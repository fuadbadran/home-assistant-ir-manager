"""A real climate entity per physical AC, with an independent belief and lock."""
from dataclasses import asdict
import json
import math
from pathlib import Path
import probatio as vol
from homeassistant.components.climate import ClimateEntity, ClimateEntityFeature, HVACMode
from homeassistant.const import ATTR_TEMPERATURE, EVENT_STATE_CHANGED, UnitOfTemperature
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv, entity_platform, entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.util.unit_conversion import TemperatureConverter
from .const import DOMAIN
from .discovery import resolve
from .engine import Belief, Controller, ControlError

async def async_setup_entry(hass,entry,async_add_entities):
    bindings=entry.options.get('devices',entry.data['devices'])
    entities=[]
    for binding in bindings:
        path=Path(__file__).parent/'profiles'/f"{binding['profile']}.json"
        profile=await hass.async_add_executor_job(lambda p=path:json.loads(p.read_text()))
        entities.append(DaikinClimate(hass,entry,binding,profile))
    async_add_entities(entities)
    platform=entity_platform.async_get_current_platform()
    platform.async_register_entity_service('resync',{
        vol.Required('power'):cv.boolean,vol.Required('mode'):str,
        vol.Required('temperature'):vol.Coerce(float),vol.Required('fan'):str},'async_resync')
    platform.async_register_entity_service('forget',{},'async_forget')
    platform.async_register_entity_service('test_profile',{vol.Required('confirm_ac_already_on'):vol.In([True])},'async_test_profile')

class DaikinClimate(ClimateEntity):
    _attr_should_poll=False
    _attr_native_temperature_unit=UnitOfTemperature.CELSIUS
    _attr_assumed_state=True
    _attr_supported_features=(ClimateEntityFeature.TARGET_TEMPERATURE|ClimateEntityFeature.FAN_MODE|
        ClimateEntityFeature.TURN_ON|ClimateEntityFeature.TURN_OFF)

    def __init__(self,hass,entry,binding,profile):
        self.hass=hass
        self.binding=binding
        self.controller=Controller(profile,binding['minimum'],binding['maximum'])
        self._attr_unique_id=binding['remote_registry_id']
        self._attr_name=binding['name']
        self._attr_min_temp=binding['minimum']
        self._attr_max_temp=binding['maximum']
        self._attr_target_temperature_step=profile['metadata']['step']
        self._store=Store(hass,1,f'{DOMAIN}.{self.unique_id}')
        self._entry=entry

    @property
    def available(self):
        remote=self.hass.states.get(resolve(self.hass,self.binding,'remote'))
        return remote is not None and remote.state not in ('unavailable','unknown')

    @property
    def hvac_modes(self):
        return [HVACMode.OFF]+[HVACMode(m) for m in self.controller.meta['modes']]

    @property
    def hvac_mode(self):
        s=self.controller.state
        return HVACMode(s.mode if s.power else 'off') if s.known else None

    @property
    def native_target_temperature(self):
        return self.controller.state.temperature

    def _sensor(self,kind):
        entity_id=resolve(self.hass,self.binding,kind)
        state=self.hass.states.get(entity_id) if entity_id else None
        try:
            value=float(state.state)
            if not math.isfinite(value):
                return None
            if kind=='temperature':
                unit=state.attributes.get('unit_of_measurement')
                if unit not in ('°C','°F'):
                    return None
                value=TemperatureConverter.convert(value,unit,UnitOfTemperature.CELSIUS)
            elif not 0<=value<=100:
                return None
            return value
        except (TypeError,ValueError,AttributeError):
            return None

    @property
    def native_current_temperature(self):
        return self._sensor('temperature')

    @property
    def current_humidity(self):
        return self._sensor('humidity')

    @property
    def fan_mode(self):
        return self.controller.state.fan

    @property
    def fan_modes(self):
        return self.controller.fans()

    @property
    def extra_state_attributes(self):
        return {'state_is_assumed':True,'power_state_known':self.controller.state.known,
                'last_operating_mode':self.controller.state.mode,'profile':self.binding['profile'],
                'ac_brand':self.binding.get('brand',self.controller.meta.get('brand','Daikin')),
                'profile_models':self.controller.meta['models'],'profile_status':self.controller.meta['status'],
                'profile_fans_by_mode':self.controller.meta['fans_by_mode'],
                'mode_has_fixed_temperature':f'{self.controller.state.mode}/{self.controller.state.fan}' in self.controller.meta.get('fixed_temperatures',{}),
                'remote_entity':resolve(self.hass,self.binding,'remote'),
                'temperature_entity':resolve(self.hass,self.binding,'temperature'),
                'humidity_entity':resolve(self.hass,self.binding,'humidity')}

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        saved=await self._store.async_load()
        if saved and saved.get('profile')==self.binding['profile']:
            try:
                belief=Belief(**saved['state'])
                self.controller.validate(belief)
                belief.known=False # Restart/reload is not evidence of physical AC power.
                self.controller.state=belief
            except (TypeError,KeyError,ValueError):
                pass
        await self._persist(self.controller.state)
        ids=[resolve(self.hass,self.binding,k) for k in ('remote','temperature','humidity')]
        @callback
        def changed(event):
            self.async_write_ha_state()
        self.async_on_remove(async_track_state_change_event(self.hass,[e for e in ids if e],changed))
        tracked={self.binding.get(k+'_registry_id') for k in ('remote','temperature','humidity')}
        @callback
        def registry_changed(event):
            if event.data.get('action')=='update' and 'entity_id' in event.data.get('changes',{}):
                current=er.async_get(self.hass).async_get(event.data.get('entity_id'))
                if current and current.id in tracked:
                    self.hass.async_create_task(self.hass.config_entries.async_reload(self._entry.entry_id))
        self.async_on_remove(self.hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED,registry_changed))
        entity=er.async_get(self.hass).async_get(self.entity_id)
        if entity and self.binding.get('area_id') and not entity.area_id:
            er.async_get(self.hass).async_update_entity(self.entity_id,area_id=self.binding['area_id'])

    async def _persist(self,state):
        await self._store.async_save({'profile':self.binding['profile'],'state':asdict(state)})
        # Controller exposes uncertainty immediately; final state is written again
        # after the operation commits in _apply/resync.
        self.async_write_ha_state()

    async def _send(self,payload):
        if not self.available:
            raise HomeAssistantError('Tuya Local remote is unavailable; inspect AC and resync')
        await self.hass.services.async_call('remote','send_command',{
            'entity_id':resolve(self.hass,self.binding,'remote'),'command':payload,'num_repeats':1},blocking=True,context=self._context)

    async def _apply(self,**changes):
        try:
            await self.controller.apply(self._send,self._persist,**changes)
        except ControlError as err:
            raise HomeAssistantError(str(err)) from err
        finally:
            self.async_write_ha_state()

    async def async_set_hvac_mode(self,hvac_mode):
        if hvac_mode not in self.hvac_modes:
            raise HomeAssistantError('Unsupported mode')
        await self._apply(**({'power':False} if hvac_mode=='off' else {'power':True,'mode':str(hvac_mode)}))

    async def async_set_temperature(self,**kwargs):
        changes={'temperature':float(kwargs[ATTR_TEMPERATURE])} if ATTR_TEMPERATURE in kwargs else {}
        if 'hvac_mode' in kwargs:
            mode=kwargs['hvac_mode']
            if mode not in self.hvac_modes:
                raise HomeAssistantError('Unsupported mode')
            changes.update({'power':False} if mode=='off' else {'power':True,'mode':str(mode)})
        await self._apply(**changes)

    async def async_set_fan_mode(self,fan_mode):
        await self._apply(fan=fan_mode)

    async def async_turn_on(self):
        await self._apply(power=True)

    async def async_turn_off(self):
        await self._apply(power=False)

    async def async_resync(self,power,mode,temperature,fan):
        try:
            await self.controller.resync(power=power,mode=mode,temperature=temperature,fan=fan,persist=self._persist)
        except ControlError as err:
            raise HomeAssistantError(str(err)) from err
        self.async_write_ha_state()

    async def async_forget(self):
        await self.controller.forget(self._persist)
        self.async_write_ha_state()

    async def async_test_profile(self,confirm_ac_already_on):
        if confirm_ac_already_on is not True:
            raise HomeAssistantError('Confirm the AC is already on before testing')
        try:
            await self.controller.test(self._send,self._persist)
        except ControlError as err:
            raise HomeAssistantError(str(err)) from err
        self.async_write_ha_state()

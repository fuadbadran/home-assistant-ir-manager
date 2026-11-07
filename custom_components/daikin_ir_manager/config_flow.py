"""UI setup: Tuya Local remote(s), Daikin model, limits and sensors."""
import json
from pathlib import Path
import probatio as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector
from .const import DOMAIN
from .discovery import describe, remote_ids

CATALOG=json.loads((Path(__file__).parent/'profiles/catalog.json').read_text())['profiles']
PROFILES={r['id']:r for r in CATALOG if r['enabled']}

def profile_selector():
    return selector.SelectSelector({'mode':'dropdown','options':[
        {'value':key,'label':f"Daikin {key} — {', '.join(row['models'])} ({row['status']})"}
        for key,row in PROFILES.items()]})

def limits_valid(profile, minimum, maximum):
    row=PROFILES[profile]
    step=row['step']
    return (row['min_temperature']<=minimum<=maximum<=row['max_temperature'] and
            all(abs((t-row['min_temperature'])/step-round((t-row['min_temperature'])/step))<1e-7 for t in (minimum,maximum)))

class SetupSteps:
    async def async_step_model(self, user_input=None):
        if user_input is not None:
            self.profile=user_input['profile']
            return await self.async_step_settings()
        return self.async_show_form(step_id='model',data_schema=vol.Schema({vol.Required('profile',default=getattr(self,'profile','1102')):profile_selector()}))

    async def async_step_settings(self, user_input=None):
        errors={}
        row=PROFILES[self.profile]
        if user_input is not None:
            minimum=float(user_input['minimum'])
            maximum=float(user_input['maximum'])
            used={d['remote_registry_id'] for entry in self.hass.config_entries.async_entries(DOMAIN) for d in entry.options.get('devices',entry.data['devices'])}
            if not self.options_mode and any(d['remote_registry_id'] in used for d in self.bindings):
                return self.async_abort(reason='already_configured')
            if len(self.bindings)==1 and not user_input.get('name','').strip():
                errors['base']='invalid_name'
            elif not limits_valid(self.profile,minimum,maximum):
                errors['base']='invalid_limits'
            else:
                devices=[]
                for binding in self.bindings:
                    item={**binding,'profile':self.profile,'minimum':minimum,'maximum':maximum}
                    if len(self.bindings)==1:
                        item['name']=user_input['name'].strip()
                        for kind in ('temperature','humidity'):
                            sensor=user_input.get(kind)
                            if sensor:
                                from homeassistant.helpers import entity_registry as er
                                entity=er.async_get(self.hass).async_get(sensor)
                                item[kind]=sensor
                                item[kind+'_registry_id']=entity.id if entity else None
                    devices.append(item)
                if self.options_mode:
                    updated={d['remote_registry_id']:d for d in self.current_devices}
                    updated.update({d['remote_registry_id']:d for d in devices})
                    return self.async_create_entry(title='',data={'devices':list(updated.values())})
                return self.async_create_entry(title=devices[0]['name'] if len(devices)==1 else f'Daikin IR — {len(devices)} ACs',data={'devices':devices})
        same_profile=len(self.bindings)==1 and self.bindings[0].get('profile')==self.profile
        minimum_default=self.bindings[0]['minimum'] if same_profile else row['min_temperature']
        maximum_default=self.bindings[0]['maximum'] if same_profile else row['max_temperature']
        schema={vol.Required('minimum',default=minimum_default):selector.NumberSelector({'min':row['min_temperature'],'max':row['max_temperature'],'step':row['step'],'mode':'box'}),
                vol.Required('maximum',default=maximum_default):selector.NumberSelector({'min':row['min_temperature'],'max':row['max_temperature'],'step':row['step'],'mode':'box'})}
        if len(self.bindings)==1:
            binding=self.bindings[0]
            schema[vol.Required('name',default=binding['name'])]=str
            for kind in ('temperature','humidity'):
                marker=vol.Optional(kind,default=binding[kind]) if binding.get(kind) else vol.Optional(kind)
                schema[marker]=selector.EntitySelector({'filter':{'domain':'sensor','device_class':kind}})
        return self.async_show_form(step_id='settings',data_schema=vol.Schema(schema),errors=errors,
            description_placeholders={'models':', '.join(row['models']),'count':str(len(self.bindings))})

class ConfigFlow(SetupSteps,config_entries.ConfigFlow,domain=DOMAIN):
    VERSION=1
    options_mode=False

    async def async_step_user(self,user_input=None):
        used={d['remote_registry_id'] for entry in self._async_current_entries() for d in entry.options.get('devices',entry.data['devices'])}
        available=remote_ids(self.hass,used)
        if not available:
            return self.async_abort(reason='no_remotes')
        errors={}
        if user_input is not None:
            try:
                selected=user_input['remotes']
                if not selected or any(e not in available for e in selected):
                    raise ValueError('Unavailable or already configured remote')
                self.bindings=[describe(self.hass,e) for e in dict.fromkeys(selected)]
                await self.async_set_unique_id('|'.join(sorted(d['remote_registry_id'] for d in self.bindings)))
                self._abort_if_unique_id_configured()
                return await self.async_step_model()
            except ValueError:
                errors['base']='invalid_remote'
        return self.async_show_form(step_id='user',data_schema=vol.Schema({vol.Required('remotes'):selector.EntitySelector({'include_entities':available,'multiple':True})}),errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return OptionsFlow()

class OptionsFlow(SetupSteps,config_entries.OptionsFlow):
    options_mode=True

    async def async_step_init(self,user_input=None):
        self.current_devices=self.config_entry.options.get('devices',self.config_entry.data['devices'])
        choices=[{'value':d['remote_registry_id'],'label':d['name']} for d in self.current_devices]
        if user_input is not None:
            self.bindings=[d for d in self.current_devices if d['remote_registry_id'] in user_input['devices']]
            if not self.bindings:
                return self.async_abort(reason='no_remotes')
            self.profile=self.bindings[0]['profile']
            return await self.async_step_model()
        return self.async_show_form(step_id='init',data_schema=vol.Schema({vol.Required('devices'):selector.SelectSelector({'options':choices,'multiple':True})}))

"""A real climate entity per physical AC, with an independent belief and lock."""

import json
import logging
import math
from asyncio import Lock, timeout
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime, timedelta
from datetime import time as clock_time
from pathlib import Path

from homeassistant.components.climate import ClimateEntity, ClimateEntityFeature, HVACMode
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import (
    async_track_point_in_utc_time,
    async_track_state_change_event,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import TemperatureConverter

from .const import BRC51D66_PROFILE, DOMAIN
from .daikin64_timer import build_off_timer
from .discovery import resolve
from .engine import Belief, Controller

_LOGGER = logging.getLogger(__name__)
_POWER_TIMER_FEEDBACK_DELAY = timedelta(seconds=61)
_RESTORE_RETRY = timedelta(seconds=30)


@dataclass(frozen=True, slots=True)
class ClockRestore:
    due: datetime
    command: str
    turn_on: bool = False


def _next_off_slot(now: datetime, requested: clock_time | None) -> datetime:
    """Resolve a real local half-hour, including across a clock transition."""
    if requested is not None and (
        requested.minute not in (0, 30)
        or requested.second
        or requested.microsecond
        or requested.tzinfo is not None
    ):
        raise ServiceValidationError('Choose an OFF time on the hour or half-hour')
    first = now.astimezone(UTC).replace(second=0, microsecond=0)
    for minute in range(1, 48 * 60 + 1):
        candidate = (first + timedelta(minutes=minute)).astimezone(now.tzinfo)
        if candidate.minute in (0, 30) and (requested is None or candidate.time() == requested):
            return candidate
    raise ServiceValidationError('No matching local OFF time is available')


async def async_setup_entry(hass, entry, async_add_entities):
    bindings = entry.options.get('devices', entry.data['devices'])
    entities = []
    for binding in bindings:
        path = Path(__file__).parent / 'profiles' / f'{binding["profile"]}.json'
        profile = await hass.async_add_executor_job(lambda p=path: json.loads(p.read_text()))
        entities.append(DaikinClimate(hass, entry, binding, profile))
    async_add_entities(entities)


class DaikinClimate(ClimateEntity):
    _attr_should_poll = False
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_assumed_state = True
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.FAN_MODE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )

    def __init__(self, hass, entry, binding, profile):
        self.hass = hass
        self.binding = binding
        self.controller = Controller(profile, binding['minimum'], binding['maximum'])
        self._attr_unique_id = binding['remote_registry_id']
        self._attr_name = binding['name']
        self._attr_min_temp = binding['minimum']
        self._attr_max_temp = binding['maximum']
        self._attr_target_temperature_step = profile['metadata']['step']
        self._store = Store(hass, 1, f'{DOMAIN}.{self.unique_id}')
        self._entry = entry
        self._operation_lock = Lock()
        self._power_timer_at: datetime | None = None
        self._timer_turns_on = False
        self._power_timer_unsubscribe = None
        self._clock_restore: ClockRestore | None = None
        self._clock_restore_unsubscribe = None

    @property
    def available(self):
        remote = self.hass.states.get(resolve(self.hass, self.binding, 'remote'))
        return remote is not None and remote.state not in ('unavailable', 'unknown')

    @property
    def hvac_modes(self):
        return [HVACMode.OFF] + [HVACMode(m) for m in self.controller.meta['modes']]

    @property
    def hvac_mode(self):
        s = self.controller.state
        return HVACMode(s.mode if s.power else 'off') if s.known else None

    @property
    def native_target_temperature(self):
        return self.controller.state.temperature

    def _sensor(self, kind):
        entity_id = resolve(self.hass, self.binding, kind)
        state = self.hass.states.get(entity_id) if entity_id else None
        try:
            value = float(state.state)
            if not math.isfinite(value):
                return None
            if kind == 'temperature':
                unit = state.attributes.get('unit_of_measurement')
                if unit not in ('°C', '°F'):
                    return None
                value = TemperatureConverter.convert(value, unit, UnitOfTemperature.CELSIUS)
            elif not 0 <= value <= 100:
                return None
            return value
        except (TypeError, ValueError, AttributeError):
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
    def _native_power_timer(self):
        return (
            self.binding['profile'] == BRC51D66_PROFILE
            and self.binding.get('native_off_brc51d66') is True
        )

    @property
    def _explicit_off(self):
        return self.controller.meta['power'] == 'explicit'

    @property
    def extra_state_attributes(self):
        attributes = {
            'state_is_assumed': True,
            'power_state_known': self.controller.state.known,
            'direct_control': True,
            'power_command_type': self.controller.meta['power'],
            'last_operating_mode': self.controller.state.mode,
            'profile': self.binding['profile'],
            'ac_brand': self.binding.get('brand', self.controller.meta.get('brand', 'Daikin')),
            'profile_models': self.controller.meta['models'],
            'profile_status': self.controller.meta['status'],
            'profile_fans_by_mode': self.controller.meta['fans_by_mode'],
            'mode_has_fixed_temperature': f'{self.controller.state.mode}/{self.controller.state.fan}'
            in self.controller.meta.get('fixed_temperatures', {}),
            'remote_entity': resolve(self.hass, self.binding, 'remote'),
            'temperature_entity': resolve(self.hass, self.binding, 'temperature'),
            'humidity_entity': resolve(self.hass, self.binding, 'humidity'),
        }
        if self._native_power_timer or self._explicit_off:
            attributes['off_timer_supported'] = True
        if self._power_timer_at is not None:
            timer_key = 'on_timer_at' if self._timer_turns_on else 'off_timer_at'
            attributes[timer_key] = self._power_timer_at.isoformat()
            if not (self._native_power_timer or self._explicit_off):
                attributes['legacy_timer_pending'] = True
        if self._native_power_timer:
            attributes['fast_off_supported'] = True
        if self._clock_restore is not None:
            pending_key = 'fast_on_pending' if self._clock_restore.turn_on else 'fast_off_pending'
            attributes[pending_key] = True
        return attributes

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        saved = await self._store.async_load()
        if saved and saved.get('profile') == self.binding['profile']:
            try:
                belief = Belief(**saved['state'])
                self.controller.validate(belief)
                # Restore the last assumed command state; it is not physical
                # feedback, and no manual status setup is required on restart.
                self.controller.state = belief
            except (TypeError, KeyError, ValueError):
                pass
            # Recover timers already sent by older releases, even if the user
            # has not yet explicitly opted into the verified BRC51D66 OFF path.
            if self.binding['profile'] == BRC51D66_PROFILE or self._explicit_off:
                on_timer = (
                    saved.get('on_timer_at')
                    if self.binding['profile'] == BRC51D66_PROFILE
                    else None
                )
                timer = on_timer or saved.get('off_timer_at')
                if isinstance(timer, str):
                    try:
                        when = datetime.fromisoformat(timer)
                        if when.tzinfo is not None:
                            self._power_timer_at = when
                            self._timer_turns_on = on_timer is not None
                    except ValueError:
                        pass
        if saved and isinstance(restore := saved.get('clock_restore'), dict):
            try:
                due = datetime.fromisoformat(restore['due'])
                command = restore['command']
                if (
                    due.tzinfo is not None
                    and isinstance(command, str)
                    and command.startswith('b64:')
                ):
                    self._clock_restore = ClockRestore(due, command, restore.get('turn_on') is True)
            except (KeyError, TypeError, ValueError):
                pass
        if not await self._async_finish_expired_timer():
            await self._persist(self.controller.state)
        self.async_on_remove(self._cancel_power_timer_tracking)
        self.async_on_remove(self._cancel_clock_restore_tracking)
        if self._power_timer_unsubscribe is None:
            self._track_power_timer()
        self._track_clock_restore()
        ids = [resolve(self.hass, self.binding, k) for k in ('remote', 'temperature', 'humidity')]

        @callback
        def changed(event):
            self.async_write_ha_state()

        self.async_on_remove(
            async_track_state_change_event(self.hass, [e for e in ids if e], changed)
        )
        tracked = {
            self.binding.get(k + '_registry_id') for k in ('remote', 'temperature', 'humidity')
        }

        @callback
        def registry_changed(event):
            if event.data.get('action') == 'update' and 'entity_id' in event.data.get(
                'changes', {}
            ):
                current = er.async_get(self.hass).async_get(event.data.get('entity_id'))
                if current and current.id in tracked:
                    self.hass.async_create_task(
                        self.hass.config_entries.async_reload(self._entry.entry_id)
                    )

        self.async_on_remove(
            self.hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, registry_changed)
        )
        entity = er.async_get(self.hass).async_get(self.entity_id)
        if entity and self.binding.get('area_id') and not entity.area_id:
            er.async_get(self.hass).async_update_entity(
                self.entity_id, area_id=self.binding['area_id']
            )

    async def _persist(self, state):
        saved = {'profile': self.binding['profile'], 'state': asdict(state)}
        if self._power_timer_at is not None:
            timer_key = 'on_timer_at' if self._timer_turns_on else 'off_timer_at'
            saved[timer_key] = self._power_timer_at.isoformat()
        if self._clock_restore is not None:
            saved['clock_restore'] = {
                'due': self._clock_restore.due.isoformat(),
                'command': self._clock_restore.command,
                'turn_on': self._clock_restore.turn_on,
            }
        await self._store.async_save(saved)
        # Controller exposes uncertainty immediately; final state is written again
        # after the operation commits in _apply.
        self.async_write_ha_state()

    async def _send(self, payload):
        if not self.available:
            raise HomeAssistantError('Tuya Local IR device is offline; check its power and Wi-Fi')
        await self.hass.services.async_call(
            'remote',
            'send_command',
            {
                'entity_id': resolve(self.hass, self.binding, 'remote'),
                'command': payload,
                'num_repeats': 1,
            },
            blocking=True,
            context=self._context,
        )

    async def _send_control(self, payload):
        if (
            self._native_power_timer
            and self._power_timer_at is not None
            and not self._timer_turns_on
        ):
            now = dt_util.now()
            if self._power_timer_at.timestamp() > now.timestamp():
                target = self._power_timer_at.astimezone(now.tzinfo).time()
                payload = build_off_timer(payload, now, target, preserve_toggle=True)
        await self._send(payload)

    @callback
    def _cancel_power_timer_tracking(self):
        if self._power_timer_unsubscribe is not None:
            self._power_timer_unsubscribe()
            self._power_timer_unsubscribe = None

    @callback
    def _track_power_timer(self, retry_at=None):
        self._cancel_power_timer_tracking()
        if self._power_timer_at is not None:
            self._power_timer_unsubscribe = async_track_point_in_utc_time(
                self.hass,
                self._async_power_timer_elapsed,
                retry_at or self._power_timer_at,
            )

    async def _async_power_timer_elapsed(self, _when):
        async with self._operation_lock:
            await self._async_finish_expired_timer()

    async def _async_finish_expired_timer(self):
        if (
            self._power_timer_at is None
            or self._power_timer_at.timestamp() > dt_util.now().timestamp()
        ):
            return False
        if self._explicit_off:
            try:
                await self.controller.apply(self._send, self._persist, power=False)
            except Exception as err:
                _LOGGER.warning('%s: scheduled OFF could not be sent; retrying: %s', self.name, err)
                self._track_power_timer(dt_util.utcnow() + _RESTORE_RETRY)
                return False
        self._power_timer_at = None
        self._cancel_power_timer_tracking()
        # The thermostat executes native timers without a follow-up power frame.
        # Never infer ON from the previously unverified generated ON timer.
        # For a legacy timer on a not-confirmed model, its physical result is
        # likewise unknown; preserve the ability to restore its clock.
        verified = self._explicit_off or (self._native_power_timer and not self._timer_turns_on)
        self.controller.state = replace(
            self.controller.state, power=self._timer_turns_on, known=verified
        )
        await self._persist(self.controller.state)
        return True

    @callback
    def _cancel_clock_restore_tracking(self):
        if self._clock_restore_unsubscribe is not None:
            self._clock_restore_unsubscribe()
            self._clock_restore_unsubscribe = None

    @callback
    def _track_clock_restore(self, retry_at=None):
        self._cancel_clock_restore_tracking()
        if self._clock_restore is not None:
            when = max(self._clock_restore.due, retry_at or dt_util.utcnow())
            self._clock_restore_unsubscribe = async_track_point_in_utc_time(
                self.hass,
                self._async_restore_clock,
                when,
            )

    async def _async_restore_clock(self, _when):
        async with self._operation_lock:
            restore = self._clock_restore
            if restore is None or restore.due > dt_util.utcnow():
                return
            await self._async_finish_expired_timer()
            try:
                payload = build_off_timer(restore.command, dt_util.now(), None)
                await self._send(payload)
            except Exception as err:
                _LOGGER.warning('%s: thermostat clock restore will be retried: %s', self.name, err)
                self._track_clock_restore(dt_util.utcnow() + _RESTORE_RETRY)
                return
            if restore.turn_on or not self._native_power_timer:
                self.controller.state = replace(self.controller.state, known=False)
            self._clock_restore = None
            self._cancel_clock_restore_tracking()
            await self._persist(self.controller.state)

    def _neutral_command(self, state):
        try:
            return self.controller.profile['commands'][self.controller.validate(state)]['normal']
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err

    async def _async_fast_off(self, **settings):
        async with self._operation_lock:
            await self._async_finish_expired_timer()
            if (self._clock_restore is not None and self._clock_restore.turn_on) or (
                self._power_timer_at is not None and self._timer_turns_on
            ):
                raise ServiceValidationError(
                    'Wait for legacy ON timer clock restoration, or cancel it'
                )
            if not self.available:
                raise HomeAssistantError(
                    'Tuya Local IR device is offline; check its power and Wi-Fi'
                )
            state = replace(self.controller.state, **settings)
            if 'mode' in settings and state.fan not in (fans := self.controller.fans(state.mode)):
                state.fan = fans[0]
            command = self._neutral_command(state)
            previous_restore = self._clock_restore
            if (
                self._power_timer_at is not None
                and previous_restore is not None
                and not previous_restore.turn_on
                and previous_restore.command == command
            ):
                return
            now = dt_util.now()
            synthetic = now.replace(hour=0, minute=59, second=0, microsecond=0)
            try:
                payload = build_off_timer(command, synthetic, clock_time(1, 0))
            except ValueError as err:
                raise HomeAssistantError(str(err)) from err

            # This command replaces an older timer on the thermostat. Journal
            # clock recovery and discard its old feedback deadline before IO.
            previous_deadline = self._power_timer_at
            previous_state = self.controller.state
            self.controller.state = replace(previous_state, known=False)
            self._power_timer_at = None
            self._clock_restore = ClockRestore(now.astimezone(UTC) + timedelta(seconds=90), command)
            try:
                await self._persist(self.controller.state)
            except Exception:
                self.controller.state = previous_state
                self._power_timer_at = previous_deadline
                self._clock_restore = previous_restore
                raise
            self._track_power_timer()
            self._track_clock_restore()
            try:
                async with timeout(15):
                    await self._send(payload)
            except TimeoutError as err:
                raise HomeAssistantError(
                    'IR send timed out. Clock restoration will still be attempted.'
                ) from err

            # Give the native timer time to run before reporting its result
            # and clearing the timer with the clock restore.
            self._power_timer_at = dt_util.now().astimezone(UTC) + _POWER_TIMER_FEEDBACK_DELAY
            self._timer_turns_on = False
            self._clock_restore = ClockRestore(self._power_timer_at, command)
            self.controller.state = state
            self._track_power_timer()
            self._track_clock_restore()
            await self._persist(state)

    async def async_set_off_timer(self, time=None):
        """Send a native OFF schedule to the selected BRC51D66."""
        await self._async_update_off_timer(time, cancel=False)

    async def async_cancel_off_timer(self):
        """Clear the scheduled power change without toggling power."""
        await self._async_update_off_timer(None, cancel=True)

    async def _async_update_off_timer(self, requested, *, cancel):
        if not (
            self._native_power_timer
            or self._explicit_off
            or (cancel and (self._clock_restore or self._power_timer_at is not None))
        ):
            raise ServiceValidationError('This AC does not have a supported OFF timer')
        async with self._operation_lock:
            if not cancel or not self._explicit_off:
                await self._async_finish_expired_timer()
            if self._clock_restore is not None and not cancel:
                raise ServiceValidationError('Wait for the one-minute power timer to finish')
            now = dt_util.now()
            when = None if cancel else _next_off_slot(now, requested)
            if (
                self._native_power_timer
                or self._clock_restore is not None
                or (cancel and not self._explicit_off and self._power_timer_at is not None)
            ):
                target = when.time() if when is not None else None
                neutral = (
                    self._clock_restore.command
                    if self._clock_restore is not None
                    else self._neutral_command(self.controller.state)
                )
                try:
                    payload = build_off_timer(neutral, now, target)
                except ValueError as err:
                    raise HomeAssistantError(str(err)) from err
                await self._send(payload)
            if cancel:
                if self._timer_turns_on or (
                    self._clock_restore is not None and self._clock_restore.turn_on
                ):
                    self.controller.state = replace(self.controller.state, known=False)
                self._clock_restore = None
                self._cancel_clock_restore_tracking()
            self._power_timer_at = when
            self._timer_turns_on = False
            self._track_power_timer()
            await self._persist(self.controller.state)

    async def _apply(self, **changes):
        if self._native_power_timer and changes.get('power') is False:
            await self._async_fast_off(**{k: v for k, v in changes.items() if k != 'power'})
            return
        try:
            async with self._operation_lock:
                await self._async_finish_expired_timer()
                if self._clock_restore is not None:
                    raise ServiceValidationError('Wait for the one-minute power timer to finish')
                if self._power_timer_at is not None and (
                    self._timer_turns_on or not (self._native_power_timer or self._explicit_off)
                ):
                    raise ServiceValidationError(
                        'Cancel the legacy timer before sending captured commands'
                    )
                await self.controller.apply(self._send_control, self._persist, **changes)
        except ValueError as err:
            raise HomeAssistantError(str(err)) from err
        finally:
            self.async_write_ha_state()

    async def async_set_hvac_mode(self, hvac_mode):
        if hvac_mode not in self.hvac_modes:
            raise HomeAssistantError('Unsupported mode')
        await self._apply(
            **({'power': False} if hvac_mode == 'off' else {'power': True, 'mode': str(hvac_mode)})
        )

    async def async_set_temperature(self, **kwargs):
        changes = (
            {'temperature': float(kwargs[ATTR_TEMPERATURE])} if ATTR_TEMPERATURE in kwargs else {}
        )
        if 'hvac_mode' in kwargs:
            mode = kwargs['hvac_mode']
            if mode not in self.hvac_modes:
                raise HomeAssistantError('Unsupported mode')
            changes.update(
                {'power': False} if mode == 'off' else {'power': True, 'mode': str(mode)}
            )
        await self._apply(**changes)

    async def async_set_fan_mode(self, fan_mode):
        await self._apply(fan=fan_mode)

    async def async_turn_on(self):
        await self._apply(power=True)

    async def async_turn_off(self):
        await self._apply(power=False)

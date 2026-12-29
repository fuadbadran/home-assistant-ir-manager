"""UI setup: Tuya Local remote(s), Daikin model, limits and sensors."""

import json
from pathlib import Path

import probatio as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import BRC51D66_PROFILE, DOMAIN
from .discovery import describe, remote_ids

CATALOG = json.loads((Path(__file__).parent / 'profiles/catalog.json').read_text())['profiles']
PROFILES = {r['id']: r for r in CATALOG if r['enabled']}


def source_brand(brand):
    return 'Fujitsu' if brand == 'O General' else brand


def available_brands():
    brands = sorted({r.get('brand', 'Daikin') for r in PROFILES.values()})
    if 'Fujitsu' in brands:
        brands.append('O General')
    return sorted(brands)


def brand_profiles(brand):
    return {
        key: row
        for key, row in PROFILES.items()
        if row.get('brand', 'Daikin') == source_brand(brand)
    }


def profile_selector(brand):
    return selector.SelectSelector(
        {
            'mode': 'dropdown',
            'options': [
                {
                    'value': key,
                    'label': f'{", ".join(row["models"]) or "Unspecified model"} — file {key}',
                }
                for key, row in brand_profiles(brand).items()
            ],
        }
    )


def limits_valid(profile, minimum, maximum):
    row = PROFILES[profile]
    step = row['step']
    return row['min_temperature'] <= minimum <= maximum <= row['max_temperature'] and all(
        abs((t - row['min_temperature']) / step - round((t - row['min_temperature']) / step)) < 1e-7
        for t in (minimum, maximum)
    )


class SetupSteps:
    async def async_step_brand(self, user_input=None):
        if user_input is not None:
            self.brand = user_input['brand']
            choices = brand_profiles(self.brand)
            if not choices:
                return self.async_abort(reason='no_profiles')
            if getattr(self, 'profile', None) not in choices:
                self.profile = '1102' if self.brand == 'Daikin' else next(iter(choices))
            return await self.async_step_model()
        return self.async_show_form(
            step_id='brand',
            data_schema=vol.Schema(
                {
                    vol.Required(
                        'brand', default=getattr(self, 'brand', 'Daikin')
                    ): selector.SelectSelector({'mode': 'dropdown', 'options': available_brands()})
                }
            ),
        )

    async def async_step_model(self, user_input=None):
        if user_input is not None:
            if user_input['profile'] not in brand_profiles(self.brand):
                return self.async_abort(reason='no_profiles')
            self.profile = user_input['profile']
            return await self.async_step_settings()
        note = (
            'O General: these are Fujitsu-family candidates, not confirmed O General model matches. Test your exact unit.'
            if self.brand == 'O General'
            else 'Match the model number on your AC or original remote. These files need testing on your equipment.'
        )
        if self.brand == 'Daikin':
            note += ' File 1102 uses captured ON frames. Its native OFF timer was verified only on thermostat BRC51D66 and must be enabled explicitly in the next step.'
        return self.async_show_form(
            step_id='model',
            data_schema=vol.Schema(
                {vol.Required('profile', default=self.profile): profile_selector(self.brand)}
            ),
            description_placeholders={'brand': self.brand, 'compatibility': note},
        )

    async def async_step_settings(self, user_input=None):
        errors = {}
        row = PROFILES[self.profile]
        if user_input is not None:
            minimum = float(user_input['minimum'])
            maximum = float(user_input['maximum'])
            used = {
                d['remote_registry_id']
                for entry in self.hass.config_entries.async_entries(DOMAIN)
                for d in entry.options.get('devices', entry.data['devices'])
            }
            if not self.options_mode and any(
                d['remote_registry_id'] in used for d in self.bindings
            ):
                return self.async_abort(reason='already_configured')
            if len(self.bindings) == 1 and not user_input.get('name', '').strip():
                errors['base'] = 'invalid_name'
            elif not limits_valid(self.profile, minimum, maximum):
                errors['base'] = 'invalid_limits'
            else:
                devices = []
                for binding in self.bindings:
                    item = {
                        **binding,
                        'brand': self.brand,
                        'profile': self.profile,
                        'minimum': minimum,
                        'maximum': maximum,
                    }
                    item['native_off_brc51d66'] = (
                        self.profile == BRC51D66_PROFILE
                        and user_input.get('native_off_brc51d66') is True
                    )
                    if len(self.bindings) == 1:
                        item['name'] = user_input['name'].strip()
                        for kind in ('temperature', 'humidity'):
                            sensor = user_input.get(kind)
                            if sensor:
                                from homeassistant.helpers import entity_registry as er

                                entity = er.async_get(self.hass).async_get(sensor)
                                item[kind] = sensor
                                item[kind + '_registry_id'] = entity.id if entity else None
                    devices.append(item)
                if self.options_mode:
                    updated = {d['remote_registry_id']: d for d in self.current_devices}
                    updated.update({d['remote_registry_id']: d for d in devices})
                    updated_devices = list(updated.values())
                    title = (
                        updated_devices[0]['name']
                        if len(updated_devices) == 1
                        else f'IR ACs — {len(updated_devices)} ACs'
                    )
                    self.hass.config_entries.async_update_entry(self.config_entry, title=title)
                    return self.async_create_entry(title='', data={'devices': updated_devices})
                return self.async_create_entry(
                    title=devices[0]['name']
                    if len(devices) == 1
                    else f'IR ACs — {len(devices)} ACs',
                    data={'devices': devices},
                )
        same_profile = len(self.bindings) == 1 and self.bindings[0].get('profile') == self.profile
        minimum_default = (user_input or {}).get(
            'minimum', self.bindings[0]['minimum'] if same_profile else row['min_temperature']
        )
        maximum_default = (user_input or {}).get(
            'maximum', self.bindings[0]['maximum'] if same_profile else row['max_temperature']
        )
        schema = {}
        if len(self.bindings) == 1:
            binding = self.bindings[0]
            name_default = (user_input or {}).get(
                'name', binding['name'] if self.options_mode else ''
            )
            schema[vol.Required('name', default=name_default)] = str
        schema.update(
            {
                vol.Required('minimum', default=minimum_default): selector.NumberSelector(
                    {
                        'min': row['min_temperature'],
                        'max': row['max_temperature'],
                        'step': row['step'],
                        'mode': 'box',
                    }
                ),
                vol.Required('maximum', default=maximum_default): selector.NumberSelector(
                    {
                        'min': row['min_temperature'],
                        'max': row['max_temperature'],
                        'step': row['step'],
                        'mode': 'box',
                    }
                ),
            }
        )
        if self.profile == BRC51D66_PROFILE:
            confirmed = all(
                b.get('profile') == BRC51D66_PROFILE and b.get('native_off_brc51d66') is True
                for b in self.bindings
            )
            schema[
                vol.Required(
                    'native_off_brc51d66',
                    default=(user_input or {}).get('native_off_brc51d66', confirmed),
                )
            ] = selector.BooleanSelector()
        if len(self.bindings) == 1:
            binding = self.bindings[0]
            for kind in ('temperature', 'humidity'):
                marker = (
                    vol.Optional(kind, default=binding[kind])
                    if binding.get(kind)
                    else vol.Optional(kind)
                )
                schema[marker] = selector.EntitySelector(
                    {'filter': {'domain': 'sensor', 'device_class': kind}}
                )
        return self.async_show_form(
            step_id='settings',
            data_schema=vol.Schema(schema),
            errors=errors,
            description_placeholders={
                'models': ', '.join(row['models']),
                'count': str(len(self.bindings)),
            },
        )


class ConfigFlow(SetupSteps, config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1
    options_mode = False

    async def async_step_user(self, user_input=None):
        used = {
            d['remote_registry_id']
            for entry in self._async_current_entries()
            for d in entry.options.get('devices', entry.data['devices'])
        }
        available = remote_ids(self.hass, used)
        if not available:
            return self.async_abort(reason='no_remotes')
        errors = {}
        if user_input is not None:
            try:
                selected = user_input['remotes']
                if not selected or any(e not in available for e in selected):
                    raise ValueError('Unavailable or already configured remote')
                self.bindings = [describe(self.hass, e) for e in dict.fromkeys(selected)]
                await self.async_set_unique_id(
                    '|'.join(sorted(d['remote_registry_id'] for d in self.bindings))
                )
                self._abort_if_unique_id_configured()
                return await self.async_step_brand()
            except ValueError:
                errors['base'] = 'invalid_remote'
        return self.async_show_form(
            step_id='user',
            data_schema=vol.Schema(
                {
                    vol.Required('remotes'): selector.EntitySelector(
                        {'include_entities': available, 'multiple': True}
                    )
                }
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return OptionsFlow()


class OptionsFlow(SetupSteps, config_entries.OptionsFlow):
    options_mode = True

    async def async_step_init(self, user_input=None):
        self.current_devices = self.config_entry.options.get(
            'devices', self.config_entry.data['devices']
        )
        choices = [
            {'value': d['remote_registry_id'], 'label': d['name']} for d in self.current_devices
        ]
        if user_input is not None:
            self.bindings = [
                d for d in self.current_devices if d['remote_registry_id'] in user_input['devices']
            ]
            if not self.bindings:
                return self.async_abort(reason='no_remotes')
            self.profile = self.bindings[0]['profile']
            self.brand = self.bindings[0].get(
                'brand', PROFILES[self.profile].get('brand', 'Daikin')
            )
            return await self.async_step_brand()
        return self.async_show_form(
            step_id='init',
            data_schema=vol.Schema(
                {
                    vol.Required('devices'): selector.SelectSelector(
                        {'options': choices, 'multiple': True}
                    )
                }
            ),
        )

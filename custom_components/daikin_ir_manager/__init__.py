"""Daikin IR Manager, using existing Tuya Local entities only."""

from pathlib import Path

import probatio as vol
from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import SupportsResponse
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_platform_entity_service

from .const import DOMAIN, PLATFORMS, VERSION

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

CARD_PATH = '/daikin_ir_manager/remote-card.js'
LEGACY_CARD_PATH = '/local/home-assistant-ir-manager/remote-card.js'


async def _register_card(hass):
    """Serve only our packaged asset; migrate exact storage resources in place."""
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_PATH, str(Path(__file__).parent / 'frontend/remote-card.js'), False)]
    )
    url = f'{CARD_PATH}?v={VERSION}'
    frontend.add_extra_js_url(hass, url)
    await _register_storage_resource(hass, url)


async def _register_storage_resource(hass, url):
    lovelace = hass.data['lovelace']
    if lovelace.resource_mode != 'storage':
        return
    resources = lovelace.resources
    await resources.async_get_info()
    matches = [
        r
        for r in resources.async_items()
        if r['url'].split('?', 1)[0] in (CARD_PATH, LEGACY_CARD_PATH)
    ]
    if not matches:
        await resources.async_create_item({'res_type': 'module', 'url': url})
        return
    # Prefer a current entry if both paths already exist. Otherwise move the
    # legacy entry, retaining its storage ID. Never touch other resources.
    existing = next((r for r in matches if r['url'].split('?', 1)[0] == CARD_PATH), matches[0])
    if existing['url'] != url or existing['type'] != 'module':
        await resources.async_update_item(existing['id'], {'res_type': 'module', 'url': url})
    for duplicate in matches:
        if duplicate['id'] != existing['id']:
            await resources.async_delete_item(duplicate['id'])


async def async_setup(hass, config):
    hass.data.setdefault(DOMAIN, {})
    await _register_card(hass)

    async def dashboard(call):
        return {
            'dashboard': {
                'title': 'Home Assistant IR Manager by Fuad Badran',
                'views': [
                    {
                        'title': 'Your ACs',
                        'path': 'acs',
                        'type': 'panel',
                        'cards': [{'type': 'custom:daikin-ir-manager'}],
                    }
                ],
            }
        }

    hass.services.async_register(
        DOMAIN,
        'dashboard',
        dashboard,
        schema=vol.Schema({}),
        supports_response=SupportsResponse.ONLY,
    )
    async_register_platform_entity_service(
        hass,
        DOMAIN,
        'set_off_timer',
        entity_domain='climate',
        schema={vol.Optional('time'): cv.time},
        func='async_set_off_timer',
    )
    async_register_platform_entity_service(
        hass,
        DOMAIN,
        'cancel_off_timer',
        entity_domain='climate',
        schema={},
        func='async_cancel_off_timer',
    )
    return True


async def async_setup_entry(hass, entry):
    entry.async_on_unload(entry.add_update_listener(_reload))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _reload(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

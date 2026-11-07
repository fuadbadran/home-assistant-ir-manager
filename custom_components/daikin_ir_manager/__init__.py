"""Daikin IR Manager, using existing Tuya Local entities only."""
from pathlib import Path
import probatio as vol
from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import SupportsResponse
from homeassistant.helpers import config_validation as cv, entity_registry as er
from .const import DOMAIN, PLATFORMS, VERSION

CONFIG_SCHEMA=cv.config_entry_only_config_schema(DOMAIN)

async def async_setup(hass, config):
    hass.data.setdefault(DOMAIN,{})
    await hass.http.async_register_static_paths([StaticPathConfig('/daikin_ir_manager/remote-card.js',str(Path(__file__).parent/'frontend/remote-card.js'),False)])
    frontend.add_extra_js_url(hass,f'/daikin_ir_manager/remote-card.js?v={VERSION}')

    async def dashboard(call):
        return {'dashboard':{'title':'Home Assistant IR Manager by Fuad Badran','views':[{
            'title':'Your ACs','path':'acs','type':'panel',
            'cards':[{'type':'custom:daikin-ir-manager'}]
        }]}}
    hass.services.async_register(DOMAIN,'dashboard',dashboard,schema=vol.Schema({}),supports_response=SupportsResponse.ONLY)
    return True

async def async_setup_entry(hass,entry):
    entry.async_on_unload(entry.add_update_listener(_reload))
    await hass.config_entries.async_forward_entry_setups(entry,PLATFORMS)
    return True

async def _reload(hass,entry):
    await hass.config_entries.async_reload(entry.entry_id)

async def async_unload_entry(hass,entry):
    return await hass.config_entries.async_unload_platforms(entry,PLATFORMS)

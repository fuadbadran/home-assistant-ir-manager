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
        registry=er.async_get(hass)
        entities=[e for e in registry.entities.values() if e.domain=='climate' and e.platform==DOMAIN and not e.disabled_by]
        return {'dashboard':{'title':'Daikin Remotes','views':[{
            'title':e.name or e.original_name or e.entity_id,'path':e.unique_id,
            'type':'sections','max_columns':1,'sections':[{'type':'grid','cards':[{'type':'custom:daikin-ir-remote','entity':e.entity_id}]}]
        } for e in entities]}}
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

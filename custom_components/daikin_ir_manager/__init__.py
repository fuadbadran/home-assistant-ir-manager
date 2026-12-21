"""Daikin IR Manager, using existing Tuya Local entities only."""
from pathlib import Path
import shutil
import probatio as vol
from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import SupportsResponse
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.service import async_register_platform_entity_service
from .const import DOMAIN, PLATFORMS, VERSION
from .definition_guard import register_guard

CONFIG_SCHEMA=cv.config_entry_only_config_schema(DOMAIN)

async def async_setup(hass, config):
    hass.data.setdefault(DOMAIN,{})
    await hass.http.async_register_static_paths([StaticPathConfig('/daikin_ir_manager/remote-card.js',str(Path(__file__).parent/'frontend/remote-card.js'),False)])
    # The public asset contains UI code only. Keep it available even when the
    # user removes every config entry and the integration is not loaded at boot.
    asset=Path(hass.config.path('www/home-assistant-ir-manager/remote-card.js'))
    def install_asset():
        asset.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(Path(__file__).parent/'frontend/remote-card.js',asset)
    await hass.async_add_executor_job(install_asset)
    url=f'/local/home-assistant-ir-manager/remote-card.js?v={VERSION}'
    await hass.http.async_register_static_paths([StaticPathConfig('/local/home-assistant-ir-manager/remote-card.js',str(asset),False)])
    frontend.add_extra_js_url(hass,url)
    lovelace=hass.data['lovelace']
    if lovelace.resource_mode=='storage':
        resources=lovelace.resources
        await resources.async_get_info()
        existing=next((r for r in resources.async_items() if r['url'].split('?')[0]=='/local/home-assistant-ir-manager/remote-card.js'),None)
        if existing:
            await resources.async_update_item(existing['id'],{'res_type':'module','url':url})
        else:
            await resources.async_create_item({'res_type':'module','url':url})

    async def dashboard(call):
        return {'dashboard':{'title':'Home Assistant IR Manager by Fuad Badran','views':[{
            'title':'Your ACs','path':'acs','type':'panel',
            'cards':[{'type':'custom:daikin-ir-manager'}]
        }]}}
    hass.services.async_register(DOMAIN,'dashboard',dashboard,schema=vol.Schema({}),supports_response=SupportsResponse.ONLY)
    async_register_platform_entity_service(
        hass, DOMAIN, 'set_off_timer', entity_domain='climate',
        schema={vol.Optional('time'): cv.time}, func='async_set_off_timer',
    )
    async_register_platform_entity_service(
        hass, DOMAIN, 'cancel_off_timer', entity_domain='climate',
        schema={}, func='async_cancel_off_timer',
    )
    register_guard(hass)
    return True

async def async_setup_entry(hass,entry):
    entry.async_on_unload(entry.add_update_listener(_reload))
    await hass.config_entries.async_forward_entry_setups(entry,PLATFORMS)
    return True

async def _reload(hass,entry):
    await hass.config_entries.async_reload(entry.entry_id)

async def async_unload_entry(hass,entry):
    return await hass.config_entries.async_unload_platforms(entry,PLATFORMS)

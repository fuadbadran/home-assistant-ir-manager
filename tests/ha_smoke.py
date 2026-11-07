"""Run against actual HA in Linux CI, using a fake local remote (no hardware)."""
import asyncio
from pathlib import Path
import shutil
import sys
import tempfile
import logging

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.helpers import entity_registry as er
from homeassistant import loader
from homeassistant.bootstrap import async_from_config_dict

async def main():
    with tempfile.TemporaryDirectory() as temporary:
        root=Path(temporary)
        shutil.copytree(Path(__file__).resolve().parents[1]/'custom_components',root/'custom_components',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        hass=HomeAssistant(str(root))
        try:
            loader.async_setup(hass)
            assert await async_from_config_dict({},hass) is not None
            assert await async_setup_component(hass,'daikin_ir_manager',{})
            asset=root/'www/home-assistant-ir-manager/remote-card.js'
            assert asset.is_file()
            resources=hass.data['lovelace'].resources
            await resources.async_get_info()
            assert any(r['url'].startswith('/local/home-assistant-ir-manager/remote-card.js?') for r in resources.async_items())
            registry=er.async_get(hass)
            remote=registry.async_get_or_create('remote','tuya_local','fake-remote-room1',suggested_object_id='ci_room1')
            hass.states.async_set(remote.entity_id,'on')
            result=await hass.config_entries.flow.async_init('daikin_ir_manager',context={'source':'user'})
            assert result['step_id']=='user',result
            result=await hass.config_entries.flow.async_configure(result['flow_id'],{'remotes':[remote.entity_id]})
            assert result['step_id']=='brand',result
            result=await hass.config_entries.flow.async_configure(result['flow_id'],{'brand':'Daikin'})
            assert result['step_id']=='model',result
            result=await hass.config_entries.flow.async_configure(result['flow_id'],{'profile':'1102'})
            assert result['step_id']=='settings',result
            result=await hass.config_entries.flow.async_configure(result['flow_id'],{'name':'CI Room 1','minimum':18,'maximum':28})
            assert result['type']=='create_entry',result
            await hass.async_block_till_done()
            climate=next(e.entity_id for e in registry.entities.values() if e.platform=='daikin_ir_manager')
            state=hass.states.get(climate)
            assert state is not None
            assert state.attributes['power_state_known'] is False
            assert state.attributes['min_temp']==18 and state.attributes['max_temp']==28
            assert state.attributes['friendly_name']=='CI Room 1'
            # Renaming through entry options updates the title and entity name,
            # while preserving the registry ID and stable climate entity ID.
            options=await hass.config_entries.options.async_init(result['result'].entry_id)
            options=await hass.config_entries.options.async_configure(options['flow_id'],{'devices':[remote.id]})
            assert options['step_id']=='brand',options
            options=await hass.config_entries.options.async_configure(options['flow_id'],{'brand':'Daikin'})
            options=await hass.config_entries.options.async_configure(options['flow_id'],{'profile':'1102'})
            options=await hass.config_entries.options.async_configure(options['flow_id'],{'name':'Living Room AC','minimum':18,'maximum':28})
            assert options['type']=='create_entry',options
            await hass.async_block_till_done()
            assert result['result'].title=='Living Room AC'
            assert hass.states.get(climate).attributes['friendly_name']=='Living Room AC'
            sent=[]
            async def capture(call):sent.append(call.data)
            hass.services.async_register('remote','send_command',capture)
            # No status service or observation step exists or is required.
            assert not hass.services.has_service('daikin_ir_manager','resync')
            assert not hass.services.has_service('daikin_ir_manager','test_profile')
            await hass.services.async_call('climate','set_temperature',{'entity_id':climate,'temperature':25},blocking=True)
            assert len(sent)==1 and hass.states.get(climate).state=='cool',sent
            await hass.services.async_call('climate','turn_on',{'entity_id':climate},blocking=True)
            assert len(sent)==2 and sent[0]['entity_id']==remote.entity_id,sent
            assert sent[0]['command'].startswith('b64:')
            # Entry reload restores the assumed state and remains directly usable.
            await hass.config_entries.async_reload(result['result'].entry_id)
            await hass.async_block_till_done()
            await hass.services.async_call('climate','set_fan_mode',{'entity_id':climate,'fan_mode':'low'},blocking=True)
            assert len(sent)==3 and hass.states.get(climate).state=='cool'
            response=await hass.services.async_call('daikin_ir_manager','dashboard',{},blocking=True,return_response=True)
            assert response['dashboard']['views'][0]['cards'][0]['type']=='custom:daikin-ir-manager'
            # A second room can select a different brand without affecting room 1.
            remote2=registry.async_get_or_create('remote','tuya_local','fake-remote-room2',suggested_object_id='ci_room2')
            hass.states.async_set(remote2.entity_id,'on')
            flow=await hass.config_entries.flow.async_init('daikin_ir_manager',context={'source':'user'})
            flow=await hass.config_entries.flow.async_configure(flow['flow_id'],{'remotes':[remote2.entity_id]})
            flow=await hass.config_entries.flow.async_configure(flow['flow_id'],{'brand':'LG'})
            from custom_components.daikin_ir_manager.config_flow import brand_profiles
            model=next(iter(brand_profiles('LG')))
            flow=await hass.config_entries.flow.async_configure(flow['flow_id'],{'profile':model})
            from custom_components.daikin_ir_manager.config_flow import PROFILES
            row=PROFILES[model]
            flow=await hass.config_entries.flow.async_configure(flow['flow_id'],{'name':'Bedroom AC','minimum':row['min_temperature'],'maximum':row['max_temperature']})
            assert flow['type']=='create_entry',flow
            await hass.async_block_till_done()
            climates=[hass.states.get(e.entity_id) for e in registry.entities.values() if e.platform=='daikin_ir_manager']
            assert len(climates)==2 and any(s.attributes['ac_brand']=='LG' for s in climates)
            assert len(sent)==3,'Creating another AC must not transmit'
            # Empty dashboards keep a persistent resource and UI asset even
            # after the user removes every entry to try setup from scratch.
            await hass.config_entries.async_remove(result['result'].entry_id)
            await hass.config_entries.async_remove(flow['result'].entry_id)
            await hass.async_block_till_done()
            assert not hass.config_entries.async_entries('daikin_ir_manager')
            assert asset.is_file()
            assert len([r for r in resources.async_items() if r['url'].startswith('/local/home-assistant-ir-manager/')])==1
            print('PASS: real HA brand/model flow, AC naming/rename, direct control without status setup, reload continuity, two-brand isolation, native send routing, automatic dashboard response')
        finally:
            await hass.async_stop()

if __name__=='__main__':
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())

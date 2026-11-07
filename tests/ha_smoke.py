"""Run against actual HA in Linux CI, using a fake local remote (no hardware)."""
import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.helpers import entity_registry as er
from homeassistant.config_entries import ConfigEntries
from homeassistant import loader
from homeassistant.helpers import area_registry as ar, device_registry as dr

async def main():
    with tempfile.TemporaryDirectory() as temporary:
        root=Path(temporary)
        shutil.copytree(Path(__file__).resolve().parents[1]/'custom_components',root/'custom_components',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        hass=HomeAssistant(str(root))
        hass.config_entries=ConfigEntries(hass,{})
        try:
            loader.async_setup(hass)
            await hass.config_entries.async_initialize()
            await ar.async_load(hass)
            await dr.async_load(hass)
            await er.async_load(hass)
            assert await async_setup_component(hass,'homeassistant',{})
            assert await async_setup_component(hass,'daikin_ir_manager',{})
            registry=er.async_get(hass)
            remote=registry.async_get_or_create('remote','tuya_local','fake-remote-room1',suggested_object_id='ci_room1')
            hass.states.async_set(remote.entity_id,'on')
            result=await hass.config_entries.flow.async_init('daikin_ir_manager',context={'source':'user'})
            assert result['step_id']=='user',result
            result=await hass.config_entries.flow.async_configure(result['flow_id'],{'remotes':[remote.entity_id]})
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
            sent=[]
            async def capture(call):sent.append(call.data)
            hass.services.async_register('remote','send_command',capture)
            await hass.services.async_call('daikin_ir_manager','resync',{'entity_id':climate,'power':False,'mode':'cool','temperature':24,'fan':'auto'},blocking=True)
            assert hass.states.get(climate).state=='off'
            await hass.services.async_call('climate','set_temperature',{'entity_id':climate,'temperature':25},blocking=True)
            assert sent==[],sent
            await hass.services.async_call('climate','turn_on',{'entity_id':climate},blocking=True)
            assert len(sent)==1 and sent[0]['entity_id']==remote.entity_id,sent
            assert sent[0]['command'].startswith('b64:')
            response=await hass.services.async_call('daikin_ir_manager','dashboard',{},blocking=True,return_response=True)
            assert response['dashboard']['views'][0]['sections'][0]['cards'][0]['entity']==climate
            print('PASS: real HA config flow, climate setup, resync, OFF setpoint, Tuya send routing, dashboard response')
        finally:
            await hass.async_stop()

if __name__=='__main__':asyncio.run(main())

"""Run against actual HA in Linux CI, using a fake local remote (no hardware)."""
import asyncio
import base64
from datetime import UTC, datetime, time, timedelta
from inspect import isawaitable
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import logging
from unittest.mock import patch

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.helpers import entity_registry as er
from homeassistant import loader
from homeassistant.bootstrap import async_from_config_dict
from homeassistant.util import dt as dt_util


def decode_daikin64(command):
    """Decode captured pulse pairs independently of the encoder."""
    prefix, separator, encoded = command.partition(':')
    assert (prefix, separator) == ('b64', ':')
    packed = base64.b64decode(encoded, validate=True)
    timings = struct.unpack(f'<{len(packed) // 2}H', packed)
    assert len(timings) in (137, 138)
    return bytes(
        sum((timings[7 + 2 * (byte * 8 + bit)] > 650) << bit for bit in range(8))
        for byte in range(8)
    )


def assert_daikin64_timer(command, scheduled_time, *, power_on=False):
    frame = decode_daikin64(command)
    checksum = sum((byte >> 4) + (byte & 0xF) for byte in frame[:7]) + (frame[7] & 0xF)
    assert frame[7] >> 4 == checksum & 0xF, 'The DAIKIN64 checksum must match'
    assert frame[7] & 0x08 == 0, 'A native timer must not send a power toggle'
    timer, other = (4, 5) if power_on else (5, 4)
    assert frame[other] & 0x80 == 0, 'The other timer must stay disabled'
    if scheduled_time is None:
        assert frame[timer] & 0x80 == 0, 'The timer must be disabled on cancellation'
    else:
        hours_bcd = (scheduled_time.hour // 10) * 16 + scheduled_time.hour % 10
        expected = 0x80 | hours_bcd | (0x40 if scheduled_time.minute == 30 else 0)
        assert frame[timer] == expected
    return frame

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
            result=await hass.config_entries.flow.async_configure(result['flow_id'],{
                'name':'CI Room 1','minimum':18,'maximum':28,
            })
            assert result['type']=='create_entry',result
            await hass.async_block_till_done()
            climate=next(e.entity_id for e in registry.entities.values() if e.platform=='daikin_ir_manager')
            state=hass.states.get(climate)
            assert state is not None
            assert state.attributes['power_state_known'] is False
            assert state.attributes['min_temp']==18 and state.attributes['max_temp']==28
            assert state.attributes['friendly_name']=='CI Room 1'
            assert state.attributes['fast_off_supported'] is True
            assert state.attributes['fast_on_supported'] is True
            # Renaming through entry options updates the title and entity name,
            # while preserving the registry ID and stable climate entity ID.
            options=await hass.config_entries.options.async_init(result['result'].entry_id)
            options=await hass.config_entries.options.async_configure(options['flow_id'],{'devices':[remote.id]})
            assert options['step_id']=='brand',options
            options=await hass.config_entries.options.async_configure(options['flow_id'],{'brand':'Daikin'})
            options=await hass.config_entries.options.async_configure(options['flow_id'],{'profile':'1102'})
            options=await hass.config_entries.options.async_configure(options['flow_id'],{
                'name':'Living Room AC','minimum':18,'maximum':28,
            })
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
            await hass.services.async_call('climate','set_temperature',{'entity_id':climate,'temperature':26},blocking=True)
            assert len(sent)==2 and all(call['entity_id']==remote.entity_id for call in sent),sent
            assert decode_daikin64(sent[-1]['command'])[7] & 0x08 == 0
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
            # LG's explicit OFF profile schedules in Home Assistant. BRC51D66
            # still programs its native thermostat timer over IR.
            lg_climate = next(s for s in climates if s.attributes['ac_brand'] == 'LG')
            assert lg_climate.attributes['off_timer_supported'] is True
            assert hass.states.get(climate).attributes['off_timer_supported'] is True
            now = dt_util.now()
            start = now + timedelta(hours=2)
            target = start.replace(minute=30 * (start.minute // 30), second=0, microsecond=0)
            target_time = target.strftime('%H:%M')
            await hass.services.async_call(
                'daikin_ir_manager', 'set_off_timer',
                {'entity_id': lg_climate.entity_id, 'time': target_time}, blocking=True,
            )
            lg_scheduled = hass.states.get(lg_climate.entity_id)
            assert datetime.fromisoformat(lg_scheduled.attributes['off_timer_at']) == target
            assert lg_scheduled.state == lg_climate.state
            assert len(sent) == 3, 'Scheduling a discrete OFF must wait for its deadline'
            await hass.services.async_call(
                'daikin_ir_manager', 'cancel_off_timer', {'entity_id': lg_climate.entity_id},
                blocking=True,
            )
            assert len(sent) == 3, 'Cancelling a discrete OFF schedule must not transmit'
            assert hass.states.get(lg_climate.entity_id).attributes.get('off_timer_at') is None
            assert hass.states.get(climate).state == 'cool'
            assert hass.states.get(climate).attributes.get('off_timer_at') is None

            await hass.services.async_call(
                'daikin_ir_manager', 'set_off_timer', {'entity_id': climate, 'time': target_time},
                blocking=True,
            )
            assert len(sent) == 4 and sent[-1]['entity_id'] == remote.entity_id
            assert_daikin64_timer(sent[-1]['command'], target)
            scheduled = hass.states.get(climate).attributes['off_timer_at']
            assert datetime.fromisoformat(scheduled) == target
            assert hass.states.get(climate).state == 'cool', 'Scheduling must not change HVAC mode'

            await hass.config_entries.async_reload(result['result'].entry_id)
            await hass.async_block_till_done()
            assert len(sent) == 4, 'Reload must restore the timer without transmitting'
            assert hass.states.get(climate).attributes['off_timer_at'] == scheduled

            for action, data in (
                ('set_temperature', {'temperature': 24}),
                ('set_fan_mode', {'fan_mode': 'medium'}),
            ):
                previous = len(sent)
                await hass.services.async_call('climate', action, {'entity_id': climate, **data}, blocking=True)
                assert len(sent) == previous + 1 and sent[-1]['entity_id'] == remote.entity_id
                assert_daikin64_timer(sent[-1]['command'], target)
                assert hass.states.get(climate).attributes['off_timer_at'] == scheduled

            await hass.services.async_call(
                'daikin_ir_manager', 'cancel_off_timer', {'entity_id': climate}, blocking=True,
            )
            assert len(sent) == 7 and sent[-1]['entity_id'] == remote.entity_id
            assert_daikin64_timer(sent[-1]['command'], None)
            assert hass.states.get(climate).attributes.get('off_timer_at') is None
            assert hass.states.get(climate).state == 'cool', 'Cancelling must not change HVAC mode'

            # Trigger the registered expiry without waiting for the real wall clock.
            from custom_components.daikin_ir_manager import climate as climate_module

            with patch.object(climate_module, 'async_track_point_in_utc_time') as track_timer:
                await hass.services.async_call(
                    'daikin_ir_manager', 'set_off_timer', {'entity_id': climate}, blocking=True,
                )
                assert len(sent) == 8 and sent[-1]['entity_id'] == remote.entity_id
                expires_at = datetime.fromisoformat(hass.states.get(climate).attributes['off_timer_at'])
                assert_daikin64_timer(sent[-1]['command'], dt_util.as_local(expires_at))
                _, expire, scheduled_at = track_timer.call_args.args
                assert scheduled_at == expires_at
                with (
                    patch.object(dt_util, 'now', return_value=expires_at),
                    patch.object(dt_util, 'utcnow', return_value=expires_at.astimezone(UTC)),
                ):
                    pending = expire(expires_at)
                    if isawaitable(pending):
                        await pending
                    await hass.async_block_till_done()
                assert len(sent) == 8, 'Timer expiry must not transmit'
                expired = hass.states.get(climate)
                assert expired.state == 'off' and expired.attributes['power_state_known'] is True
                assert expired.attributes['state_is_assumed'] is True
                assert expired.attributes.get('off_timer_at') is None

            # Standard ON and OFF schedule the native thermostat timer using a
            # temporary clock. Home Assistant restores the clock at +61 s.
            assert hass.states.get(climate).attributes['fast_off_supported'] is True
            assert hass.states.get(climate).attributes['fast_on_supported'] is True
            assert not lg_climate.attributes.get('fast_off_supported')
            assert not lg_climate.attributes.get('fast_on_supported')
            assert not hass.services.has_service('daikin_ir_manager', 'fast_off')
            assert len(sent) == 8

            start = dt_util.now().replace(hour=17, minute=23, second=12, microsecond=0)
            simulated_now = start
            thermostat_due = start + timedelta(seconds=60)
            feedback_at = start + timedelta(seconds=61)
            with (
                patch.object(dt_util, 'now', side_effect=lambda *args, **kwargs: simulated_now),
                patch.object(dt_util, 'utcnow', side_effect=lambda: simulated_now.astimezone(UTC)),
                patch.object(climate_module, 'async_track_point_in_utc_time') as track_fast,
            ):
                async def run_scheduled(when):
                    matches = [call.args[1] for call in track_fast.call_args_list if call.args[2] == when]
                    assert matches, f'No callback scheduled for {when.isoformat()}'
                    for callback in reversed(matches):
                        pending = callback(when)
                        if isawaitable(pending):
                            await pending
                    await hass.async_block_till_done()

                await hass.services.async_call(
                    'daikin_ir_manager', 'set_off_timer',
                    {'entity_id': climate, 'time': '18:00'}, blocking=True,
                )
                manual = hass.states.get(climate)
                assert datetime.fromisoformat(manual.attributes['off_timer_at']).hour == 18
                assert len(sent) == 9 and sent[-1]['entity_id'] == remote.entity_id
                assert_daikin64_timer(sent[-1]['command'], time(18))

                await hass.services.async_call(
                    'climate', 'turn_on', {'entity_id': climate}, blocking=True,
                )
                assert len(sent) == 10 and sent[-1]['entity_id'] == remote.entity_id
                frame = assert_daikin64_timer(sent[-1]['command'], time(1), power_on=True)
                assert frame[2:4] == bytes.fromhex('59 00')
                state = hass.states.get(climate)
                assert state.state == 'off' and state.attributes['fast_on_pending']
                assert not state.attributes.get('fast_off_pending')
                assert datetime.fromisoformat(state.attributes['on_timer_at']) == feedback_at
                assert state.attributes.get('off_timer_at') is None

                simulated_now = start + timedelta(seconds=15)
                await hass.services.async_call(
                    'climate', 'set_hvac_mode', {'entity_id': climate, 'hvac_mode': 'cool'},
                    blocking=True,
                )
                assert len(sent) == 10, 'A repeated ON with the same settings must not rearm the thermostat'
                assert datetime.fromisoformat(hass.states.get(climate).attributes['on_timer_at']) == feedback_at

                await hass.services.async_call(
                    'climate', 'turn_off', {'entity_id': climate}, blocking=True,
                )
                assert len(sent) == 11 and sent[-1]['entity_id'] == remote.entity_id
                frame = assert_daikin64_timer(sent[-1]['command'], time(1))
                assert frame[2:4] == bytes.fromhex('59 00')
                replacement_due = simulated_now + timedelta(seconds=61)
                state = hass.states.get(climate)
                assert state.state == 'off' and state.attributes['fast_off_pending']
                assert state.attributes.get('on_timer_at') is None
                assert not state.attributes.get('fast_on_pending')
                assert datetime.fromisoformat(state.attributes['off_timer_at']) == replacement_due

                # A callback already in flight for the superseded ON must leave
                # the replacement deadline and climate state alone.
                simulated_now = feedback_at
                await run_scheduled(feedback_at)
                assert len(sent) == 11 and hass.states.get(climate).state == 'off'
                assert datetime.fromisoformat(hass.states.get(climate).attributes['off_timer_at']) == replacement_due

                simulated_now = replacement_due
                await run_scheduled(replacement_due)
                assert len(sent) == 12 and sent[-1]['entity_id'] == remote.entity_id
                frame = assert_daikin64_timer(sent[-1]['command'], None)
                assert frame[2:4] == bytes.fromhex('24 17'), 'Replacement restore must send the current real clock'
                state = hass.states.get(climate)
                assert state.state == 'off' and not state.attributes.get('fast_off_pending')
                assert state.attributes.get('off_timer_at') is None

                track_fast.reset_mock()
                start = replacement_due + timedelta(seconds=30)
                simulated_now = start
                thermostat_due = start + timedelta(seconds=60)
                feedback_at = start + timedelta(seconds=61)
                await hass.services.async_call(
                    'climate', 'turn_on', {'entity_id': climate}, blocking=True,
                )
                assert len(sent) == 13 and sent[-1]['entity_id'] == remote.entity_id
                assert_daikin64_timer(sent[-1]['command'], time(1), power_on=True)

                track_fast.reset_mock()
                await hass.config_entries.async_reload(result['result'].entry_id)
                await hass.async_block_till_done()
                assert len(sent) == 13, 'Reload must not rearm the ON timer'
                state = hass.states.get(climate)
                assert state.state == 'off' and state.attributes['fast_on_pending']
                assert datetime.fromisoformat(state.attributes['on_timer_at']) == feedback_at

                simulated_now = thermostat_due
                assert not any(call.args[2] == thermostat_due for call in track_fast.call_args_list)
                assert hass.states.get(climate).state == 'off' and len(sent) == 13

                simulated_now = feedback_at
                await run_scheduled(feedback_at)
                assert len(sent) == 14 and sent[-1]['entity_id'] == remote.entity_id
                frame = assert_daikin64_timer(sent[-1]['command'], None)
                assert frame[2:4] == bytes.fromhex('25 17'), 'ON restore must send the current real clock'
                state = hass.states.get(climate)
                assert state.state == 'cool' and not state.attributes.get('fast_on_pending')
                assert state.attributes.get('on_timer_at') is None

                track_fast.reset_mock()
                start = feedback_at + timedelta(seconds=30)
                simulated_now = start
                thermostat_due = start + timedelta(seconds=60)
                feedback_at = start + timedelta(seconds=61)
                await hass.services.async_call(
                    'climate', 'turn_off', {'entity_id': climate}, blocking=True,
                )
                assert len(sent) == 15 and sent[-1]['entity_id'] == remote.entity_id
                frame = assert_daikin64_timer(sent[-1]['command'], time(1))
                assert frame[2:4] == bytes.fromhex('59 00')
                state = hass.states.get(climate)
                assert state.state == 'cool' and state.attributes['fast_off_pending']
                assert datetime.fromisoformat(state.attributes['off_timer_at']) == feedback_at

                simulated_now = start + timedelta(seconds=15)
                await hass.services.async_call(
                    'climate', 'set_hvac_mode', {'entity_id': climate, 'hvac_mode': 'off'},
                    blocking=True,
                )
                assert len(sent) == 15, 'A repeated Fast OFF must not rearm the thermostat'
                assert datetime.fromisoformat(hass.states.get(climate).attributes['off_timer_at']) == feedback_at

                track_fast.reset_mock()
                await hass.config_entries.async_reload(result['result'].entry_id)
                await hass.async_block_till_done()
                assert len(sent) == 15, 'Reload must not resend the synthetic clock'
                state = hass.states.get(climate)
                assert state.attributes['fast_off_pending']
                assert datetime.fromisoformat(state.attributes['off_timer_at']) == feedback_at

                simulated_now = thermostat_due
                assert not any(call.args[2] == thermostat_due for call in track_fast.call_args_list)
                assert hass.states.get(climate).state == 'cool'
                assert len(sent) == 15, 'The native thermostat determines when to turn off'

                simulated_now = feedback_at
                await run_scheduled(feedback_at)
                assert len(sent) == 16 and sent[-1]['entity_id'] == remote.entity_id
                frame = assert_daikin64_timer(sent[-1]['command'], None)
                assert frame[2:4] == bytes.fromhex('27 17'), 'OFF restore must send the current real clock'
                state = hass.states.get(climate)
                assert state.state == 'off' and not state.attributes.get('fast_off_pending')
                assert state.attributes.get('off_timer_at') is None

            await hass.services.async_call(
                'climate', 'turn_off', {'entity_id': lg_climate.entity_id}, blocking=True,
            )
            assert len(sent) == 17 and sent[-1]['entity_id'] == remote2.entity_id
            assert hass.states.get(lg_climate.entity_id).state == 'off'
            assert not hass.states.get(lg_climate.entity_id).attributes.get('fast_off_pending')
            lg_off_command = sent[-1]['command']

            await hass.services.async_call(
                'daikin_ir_manager', 'set_off_timer',
                {'entity_id': lg_climate.entity_id, 'time': target_time}, blocking=True,
            )
            assert len(sent) == 17
            lg_due = datetime.fromisoformat(hass.states.get(lg_climate.entity_id).attributes['off_timer_at'])
            with (
                patch.object(dt_util, 'now', return_value=lg_due),
                patch.object(dt_util, 'utcnow', return_value=lg_due.astimezone(UTC)),
            ):
                await hass.config_entries.async_reload(flow['result'].entry_id)
                await hass.async_block_till_done()
            assert len(sent) == 18 and sent[-1]['entity_id'] == remote2.entity_id
            assert sent[-1]['command'] == lg_off_command, 'An overdue LG timer must send the normal discrete OFF'
            assert hass.states.get(lg_climate.entity_id).attributes.get('off_timer_at') is None
            assert hass.states.get(climate).attributes.get('off_timer_at') is None

            # Empty dashboards keep a persistent resource and UI asset even
            # after the user removes every entry to try setup from scratch.
            await hass.config_entries.async_remove(result['result'].entry_id)
            await hass.config_entries.async_remove(flow['result'].entry_id)
            await hass.async_block_till_done()
            assert not hass.config_entries.async_entries('daikin_ir_manager')
            assert asset.is_file()
            assert len([r for r in resources.async_items() if r['url'].startswith('/local/home-assistant-ir-manager/')])==1
            print('PASS: real HA brand/model flow, AC naming/rename, direct control without status setup, reload continuity, two-brand isolation, native send routing, native and scheduled discrete OFF, Fast ON/OFF and clock restoration, automatic dashboard response')
        finally:
            await hass.async_stop()

if __name__=='__main__':
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())

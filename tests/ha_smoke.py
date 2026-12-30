"""Run against actual HA in Linux CI, using a fake local remote (no hardware)."""

import asyncio
import base64
import json
import logging
import shutil
import struct
import tempfile
from datetime import UTC, datetime, time, timedelta
from inspect import isawaitable
from pathlib import Path
from unittest.mock import patch

from homeassistant import loader
from homeassistant.bootstrap import async_from_config_dict
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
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
        root = Path(temporary)
        shutil.copytree(
            Path(__file__).resolve().parents[1] / 'custom_components',
            root / 'custom_components',
            ignore=shutil.ignore_patterns('__pycache__', '*.pyc'),
        )
        hass = HomeAssistant(str(root))
        try:
            loader.async_setup(hass)
            # Test a deterministic fake local network; never enumerate or
            # connect to host adapters in restricted CI environments.
            with (
                patch(
                    'homeassistant.components.network.network.async_load_adapters', return_value=[]
                ),
                patch(
                    'homeassistant.components.network.util.async_get_source_ip',
                    return_value='127.0.0.1',
                ),
                # Skip unrelated default domains (voice, camera, etc.). The
                # integration and its dependencies still run real setup.
                patch('homeassistant.bootstrap._async_set_up_integrations'),
            ):
                config = {'http': {'server_host': '127.0.0.1'}}
                assert await async_from_config_dict(config, hass) is not None
                assert await async_setup_component(hass, 'daikin_ir_manager', config)
            from custom_components.daikin_ir_manager import (
                CARD_PATH,
                LEGACY_CARD_PATH,
                VERSION,
                _register_storage_resource,
            )

            url = f'{CARD_PATH}?v={VERSION}'
            asset = root / 'www/home-assistant-ir-manager/remote-card.js'
            assert not asset.exists(), 'Never write an asset into the user www folder'
            routes = [r.resource.canonical for r in hass.http.app.router.routes()]
            assert CARD_PATH in routes and LEGACY_CARD_PATH not in routes
            assert not (
                root / 'custom_components/daikin_ir_manager/entrance_hall_ir_th.yaml'
            ).exists()
            assert not (root / 'custom_components/daikin_ir_manager/definition_guard.py').exists()
            resources = hass.data['lovelace'].resources
            await resources.async_get_info()
            current = next(r for r in resources.async_items() if r['url'] == url)
            # Verify fresh install, exact legacy migration with ID retained,
            # current+legacy duplicates, unrelated URLs, and repeated startup.
            await resources.async_delete_item(current['id'])
            legacy = await resources.async_create_item(
                {'res_type': 'module', 'url': LEGACY_CARD_PATH + '?v=0.2.9'}
            )
            unrelated = await resources.async_create_item(
                {'res_type': 'module', 'url': LEGACY_CARD_PATH + '.backup?test=1'}
            )
            await _register_storage_resource(hass, url)
            assert next(r for r in resources.async_items() if r['id'] == legacy['id'])['url'] == url
            duplicate = await resources.async_create_item(
                {'res_type': 'module', 'url': LEGACY_CARD_PATH}
            )
            await _register_storage_resource(hass, url)
            await _register_storage_resource(hass, url)
            assert [r['id'] for r in resources.async_items() if r['url'] == url] == [legacy['id']]
            assert not any(r['id'] == duplicate['id'] for r in resources.async_items())
            assert any(r['id'] == unrelated['id'] for r in resources.async_items())
            # Actual storage serialization/reload, then a second registration.
            from homeassistant.components.lovelace.resources import ResourceStorageCollection

            await resources.store.async_save({'items': list(resources.async_items())})
            old_resources = resources
            resources = ResourceStorageCollection(hass, old_resources.ll_config)
            with patch.object(hass.data['lovelace'], 'resources', resources):
                await _register_storage_resource(hass, url)
                assert [r['id'] for r in resources.async_items() if r['url'] == url] == [
                    legacy['id']
                ]
            resources = old_resources
            # YAML dashboard resources are user managed; do not edit them.
            with patch.object(hass.data['lovelace'], 'resource_mode', 'yaml'):
                before = list(resources.async_items())
                await _register_storage_resource(hass, url)
                assert list(resources.async_items()) == before
            assert not asset.exists()
            # Existing /www files are deliberately left untouched during migration.
            asset.parent.mkdir(parents=True)
            asset.write_bytes(b'legacy user file, untouched')
            await _register_storage_resource(hass, url)
            assert asset.read_bytes() == b'legacy user file, untouched'
            registry = er.async_get(hass)
            remote = registry.async_get_or_create(
                'remote', 'tuya_local', 'fake-remote-room1', suggested_object_id='ci_room1'
            )
            hass.states.async_set(remote.entity_id, 'on')
            result = await hass.config_entries.flow.async_init(
                'daikin_ir_manager', context={'source': 'user'}
            )
            assert result['step_id'] == 'user', result
            result = await hass.config_entries.flow.async_configure(
                result['flow_id'], {'remotes': [remote.entity_id]}
            )
            assert result['step_id'] == 'brand', result
            result = await hass.config_entries.flow.async_configure(
                result['flow_id'], {'brand': 'Daikin'}
            )
            assert result['step_id'] == 'model', result
            result = await hass.config_entries.flow.async_configure(
                result['flow_id'], {'profile': '1102'}
            )
            assert result['step_id'] == 'settings', result
            result = await hass.config_entries.flow.async_configure(
                result['flow_id'],
                {
                    'name': 'CI Room 1',
                    'minimum': 18,
                    'maximum': 28,
                },
            )
            assert result['type'] == 'create_entry', result
            await hass.async_block_till_done()
            climate = next(
                e.entity_id for e in registry.entities.values() if e.platform == 'daikin_ir_manager'
            )
            state = hass.states.get(climate)
            assert state is not None
            assert state.attributes['power_state_known'] is False
            assert state.attributes['min_temp'] == 18 and state.attributes['max_temp'] == 28
            assert state.attributes['friendly_name'] == 'CI Room 1'
            assert not state.attributes.get('fast_off_supported')
            assert not state.attributes.get('fast_on_supported')
            assert not state.attributes.get('off_timer_supported')
            assert result['result'].data['devices'][0]['native_off_brc51d66'] is False
            # Renaming through entry options updates the title and entity name,
            # while preserving the registry ID and stable climate entity ID.
            options = await hass.config_entries.options.async_init(result['result'].entry_id)
            options = await hass.config_entries.options.async_configure(
                options['flow_id'], {'devices': [remote.id]}
            )
            assert options['step_id'] == 'brand', options
            options = await hass.config_entries.options.async_configure(
                options['flow_id'], {'brand': 'Daikin'}
            )
            options = await hass.config_entries.options.async_configure(
                options['flow_id'], {'profile': '1102'}
            )
            options = await hass.config_entries.options.async_configure(
                options['flow_id'],
                {
                    'name': 'Living Room AC',
                    'minimum': 18,
                    'maximum': 28,
                    'native_off_brc51d66': True,
                },
            )
            assert options['type'] == 'create_entry', options
            await hass.async_block_till_done()
            assert result['result'].title == 'Living Room AC'
            assert hass.states.get(climate).attributes['friendly_name'] == 'Living Room AC'
            assert hass.states.get(climate).attributes['fast_off_supported'] is True
            assert not hass.states.get(climate).attributes.get('fast_on_supported')
            sent = []

            async def capture(call):
                sent.append(call.data)

            hass.services.async_register('remote', 'send_command', capture)
            # No status service or observation step exists or is required.
            assert not hass.services.has_service('daikin_ir_manager', 'resync')
            assert not hass.services.has_service('daikin_ir_manager', 'test_profile')
            await hass.services.async_call(
                'climate',
                'set_temperature',
                {'entity_id': climate, 'temperature': 25},
                blocking=True,
            )
            assert len(sent) == 1 and hass.states.get(climate).state == 'cool', sent
            await hass.services.async_call(
                'climate',
                'set_temperature',
                {'entity_id': climate, 'temperature': 26},
                blocking=True,
            )
            assert len(sent) == 2 and all(call['entity_id'] == remote.entity_id for call in sent), (
                sent
            )
            assert decode_daikin64(sent[-1]['command'])[7] & 0x08 == 0
            # Entry reload restores the assumed state and remains directly usable.
            await hass.config_entries.async_reload(result['result'].entry_id)
            await hass.async_block_till_done()
            await hass.services.async_call(
                'climate', 'set_fan_mode', {'entity_id': climate, 'fan_mode': 'low'}, blocking=True
            )
            assert len(sent) == 3 and hass.states.get(climate).state == 'cool'
            response = await hass.services.async_call(
                'daikin_ir_manager', 'dashboard', {}, blocking=True, return_response=True
            )
            assert (
                response['dashboard']['views'][0]['cards'][0]['type'] == 'custom:daikin-ir-manager'
            )
            # A second room can select a different brand without affecting room 1.
            remote2 = registry.async_get_or_create(
                'remote', 'tuya_local', 'fake-remote-room2', suggested_object_id='ci_room2'
            )
            hass.states.async_set(remote2.entity_id, 'on')
            flow = await hass.config_entries.flow.async_init(
                'daikin_ir_manager', context={'source': 'user'}
            )
            flow = await hass.config_entries.flow.async_configure(
                flow['flow_id'], {'remotes': [remote2.entity_id]}
            )
            flow = await hass.config_entries.flow.async_configure(flow['flow_id'], {'brand': 'LG'})
            from custom_components.daikin_ir_manager.config_flow import brand_profiles

            model = next(iter(brand_profiles('LG')))
            flow = await hass.config_entries.flow.async_configure(
                flow['flow_id'], {'profile': model}
            )
            from custom_components.daikin_ir_manager.config_flow import PROFILES

            row = PROFILES[model]
            flow = await hass.config_entries.flow.async_configure(
                flow['flow_id'],
                {
                    'name': 'Bedroom AC',
                    'minimum': row['min_temperature'],
                    'maximum': row['max_temperature'],
                },
            )
            assert flow['type'] == 'create_entry', flow
            await hass.async_block_till_done()
            climates = [
                hass.states.get(e.entity_id)
                for e in registry.entities.values()
                if e.platform == 'daikin_ir_manager'
            ]
            assert len(climates) == 2 and any(s.attributes['ac_brand'] == 'LG' for s in climates)
            assert len(sent) == 3, 'Creating another AC must not transmit'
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
                'daikin_ir_manager',
                'set_off_timer',
                {'entity_id': lg_climate.entity_id, 'time': target_time},
                blocking=True,
            )
            lg_scheduled = hass.states.get(lg_climate.entity_id)
            assert datetime.fromisoformat(lg_scheduled.attributes['off_timer_at']) == target
            assert lg_scheduled.state == lg_climate.state
            assert len(sent) == 3, 'Scheduling a discrete OFF must wait for its deadline'
            await hass.services.async_call(
                'daikin_ir_manager',
                'cancel_off_timer',
                {'entity_id': lg_climate.entity_id},
                blocking=True,
            )
            assert len(sent) == 3, 'Cancelling a discrete OFF schedule must not transmit'
            assert hass.states.get(lg_climate.entity_id).attributes.get('off_timer_at') is None
            assert hass.states.get(climate).state == 'cool'
            assert hass.states.get(climate).attributes.get('off_timer_at') is None

            await hass.services.async_call(
                'daikin_ir_manager',
                'set_off_timer',
                {'entity_id': climate, 'time': target_time},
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
                await hass.services.async_call(
                    'climate', action, {'entity_id': climate, **data}, blocking=True
                )
                assert len(sent) == previous + 1 and sent[-1]['entity_id'] == remote.entity_id
                assert_daikin64_timer(sent[-1]['command'], target)
                assert hass.states.get(climate).attributes['off_timer_at'] == scheduled

            await hass.services.async_call(
                'daikin_ir_manager',
                'cancel_off_timer',
                {'entity_id': climate},
                blocking=True,
            )
            assert len(sent) == 7 and sent[-1]['entity_id'] == remote.entity_id
            assert_daikin64_timer(sent[-1]['command'], None)
            assert hass.states.get(climate).attributes.get('off_timer_at') is None
            assert hass.states.get(climate).state == 'cool', 'Cancelling must not change HVAC mode'

            # Trigger the registered expiry without waiting for the real wall clock.
            from custom_components.daikin_ir_manager import climate as climate_module

            with patch.object(climate_module, 'async_track_point_in_utc_time') as track_timer:
                await hass.services.async_call(
                    'daikin_ir_manager',
                    'set_off_timer',
                    {'entity_id': climate},
                    blocking=True,
                )
                assert len(sent) == 8 and sent[-1]['entity_id'] == remote.entity_id
                expires_at = datetime.fromisoformat(
                    hass.states.get(climate).attributes['off_timer_at']
                )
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

            # ON from assumed OFF sends the exact captured toggle. Repeated
            # ON and a mode change while assumed ON send captured neutral
            # frames; none may set a generated native ON timer.
            p = json.loads(
                (root / 'custom_components/daikin_ir_manager/profiles/1102.json').read_text()
            )

            def expected_frame(state, kind):
                attrs = state.attributes
                temp = attrs['temperature']
                mode = (
                    state.state
                    if state.state not in ('off', 'unknown')
                    else attrs['last_operating_mode']
                )
                fan = attrs['fan_mode']
                temp = p['metadata'].get('fixed_temperatures', {}).get(f'{mode}/{fan}', temp)
                return p['commands'][f'{mode}/{fan}/{temp:g}'][kind]

            async def act(name, **data):
                await hass.services.async_call(
                    'climate', name, {'entity_id': climate, **data}, blocking=True
                )

            await act('turn_on')
            assert sent[-1]['command'] == expected_frame(hass.states.get(climate), 'toggle')
            assert hass.states.get(climate).state == 'cool'
            await act('turn_on')
            assert sent[-1]['command'] == expected_frame(hass.states.get(climate), 'normal')
            await act('set_hvac_mode', hvac_mode='dry')
            assert sent[-1]['command'] == expected_frame(hass.states.get(climate), 'normal')
            assert hass.states.get(climate).state == 'dry'
            assert not hass.states.get(climate).attributes.get('on_timer_at')
            # Wait for OFF, then inject failure in the captured ON path. It
            # must leave power uncertain and must not automatically resend.
            start = dt_util.now().replace(hour=17, minute=23, second=12, microsecond=0)
            simulated_now = start
            feedback_at = start + timedelta(seconds=61)
            with (
                patch.object(dt_util, 'now', side_effect=lambda *args, **kwargs: simulated_now),
                patch.object(dt_util, 'utcnow', side_effect=lambda: simulated_now.astimezone(UTC)),
                patch.object(climate_module, 'async_track_point_in_utc_time') as track_fast,
            ):

                async def run_scheduled(when):
                    matches = [c.args[1] for c in track_fast.call_args_list if c.args[2] == when]
                    assert matches, f'No callback scheduled for {when}'
                    for cb in reversed(matches):
                        pending = cb(when)
                        if isawaitable(pending):
                            await pending
                    await hass.async_block_till_done()

                previous = len(sent)
                await act('turn_off')
                assert len(sent) == previous + 1
                frame = assert_daikin64_timer(sent[-1]['command'], time(1))
                assert frame[2:4] == bytes.fromhex('59 00')
                assert hass.states.get(climate).attributes['fast_off_pending']
                await act('turn_off')
                assert len(sent) == previous + 1, 'Repeated OFF must not reset countdown'
                track_fast.reset_mock()
                await hass.config_entries.async_reload(result['result'].entry_id)
                await hass.async_block_till_done()
                assert len(sent) == previous + 1
                assert hass.states.get(climate).attributes['fast_off_pending']
                simulated_now = feedback_at
                await run_scheduled(feedback_at)
                assert len(sent) == previous + 2
                frame = assert_daikin64_timer(sent[-1]['command'], None)
                assert frame[2:4] == bytes.fromhex('24 17')
                assert hass.states.get(climate).state == 'off'
                assert not hass.states.get(climate).attributes.get('fast_off_pending')

            from homeassistant.exceptions import HomeAssistantError

            failing = []

            async def fail_capture(call):
                failing.append(call.data)
                raise HomeAssistantError('Simulated failed remote transmission')

            hass.services.async_register('remote', 'send_command', fail_capture)
            try:
                await act('turn_on')
            except HomeAssistantError:
                pass
            else:
                raise AssertionError('Failed captured ON must report failure')
            await hass.async_block_till_done()
            assert (
                len(failing) == 1
                and hass.states.get(climate).attributes['power_state_known'] is False
            )
            assert not hass.states.get(climate).attributes.get('on_timer_at')
            hass.services.async_register('remote', 'send_command', capture)
            await act('turn_on')
            assert sent[-1]['command'] == expected_frame(hass.states.get(climate), 'toggle')

            # Simulate an upgrade from 0.2.9 with an outstanding generated ON
            # timer and persisted clock recovery. Opt-out is the safe default.
            from homeassistant.helpers.storage import Store

            entry = result['result']
            await hass.config_entries.async_unload(entry.entry_id)
            assert entry.state.value == 'not_loaded'
            new_devices = [
                {k: v for k, v in d.items() if k != 'native_off_brc51d66'}
                for d in entry.options['devices']
            ]
            hass.config_entries.async_update_entry(entry, options={'devices': new_devices})
            await hass.async_block_till_done()
            if entry.state.value == 'loaded':
                await hass.config_entries.async_unload(entry.entry_id)
            start = dt_util.now().replace(hour=12, minute=10, second=0, microsecond=0)
            due = start + timedelta(seconds=61)
            neutral = p['commands']['cool/auto/24']['normal']
            store = Store(hass, 1, f'daikin_ir_manager.{remote.id}')
            await store.async_save(
                {
                    'profile': '1102',
                    'state': {
                        'known': True,
                        'power': False,
                        'mode': 'cool',
                        'temperature': 24,
                        'fan': 'auto',
                    },
                    'on_timer_at': due.isoformat(),
                    'clock_restore': {'due': due.isoformat(), 'command': neutral, 'turn_on': True},
                }
            )
            previous = len(sent)
            simulated_now = start
            with (
                patch.object(dt_util, 'now', side_effect=lambda *args, **kwargs: simulated_now),
                patch.object(dt_util, 'utcnow', side_effect=lambda: simulated_now.astimezone(UTC)),
                patch.object(climate_module, 'async_track_point_in_utc_time') as track_fast,
            ):
                assert await hass.config_entries.async_setup(entry.entry_id)
                await hass.async_block_till_done()
                state = hass.states.get(climate)
                assert state.attributes['fast_on_pending']
                assert not state.attributes.get('fast_off_supported')
                assert not state.attributes.get('off_timer_supported')
                assert len(sent) == previous, 'Upgrade must not resend synthetic ON'
                # A failed neutral clock restoration is safe to retry, but
                # must not retry any generated ON or power toggle.
                simulated_now = due
                failed_restore = []

                async def fail_restore(call):
                    failed_restore.append(call.data)
                    raise HomeAssistantError('Simulated offline hub during clock restoration')

                hass.services.async_register('remote', 'send_command', fail_restore)
                await run_scheduled(due)
                assert len(failed_restore) == 1 and len(sent) == previous
                assert_daikin64_timer(failed_restore[0]['command'], None)
                assert hass.states.get(climate).attributes['fast_on_pending']
                assert hass.states.get(climate).attributes['power_state_known'] is False
                await hass.async_block_till_done()
                assert len(failed_restore) == 1, 'No immediate repeated transmission'
                hass.services.async_register('remote', 'send_command', capture)
                simulated_now = due + timedelta(seconds=30)
                await run_scheduled(simulated_now)
                assert len(sent) == previous + 1
                assert_daikin64_timer(sent[-1]['command'], None)
                assert not hass.states.get(climate).attributes.get('fast_on_pending')
                assert hass.states.get(climate).attributes['power_state_known'] is False
                await act('turn_on')
                assert sent[-1]['command'] == expected_frame(hass.states.get(climate), 'toggle')
                assert not hass.states.get(climate).attributes.get('on_timer_at')
                await act('turn_off')
                assert sent[-1]['command'] == p['commands']['cool/auto/24']['toggle']
                assert hass.states.get(climate).state == 'off'
                try:
                    await hass.services.async_call(
                        'daikin_ir_manager', 'set_off_timer', {'entity_id': climate}, blocking=True
                    )
                except HomeAssistantError:
                    pass
                else:
                    raise AssertionError('Unconfirmed 1102 must not expose native OFF schedule')
            previous = len(sent)
            await hass.services.async_call(
                'climate',
                'turn_off',
                {'entity_id': lg_climate.entity_id},
                blocking=True,
            )
            assert len(sent) == previous + 1 and sent[-1]['entity_id'] == remote2.entity_id
            assert hass.states.get(lg_climate.entity_id).state == 'off'
            assert not hass.states.get(lg_climate.entity_id).attributes.get('fast_off_pending')
            lg_off_command = sent[-1]['command']

            await hass.services.async_call(
                'daikin_ir_manager',
                'set_off_timer',
                {'entity_id': lg_climate.entity_id, 'time': target_time},
                blocking=True,
            )
            assert len(sent) == previous + 1
            lg_due = datetime.fromisoformat(
                hass.states.get(lg_climate.entity_id).attributes['off_timer_at']
            )
            with (
                patch.object(dt_util, 'now', return_value=lg_due),
                patch.object(dt_util, 'utcnow', return_value=lg_due.astimezone(UTC)),
            ):
                await hass.config_entries.async_reload(flow['result'].entry_id)
                await hass.async_block_till_done()
            assert len(sent) == previous + 2 and sent[-1]['entity_id'] == remote2.entity_id
            assert sent[-1]['command'] == lg_off_command, (
                'An overdue LG timer must send the normal discrete OFF'
            )
            assert hass.states.get(lg_climate.entity_id).attributes.get('off_timer_at') is None
            assert hass.states.get(climate).attributes.get('off_timer_at') is None

            # Removing entries in this process must not overwrite the legacy local asset.
            await hass.config_entries.async_remove(result['result'].entry_id)
            await hass.config_entries.async_remove(flow['result'].entry_id)
            await hass.async_block_till_done()
            assert not hass.config_entries.async_entries('daikin_ir_manager')
            assert asset.read_bytes() == b'legacy user file, untouched'
            assert len([r for r in resources.async_items() if r['url'] == url]) == 1
            print(
                'PASS: real HA brand/model flow, AC naming/rename, direct control without status setup, reload continuity, two-brand isolation, native send routing, native and scheduled discrete OFF, captured ON, verified-model OFF and legacy clock restoration, automatic dashboard response'
            )
        finally:
            await hass.async_stop()


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())

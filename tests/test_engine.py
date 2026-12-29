"""Behavioral safety and isolation tests, without sending IR or requiring HA."""

import asyncio
import base64
import importlib.util
import json
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    'engine', ROOT / 'custom_components/daikin_ir_manager/engine.py'
)
engine = importlib.util.module_from_spec(SPEC)
sys.modules['engine'] = engine
SPEC.loader.exec_module(engine)
P = ROOT / 'custom_components/daikin_ir_manager/profiles'


def profile(code='1102'):
    return json.loads((P / f'{code}.json').read_text())


class Controls(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.c = engine.Controller(profile())
        self.sent = []
        self.saved = []

    async def send(self, raw):
        self.sent.append(raw)

    async def persist(self, state):
        self.saved.append(engine.asdict(state))

    async def sync(self, c=None, power=False):
        (c or self.c).state = engine.Belief(True, power, 'cool', 24, 'auto')

    async def test_first_command_transmits_without_status_setup(self):
        await self.c.apply(self.send, self.persist, power=True)
        self.assertEqual(self.sent, [profile()['commands']['cool/auto/24']['toggle']])
        self.assertTrue(self.c.state.power)

    async def test_settings_from_off_send_immediately(self):
        await self.sync()
        await self.c.apply(self.send, self.persist, temperature=25)
        self.assertEqual(self.sent, [profile()['commands']['cool/auto/25']['toggle']])
        self.assertTrue(self.c.state.power)
        self.assertEqual(self.c.state.temperature, 25)

    async def test_only_power_transitions_toggle(self):
        await self.sync()
        await self.c.apply(self.send, self.persist, power=True)
        self.assertEqual(self.sent[-1], profile()['commands']['cool/auto/24']['toggle'])
        await self.c.apply(self.send, self.persist, temperature=25)
        self.assertEqual(self.sent[-1], profile()['commands']['cool/auto/25']['normal'])
        await self.c.apply(self.send, self.persist, power=False)
        self.assertEqual(self.sent[-1], profile()['commands']['cool/auto/25']['toggle'])

    async def test_failure_has_no_automatic_retry_and_allows_manual_command(self):
        await self.sync()

        async def fail(raw):
            self.assertFalse(self.saved[-1]['known'])
            raise TimeoutError()

        with self.assertRaises(TimeoutError):
            await self.c.apply(fail, self.persist, power=True)
        self.assertFalse(self.c.state.known)
        await self.c.apply(self.send, self.persist, power=True)
        self.assertEqual(len(self.sent), 1)
        self.assertTrue(self.c.state.known)

    async def test_cancel_is_uncertain(self):
        await self.sync()

        async def cancel(raw):
            raise asyncio.CancelledError()

        with self.assertRaises(asyncio.CancelledError):
            await self.c.apply(cancel, self.persist, power=True)
        self.assertFalse(self.c.state.known)

    async def test_15_rooms_are_isolated(self):
        rooms = [engine.Controller(profile()) for _ in range(15)]
        for c in rooms:
            await self.sync(c)
        await rooms[3].apply(self.send, self.persist, power=True, temperature=26)
        for i, c in enumerate(rooms):
            self.assertEqual(c.state.power, i == 3)
            self.assertEqual(c.state.temperature, 26 if i == 3 else 24)

    async def test_concurrent_on_only_toggles_once(self):
        await self.sync()
        await asyncio.gather(
            *(self.c.apply(self.send, self.persist, power=True) for _ in range(20))
        )
        self.assertEqual(len(self.sent), 20)
        self.assertEqual(self.sent.count(profile()['commands']['cool/auto/24']['toggle']), 1)

    async def test_limits_and_invalid_fan(self):
        await self.sync(power=True)
        for t in [15, 31, float('nan'), float('inf'), 24.5]:
            with self.assertRaises(engine.ControlError):
                await self.c.apply(self.send, self.persist, temperature=t)
        await self.c.apply(self.send, self.persist, mode='dry')
        with self.assertRaises(engine.ControlError):
            await self.c.apply(self.send, self.persist, fan='high')

    async def test_repeating_settings_resends_without_extra_power_toggle(self):
        await self.c.apply(self.send, self.persist, power=True)
        await self.c.apply(self.send, self.persist, temperature=24)
        await self.c.apply(self.send, self.persist, temperature=24)
        self.assertEqual(self.sent[1:], [profile()['commands']['cool/auto/24']['normal']] * 2)

    async def test_explicit_off_profile(self):
        c = engine.Controller(profile('1100'))
        c.state = engine.Belief(True, True, 'cool', 24, c.fans('cool')[0])
        await c.apply(self.send, self.persist, power=False)
        self.assertEqual(self.sent[-1], profile('1100')['commands']['off'])


class Catalog(unittest.TestCase):
    def test_every_enabled_payload_is_uint16_and_every_matrix_cell_exists(self):
        catalog = json.loads((P / 'catalog.json').read_text())
        for item in catalog['profiles']:
            if not item['enabled']:
                continue
            data = profile(item['id'])
            c = engine.Controller(data)
            c.validate(c.state)
            for mode in item['modes']:
                for fan in c.fans(mode):
                    t = item['min_temperature']
                    while t <= item['max_temperature']:
                        c.validate(engine.Belief(True, True, mode, t, fan))
                        t += item['step']
            for payload in data['commands'].values():
                for raw in payload.values() if isinstance(payload, dict) else [payload]:
                    self.assertTrue(raw.startswith('b64:'))
                    b = base64.b64decode(raw[4:], validate=True)
                    self.assertEqual(len(b) % 2, 0)
                    values = struct.unpack('<' + 'H' * (len(b) // 2), b)
                    self.assertTrue(all(values))
                    self.assertEqual(len(values) % 2, 1)

    def test_normalized_daikin64_checksum_and_toggle(self):
        for key, value in profile()['commands'].items():
            decoded = []
            for variant in ('normal', 'toggle'):
                raw = base64.b64decode(value[variant][4:])
                pulses = struct.unpack('<' + 'H' * (len(raw) // 2), raw)
                bits = [int(pulses[7 + 2 * i] > 650) for i in range(64)]
                data = [sum(bits[j * 8 + i] << i for i in range(8)) for j in range(8)]
                checksum = (sum((b & 15) + (b >> 4) for b in data[:7]) + (data[7] & 15)) & 15
                self.assertEqual(checksum, data[7] >> 4)
                self.assertEqual(data[7] & 3, 0)
                self.assertEqual(bool(data[7] & 8), variant == 'toggle')
                decoded.append(data)
            self.assertEqual(decoded[0][:7], decoded[1][:7])


if __name__ == '__main__':
    unittest.main()

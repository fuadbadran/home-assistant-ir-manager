import importlib.util
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    sys.modules[name] = m
    s.loader.exec_module(m)
    return m


codec = load('codec', ROOT / 'tools/daikin280_off.py')
engine = load('engine_repair', ROOT / 'custom_components/daikin_ir_manager/engine.py')
P = json.loads((ROOT / 'custom_components/daikin_ir_manager/profiles/5126.json').read_text())


class OffRepair(unittest.IsolatedAsyncioTestCase):
    def test_all_generated_frames_change_only_power_and_checksum(self):
        self.assertEqual(len(P['off_commands']), 258)
        for key, off in P['off_commands'].items():
            src, frames = codec.decode(P['commands'][key])
            dst, off_frames = codec.decode(off)
            self.assertEqual(frames[:2], off_frames[:2])
            self.assertEqual(len(src), len(dst))
            expected = bytearray(frames[2])
            expected[5] &= 254
            expected[-1] = sum(expected[:-1]) % 256
            self.assertEqual(bytes(expected), off_frames[2])
            self.assertFalse(off_frames[2][5] & 1)
            self.assertEqual(off_frames[2][5] & 0xFE, frames[2][5] & 0xFE)
            self.assertTrue(
                all(
                    i % 2 == 1 and 278 < i < 582 for i, (a, b) in enumerate(zip(src, dst)) if a != b
                )
            )

    def test_invalid_capture_is_rejected(self):
        with self.assertRaises(ValueError):
            codec.explicit_off(P['commands']['cool/auto/22'])

    async def test_off_uses_last_state_and_manual_off_repeats(self):
        c = engine.Controller(P)
        sent = []

        async def send(raw):
            sent.append(raw)

        async def persist(_):
            pass

        await c.apply(send, persist, mode='cool', temperature=23, fan='low')
        self.assertEqual(sent[-1], P['commands']['cool/low/23'])
        await c.apply(send, persist, power=False)
        await c.apply(send, persist, power=False)
        self.assertEqual(sent[-2:], [P['off_commands']['cool/low/23']] * 2)
        self.assertFalse(c.state.power)


if __name__ == '__main__':
    unittest.main()

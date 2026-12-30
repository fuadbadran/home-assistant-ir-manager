"""Strict decoder and power-bit-only repair for captured DAIKIN 280 frames."""

import base64
import statistics
import struct


def decode(payload):
    if not isinstance(payload, str) or not payload.startswith('b64:'):
        raise ValueError('Expected Tuya raw pulses')
    raw = base64.b64decode(payload[4:], validate=True)
    if len(raw) % 2:
        raise ValueError('Odd raw byte count')
    pulses = list(struct.unpack('<' + 'H' * (len(raw) // 2), raw))
    if len(pulses) != 583:
        raise ValueError('Expected 583 pulse timings')
    for i in range(0, 10, 2):
        if not (250 < pulses[i] < 650 and 250 < pulses[i + 1] < 650):
            raise ValueError('Invalid leader')
    if not (250 < pulses[10] < 650 and 20000 < pulses[11] < 30000):
        raise ValueError('Invalid leader gap')
    frames = []
    for head, start, size in [(12, 14, 8), (144, 146, 8), (276, 278, 19)]:
        if not (3100 < pulses[head] < 3900 and 1400 < pulses[head + 1] < 2100):
            raise ValueError('Invalid header')
        bits = []
        for i in range(size * 8):
            mark, space = pulses[start + 2 * i : start + 2 * i + 2]
            if not (250 < mark < 650 and (250 < space < 650 or 1000 < space < 1800)):
                raise ValueError('Invalid data timing')
            bits.append(int(space > 850))
        data = bytes(sum(bits[j + k] << k for k in range(8)) for j in range(0, len(bits), 8))
        if data[:3] != bytes.fromhex('11da27') or sum(data[:-1]) % 256 != data[-1]:
            raise ValueError('Invalid signature/checksum')
        frames.append(data)
    return pulses, frames


def explicit_off(payload):
    pulses, frames = decode(payload)
    body = bytearray(frames[2])
    if not body[5] & 1:
        raise ValueError('Source must be a powered-on frame')
    if body[5] & 6:
        raise ValueError('Timer bits set; cannot safely derive OFF')
    old = bytes(body)
    body[5] &= 0xFE
    body[-1] = sum(body[:-1]) % 256
    zero = round(
        statistics.median(pulses[279 + 2 * i] for i in range(152) if pulses[279 + 2 * i] < 850)
    )
    one = round(
        statistics.median(pulses[279 + 2 * i] for i in range(152) if pulses[279 + 2 * i] > 850)
    )
    for i in range(152):
        if ((old[i // 8] >> i % 8) & 1) != ((body[i // 8] >> i % 8) & 1):
            pulses[279 + 2 * i] = one if (body[i // 8] >> i % 8) & 1 else zero
    result = 'b64:' + base64.b64encode(struct.pack('<' + 'H' * len(pulses), *pulses)).decode()
    _, check = decode(result)
    if check[:2] != frames[:2] or check[2] != bytes(body):
        raise ValueError('Round-trip mismatch')
    return result


def repair_profile(profile):
    """Retain every operating capture; derive only strictly validated OFF frames."""
    import copy

    result = copy.deepcopy(profile)
    if str(result['metadata']['id']) != '5126':
        raise ValueError('Repair is audited only for profile 5126')
    frames = {}
    fallback = []
    for key, payload in result['commands'].items():
        if key == 'off':
            continue
        try:
            frames[key] = explicit_off(payload)
        except ValueError:
            fallback.append(key)
    # Fail rather than guessing if the known default is no longer valid.
    default = frames['cool/auto/24']
    result['source_off_capture'] = result.get('source_off_capture', result['commands']['off'])
    result['off_commands'] = frames
    result['commands']['off'] = default
    result['metadata']['off_strategy'] = (
        'DAIKIN280 power-bit-only OFF from validated per-state captures; Cool/Auto/24 fallback for malformed captures'
    )
    result['metadata']['off_fallback_keys'] = fallback
    return result

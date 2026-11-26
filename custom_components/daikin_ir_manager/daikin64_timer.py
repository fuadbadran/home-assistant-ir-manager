"""Build native OFF timer commands from profile 1102 captures."""

import base64
from datetime import datetime, time
from statistics import median_low
import struct


_PULSES = struct.Struct("<137H")
_DATA_START = 6
_DATA_END = _DATA_START + 128
_TIMER_ENABLED = 0x80
_HALF_HOUR = 0x40
_POWER_TOGGLE = 0x08


def _checksum(frame):
    low_nibble = frame[7] & 0xF
    return (sum((byte >> 4) + (byte & 0xF) for byte in frame[:7]) + low_nibble) & 0xF


def _decode(command):
    if not isinstance(command, str) or not command.startswith("b64:"):
        raise ValueError("Expected a base64 profile 1102 IR command")
    try:
        pulses = _PULSES.unpack(base64.b64decode(command[4:], validate=True))
    except (struct.error, ValueError) as error:
        raise ValueError("Expected a 137-pulse profile 1102 IR command") from error

    marks = pulses[_DATA_START:_DATA_END + 1:2]
    spaces = pulses[_DATA_START + 1:_DATA_END:2]
    if not (
        all(9000 <= pulse <= 11000 for pulse in pulses[:4])
        and all(4200 <= pulse <= 5000 for pulse in (pulses[4], pulses[-1]))
        and 2200 <= pulses[5] <= 2800
        and 18000 <= pulses[-2] <= 23000
        and all(250 <= mark <= 500 for mark in marks)
        and all(250 <= space <= 500 or 820 <= space <= 1120 for space in spaces)
    ):
        raise ValueError("Unexpected profile 1102 IR pulse timing")

    bits = [space >= 820 for space in spaces]
    frame = bytes(
        sum(bits[index + bit] << bit for bit in range(8))
        for index in range(0, len(bits), 8)
    )
    if frame[0] != 0x16 or frame[7] >> 4 != _checksum(frame):
        raise ValueError("Invalid DAIKIN64 signature or checksum")
    return pulses, frame, bits


def _bcd(value):
    return (value // 10 << 4) | (value % 10)


def build_off_timer(
    command: str, now: datetime, target: time | None, *, preserve_toggle: bool = False
) -> str:
    """Set or clear an OFF time using the real local clock.

    Timer actions use a neutral command. Ordinary commands can retain their
    existing power toggle while carrying a pending timer.
    """
    if target is not None and (
        target.minute not in (0, 30) or target.second or target.microsecond
    ):
        raise ValueError("OFF timer time must be on the hour or half-hour")

    pulses, source, source_bits = _decode(command)
    if source[4] & _TIMER_ENABLED:
        raise ValueError("Expected a profile 1102 command with no ON timer")
    if source[7] & _POWER_TOGGLE and not preserve_toggle:
        raise ValueError("Timer actions require a profile 1102 command with no power toggle")

    # IRremoteESP8266 DAIKIN64 stores the clock in BCD. Each timer has a
    # six-bit BCD hour, a half-hour flag, and an enable flag of its own.
    frame = bytearray(source)
    frame[2] = _bcd(now.minute)
    frame[3] = _bcd(now.hour)
    if target is None:
        frame[5] &= ~_TIMER_ENABLED
    else:
        frame[5] = _TIMER_ENABLED | _bcd(target.hour)
        if target.minute == 30:
            frame[5] |= _HALF_HOUR
    frame[7] = (frame[7] & 0xF) | (_checksum(frame) << 4)

    # Keep the capture's marks, framing and unchanged spaces. For changed
    # bits, use representative zero and one spaces from the same capture.
    spaces = pulses[_DATA_START + 1:_DATA_END:2]
    zero = median_low(space for space, bit in zip(spaces, source_bits) if not bit)
    one = median_low(space for space, bit in zip(spaces, source_bits) if bit)
    timings = list(pulses)
    for index, old_bit in enumerate(source_bits):
        new_bit = bool(frame[index // 8] & (1 << (index % 8)))
        if new_bit != old_bit:
            timings[_DATA_START + 1 + 2 * index] = one if new_bit else zero
    result = "b64:" + base64.b64encode(_PULSES.pack(*timings)).decode("ascii")
    if _decode(result)[1] != frame:
        raise ValueError("Could not encode the DAIKIN64 OFF timer")
    return result

"""Pin and convert model profiles for AC brands sold in the UAE."""

import base64
import hashlib
import json
import math
import re
import struct
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from daikin280_off import repair_profile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'custom_components/daikin_ir_manager/profiles'


def get(url):
    with urllib.request.urlopen(
        urllib.request.Request(url, headers={'User-Agent': 'Daikin-IR-Manager'}), timeout=45
    ) as response:
        return response.read()


def convert(code):
    # Canonicalize padding only; never repair payload bytes or timings.
    if not isinstance(code, str) or not code.strip():
        raise ValueError('Missing or unsupported command payload')
    text = ''.join(code.split()).rstrip('=')
    packet = base64.b64decode(text + '=' * ((-len(text)) % 4), validate=True)
    if len(packet) < 4 or packet[0] != 0x26 or packet[1] != 0:
        raise ValueError('Only unrepeated Broadlink IR is supported')
    end = 4 + int.from_bytes(packet[2:4], 'little')
    if end > len(packet):
        raise ValueError('Truncated packet')
    pulses, i = [], 4
    while i < end:
        n = packet[i]
        i += 1
        if not n:
            if i + 2 > end:
                raise ValueError('Truncated extended duration')
            n = int.from_bytes(packet[i : i + 2], 'big')
            i += 2
        pulses.append(round(n * 8192 / 269))
    # Broadlink appends an inter-command silence. It is not an IR mark.
    if len(pulses) % 2 == 0:
        pulses.pop()
    if not pulses or any(not 0 < n <= 65535 for n in pulses):
        raise ValueError('Duration cannot be encoded as Tuya uint16')
    return 'b64:' + base64.b64encode(struct.pack('<' + 'H' * len(pulses), *pulses)).decode()


def main():
    cache = ROOT / 'upstream'
    cache.mkdir(exist_ok=True)
    previous = OUT / 'catalog.json'
    commit = (
        json.loads(previous.read_text())['upstream_commit']
        if previous.exists() and '--refresh' not in sys.argv
        else json.loads(get('https://api.github.com/repos/smartHomeHub/SmartIR/commits/master'))[
            'sha'
        ]
    )
    base = f'https://raw.githubusercontent.com/smartHomeHub/SmartIR/{commit}/'
    docs_path = cache / f'{commit}-CLIMATE.md'
    if not docs_path.exists():
        docs_path.write_bytes(get(base + 'docs/CLIMATE.md'))
    docs = docs_path.read_text()
    brands = [
        'Daikin',
        'Samsung',
        'LG',
        'Mitsubishi Electric',
        'Mitsubishi Heavy',
        'Fujitsu',
        'Gree',
        'Midea',
        'Carrier',
        'Hisense',
        'Panasonic',
        'Toshiba',
        'Sharp',
        'Haier',
        'Hitachi',
        'TCL',
        'AUX',
        'Chigo',
        'Akai',
        'Sanyo',
        'Whirlpool',
        'Bosch',
        'Electrolux',
    ]
    selected = {}
    for brand in brands:
        section = docs.split(f'#### {brand}\n', 1)[1].split('#### ', 1)[0]
        for code_id in re.findall(r'\[(\d+)\]\(../codes/climate/', section):
            selected.setdefault(code_id, brand)
    ids = list(selected)

    def fetch(code_id):
        path = cache / f'{commit}-{code_id}.json'
        if not path.exists():
            path.write_bytes(get(base + f'codes/climate/{code_id}.json'))

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(fetch, ids))
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for code_id in ids:
        source_path = cache / f'{commit}-{code_id}.json'
        if not source_path.exists():
            source_path.write_bytes(get(base + f'codes/climate/{code_id}.json'))
        raw = source_path.read_bytes()
        try:
            source = json.loads(raw)
        except (ValueError, UnicodeError):
            rows.append(
                {
                    'id': code_id,
                    'brand': selected[code_id],
                    'models': [],
                    'source_url': base + f'codes/climate/{code_id}.json',
                    'source_sha256': hashlib.sha256(raw).hexdigest(),
                    'enabled': False,
                    'status': 'excluded',
                    'reason': 'Invalid upstream JSON; not repaired or guessed',
                }
            )
            continue
        row = {
            'id': code_id,
            'brand': selected[code_id],
            'models': source.get('supportedModels', []),
            'source_url': base + f'codes/climate/{code_id}.json',
            'source_sha256': hashlib.sha256(raw).hexdigest(),
            'status': 'experimental',
            'power': 'explicit',
            'min_temperature': source['minTemperature'],
            'max_temperature': source['maxTemperature'],
            'step': source.get('precision', 1),
            'modes': source['operationModes'],
        }
        commands = {}
        try:
            if (
                source['supportedController'] != 'Broadlink'
                or source['commandsEncoding'] != 'Base64'
            ):
                raise ValueError('Not a Broadlink Base64 profile')
            if source['maxTemperature'] > 45:
                raise ValueError(
                    'Source appears to use Fahrenheit; Celsius mapping requires verification'
                )
            if not math.isfinite(row['step']) or row['step'] <= 0:
                raise ValueError('Invalid temperature step')
            if not set(row['modes']) <= set(
                ('cool', 'heat', 'dry', 'fan_only', 'auto', 'heat_cool')
            ):
                raise ValueError('Unsupported operating mode')
            for mode, fans in source['commands'].items():
                if isinstance(fans, str):
                    commands[mode] = convert(fans)
                    continue
                for fan, temperatures in fans.items():
                    if temperatures and isinstance(next(iter(temperatures.values())), dict):
                        stop = next(
                            (s for s in ('stop_swing', 'stop', 'off') if s in temperatures), None
                        )
                        if stop is None:
                            raise ValueError('No unambiguous swing-off variant')
                        temperatures = temperatures[stop]
                        row['swing_variant'] = stop
                    for temperature, payload in temperatures.items():
                        commands[f'{mode}/{fan}/{temperature}'] = convert(payload)
            if code_id == '1102':
                # Previously audited DAIKIN64 toggle/checksum normalization.
                commands = json.loads((ROOT / 'tools/normalized-1102.json').read_text())
                row.update(
                    power='toggle', status='offline_validated', modes=['cool', 'dry', 'fan_only']
                )
                row['notes'] = (
                    'Sleep/swing normalized off. Physical validation pending; original source Cool/24/Auto previously worked.'
                )
            elif not isinstance(commands.get('off'), str):
                raise ValueError('No explicit off command')
            row['fans_by_mode'] = {
                mode: sorted({key.split('/')[1] for key in commands if key.startswith(mode + '/')})
                for mode in row['modes']
            }
            if code_id == '1102':
                row['fans_by_mode']['dry'] = ['auto']
                row['fans_by_mode']['fan_only'] = ['low', 'medium', 'high']
            # Use the intersection of each adjustable mode's complete range.
            # Fixed-temperature dry/fan-only captures are explicitly documented.
            row['fixed_temperatures'] = {}
            ranges = []
            for mode, fans in row['fans_by_mode'].items():
                for fan in fans:
                    values = sorted(
                        float(k.split('/')[-1]) for k in commands if k.startswith(f'{mode}/{fan}/')
                    )
                    if len(values) == 1:
                        row['fixed_temperatures'][f'{mode}/{fan}'] = values[0]
                        if mode not in ('dry', 'fan_only'):
                            ranges.append((values[0], values[0]))
                    else:
                        ranges.append((min(values), max(values)))
            if ranges:
                row['min_temperature'] = max(r[0] for r in ranges)
                row['max_temperature'] = min(r[1] for r in ranges)
            if row['min_temperature'] > row['max_temperature']:
                raise ValueError('No common complete temperature range')
            for mode, fans in list(row['fans_by_mode'].items()):
                complete = []
                for fan in fans:
                    if f'{mode}/{fan}' in row['fixed_temperatures']:
                        complete.append(fan)
                        continue
                    t = row['min_temperature']
                    missing = False
                    while t <= row['max_temperature']:
                        if f'{mode}/{fan}/{t:g}' not in commands:
                            missing = True
                        t += row['step']
                    if not missing:
                        complete.append(fan)
                row['fans_by_mode'][mode] = complete
            if not all(row['fans_by_mode'].values()):
                raise ValueError('Mode has no complete commands')
            row['enabled'] = True
            profile = {'metadata': row, 'commands': commands}
            if code_id == '5126':
                profile = repair_profile(profile)
                row = profile['metadata']
            (OUT / f'{code_id}.json').write_text(json.dumps(profile, indent=2) + '\n')
        except (ValueError, TypeError, KeyError) as err:
            row.update(enabled=False, reason=str(err))
        rows.append(row)
    (OUT / 'catalog.json').write_text(
        json.dumps({'upstream_commit': commit, 'profiles': rows}, indent=2) + '\n'
    )
    (ROOT / 'LICENSE-SmartIR').write_bytes(get(base + 'LICENSE'))
    print(
        json.dumps(
            {
                brand: {
                    'selectable': sum(r['enabled'] for r in rows if r['brand'] == brand),
                    'catalog': sum(r['brand'] == brand for r in rows),
                }
                for brand in brands
            },
            indent=2,
        )
    )


if __name__ == '__main__':
    main()

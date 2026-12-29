"""Build a clean install ZIP and generated service/form descriptions."""

import json
import runpy
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / 'custom_components/daikin_ir_manager'
step = {
    'brand': {
        'title': 'Choose your AC brand',
        'description': 'Choose the brand printed on the AC or original remote. Only brands with convertible IR files are offered. O General uses experimental Fujitsu-family candidates; it is not General Electric or Super General.',
        'data': {'brand': 'AC brand'},
    },
    'user': {
        'title': 'Choose Tuya Local IR devices',
        'description': 'Select one remote, or several to set up a whole project. Add the devices to Tuya Local first. Each selected remote must control a different AC. Sensors are matched only from that physical device.',
        'data': {'remotes': 'Tuya Local IR remotes'},
    },
    'model': {
        'title': 'Choose your {brand} model',
        'description': '{compatibility} Select a matching model or remote number below. No IR is sent during setup. You can change the model later in Configure.',
        'data': {'profile': 'AC / remote model'},
    },
    'settings': {
        'title': 'Name your AC and choose its settings',
        'description': 'Enter the AC name you want to see in Entities and on the remote, for example Living Room AC. This is independent of the IR device name. Setting up {count} AC(s); model: {models}. Limits are in Celsius. Batches use room/device names; select one AC in Configure to name it individually.',
        'data': {
            'name': 'AC name',
            'minimum': 'Minimum target temperature (°C)',
            'maximum': 'Maximum target temperature (°C)',
            'temperature': 'Room temperature sensor (optional)',
            'humidity': 'Room humidity sensor (optional)',
            'native_off_brc51d66': 'Enable native OFF timer only if ALL selected thermostats are Daikin BRC51D66 (verified model)',
        },
    },
    'init': {'title': 'Which ACs would you like to change?', 'data': {'devices': 'ACs'}},
}
strings = {
    'title': 'Daikin IR Manager',
    'config': {
        'step': {k: v for k, v in step.items() if k != 'init'},
        'error': {
            'invalid_limits': 'Use limits and steps supported by the selected profile.',
            'invalid_name': 'Enter a remote name.',
            'invalid_remote': 'Select an available Tuya Local remote with unambiguous sensors.',
        },
        'abort': {
            'no_remotes': 'No unused Tuya Local remotes found. Add and enable a device in Tuya Local first.',
            'already_configured': 'This remote already has a Daikin IR Manager climate.',
        },
    },
    'options': {
        'step': {k: v for k, v in step.items() if k != 'user'},
        'error': {
            'invalid_limits': 'Use limits and steps supported by the selected profile.',
            'invalid_name': 'Enter a remote name.',
        },
        'abort': {'no_remotes': 'Select at least one AC.'},
    },
}
strings['title'] = json.loads((COMPONENT / 'manifest.json').read_text())['name']
strings['config']['abort']['already_configured'] = (
    'This IR device already has an AC entity in Home Assistant IR Manager.'
)
for flow in ('config', 'options'):
    strings[flow]['error']['invalid_name'] = (
        'Enter the AC name you want to see in Entities, for example Living Room AC.'
    )
    strings[flow]['abort']['no_profiles'] = (
        'No convertible model files are available for this brand.'
    )
(COMPONENT / 'strings.json').write_text(json.dumps(strings, indent=2) + '\n')
(COMPONENT / 'translations').mkdir(exist_ok=True)
(COMPONENT / 'translations/en.json').write_text(json.dumps(strings, indent=2) + '\n')
services = """dashboard:
  name: Generate remotes dashboard
  description: Return an automatic dashboard for Home Assistant IR Manager by Fuad Badran. Does not modify existing dashboards.
set_off_timer:
  name: Set AC OFF timer
  description: Schedule shutdown for a supported AC on the hour or half-hour in Home Assistant's time zone.
  target:
    entity:
      integration: daikin_ir_manager
      domain: climate
  fields:
    time:
      name: OFF time
      description: Leave empty for the next hour or half-hour.
      selector:
        time:
cancel_off_timer:
  name: Cancel AC power timer
  description: Clear the scheduled power action for a supported AC. For a BRC51D66, this also restores the clock when needed.
  target:
    entity:
      integration: daikin_ir_manager
      domain: climate
"""
(COMPONENT / 'services.yaml').write_text(services)
catalog = json.loads((COMPONENT / 'profiles/catalog.json').read_text())
lines = [
    '# IR model profile catalog',
    '',
    f'Pinned SmartIR commit: `{catalog["upstream_commit"]}`',
    '',
    'A profile lists candidate models, not a guarantee for every firmware or indoor unit. Only source-original Daikin 1102 Cool/24/Auto was physically confirmed in the original setup. Converted/normalized profiles require on-site tests. O General uses Fujitsu-family candidates only; see BRANDS.md.',
    '',
    '| Brand | File | Models | Availability |',
    '|---|---|---|---|',
]
for row in catalog['profiles']:
    status = row['status'] if row['enabled'] else 'Not offered: ' + row['reason']
    lines.append(f'| {row["brand"]} | {row["id"]} | {", ".join(row["models"])} | {status} |')
lines += [
    '',
    'Other known Daikin protocol families include DAIKIN, DAIKIN2, DAIKIN64, DAIKIN128, DAIKIN152, DAIKIN160, DAIKIN176, DAIKIN200, DAIKIN216 and DAIKIN312. These are protocol families, not interchangeable Tuya code files. This release does not claim to generate all of them.',
    '',
    'Sources: [SmartIR catalog](https://github.com/smartHomeHub/SmartIR/blob/master/docs/CLIMATE.md), [IRremoteESP8266 supported protocols](https://github.com/crankyoldgit/IRremoteESP8266/blob/master/SupportedProtocols.md).',
    '',
]
(ROOT / 'PROFILES.md').write_text('\n'.join(lines))
runpy.run_path(str(ROOT / 'tools/build_docs.py'))
dist = ROOT / 'dist'
dist.mkdir(exist_ok=True)
version = json.loads((COMPONENT / 'manifest.json').read_text())['version']
with zipfile.ZipFile(
    dist / f'home-assistant-ir-manager-{version}.zip', 'w', zipfile.ZIP_DEFLATED
) as archive:
    for p in COMPONENT.rglob('*'):
        if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc':
            archive.write(p, p.relative_to(ROOT))
    for name in [
        'README.md',
        'SETUP.md',
        'SETUP-AR.md',
        'BRANDS.md',
        'LICENSE',
        'LICENSE-SmartIR',
        'PROFILES.md',
        'docs/brand-banner.svg',
    ]:
        if (ROOT / name).exists():
            archive.write(ROOT / name, name)
print('Generated forms, services, profile catalog, and install ZIP')

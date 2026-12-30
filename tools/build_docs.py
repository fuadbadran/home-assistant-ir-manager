"""Generate English release documentation from the pinned profile catalog."""

import json
from collections import Counter
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://github.com/fuadbadran/home-assistant-ir-manager'
COMPONENT = ROOT / 'custom_components/daikin_ir_manager'
version = json.loads((COMPONENT / 'manifest.json').read_text())['version']
catalog = json.loads((COMPONENT / 'profiles/catalog.json').read_text())['profiles']
offered = [r for r in catalog if r['enabled']]
counts = Counter(r['brand'] for r in offered)
badge = '[![Add to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=daikin_ir_manager)'
market = '[![Open IR Manager in Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=fuadbadran&repository=home-assistant-ir-manager&category=integration)'
download = f'{BASE}/archive/refs/heads/main.zip'

readme = f"""# Home Assistant IR Manager by Fuad Badran

![AC brands background](docs/brand-banner.svg)

Control your air conditioners from Home Assistant with a Tuya Local IR hub. Get a separate climate entity for each AC, a dashboard that grows as you add rooms, and optional temperature and humidity readings.

{market} &nbsp; {badge}

[**Step-by-step setup**](SETUP.md) · [**Brands and models**](BRANDS.md) · [**All profiles**](PROFILES.md) · [**Download source · {version}**]({download})

## Quick start

1. Use Home Assistant **2026.11.0 or newer**. Set up each IR hub in [Tuya Local](https://github.com/make-all/tuya-local) and confirm its `remote` entity is available.
2. Select **Open in Marketplace** above. If prompted, add this repository as an **Integration**. Download it and restart Home Assistant.
3. Select **Add to Home Assistant** above. Choose **IR hub → brand → model → AC name, limits and sensors**. Save to create the climate entity.
4. [Add the dashboard card](#one-dashboard-for-all-acs) once to see all your ACs.

If the Marketplace link does not open, go to **Settings → Marketplace → ⋮ → Custom repositories**. Enter `{BASE}` and choose **Integration**. [Manual installation](SETUP.md#2-download-and-install) also works.

## Remote controls

The manager dashboard automatically shows every AC you add. Its normal remote contains temperature, humidity, ON/OFF, mode and fan controls. Fan speed opens a visual picker with compact fan icons and an Auto fan symbol and a selected-speed checkmark. AC configuration stays in Devices & services.

Large **− / +** buttons adjust the target temperature. Room temperature and humidity use larger, separate readings. Fan speeds have friendly names such as Auto, Low, Medium and High while keeping the original IR command keys unchanged.

In standard dashboard storage mode, the UI resource is registered automatically while the integration is loaded. Existing legacy resource entries are migrated to the integration-owned static path. If all integration entries are removed, reinstall or re-add the integration before using its card after a restart.

## Tuya Local hub compatibility

For the WL-IRT hub with product ID `21ikckanjh9n5tzt`, use Tuya Local **2026.12.0 or newer** and its official [WL-IRT remote control definition](https://github.com/make-all/tuya-local/blob/2026.12.0/custom_components/tuya_local/devices/wlirt_climate_remotecontrol.yaml), `wlirt_climate_remotecontrol.yaml`. IR Manager does not modify Tuya Local files or reload its entries.

If an older installation uses the custom `entrance_hall_ir_th` type, [follow the migration checklist](SETUP.md#1-prepare-your-ir-devices) before updating existing hubs. Other hubs continue using their matching Tuya Local definitions.

## One dashboard for all ACs

Add this Manual card once. Every new AC from this integration appears automatically:

```yaml
type: custom:daikin-ir-manager
```

Use a Panel view for the full-width multi-AC layout. To display just one AC instead:

```yaml
type: custom:daikin-ir-remote
entity: climate.your_ac
```

Your existing remotes are preserved. Generated climate entities can also be used in standard thermostat cards, automations and your chosen Alexa connection. This integration does not configure Alexa for you.

## Brand and model coverage

**{len(offered)} convertible IR profiles across {len(counts)} source brands**, from a pinned catalog of {len(catalog)} files. See [BRANDS.md](BRANDS.md) for counts and limitations, and [PROFILES.md](PROFILES.md) for every model and exclusion reason.

O General is offered separately as **experimental Fujitsu-family candidates**. Those files are not confirmed O General model matches. O General, Super General and General Electric are different names and are never treated as interchangeable. TCL, Bosch and other brands without a convertible matching file are not advertised as working.

This is broad model-file coverage, **not a guarantee for every AC sold in the UAE**. All converted profiles require physical testing on the intended AC. No missing IR code or unsupported brand mapping is invented.

## Direct control

Choose a brand/model, name the AC and save. Controls are available immediately, including after restart or integration reload. There is no status-confirmation form, synchronization step or model-test button. Use **Configure** on the integration page in Devices & services to edit the AC setup.

Commands are optimistic. IR does not report the actual AC power state. The last assumed settings are restored after restart, but never presented as measured feedback. A temperature or fan request sends the selected operating settings immediately, even if the previous assumed state was OFF. Repeating a request resends its settings. Failures are reported without automatic retries; the next manual request is allowed.

For explicit-power profiles, commands contain the source file's ON/settings or OFF instruction. All toggle-power profiles, including Daikin 1102, use captured power-toggle frames for transitions or uncertain first commands and captured non-toggle frames for repeated settings. The confirmed BRC51D66 can optionally use native OFF. A toggle can invert power when the physical AC differs from the assumed state.

Room temperature and humidity come from linked sensors. Missing values display `—`. Each AC has independent state and a command queue. Creating, naming or configuring an AC sends no IR.

### Optional native OFF for Daikin BRC51D66

File **1102** alone does not identify the thermostat model. ON, temperature, fan and mode changes use the captured frames, not generated ON timers. The native OFF sequence was verified only on a Daikin **BRC51D66** thermostat. In Configure, enable the native OFF timer only when every selected thermostat is this exact model. It defaults off for new and existing entries, including the FTV20AXV14 candidate.

With native OFF enabled, **OFF** schedules shutdown in about a minute and the integration restores the clock after about 61 seconds. A pending older ON/OFF clock restoration is retained across upgrades and restarts; no new generated ON timer is sent. Wait for restoration or use **Cancel timer** before sending new ON/settings. The result is assumed, not physical feedback; an older unverified ON timer leaves power knowledge uncertain.

Open **Off timer** to schedule a separate shutdown on the hour or half-hour. ON/settings preserve an opted-in scheduled OFF; pressing OFF replaces it. Legacy timers on an unconfirmed thermostat can be cancelled or allowed to expire before normal commands resume. Profiles with a separate OFF command schedule through Home Assistant and send that command immediately for manual OFF.

## Validation and limits

Offline tests decode every offered payload, validate the complete exposed command matrix, check DAIKIN64 checksums and test concurrent commands, failures and independent rooms. The CI smoke test runs actual Home Assistant 2026.11.0 with simulated remotes: brand/model setup, naming/rename, stable entity IDs, two-brand isolation, immediate control without state setup, reload continuity, send routing and manager dashboard generation. See **Actions** for the result of the current commit.

The BRC51D66 OFF timer was tested with two thermostats receiving a shared signal. At the scheduled time the running unit stopped and the other stayed off. Other model profiles require their own hardware validation. Some source dry/fan-only modes have fixed temperatures; see profile metadata. Use one IR hub per unit for independent controls.

## Development and compatibility

```sh
python -m unittest discover -s tests -v
node --check custom_components/daikin_ir_manager/frontend/remote-card.js
python tools/package.py
```

The existing `daikin_ir_manager` component folder, service domain and card types are retained for compatibility. Existing config entries and entity unique IDs remain valid. Please remove device keys, tokens, addresses and personal data before sharing diagnostics in an issue.

This community integration is maintained independently by Fuad Badran. [Third-party notices](custom_components/daikin_ir_manager/THIRD_PARTY_NOTICES.txt) cover derived IR profiles and previous Tuya Local mapping attribution.

Original code: MIT, copyright Fuad Badran. SmartIR-derived profile data: MIT, copyright Vassilis Panos; see [LICENSE-SmartIR](LICENSE-SmartIR). Sources: [SmartIR model catalog](https://github.com/smartHomeHub/SmartIR/blob/master/docs/CLIMATE.md), [Home Assistant climate API](https://developers.home-assistant.io/docs/core/entity/climate/), [Tuya Local](https://github.com/make-all/tuya-local).
"""

setup = f"""# Home Assistant IR Manager setup

{market} &nbsp; {badge}

Requires Home Assistant 2026.11.0 or newer and [Tuya Local](https://github.com/make-all/tuya-local).

## 1. Prepare your IR devices

1. Add each hub to **Tuya Local** in Home Assistant. Adding it only to Smart Life or the cloud Tuya integration is not enough.
2. Open **Settings → Devices & services → Tuya Local**. Confirm its `remote` entity is available.
3. Give the hub a clear name such as Living Room IR. This identifies the transmitter; you will choose a separate AC name later.
4. Check its temperature/humidity sensors if present. Values visible only in Smart Life cannot automatically be used here.

For WL-IRT (product ID `21ikckanjh9n5tzt`), update Tuya Local to **2026.12.0 or newer** and use the official `wlirt_climate_remotecontrol.yaml` device type. IR Manager no longer installs or restores custom definitions.

Existing `entrance_hall_ir_th` users: take a full Home Assistant backup and separately export/record learned commands if possible (a YAML file is not a backup of learned codes). Record each hub's remote/sensor entity IDs and automations. Migrate **one hub first** in Tuya Local, using its official WL-IRT type; do not delete working entries or all hubs at once. Confirm remote availability, a known learned command, both sensors, IR Manager's bindings and one existing automation; restore from backup if necessary. Reconfigure IR Manager only if a binding changed. Then migrate the remaining hubs.

## 2. Download and install

### Marketplace

1. Select **Open in Marketplace** above and confirm your Home Assistant instance.
2. If prompted, add the custom repository as an **Integration**. You can also add `{BASE}` under **Settings → Marketplace → ⋮ → Custom repositories**.
3. Download **Home Assistant IR Manager by Fuad Badran** and restart Home Assistant.

### Manual installation

1. Download the [current code ZIP]({download}) and extract it.
2. Copy `custom_components/daikin_ir_manager` into `/config/custom_components/`. The manifest should be at `/config/custom_components/daikin_ir_manager/manifest.json`.
3. Restart Home Assistant and refresh your browser.

After either installation, select **Add to Home Assistant** above or use **Settings → Devices & services → Add integration → Home Assistant IR Manager by Fuad Badran**.

For an existing installation, back up the current component folder and replace that folder's files with this version. Keep the same folder/domain and your existing entries; do not delete working remotes.

## 3. Add and name an AC

| Screen | What you do |
|---|---|
| IR device | Select the Tuya Local transmitter by its friendly name. |
| AC brand | Choose Samsung, LG, Daikin, Mitsubishi or another offered brand. |
| AC / remote model | Match the model printed on the unit or original remote. File numbers identify code libraries, not quality. |
| AC name | Type the name you want in Entities and on the remote, such as **Living Room AC**. This is a required first field for a single AC; it is not the IR device name. |
| Minimum target temperature | Choose the lowest allowed setpoint in Celsius, within the offered profile range and step. |
| Maximum target temperature | Choose the highest allowed setpoint. It must be at least the minimum. |
| Room temperature sensor | Keep the auto-detected same-device sensor or choose another temperature sensor. |
| Room humidity sensor | Keep the auto-detected same-device sensor or choose another humidity sensor. |

Press **Submit** to save. The integration entry and new climate entity use your chosen AC name. Setup sends no IR commands.

For 14 or 15 ACs sharing a starting model/limits, select all their IR hubs on the first screen. Batch setup uses room/device names and auto-detected sensors. To set an individual AC name or sensor afterward, choose **Configure** and select only that AC. Devices with different brands/models can be added in separate entries or batches.

O General offers Fujitsu-family candidate files for testing, not verified O General model matches. If the model is absent or no candidate works, do not assume another brand is compatible.

## 4. Add a dashboard that updates itself

1. Open your dashboard and select **Edit dashboard → Add card → Manual**.
2. Paste:

```yaml
type: custom:daikin-ir-manager
```

3. Save and refresh the browser. A Panel view gives the full-width layout.
4. All ACs added through this integration appear by their chosen names. Future entries appear automatically; no extra card or copied configuration is required for each AC.

For a separate new dashboard, you can also run `daikin_ir_manager.dashboard` from **Developer tools → Actions** and copy its returned `dashboard` object into the new dashboard's raw editor. The action returns configuration; it does not overwrite existing dashboards.

For a single AC card, use `type: custom:daikin-ir-remote` with `entity: climate.your_ac`. Find the actual entity ID in **Settings → Devices & services → Entities**. Changing an AC's display name later preserves its existing entity ID so automations keep working.

## 5. Use the remote immediately

After saving the setup, use ON/OFF, the large −/+ buttons, operating mode or the named fan-speed dropdown (Auto, Low, Medium, High and any additional speeds supported by the model). Room temperature and humidity have larger displays. No synchronization, status form or test is required. The same applies after a Home Assistant restart or integration reload. The app restores its last assumed settings and accepts the next command directly.

A temperature/fan request sends the selected operating settings immediately. Room temperature and humidity are actual linked sensor readings; AC power/mode are assumed because IR has no acknowledgement. Toggle-power profiles can invert the physical state when it differs from the assumed state; an absolute ON/OFF override cannot be guaranteed for those profiles.

### Turn a Daikin 1102 AC on or off

1. Select file **1102** for a matching AC. ON and mode changes use captured frames. Enable the native OFF timer in Configure only if **all** selected thermostats are exactly Daikin **BRC51D66**, the model on which OFF was physically verified. The option defaults off, including existing configurations and FTV20AXV14 candidates.
2. Without this option, ON/OFF use captured toggle frames; with it, OFF uses the one-minute schedule and restores the real clock about 61 seconds after sending. IR cannot confirm the actual power state or clock.
3. If upgrading with a pending timer, await clock restoration or use **Cancel timer**; verify the physical thermostat before sending another toggle. An old generated ON timer is not considered verified.

### Schedule a later shutdown

1. Open **Off timer**, then choose **Next half-hour mark**, or select a time and press **Set timer**. Times use the Home Assistant time zone and end in `:00` or `:30`.
2. An opted-in BRC51D66 executes its OFF schedule locally. Check its timer indicator. With a discrete OFF profile, Home Assistant sends the command at the scheduled time.
3. Use **Cancel timer** to clear the schedule. ON/settings preserve a scheduled native OFF; OFF replaces it with the one-minute shutdown. For unconfirmed legacy timers, cancel or wait before normal commands resume.

## 6. Change an AC's settings

Open **Settings → Devices & services → Home Assistant IR Manager by Fuad Badran**. Choose the entry's **Configure** button to change AC name, brand/model, target limits or sensors.

Changing the display name keeps the existing entity ID stable. Adding a new AC creates its entity and automatically adds it to the manager dashboard. Configuration changes do not send IR commands; use the normal remote controls to check the selected model on the physical AC.

## Troubleshooting

| Problem | Check |
|---|---|
| Missing from Marketplace search | Open the Marketplace link above or add the custom repository manually. |
| Integration is missing | Check the folder and manifest path, restart HA and inspect its logs. |
| No IR device is listed | It must have an enabled Tuya Local remote entity and not already be bound here. |
| A new AC does not appear | Use the automatic manager card above; a single-AC card shows only its specified entity. |
| Temperature/humidity is missing | Check the linked sensor exists and has a numeric reading. Configure one AC to select sensors manually. Missing/ambiguous readings are not guessed. |
| Limits are rejected | Use the profile's offered range and step, with minimum at or below maximum. |
| Controls are disabled | If a power timer is pending, wait for clock restoration or use Cancel timer. Otherwise, check hub power, Wi-Fi and local connectivity. |
| Card is missing | Refresh the browser after installation and confirm the card type. |
| AC does not respond | Check transmitter placement and exact model compatibility. IR reception cannot be confirmed by software alone. |

Available controls depend on the profile. A BRC51D66 configured with file 1102 and explicit native-OFF opt-in can use the native OFF timer. Profiles with a separate OFF command can schedule it through Home Assistant. Alexa is a separate Home Assistant connection you can configure later. See [BRANDS.md](BRANDS.md), [PROFILES.md](PROFILES.md) and [README.md](README.md) for coverage and test limits.

If you manage dashboard resources in YAML instead of standard storage mode, replace the old `/local/home-assistant-ir-manager/remote-card.js` resource with `/daikin_ir_manager/remote-card.js?v={version}` as a `module` resource; do not add a duplicate. Update the version query when upgrading. Storage-mode installations migrate the exact old resource automatically, leaving unrelated resources and old files untouched.
"""

brands = [
    '# UAE brand coverage',
    '',
    f'{len(offered)} selectable converted profiles across {len(counts)} source brands. All are experimental until tested on the intended AC.',
    '',
    '| Brand | Selectable profiles | Catalog files reviewed |',
    '|---|---:|---:|',
]
for brand in sorted({r['brand'] for r in catalog}):
    brands.append(f'| {brand} | {counts[brand]} | {sum(r["brand"] == brand for r in catalog)} |')
brands += [
    '',
    '**O General:** a separate dropdown option offers the Fujitsu-family files above as candidates. This is not additional unique code coverage or confirmed O General compatibility. Select by exact AC/remote model and test. Never substitute General Electric or Super General files by name similarity.',
    '',
    '**Other UAE-market brands:** Super General, Nikai, Aftron, York, SKM, Trane and Gibson are not offered because this pinned catalog does not provide verified matching model files for them. TCL/Bosch files were reviewed but none passed this converter. No compatibility is inferred from an OEM/rebadge guess. Capturing and validating the exact original remote would be needed for an unsupported unit.',
    '',
    'Exclusions include unsupported source formats, missing commands, ambiguous swing variants, invalid JSON, Fahrenheit ambiguity and timings outside the native Tuya encoding range. See [PROFILES.md](PROFILES.md).',
    '',
    'Coverage research:',
    '- [UAE retailer brand selection](https://uae.sharafdg.com/c/cooling_heating/air_conditioners/)',
    '- [UAE AC retailer brand catalog](https://theaccompany.ae/air-conditioners?brand=super-general)',
    '- [General/Fujitsu General UAE product catalog](https://www.generalww.com/shared/g-mea/pdf-gmea-ctlg-3mgu11-2301ea-01.pdf)',
    '- [SmartIR model files](https://github.com/smartHomeHub/SmartIR/blob/master/docs/CLIMATE.md)',
    '',
    'Retail availability is not a popularity ranking or proof of IR compatibility. This release does not cover every AC sold in the UAE.',
    '',
]

for name, text in [('README.md', readme), ('SETUP.md', setup), ('BRANDS.md', '\n'.join(brands))]:
    (ROOT / name).write_text(text, encoding='utf-8')
(ROOT / 'SETUP-AR.md').write_text(
    '# Setup guide\n\nRead the English [setup guide](SETUP.md).\n', encoding='utf-8'
)
labels = [
    'DAIKIN',
    'SAMSUNG',
    'LG',
    'MITSUBISHI',
    'GREE',
    'MIDEA',
    'CARRIER',
    'HISENSE',
    'PANASONIC',
    'FUJITSU',
    'TOSHIBA',
    'HAIER',
    'O GENERAL',
    'SHARP',
    'HITACHI',
    'AUX',
]
words = ''.join(
    f'<text x="{35 + (i % 4) * 320}" y="{48 + (i // 4) * 62}" fill="white" opacity="0.13" font-size="{24 if len(s) > 10 else 30}" font-weight="700">{escape(s)}</text>'
    for i, s in enumerate(labels)
)
svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="300" viewBox="0 0 1280 300" role="img" aria-label="Home Assistant IR Manager by Fuad Badran with AC brand names in the background"><defs><linearGradient id="bg"><stop stop-color="#0a2540"/><stop offset="1" stop-color="#106b87"/></linearGradient></defs><rect width="1280" height="300" rx="28" fill="url(#bg)"/><g font-family="Arial,sans-serif">{words}<rect x="55" y="93" width="1170" height="112" rx="18" fill="#092940" opacity="0.88"/><text x="80" y="140" fill="white" font-size="40" font-weight="700">Home Assistant IR Manager</text><text x="82" y="180" fill="#8cdded" font-size="25">by Fuad Badran · Local IR control for every room</text></g></svg>"""
(ROOT / 'docs').mkdir(exist_ok=True)
(ROOT / 'docs/brand-banner.svg').write_text(svg, encoding='utf-8')

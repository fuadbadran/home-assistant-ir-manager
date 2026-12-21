# Home Assistant IR Manager by Fuad Badran

![AC brands background](docs/brand-banner.svg)

Control your air conditioners from Home Assistant with a Tuya Local IR hub. Get a separate climate entity for each AC, a dashboard that grows as you add rooms, and optional temperature and humidity readings.

[![Open IR Manager in Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=fuadbadran&repository=home-assistant-ir-manager&category=integration) &nbsp; [![Add to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=daikin_ir_manager)

[**Step-by-step setup**](SETUP.md) · [**Brands and models**](BRANDS.md) · [**All profiles**](PROFILES.md) · [**Download source · 0.2.9**](https://github.com/fuadbadran/home-assistant-ir-manager/archive/refs/heads/main.zip)

## Quick start

1. Use Home Assistant **2026.11.0 or newer**. Set up each IR hub in [Tuya Local](https://github.com/make-all/tuya-local) and confirm its `remote` entity is available.
2. Select **Open in Marketplace** above. If prompted, add this repository as an **Integration**. Download it and restart Home Assistant.
3. Select **Add to Home Assistant** above. Choose **IR hub → brand → model → AC name, limits and sensors**. Save to create the climate entity.
4. [Add the dashboard card](#one-dashboard-for-all-acs) once to see all your ACs.

If the Marketplace link does not open, go to **Settings → Marketplace → ⋮ → Custom repositories**. Enter `https://github.com/fuadbadran/home-assistant-ir-manager` and choose **Integration**. [Manual installation](SETUP.md#2-download-and-install) also works.

## Remote controls

The manager dashboard automatically shows every AC you add. Its normal remote contains temperature, humidity, ON/OFF, mode and fan controls. Fan speed opens a visual picker with compact fan icons and an Auto fan symbol and a selected-speed checkmark. AC configuration stays in Devices & services.

Large **− / +** buttons adjust the target temperature. Room temperature and humidity use larger, separate readings. Fan speeds have friendly names such as Auto, Low, Medium and High while keeping the original IR command keys unchanged.

In standard dashboard storage mode, the UI resource is registered persistently. Removing all AC entries no longer leaves an empty manager dashboard with a missing-card error after restart.

## Automatic IR definition recovery

When an enabled Tuya Local entry uses the custom `entrance_hall_ir_th` type, IR Manager checks its device definition after Home Assistant starts and every five minutes. If an update removed the file, the manager restores its verified copy, then retries only matching entries that failed setup. Healthy devices and disabled entries are left alone. Recovery sends no IR commands and does not rewrite AC settings or saved timers.

An existing file always wins. If it differs, the backup fails verification, or the Tuya Local installation layout changes, check the Home Assistant logs. Recovery covers a missing definition and cannot guarantee compatibility with future protocol changes.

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

**124 convertible IR profiles across 21 source brands**, from a pinned catalog of 240 files. See [BRANDS.md](BRANDS.md) for counts and limitations, and [PROFILES.md](PROFILES.md) for every model and exclusion reason.

O General is offered separately as **experimental Fujitsu-family candidates**. Those files are not confirmed O General model matches. O General, Super General and General Electric are different names and are never treated as interchangeable. TCL, Bosch and other brands without a convertible matching file are not advertised as working.

This is broad model-file coverage, **not a guarantee for every AC sold in the UAE**. All converted profiles require physical testing on the intended AC. No missing IR code or unsupported brand mapping is invented.

## Direct control

Choose a brand/model, name the AC and save. Controls are available immediately, including after restart or integration reload. There is no status-confirmation form, synchronization step or model-test button. Use **Configure** on the integration page in Devices & services to edit the AC setup.

Commands are optimistic. IR does not report the actual AC power state. The last assumed settings are restored after restart, but never presented as measured feedback. A temperature or fan request sends the selected operating settings immediately, even if the previous assumed state was OFF. Repeating a request resends its settings. Failures are reported without automatic retries; the next manual request is allowed.

For explicit-power profiles, commands contain the source file's ON/settings or OFF instruction. Daikin 1102 uses native power timers for ON and OFF. Other toggle-power profiles use a power toggle for a transition or uncertain first command and a non-toggle frame for repeated settings. A toggle can invert power when the physical AC differs from the assumed state.

Room temperature and humidity come from linked sensors. Missing values display `—`. Each AC has independent state and a command queue. Creating, naming or configuring an AC sends no IR.

### One-minute ON and OFF with Daikin 1102

One-minute ON and OFF apply to every existing and newly added AC using file **1102**. The OFF sequence was verified on a Daikin BRC51D66. ON still needs on-site verification. Check compatibility before using file 1102 with a different thermostat model.

Use **ON** or **OFF** on the remote or the standard Home Assistant climate actions. The thermostat schedules the requested state in about one minute, including when Home Assistant already shows that state. The remote displays the pending request. Home Assistant temporarily changes the thermostat clock to schedule the action, then records the assumed power state and starts restoring the actual local time about 61 seconds after sending the request. If Home Assistant restarts, it resumes pending clock restoration when it can reach the IR hub. Use **Cancel timer** to clear the pending action and restore the clock. Temperature, mode and fan controls pause until this process finishes.

Open **Off timer** to schedule a separate shutdown on the hour or half-hour. On a BRC51D66, the thermostat runs the schedule and Home Assistant records assumed OFF at the scheduled time. Pressing **ON** or **OFF** replaces a scheduled shutdown or a pending opposite power action. Repeating the same pending action keeps its countdown.

IR provides no confirmation that the thermostat received the frames or changed power.

Profiles with a separate OFF command use Home Assistant to send that command at the scheduled time. Their **OFF** button sends it immediately.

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

This community integration is maintained independently by Fuad Badran. [Third-party notices](custom_components/daikin_ir_manager/THIRD_PARTY_NOTICES.txt) cover derived IR profiles and the Tuya Local device mapping.

Original code: MIT, copyright Fuad Badran. SmartIR-derived profile data: MIT, copyright Vassilis Panos; see [LICENSE-SmartIR](LICENSE-SmartIR). Sources: [SmartIR model catalog](https://github.com/smartHomeHub/SmartIR/blob/master/docs/CLIMATE.md), [Home Assistant climate API](https://developers.home-assistant.io/docs/core/entity/climate/), [Tuya Local](https://github.com/make-all/tuya-local).

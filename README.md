# Daikin IR Manager

[![Add to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=daikin_ir_manager)

[**Download install ZIP · v0.1.0**](https://github.com/fuadbadran/daikin-ir-manager/releases/download/v0.1.0/daikin-ir-manager-0.1.0.zip)

**Private repository · personal Home Assistant integration.** The blue button opens the setup wizard **after the component is installed**; it does not download private GitHub code into Home Assistant.

**Start here:** [Quick setup guide](SETUP.md) · [Daikin model profiles](PROFILES.md)

The [step-by-step setup guide](SETUP.md) covers downloading the private install ZIP, copying files, linking Tuya Local devices, every setup option, batch configuration, dashboard cards, resync and troubleshooting.

**Quick setup:** Install the files once, then click the blue button. Choose the Tuya Local device by name, select a Daikin model profile, set the remote name and temperature limits, and save. Select several devices together; each AC gets an independent climate entity and state, with temperature and humidity from its own device.

Create real Home Assistant climate entities from existing **Tuya Local IR remotes**, with room temperature, humidity, and a compact English remote card. Set up one AC or a batch of 14, 15, or more without writing a YAML script per AC.

**Version 0.1.0 is a preview.** The 17 offline tests and an actual isolated Home Assistant 2026.11.0 smoke test pass: guided setup, climate creation, resync, no-send OFF setpoint changes, native Tuya send routing and dashboard generation. [Verified CI run](https://github.com/fuadbadran/daikin-ir-manager/actions/runs/42338367696). Physical compatibility of converted profiles remains to be tested on each AC. This component has not been installed over the original working remotes.

## Install once

1. Add your IR devices to [Tuya Local](https://github.com/make-all/tuya-local). Verify that each has an available `remote` entity. Assign rooms there if you want room-based default names.
2. While signed into this GitHub account, download the repository using **Code → Download ZIP**, or download an install ZIP from Releases when available. [Private repositories are not supported by HACS](https://www.hacs.xyz/docs/faq/private_repositories/); no HACS download button is advertised here.
3. Extract the ZIP and copy `custom_components/daikin_ir_manager` into `/config/custom_components/` (beside `configuration.yaml`). Restart Home Assistant once after installing the component.
4. Click the blue **Add to Home Assistant** button above, or Settings → Devices & services → Add integration → **Daikin IR Manager**.

Designed against Home Assistant 2026.11 APIs and Tuya Local's native `b64:` send command. No Tuya Developer subscription, key copying, cloud control, or separate SmartIR installation is needed. Tuya Local handles device authentication and networking.

## Add an AC

1. **Choose the Tuya Local IR device by its friendly name.** You can select several at once when they use the same starting profile and limits.
2. **Choose the Daikin code file by model**, for example `Daikin 1102 — FTV20AXV14`. See [PROFILES.md](PROFILES.md). File numbers are identifiers, not a ranking.
3. **Set the name and minimum/maximum target temperature.** A single device also offers optional room-temperature and humidity selectors. Sensors are detected from the same physical IR device, never by a guessed similar name. A batch uses room/device names and auto-detected sensors.
4. Save. Each AC gets its own `climate` entity, lock, settings and power belief. Setup sends **zero IR commands**.
5. Open its remote and choose **Resync observed AC state**. Enter actual power, last operating mode, target temperature and fan. This also sends no IR.

No fixed project-size limit is imposed. One IR device is bound to one AC; overlapping bindings are rejected inside this integration. Ensure physical IR placement avoids signals reaching a different AC.

## Get the same remote UI

The component loads its own card automatically. Add a **Manual card** to any dashboard:

```yaml
type: custom:daikin-ir-remote
entity: climate.your_ac
```

The card retains the 380 px responsive white remote layout: large target temperature, actual room temperature and humidity, Cooler/Warmer, ON/OFF, mode and fan buttons. Missing sensor readings display `—`.

For all ACs at once, Tools → Actions → `daikin_ir_manager.dashboard` → run the action with a response. Copy the returned `dashboard` object into a **new** dashboard's raw editor. This action returns configuration; it never overwrites an existing dashboard. After installation, refresh the browser if the custom card is not yet registered.

The generated `climate` entities also work with standard Home Assistant thermostat/tile cards, automations, and the usual climate services. Alexa can use supported capabilities after you expose the entities through your chosen Home Assistant/Alexa connection; this component does not create or authorize that connection.

![Remote card preview with demo room data](docs/remote-preview.png)

## Try another Daikin profile

Devices & services → Daikin IR Manager → **Configure** → select the AC(s) → choose another model profile → save name/limits. Existing climate unique IDs stay stable. A changed profile requires resync; it does not automatically send or cycle codes.

**Test selected profile** sends exactly one deliberately confirmed settings signal. Turn the AC on using its original remote first. A DAIKIN64 test uses a non-toggle command; other experimental profiles can change mode/setpoint. Observe the result and resync afterward. If it does not respond, change profile and test again. There is no reliable IR acknowledgement, so the software cannot automatically decide which file worked.

## Limits and state

- Room temperature/humidity are telemetry; IR operating state is **assumed**. Using the physical remote or another integration can desynchronize it.
- Each AC starts with unknown power. Restart, reload or profile change also requires resync. Settings are retained, but downtime is not proof of the AC's current power.
- For profile 1102, power is a toggle. A transition sends one toggle; an on-state settings change sends no toggle; adjusting settings while off sends nothing. Before dispatch, uncertainty is persisted. An error/cancellation never triggers an automatic retry.
- Configured min/max limits must fit the selected profile's encoded range and step; invalid requests are rejected. No missing codes or checksums are invented.
- Some source files have one fixed dry/fan-only temperature. Those modes reuse the single recorded command and expose `mode_has_fixed_temperature`; the displayed target is a preference, not proof the AC applies it.
- Swing-off variants are selected where the source provides an unambiguous one. This release does not expose swing/sleep/timer controls.
- Renaming a device does not rebind it to another physical unit. Entity registry IDs are stored; entity-ID changes trigger a reload/resync.
- Keep existing remotes during migration, but avoid concurrently controlling the **same physical AC** through independent state machines. No old YAML, helpers, dashboards or integrations are deleted by this component.

## Daikin coverage

The pinned upstream catalog has 29 Daikin entries. Only entries that convert to native Tuya uint16 timing arrays and have complete exposed command combinations are selectable. The catalog documents excluded files and the reason, including long timings, Fahrenheit ambiguity and unsupported source formats. **This is not every Daikin ever made.** Protocol-family support in an ESP library is not a ready-made Tuya code file.

All selectable converted profiles are **experimental**. The 1102 normalized library passed checksum/timing validation, while its original source Cool/24/Auto was the physically confirmed signal in the original setup. That does not certify every normalized mode/temperature/fan for another installation.

## Development

```sh
python -m unittest discover -s tests -v
python -m compileall -q custom_components
node --check custom_components/daikin_ir_manager/frontend/remote-card.js
python tools/package.py
```

`python tools/build_catalog.py` rebuilds against the pinned upstream commit (network required on first run). `--refresh` explicitly chooses a new upstream commit. It does not access Home Assistant. The previous normalized 1102 table is bundled under `tools/normalized-1102.json` as an audited reference; the standard library tests independently decode its checksum and toggle bit.

The repository contains code and public IR payloads only. Never commit Tuya local keys, Home Assistant tokens, `.storage`, `secrets.yaml`, project device IDs, or customer configurations.

## Sources and license

- [SmartIR profile catalog](https://github.com/smartHomeHub/SmartIR/blob/master/docs/CLIMATE.md), snapshots pinned in `profiles/catalog.json` with SHA-256 hashes. SmartIR-derived IR data: MIT, copyright Vassilis Panos, see [LICENSE-SmartIR](LICENSE-SmartIR).
- [IRremoteESP8266 protocol/model reference](https://github.com/crankyoldgit/IRremoteESP8266/blob/master/SupportedProtocols.md), consulted for coverage research; no ESP code copied.
- [Home Assistant climate API](https://developers.home-assistant.io/docs/core/entity/climate/) and [config flows](https://developers.home-assistant.io/docs/config_entries_config_flow_handler/).
- [Tuya Local remote implementation](https://github.com/make-all/tuya-local/blob/main/custom_components/tuya_local/remote.py).

Original integration/card code: MIT, see [LICENSE](LICENSE).

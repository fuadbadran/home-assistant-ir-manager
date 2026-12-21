# Home Assistant IR Manager setup

[![Open IR Manager in Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=fuadbadran&repository=home-assistant-ir-manager&category=integration) &nbsp; [![Add to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=daikin_ir_manager)

Requires Home Assistant 2026.11.0 or newer and [Tuya Local](https://github.com/make-all/tuya-local).

## 1. Prepare your IR devices

1. Add each hub to **Tuya Local** in Home Assistant. Adding it only to Smart Life or the cloud Tuya integration is not enough.
2. Open **Settings → Devices & services → Tuya Local**. Confirm its `remote` entity is available.
3. Give the hub a clear name such as Living Room IR. This identifies the transmitter; you will choose a separate AC name later.
4. Check its temperature/humidity sensors if present. Values visible only in Smart Life cannot automatically be used here.

## 2. Download and install

### Marketplace

1. Select **Open in Marketplace** above and confirm your Home Assistant instance.
2. If prompted, add the custom repository as an **Integration**. You can also add `https://github.com/fuadbadran/home-assistant-ir-manager` under **Settings → Marketplace → ⋮ → Custom repositories**.
3. Download **Home Assistant IR Manager by Fuad Badran** and restart Home Assistant.

### Manual installation

1. Download the [current code ZIP](https://github.com/fuadbadran/home-assistant-ir-manager/archive/refs/heads/main.zip) and extract it.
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

1. Select file **1102** when adding or configuring a compatible AC. Existing and new entries using this file get one-minute ON and OFF automatically. The OFF sequence was verified on the Daikin BRC51D66. ON still needs on-site verification.
2. Use **ON** or **OFF** on the remote or Home Assistant's standard climate actions. The power timer appears on the remote when the request is pending. Home Assistant records the assumed power state and starts restoring the thermostat clock about 61 seconds after sending the request. It resumes pending restoration after a restart.
3. Check the thermostat's power and clock on the first test. Select **Cancel timer** in the power timer panel to cancel the countdown and restore the clock. If the timer has already run, cancellation restores the clock. IR provides no physical confirmation of the power state or clock.

### Schedule a later shutdown

1. Open **Off timer**, then choose **Next half-hour mark**, or select a time and press **Set timer**. Times use the Home Assistant time zone and end in `:00` or `:30`.
2. For a BRC51D66, the thermostat runs the schedule locally. Check its timer indicator. For a profile with a separate OFF command, Home Assistant sends that command at the scheduled time.
3. Use **Cancel timer** to clear the schedule. On a BRC51D66, pressing **ON** or **OFF** replaces the schedule with the one-minute power action.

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

Available controls depend on the profile. A BRC51D66 configured with file 1102 can use the native timer. Profiles with a separate OFF command can schedule it through Home Assistant. Alexa is a separate Home Assistant connection you can configure later. See [BRANDS.md](BRANDS.md), [PROFILES.md](PROFILES.md) and [README.md](README.md) for coverage and test limits.

If you manage dashboard resources in YAML instead of standard storage mode, register `/local/home-assistant-ir-manager/remote-card.js` as a `module` resource once. Standard storage-mode installations register it automatically.

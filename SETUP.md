# Setup: Home Assistant IR Manager by Fuad Badran

[![Add to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=daikin_ir_manager)

## 1. Prepare your IR devices

1. Add each hub to **Tuya Local** in Home Assistant. Adding it only to Smart Life or the cloud Tuya integration is not enough.
2. Open **Settings → Devices & services → Tuya Local**. Confirm its `remote` entity is available.
3. Give the hub a clear name such as Living Room IR. This identifies the transmitter; you will choose a separate AC name later.
4. Check its temperature/humidity sensors if present. Values visible only in Smart Life cannot automatically be used here.

## 2. Download and install

1. Sign into the GitHub account that owns this private repository.
2. Open [Releases](https://github.com/fuadbadran/home-assistant-ir-manager/releases/tag/v0.2.5), expand **Assets**, and download **home-assistant-ir-manager-0.2.5.zip**. Choose the install ZIP rather than an automatic Source code archive.
3. Extract it on your computer. Using your normal Home Assistant file-access method, copy `custom_components/daikin_ir_manager` into `/config/custom_components/`.
4. Confirm this exact file exists: `/config/custom_components/daikin_ir_manager/manifest.json`. Avoid an extra nested ZIP folder.
5. Restart Home Assistant once and refresh the browser.
6. Click **Add to Home Assistant** above, or use **Settings → Devices & services → Add integration → Home Assistant IR Manager by Fuad Badran**.

The button opens the wizard after installation; it does not download private GitHub files. Standard HACS cannot install private repositories.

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

## 6. Change an AC's settings

The remote has one **Settings** link. It opens **Settings → Devices & services → Home Assistant IR Manager by Fuad Badran**. Choose the entry's **Configure** button to change AC name, brand/model, target limits or sensors. There are no status, synchronization or test controls on the remote or in the required setup flow.

Changing the display name keeps the existing entity ID stable. Adding a new AC creates its entity and automatically adds it to the manager dashboard. Configuration changes do not send IR commands; use the normal remote controls to check the selected model on the physical AC.

## Troubleshooting

| Problem | Check |
|---|---|
| GitHub shows 404 | Sign into the repository owner's account. The repository is Private. |
| Integration is missing | Check the folder and manifest path, restart HA and inspect its logs. |
| No IR device is listed | It must have an enabled Tuya Local remote entity and not already be bound here. |
| A new AC does not appear | Use the automatic manager card above; a single-AC card shows only its specified entity. |
| Temperature/humidity is missing | Check the linked sensor exists and has a numeric reading. Configure one AC to select sensors manually. Missing/ambiguous readings are not guessed. |
| Limits are rejected | Use the profile's offered range and step, with minimum at or below maximum. |
| Controls are disabled | Check hub power/Wi-Fi and local connectivity. No manual status setup is required. |
| Card is missing | Refresh the browser after installation and confirm the card type. |
| AC does not respond | Check transmitter placement and exact model compatibility. IR reception cannot be confirmed by software alone. |

Only controls present in a profile are offered. Swing, sleep and timer are not supported in this preview. Alexa is a separate Home Assistant connection you can configure later. See [BRANDS.md](BRANDS.md), [PROFILES.md](PROFILES.md) and [README.md](README.md) for coverage and test limits.

If you manage dashboard resources in YAML instead of standard storage mode, register `/local/home-assistant-ir-manager/remote-card.js` as a `module` resource once. Standard storage-mode installations register it automatically.

# Setup: Home Assistant IR Manager by Fuad Badran

[![Add to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=daikin_ir_manager)

## 1. Prepare your IR devices

1. Add each hub to **Tuya Local** in Home Assistant. Adding it only to Smart Life or the cloud Tuya integration is not enough.
2. Open **Settings → Devices & services → Tuya Local**. Confirm its `remote` entity is available.
3. Give the hub a clear name such as Living Room IR. This identifies the transmitter; you will choose a separate AC name later.
4. Check its temperature/humidity sensors if present. Values visible only in Smart Life cannot automatically be used here.

## 2. Download and install

1. Sign into the GitHub account that owns this private repository.
2. Open [Releases](https://github.com/fuadbadran/home-assistant-ir-manager/releases/tag/v0.2.0), expand **Assets**, and download **home-assistant-ir-manager-0.2.0.zip**. Choose the install ZIP rather than an automatic Source code archive.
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

## 5. Start using the remote

The main remote contains ON/OFF, target temperature, operating modes and fan speed, plus actual room temperature/humidity when available. Modes and fan speeds depend on the selected model.

If it says **Open Settings once**, open **Settings → Match the AC's current status**:

1. Look at the actual AC or use its original remote to establish a known state.
2. Choose **AC is ON** or **AC is OFF**.
3. Enter operating mode, set temperature and fan speed. If OFF, use the last-used settings.
4. Press **Save current AC status**. This updates the app without sending a command.
5. Close Settings and use the normal remote controls.

Why this is needed: IR commands travel from the hub to the AC, but the AC does not send its power status back. A temperature sensor reports room conditions, not whether the AC is on. Repeat this step after a restart, model change or use of another remote if state no longer matches.

## 6. Change a name, brand, model or sensors

Open the remote's **Settings → Edit AC name, model or sensors**, or **Settings → Devices & services → Home Assistant IR Manager by Fuad Badran → Configure**. Select the AC, choose brand/model, then edit **AC name**, limits and sensors. Save. Its entry and remote use the new name; existing entity IDs remain stable.

## 7. Test an unfamiliar model

1. Choose the candidate brand/model through **Configure**.
2. Turn the AC on with its original remote.
3. Open the card's **Settings → Test this AC model** and read the explanation.
4. Choose **Send test command** and confirm the AC is already on. This sends one command and may change settings.
5. Observe whether the AC responds, then use **Match the AC's current status** above.

If it does not respond, choose another appropriate model and test deliberately. The app cannot automatically confirm which IR code worked. It does not cycle through models or invent missing codes.

## Troubleshooting

| Problem | Check |
|---|---|
| GitHub shows 404 | Sign into the repository owner's account. The repository is Private. |
| Integration is missing | Check the folder and manifest path, restart HA and inspect its logs. |
| No IR device is listed | It must have an enabled Tuya Local remote entity and not already be bound here. |
| A new AC does not appear | Use the automatic manager card above; a single-AC card shows only its specified entity. |
| Temperature/humidity is missing | Check the linked sensor exists and has a numeric reading. Configure one AC to select sensors manually. Missing/ambiguous readings are not guessed. |
| Limits are rejected | Use the profile's offered range and step, with minimum at or below maximum. |
| Controls are disabled | If offline, check hub power/Wi-Fi and local connectivity. If status is unknown, open Settings and save the actual AC status. |
| Card is missing | Refresh the browser after installation and confirm the card type. |
| AC does not respond | Check transmitter placement and exact model compatibility. IR reception cannot be confirmed by software alone. |

Only controls present in a profile are offered. Swing, sleep and timer are not supported in this preview. Alexa is a separate Home Assistant connection you can configure later. See [BRANDS.md](BRANDS.md), [PROFILES.md](PROFILES.md) and [README.md](README.md) for coverage and test limits.

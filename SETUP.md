# Daikin IR Manager setup

This is a preview release. Existing remotes remain unchanged.

[![Add to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=daikin_ir_manager)

## 1. Prepare your Tuya Local devices

This integration uses devices already added to **Tuya Local** in Home Assistant. Adding a device only to Smart Life or the cloud Tuya integration is not enough.

1. Open **Settings → Devices & services → Tuya Local**.
2. Open each IR device and confirm its `remote` entity is available. If needed, finish adding the device through Tuya Local first.
3. Use clear names such as **Living Room IR** and **Bedroom IR**. Assign a Home Assistant area to each physical device for room-based default names.
4. Check its temperature and humidity sensor entities. Only sensors exposed to Home Assistant can be linked; a value shown only in Smart Life is not automatically available here.

Use one physical IR hub for each AC you want to control independently.

## 2. Download and install once

1. Sign into the GitHub account that owns this private repository.
2. Open [the release page](https://github.com/fuadbadran/daikin-ir-manager/releases/tag/v0.1.0), expand **Assets**, and download **daikin-ir-manager-0.1.0.zip**. Choose the install ZIP, rather than the automatically generated Source code archives.
3. Extract the ZIP on your computer.
4. Using your existing Home Assistant file access method, copy the extracted `custom_components/daikin_ir_manager` folder into `/config/custom_components/`. Create `custom_components` if it does not exist. The final file must be `/config/custom_components/daikin_ir_manager/manifest.json`; do not add an extra nested ZIP folder.
5. Restart Home Assistant once. Refresh your browser afterward.
6. Click **Add to Home Assistant** above and select your Home Assistant server if prompted. Alternatively, open **Settings → Devices & services → Add integration → Daikin IR Manager**.

This repository is **Private**. The button opens setup after installation; it does not download private code. Standard HACS does not support private repositories.

## 3. Link devices and choose setup options

The wizard has three screens:

| Screen / option | What to choose | What it does |
|---|---|---|
| Tuya Local IR remotes | One available IR remote, or several for a batch | Binds each selected physical hub to its own AC. Already configured hubs are excluded. |
| Daikin profile / supported models | Match the AC or original remote model to the profile label; see [PROFILES.md](PROFILES.md) | Chooses the IR command library. Profile numbers identify files; they do not rank quality. |
| Remote name | A clear name such as Living Room AC | Sets the name shown in Home Assistant. Available during single-device setup. |
| Minimum target temperature | Your lowest allowed setpoint in Celsius | Limits target selection. Must fit the selected profile's range and temperature step. |
| Maximum target temperature | Your highest allowed setpoint in Celsius | Limits target selection. Must be at least the minimum and fit the selected profile. |
| Room temperature sensor (optional) | Keep the detected sensor or choose a temperature sensor | Supplies actual room temperature. Available during single-device setup. |
| Room humidity sensor (optional) | Keep the detected sensor or choose a humidity sensor | Supplies actual room humidity. Available during single-device setup. |

For example, use **Living Room IR → Daikin 1102 — FTV20AXV14 → Living Room AC**, then choose your limits within the range offered by the form. Use profile 1102 only if it matches your equipment or an on-site test confirms compatibility.

For 14 or 15 ACs with the same starting profile and limits, select all their IR hubs on the first screen. Batch setup uses room/device names and automatically detected sensors. To customize one AC afterward, open **Configure** and select only that AC; its name and sensor fields will then be available. Devices using different profiles can be added in separate batches.

Sensors are detected only from the same physical IR device. Missing or ambiguous sensors are not guessed. Missing readings display `—`; the target setpoint is never used as room temperature. A sensor selector left empty does not remove an already detected binding in this preview.

Save to create the entities. Setup itself sends no IR commands.

## 4. Add the remote to your dashboard

1. Find the newly created `climate` entity in **Settings → Devices & services → Entities**. Open it and copy its entity ID, for example `climate.living_room_ac`. Use the actual generated ID.
2. Open your dashboard and choose **Edit dashboard → Add card → Manual**.
3. Paste the following YAML and replace `climate.your_ac` with your entity ID:

```yaml
type: custom:daikin-ir-remote
entity: climate.your_ac
```

4. Save the card. The integration loads the custom card automatically; refresh the browser if needed.

For all ACs together, open **Developer tools → Actions**, run `daikin_ir_manager.dashboard`, and copy the returned `dashboard` object into a **new** dashboard's raw configuration editor. This action generates configuration; it does not create or overwrite a dashboard automatically.

## 5. Synchronize once, then use the remote

1. Observe the actual AC or set it to a known state with its original remote.
2. In the new card, open **Resync observed AC state**.
3. Enter observed power, the last operating mode, target temperature and fan speed. Choose values supported by the selected profile.
4. Save the observed state. Resync records your observation without sending IR.
5. Use **ON/OFF**, **Cooler/Warmer**, mode and fan controls. Available modes and fan speeds depend on the profile. Target limits come from your configuration.

Resync is required again after a Home Assistant restart, integration reload or profile change. Also resync after using another remote if the physical AC state no longer matches. IR is one-way: temperature/humidity sensors report room conditions, not confirmation that an AC command worked.

## 6. Change options or try another model

Open **Settings → Devices & services → Daikin IR Manager → Configure**. Select the AC(s), choose the profile, then save limits and any single-device name/sensor changes. Existing climate unique IDs remain stable. Configuration changes do not automatically send IR.

If a profile does not work, open **Configure** and select another profile for the same device. **Test selected profile** sends one command after you confirm the AC is already on. Observe the result and resync afterward. IR provides no response from the AC, so automatic profile detection is not guaranteed.

| Additional action | When to use it |
|---|---|
| Resync observed AC state | Record actual state without sending IR. |
| Forget assumed AC state | Mark state unknown and require resync before further control. Sends no IR. |
| Test selected profile | Deliberately send one test command after confirming the AC is already on. Observe the result, then resync. |
| Generate remotes dashboard | Return dashboard configuration for all managed ACs. Existing dashboards remain unchanged. |

This preview does not expose swing, sleep or timer controls. Alexa is a separate connection: expose the generated climate entities through your chosen Home Assistant/Alexa setup later.

## Troubleshooting

| What you see | What to check |
|---|---|
| GitHub shows 404 | Sign into the owning account; the repository is private. |
| Integration is missing | Verify the exact folder path and `manifest.json`, restart Home Assistant, and inspect its logs if it still does not appear. |
| No IR remotes available | Confirm an enabled, available Tuya Local `remote` entity exists and is not already bound in this integration. Cloud-only Tuya devices are excluded. |
| Temperature or humidity is missing | Check that the sensor entity exists and has a numeric reading. Configure one AC at a time to choose a sensor manually. |
| Temperature limits are rejected | Keep minimum at or below maximum and use the selected profile's offered range and step. |
| Unknown state or disabled controls | Use Resync observed AC state. Do not guess power for a toggle-based profile. |
| Custom card is missing | Refresh the browser after installation; check the card type and actual climate entity ID. |
| AC does not respond | Check hub power, local connectivity and IR placement. Confirm model compatibility, test deliberately, observe the AC and resync. The software cannot confirm reception. |

The remote includes a large target temperature, room temperature and humidity, ON/OFF, mode and fan controls. You can also use the climate entity in a standard Home Assistant card or expose it to Alexa later through your chosen connection.

All 17 offline tests and an isolated Home Assistant 2026.11.0 smoke test passed. Physical AC compatibility still needs testing for each selected profile. See [PROFILES.md](PROFILES.md) and [README.md](README.md) for supported models and validation limits.

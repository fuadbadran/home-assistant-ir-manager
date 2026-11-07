# Daikin IR Manager setup

This is a preview release. Existing remotes remain unchanged.

[![Add to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=daikin_ir_manager)

## Install once

1. Add your IR devices to Tuya Local. Give each device a name and assign its room.
2. While signed into GitHub, download the install ZIP from [Releases](https://github.com/fuadbadran/daikin-ir-manager/releases/tag/v0.1.0) and extract it.
3. Copy `custom_components/daikin_ir_manager` into `/config/custom_components/` and restart Home Assistant once.
4. Click **Add to Home Assistant** above, or go to **Settings → Devices & services → Add integration → Daikin IR Manager**.

This repository is **Private**. The button opens setup after installation; it does not download private code. Standard HACS does not support private repositories.

## Add your ACs

1. Select a Tuya Local IR device by name. Select several devices together if they will start with the same profile and limits.
2. Choose the Daikin profile/model, remote name and minimum/maximum target temperature.
3. Temperature and humidity are detected from the same physical IR device. Single-device setup also allows manual sensor selection.
4. Save. Each AC gets an independent `climate` entity and state. Setup sends no IR commands.
5. Add a Manual dashboard card:

```yaml
type: custom:daikin-ir-remote
entity: climate.your_ac
```

6. Choose **Resync observed AC state** and enter the state you can physically observe. Resync records the state without sending IR.

If a profile does not work, open **Configure** and select another profile for the same device. **Test selected profile** sends one command after you confirm the AC is already on. Observe the result and resync afterward. IR provides no response from the AC, so automatic profile detection is not guaranteed.

To create a dashboard for all ACs, run `daikin_ir_manager.dashboard` from **Developer tools → Actions** and copy the returned dashboard object into a new dashboard. Existing dashboards remain unchanged.

The remote includes a large target temperature, room temperature and humidity, ON/OFF, mode and fan controls. You can also use the climate entity in a standard Home Assistant card or expose it to Alexa later through your chosen connection.

All 17 offline tests and an isolated Home Assistant 2026.11.0 smoke test passed. Physical AC compatibility still needs testing for each selected profile. See [PROFILES.md](PROFILES.md) and [README.md](README.md) for supported models and validation limits.

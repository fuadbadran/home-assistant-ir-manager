"""Build a clean install ZIP and generated service/form descriptions."""
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[1]
COMPONENT=ROOT/'custom_components/daikin_ir_manager'
step={
 'user':{'title':'Choose Tuya Local IR devices','description':'Select one remote, or several to set up a whole project. Add the devices to Tuya Local first. Each selected remote must control a different AC. Sensors are matched only from that physical device.','data':{'remotes':'Tuya Local IR remotes'}},
 'model':{'title':'Choose a Daikin code profile','description':'Choose by the AC or remote model number. Experimental profiles need physical testing. No signal is sent during setup. You can change this later.','data':{'profile':'Daikin profile / supported models'}},
 'settings':{'title':'Name and temperature limits','description':'Setting up {count} AC(s). Profile models: {models}. Limits are in Celsius. Multiple devices use their room/device names automatically; choose one device later in Configure to customize its name or sensors.','data':{'name':'Remote name','minimum':'Minimum target temperature (°C)','maximum':'Maximum target temperature (°C)','temperature':'Room temperature sensor (optional)','humidity':'Room humidity sensor (optional)'}},
 'init':{'title':'Which ACs would you like to change?','data':{'devices':'ACs'}}}
strings={'title':'Daikin IR Manager','config':{'step':{k:v for k,v in step.items() if k!='init'},'error':{'invalid_limits':'Use limits and steps supported by the selected profile.','invalid_name':'Enter a remote name.','invalid_remote':'Select an available Tuya Local remote with unambiguous sensors.'},'abort':{'no_remotes':'No unused Tuya Local remotes found. Add and enable a device in Tuya Local first.','already_configured':'This remote already has a Daikin IR Manager climate.'}},'options':{'step':{k:v for k,v in step.items() if k!='user'},'error':{'invalid_limits':'Use limits and steps supported by the selected profile.','invalid_name':'Enter a remote name.'},'abort':{'no_remotes':'Select at least one AC.'}}}
(COMPONENT/'strings.json').write_text(json.dumps(strings,indent=2)+'\n')
(COMPONENT/'translations').mkdir(exist_ok=True)
(COMPONENT/'translations/en.json').write_text(json.dumps(strings,indent=2)+'\n')
services='''resync:
  name: Resync observed AC state
  description: Record actual observed power, last mode, target temperature in Celsius and fan. Sends no IR.
  target:
    entity:
      integration: daikin_ir_manager
      domain: climate
  fields:
    power:
      required: true
      selector:
        boolean:
    mode:
      required: true
      selector:
        text:
    temperature:
      required: true
      selector:
        number:
          min: 10
          max: 40
          step: 0.5
          mode: box
    fan:
      required: true
      selector:
        text:
forget:
  name: Forget assumed AC state
  description: Require observation and resync before further control. Sends no IR.
  target:
    entity:
      integration: daikin_ir_manager
      domain: climate
test_profile:
  name: Test selected Daikin profile
  description: Sends one settings signal. AC must already be on. Observe the result and resync afterwards.
  target:
    entity:
      integration: daikin_ir_manager
      domain: climate
  fields:
    confirm_ac_already_on:
      required: true
      selector:
        boolean:
dashboard:
  name: Generate remotes dashboard
  description: Return a dashboard configuration containing every Daikin IR Manager climate. Does not modify existing dashboards.
'''
(COMPONENT/'services.yaml').write_text(services)
catalog=json.loads((COMPONENT/'profiles/catalog.json').read_text())
lines=['# Daikin profile catalog','',f"Pinned SmartIR commit: `{catalog['upstream_commit']}`",'', 'A profile lists candidate models, not a guarantee for every firmware or indoor unit. Only source-original 1102 Cool/24/Auto was physically confirmed in the original setup. Converted/normalized profiles require on-site tests.','', '| Profile | Models | Availability |','|---|---|---|']
for row in catalog['profiles']:
    status=row['status'] if row['enabled'] else 'Not offered: '+row['reason']
    lines.append(f"| {row['id']} | {', '.join(row['models'])} | {status} |")
lines+=['','Other known Daikin protocol families include DAIKIN, DAIKIN2, DAIKIN64, DAIKIN128, DAIKIN152, DAIKIN160, DAIKIN176, DAIKIN200, DAIKIN216 and DAIKIN312. These are protocol families, not interchangeable Tuya code files. This release does not claim to generate all of them.','', 'Sources: [SmartIR catalog](https://github.com/smartHomeHub/SmartIR/blob/master/docs/CLIMATE.md), [IRremoteESP8266 supported protocols](https://github.com/crankyoldgit/IRremoteESP8266/blob/master/SupportedProtocols.md).','']
(ROOT/'PROFILES.md').write_text('\n'.join(lines))
dist=ROOT/'dist';dist.mkdir(exist_ok=True)
with zipfile.ZipFile(dist/'daikin-ir-manager-0.1.0.zip','w',zipfile.ZIP_DEFLATED) as archive:
    for p in COMPONENT.rglob('*'):
        if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc':archive.write(p,p.relative_to(ROOT))
    for name in ['README.md','SETUP.md','SETUP-AR.md','LICENSE','LICENSE-SmartIR','PROFILES.md']:
        if (ROOT/name).exists():archive.write(ROOT/name,name)
print('Generated forms, services, profile catalog, and install ZIP')

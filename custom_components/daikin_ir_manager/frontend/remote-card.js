/* Daikin IR Manager: dependency-free, English-only remote card. */
class DaikinIRRemote extends HTMLElement {
  setConfig(config) {
    if (!config.entity) throw new Error('Choose a climate entity');
    this.config = config;
    if (!this.shadowRoot) this.attachShadow({mode:'open'});
    this.shadowRoot.innerHTML = `<style>
      :host{display:block;width:min(380px,calc(100vw - 32px));max-width:100%;margin:auto;font-family:var(--paper-font-body1_-_font-family,Arial,sans-serif)}
      .remote{background:#fff;border:1px solid #dbe5ed;border-radius:28px;padding:24px;color:#183b54;box-sizing:border-box;box-shadow:0 8px 24px #0002}
      header{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:16px}h3{font-size:15px;letter-spacing:2px;margin:0;overflow-wrap:anywhere}#status{font-size:12px}
      .display{text-align:center;border-radius:22px;background:#f0f4f8;padding:19px 4px;margin-bottom:14px}#target{font-size:64px;font-weight:700;line-height:1.2}.caption{font-size:11px;color:#60768a}
      .row{display:flex;gap:10px;margin-top:12px}.row>*{flex:1;min-width:0}button{cursor:pointer;border:2px solid transparent;border-radius:18px;min-height:66px;background:#f0f4f8;color:#183b54;font-weight:600;font-size:14px}button.active{border-color:#2085b5;background:#e4f4fd}button:disabled{opacity:.45;cursor:default}button:hover:enabled{filter:brightness(.96)}
      #modes{flex-wrap:wrap}#modes button{flex:1 0 25%;font-size:12px}.room{display:flex;justify-content:space-between;gap:8px;font-size:12px;margin:14px 0}.note{text-align:center;font-size:11px;color:#74879a;margin:15px 0 0}#error{font-size:12px;color:#b42318;white-space:pre-wrap}#fan{width:100%;margin-top:12px;min-height:78px}.small{min-height:34px;font-size:11px}
      form{border-top:1px solid #dbe5ed;margin-top:16px;padding-top:12px}label{display:block;font-size:12px;margin:10px 0}select,input{box-sizing:border-box;width:100%;padding:8px;border:1px solid #c7d5e1;border-radius:8px;background:white;color:#183b54}.hidden{display:none}
      details{margin-top:18px;border-top:1px solid #dbe5ed;padding-top:12px}summary{cursor:pointer;font-size:13px;font-weight:600;padding:8px}details p{font-size:12px;line-height:1.5}#settingsInfo{overflow-wrap:anywhere;color:#60768a}a{color:#176c96}form button,#test{width:100%;min-height:42px;font-size:12px}
    </style><div class="remote"><header><h3 id="name"></h3><span id="status"></span></header>
      <div class="display"><div id="target"></div><span class="caption" id="unit"></span></div>
      <div class="room"><span id="temperature"></span><span id="humidity"></span></div>
      <div class="row"><button id="cooler">Cooler −</button><button id="warmer">Warmer +</button></div>
      <div class="row"><button id="on">ON</button><button id="off">OFF</button></div>
      <div class="row" id="modes"></div><button id="fan"></button>
      <p class="note" id="note"></p><div id="error" role="alert"></div>
      <details id="settings"><summary>Settings</summary>
        <p id="settingsInfo"></p><a href="/config/integrations/integration/daikin_ir_manager">Edit AC name, model or sensors</a>
        <form id="syncform"><strong>Match the AC's current status</strong><p>The remote cannot read the AC's power status. Check the AC and enter its current settings below. This only updates the app; it does not send a command.</p>
        <label>Is the AC on or off?<select id="observedPower"><option value="off">AC is OFF</option><option value="on">AC is ON</option></select></label>
        <label>Operating mode (last used if OFF)<select id="observedMode"></select></label><label>Set temperature (last used if OFF)<input id="observedTemp" type="number" required></label>
        <label>Fan speed (last used if OFF)<select id="observedFan"></select></label><button id="sync" type="submit">Save current AC status</button><p id="savedStatus" role="status"></p></form>
        <details><summary>Test this AC model</summary><p>Use this only to check whether the selected model works. Turn the AC on with its original remote first. This sends one command and may change its settings. Check the result, then update the current AC status above.</p><button id="test">Send test command</button></details>
      </details></div>`;
    const el=id=>this.shadowRoot.getElementById(id);
    el('cooler').onclick=()=>this.adjust(-1);el('warmer').onclick=()=>this.adjust(1);
    el('on').onclick=()=>this.call('climate','turn_on');el('off').onclick=()=>this.call('climate','turn_off');
    el('fan').onclick=()=>{const f=this.state.attributes.fan_modes||[];return this.call('climate','set_fan_mode',{fan_mode:f[(f.indexOf(this.state.attributes.fan_mode)+1)%f.length]});};
    el('observedMode').onchange=()=>this.fillFans();
    el('syncform').onsubmit=async event=>{event.preventDefault();const value=Number(el('observedTemp').value);const unit=this.state.attributes.temperature_unit||'°C';el('savedStatus').textContent='';const saved=await this.call('daikin_ir_manager','resync',{power:el('observedPower').value==='on',mode:el('observedMode').value,temperature:unit==='°F'?(value-32)*5/9:value,fan:el('observedFan').value});if(saved)el('savedStatus').textContent='Status saved. You can use the remote now.';};
    el('test').onclick=()=>{if(window.confirm('Is this AC already ON? Send one test command? This may change its settings. Check the result, then save the current AC status in Settings.'))this.call('daikin_ir_manager','test_profile',{confirm_ac_already_on:true});};
    if(this._hass)this.update();
  }
  set hass(hass){this._hass=hass;if(this.config)this.update();}
  getCardSize(){return 7;}
  static getStubConfig(hass){const entity=Object.keys(hass.states).find(e=>e.startsWith('climate.')&&hass.states[e].attributes.remote_entity);return {entity:entity||'climate.choose_your_daikin'};}
  update(){
    const el=id=>this.shadowRoot.getElementById(id);this.state=this._hass.states[this.config.entity];
    if(!this.state){el('name').textContent='Climate entity not found';this.shadowRoot.querySelectorAll('button').forEach(b=>b.disabled=true);return;}
    const s=this.state,a=s.attributes,unit=a.temperature_unit||'°C';
    const ready=a.power_state_known===true&&!['unknown','unavailable'].includes(s.state);
    el('name').textContent=this.config.name||a.friendly_name||'DAIKIN';el('status').textContent=s.state.toUpperCase();
    el('target').textContent=Number.isFinite(a.temperature)?`${a.temperature}°`:'—';el('unit').textContent=`Target temperature · ${unit}`;
    el('temperature').textContent=`Room temperature  ${Number.isFinite(a.current_temperature)?a.current_temperature+' '+unit:'—'}`;
    el('humidity').textContent=`Humidity  ${Number.isFinite(a.current_humidity)?a.current_humidity+'%':'—'}`;
    const offline=s.state==='unavailable';
    el('note').textContent=offline?'IR device offline. Check its power and Wi-Fi.':ready?'IR control · update status in Settings after using another remote':'Open Settings once to confirm whether the AC is on or off.';
    const remote=this._hass.states[a.remote_entity];
    el('settingsInfo').textContent=`IR device: ${remote?.attributes.friendly_name||a.remote_entity||'Not linked'} · Brand: ${a.ac_brand||'Daikin'} · AC model: ${(a.profile_models||[]).join(', ')} · File ${a.profile}`;
    for(const id of ['cooler','warmer','on','off','fan'])el(id).disabled=!ready||this.busy;
    el('test').disabled=offline||this.busy;el('sync').disabled=offline||this.busy;
    el('on').classList.toggle('active',ready&&s.state!=='off');el('off').classList.toggle('active',ready&&s.state==='off');
    el('fan').textContent=`Fan · ${(a.fan_mode||'—').toUpperCase()}  ↻`;
    el('modes').replaceChildren();for(const mode of (a.hvac_modes||[]).filter(m=>m!=='off')){const b=document.createElement('button');b.textContent=mode==='fan_only'?'FAN':mode.replaceAll('_',' ').toUpperCase();b.disabled=!ready||this.busy;b.classList.toggle('active',s.state===mode);b.onclick=()=>this.call('climate','set_hvac_mode',{hvac_mode:mode});el('modes').appendChild(b);}
    const observedSignature=JSON.stringify([a.profile,a.hvac_modes,a.profile_fans_by_mode]);
    if(this.observedSignature!==observedSignature){this.observedSignature=observedSignature;el('observedMode').replaceChildren();for(const mode of (a.hvac_modes||[]).filter(m=>m!=='off')){const option=document.createElement('option');option.value=mode;option.textContent=mode==='fan_only'?'Fan only':mode.replaceAll('_',' ');el('observedMode').appendChild(option);}el('observedMode').value=a.last_operating_mode;this.fillFans();}
    if(!el('settings').open){el('observedTemp').value=a.temperature;if(ready)el('observedPower').value=s.state==='off'?'off':'on';}
    el('observedTemp').min=a.min_temp;el('observedTemp').max=a.max_temp;el('observedTemp').step=a.target_temp_step||1;
  }
  fillFans(){const el=id=>this.shadowRoot.getElementById(id);const mode=el('observedMode').value;const fans=this.state.attributes.profile_fans_by_mode?.[mode]||this.state.attributes.fan_modes||[];el('observedFan').replaceChildren();for(const fan of fans){const o=document.createElement('option');o.value=fan;o.textContent=fan;el('observedFan').appendChild(o);}const current=this.state.attributes.fan_mode;if(fans.includes(current))el('observedFan').value=current;}
  adjust(direction){const a=this.state.attributes;const target=Math.max(a.min_temp,Math.min(a.max_temp,a.temperature+direction*(a.target_temp_step||1)));return this.call('climate','set_temperature',{temperature:target});}
  async call(domain,service,data={}){if(this.busy)return false;this.busy=true;this.update();const err=this.shadowRoot.getElementById('error');err.textContent='';try{await this._hass.callService(domain,service,{entity_id:this.config.entity,...data});return true;}catch(error){err.textContent=error.message||String(error);return false;}finally{this.busy=false;this.update();}}
}
if(!customElements.get('daikin-ir-remote'))customElements.define('daikin-ir-remote',DaikinIRRemote);
window.customCards=window.customCards||[];
if(!window.customCards.some(c=>c.type==='daikin-ir-remote'))window.customCards.push({type:'daikin-ir-remote',name:'AC IR Remote',description:'Named AC remote with room temperature, humidity, modes, fan and simple Settings.'});

/* One dashboard card discovers only this integration's climate entities.
   Existing child cards are retained so incoming sensor readings do not reset
   an open Settings form. Registry refreshes never send device commands. */
class DaikinIRManager extends HTMLElement {
  setConfig(config){
    this.config=config;
    if(!this.shadowRoot){
      this.attachShadow({mode:'open'});
      this.shadowRoot.innerHTML=`<style>
        :host{display:block;padding:16px;box-sizing:border-box;font-family:var(--paper-font-body1_-_font-family,Arial,sans-serif)}
        header{position:relative;overflow:hidden;max-width:1240px;margin:0 auto 26px;border-radius:24px;background:linear-gradient(120deg,#0a2540,#106b87);color:white;padding:30px;box-sizing:border-box}
        .brands{position:absolute;inset:0;display:grid;grid-template-columns:repeat(4,1fr);align-items:center;gap:18px;transform:rotate(-7deg) scale(1.1);opacity:.12;pointer-events:none;font-weight:800;font-size:22px}
        .hero{position:relative;z-index:1;padding:8px;background:#0a2940c9;border-radius:14px;display:inline-block}h2{margin:0;font-size:clamp(23px,4vw,32px);line-height:1.25}.by{margin:8px 0 0;color:#9ee8ef;font-size:15px}.intro{margin:10px 0 0;font-size:12px;color:#d3e9f2}
        nav{max-width:1240px;margin:0 auto 20px;display:flex;justify-content:space-between;align-items:center;gap:14px}h3{font-size:18px;margin:0}a{font-size:13px;color:var(--primary-color,#2085b5)}
        #grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:24px;align-items:start;max-width:1240px;margin:auto}#message{text-align:center;font-size:14px;padding:20px}#grid>daikin-ir-remote{width:100%;max-width:380px}
        @media(max-width:500px){:host{padding:8px}header{padding:20px}.brands{font-size:14px;gap:12px}.intro{max-width:240px}}
      </style><header><div class="brands" aria-hidden="true"><span>DAIKIN</span><span>SAMSUNG</span><span>LG</span><span>MITSUBISHI</span><span>GREE</span><span>MIDEA</span><span>CARRIER</span><span>HISENSE</span><span>PANASONIC</span><span>FUJITSU</span><span>O GENERAL</span><span>HAIER</span></div><div class="hero"><h2>Home Assistant IR Manager</h2><p class="by">by Fuad Badran</p><p class="intro">Local IR control for every room</p></div></header><nav><h3>Your ACs</h3><a href="/config/integrations/integration/daikin_ir_manager">Add or edit ACs</a></nav><div id="message" role="status">Loading your ACs…</div><div id="grid"></div>`;
      this.cards=new Map();
    }
    if(this._hass)this.refresh();
  }
  set hass(hass){this._hass=hass;if(this.config)this.refresh();}
  getCardSize(){return Math.max(7,(this.cards?.size||1)*7);}
  connectedCallback(){if(this._hass&&this.config)this.refresh();}
  refresh(){
    const keys=Object.keys(this._hass.states).filter(id=>id.startsWith('climate.')).sort().join('|');
    if(keys!==this.signature&&!this.loading){this.loading=true;this.loadRegistry(keys);}
    if(this.registry)this.render();
  }
  async loadRegistry(signature){
    try{this.registry=await this._hass.callWS({type:'config/entity_registry/list'});this.signature=signature;this.render();}
    catch(error){this.shadowRoot.getElementById('message').textContent='Could not load ACs. Refresh the page to try again.';}
    finally{this.loading=false;const current=Object.keys(this._hass.states).filter(id=>id.startsWith('climate.')).sort().join('|');if(this.registry&&current!==this.signature)this.refresh();}
  }
  render(){
    const ids=this.registry.filter(e=>e.platform==='daikin_ir_manager'&&!e.disabled_by&&e.entity_id.startsWith('climate.')&&this._hass.states[e.entity_id]).map(e=>e.entity_id).sort((a,b)=>(this._hass.states[a].attributes.friendly_name||a).localeCompare(this._hass.states[b].attributes.friendly_name||b));
    const message=this.shadowRoot.getElementById('message');message.textContent=ids.length?'':'No ACs yet. Choose Add or edit ACs, then Add entry.';message.hidden=ids.length>0;
    const grid=this.shadowRoot.getElementById('grid');
    for(const [id,card] of this.cards){if(!ids.includes(id)){card.remove();this.cards.delete(id);}}
    for(const [index,id] of ids.entries()){let card=this.cards.get(id);if(!card){card=document.createElement('daikin-ir-remote');card.setConfig({entity:id});this.cards.set(id,card);}card.hass=this._hass;if(grid.children[index]!==card)grid.insertBefore(card,grid.children[index]||null);}
  }
}
if(!customElements.get('daikin-ir-manager'))customElements.define('daikin-ir-manager',DaikinIRManager);
if(!window.customCards.some(c=>c.type==='daikin-ir-manager'))window.customCards.push({type:'daikin-ir-manager',name:'Home Assistant IR Manager — All ACs',description:'Automatically show all ACs added to Home Assistant IR Manager by Fuad Badran.'});

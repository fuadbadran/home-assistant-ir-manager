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
    </style><div class="remote"><header><h3 id="name"></h3><span id="status"></span></header>
      <div class="display"><div id="target"></div><span class="caption" id="unit"></span></div>
      <div class="room"><span id="temperature"></span><span id="humidity"></span></div>
      <div class="row"><button id="cooler">Cooler −</button><button id="warmer">Warmer +</button></div>
      <div class="row"><button id="on">ON</button><button id="off">OFF</button></div>
      <div class="row" id="modes"></div><button id="fan"></button>
      <p class="note" id="note"></p><div id="error" role="alert"></div>
      <div class="row"><button class="small" id="sync">Resync observed AC state</button><button class="small" id="test">Test selected profile</button></div>
      <form class="hidden" id="syncform"><p class="caption">Enter the actual AC state. This saves the state without sending IR.</p>
        <label>Observed power<select id="observedPower"><option value="off">OFF</option><option value="on">ON</option></select></label>
        <label>Last operating mode<select id="observedMode"></select></label><label>Target temperature<input id="observedTemp" type="number" required></label>
        <label>Fan<select id="observedFan"></select></label><button type="submit">Save observed state</button></form></div>`;
    const el=id=>this.shadowRoot.getElementById(id);
    el('cooler').onclick=()=>this.adjust(-1);el('warmer').onclick=()=>this.adjust(1);
    el('on').onclick=()=>this.call('climate','turn_on');el('off').onclick=()=>this.call('climate','turn_off');
    el('fan').onclick=()=>{const f=this.state.attributes.fan_modes||[];return this.call('climate','set_fan_mode',{fan_mode:f[(f.indexOf(this.state.attributes.fan_mode)+1)%f.length]});};
    el('sync').onclick=()=>el('syncform').classList.toggle('hidden');
    el('observedMode').onchange=()=>this.fillFans();
    el('syncform').onsubmit=async event=>{event.preventDefault();const value=Number(el('observedTemp').value);const unit=this.state.attributes.temperature_unit||'°C';await this.call('daikin_ir_manager','resync',{power:el('observedPower').value==='on',mode:el('observedMode').value,temperature:unit==='°F'?(value-32)*5/9:value,fan:el('observedFan').value});};
    el('test').onclick=()=>{if(window.confirm('Confirm this AC is already ON. Send one test using the selected profile? This can change its settings. Observe the result, then resync.'))this.call('daikin_ir_manager','test_profile',{confirm_ac_already_on:true});};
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
    el('note').textContent=ready?`Assumed IR state · Daikin ${a.profile}`:'Check AC, then resync';
    for(const id of ['cooler','warmer','on','off','fan'])el(id).disabled=!ready||this.busy;
    el('test').disabled=s.state==='unavailable'||this.busy;el('sync').disabled=this.busy;
    el('on').classList.toggle('active',ready&&s.state!=='off');el('off').classList.toggle('active',ready&&s.state==='off');
    el('fan').textContent=`Fan · ${(a.fan_mode||'—').toUpperCase()}  ↻`;
    el('modes').replaceChildren();for(const mode of (a.hvac_modes||[]).filter(m=>m!=='off')){const b=document.createElement('button');b.textContent=mode==='fan_only'?'FAN':mode.replaceAll('_',' ').toUpperCase();b.disabled=!ready||this.busy;b.classList.toggle('active',s.state===mode);b.onclick=()=>this.call('climate','set_hvac_mode',{hvac_mode:mode});el('modes').appendChild(b);}
    if(el('observedMode').options.length===0){for(const mode of (a.hvac_modes||[]).filter(m=>m!=='off')){const option=document.createElement('option');option.value=mode;option.textContent=mode;el('observedMode').appendChild(option);}el('observedMode').value=a.last_operating_mode;this.fillFans();}
    if(document.activeElement!==el('observedTemp')&&el('syncform').classList.contains('hidden'))el('observedTemp').value=a.temperature;
    el('observedTemp').min=a.min_temp;el('observedTemp').max=a.max_temp;el('observedTemp').step=a.target_temp_step||1;
  }
  fillFans(){const el=id=>this.shadowRoot.getElementById(id);const mode=el('observedMode').value;const fans=this.state.attributes.profile_fans_by_mode?.[mode]||this.state.attributes.fan_modes||[];el('observedFan').replaceChildren();for(const fan of fans){const o=document.createElement('option');o.value=fan;o.textContent=fan;el('observedFan').appendChild(o);}const current=this.state.attributes.fan_mode;if(fans.includes(current))el('observedFan').value=current;}
  adjust(direction){const a=this.state.attributes;const target=Math.max(a.min_temp,Math.min(a.max_temp,a.temperature+direction*(a.target_temp_step||1)));return this.call('climate','set_temperature',{temperature:target});}
  async call(domain,service,data={}){if(this.busy)return;this.busy=true;this.update();const err=this.shadowRoot.getElementById('error');err.textContent='';try{await this._hass.callService(domain,service,{entity_id:this.config.entity,...data});}catch(error){err.textContent=error.message||String(error);}finally{this.busy=false;this.update();}}
}
if(!customElements.get('daikin-ir-remote'))customElements.define('daikin-ir-remote',DaikinIRRemote);
window.customCards=window.customCards||[];
if(!window.customCards.some(c=>c.type==='daikin-ir-remote'))window.customCards.push({type:'daikin-ir-remote',name:'Daikin IR Remote',description:'Daikin remote with room temperature, humidity, modes and fan.'});

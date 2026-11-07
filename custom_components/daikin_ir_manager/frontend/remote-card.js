/* Daikin IR Manager: dependency-free, English-only remote card. */
function fanLabel(value,available=[]){
  const raw=String(value||''),key=raw.toLowerCase();
  const aliases={auto:'Auto',quiet:'Quiet',silent:'Silent',low:'Low',mid:'Medium',med:'Medium',middle:'Medium',medium:'Medium',high:'High',lowmedium:'Medium-low',mediumlow:'Medium-low',mediumhigh:'Medium-high',highest:'Max',top:'Max',max:'Max',lowest:'Very low',ultralow:'Very low',min:'Min',turbo:'Turbo',powerful:'Powerful',nature:'Natural',breeze:'Breeze',night:'Night',sleep:'Sleep',econo:'Eco',eco:'Eco',normal:'Normal',soft:'Soft'};
  if(aliases[key])return aliases[key];
  const match=key.match(/^(?:level)?(\d+)$/);
  if(match){
    const speeds=available.map(String).filter(v=>/^(?:level)?\d+$/i.test(v)).sort((a,b)=>Number(a.replace(/level/i,''))-Number(b.replace(/level/i,'')));
    const labels={2:['Low','High'],3:['Low','Medium','High'],4:['Low','Medium-low','Medium-high','High'],5:['Low','Medium-low','Medium','Medium-high','High']};
    const index=speeds.indexOf(raw);
    if(!speeds.some(v=>Number(v.replace(/level/i,''))===0)&&labels[speeds.length]&&index>=0)return labels[speeds.length][index];
    return `Speed ${match[1]}`;
  }
  return raw?raw.charAt(0).toUpperCase()+raw.slice(1):'—';
}
function fanOptions(available=[]){
  const rank={Auto:0,Quiet:10,Silent:11,Night:12,Sleep:13,'Very low':20,Min:21,Low:30,'Medium-low':40,Medium:50,'Medium-high':60,High:70,Max:80,Turbo:90,Powerful:91};
  return available.map(value=>({value,label:fanLabel(value,available)})).sort((a,b)=>(rank[a.label]??95)-(rank[b.label]??95)||a.label.localeCompare(b.label));
}
function fanSymbol(label){
  const counts={Low:1,'Medium-low':2,Medium:2,'Medium-high':3,High:3,Max:3,Turbo:3,Powerful:3};
  const count=counts[label]||1;
  const group=document.createElement('span');group.className='fanGlyphs';
  for(let i=0;i<count;i++){
    const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');
    const partial=(label==='Medium-low'&&i===1)||(label==='Medium-high'&&i===2);
    if(partial)svg.classList.add('partial');
    for(const angle of [0,120,240]){const blade=document.createElementNS(svg.namespaceURI,'path');blade.setAttribute('d','M12 10 C8 10 6 7 8 4 C10 1 15 2 15 5 C15 7 13 9 12 10 Z');blade.setAttribute('transform',`rotate(${angle} 12 12)`);svg.appendChild(blade);}
    const hub=document.createElementNS(svg.namespaceURI,'circle');hub.setAttribute('cx','12');hub.setAttribute('cy','12');hub.setAttribute('r',label==='Auto'?'5':'2.2');hub.setAttribute('class','fanHub');svg.appendChild(hub);
    if(label==='Auto'){const text=document.createElementNS(svg.namespaceURI,'text');text.setAttribute('x','12');text.setAttribute('y','14.6');text.setAttribute('text-anchor','middle');text.setAttribute('class','fanAuto');text.textContent='A';svg.appendChild(text);}
    group.appendChild(svg);
  }
  return group;
}
class DaikinIRRemote extends HTMLElement {
  setConfig(config) {
    if (!config.entity) throw new Error('Choose a climate entity');
    this.config = config;
    this.speedSignature=undefined;
    if (!this.shadowRoot) this.attachShadow({mode:'open'});
    this.shadowRoot.innerHTML = `<style>
      :host{display:block;width:min(380px,calc(100vw - 32px));max-width:100%;margin:auto;font-family:var(--paper-font-body1_-_font-family,Arial,sans-serif)}
      .remote{background:#fff;border:1px solid #dbe5ed;border-radius:28px;padding:24px;color:#183b54;box-sizing:border-box;box-shadow:0 8px 24px #0002}
      header{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:16px}h3{font-size:15px;letter-spacing:2px;margin:0;overflow-wrap:anywhere}#status{font-size:12px}
      .display{text-align:center;border-radius:22px;background:#f0f4f8;padding:19px 4px;margin-bottom:14px}#target{font-size:64px;font-weight:700;line-height:1.2}.caption{font-size:11px;color:#60768a}
      .row{display:flex;gap:10px;margin-top:12px}.row>*{flex:1;min-width:0}button{cursor:pointer;border:2px solid transparent;border-radius:18px;min-height:66px;background:#f0f4f8;color:#183b54;font-weight:600;font-size:14px}button.active{border-color:#2085b5;background:#e4f4fd}button:disabled{opacity:.45;cursor:default}button:hover:enabled{filter:brightness(.96)}
      #modes{flex-wrap:wrap}#modes button{flex:1 0 25%;font-size:12px}.room{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:14px 0}.room>div{background:#f6f9fb;border-radius:14px;padding:12px 5px;text-align:center}.sensorLabel{display:block;font-size:12px;color:#60768a;margin-bottom:6px}.room strong{display:block;font-size:24px;line-height:1.2;font-weight:700;white-space:nowrap}.note{text-align:center;font-size:11px;color:#74879a;margin:15px 0 0}#error{font-size:12px;color:#b42318;white-space:pre-wrap}.tempButton{font-size:42px;font-weight:500;line-height:1;min-height:72px}.fanControl{margin-top:12px;background:#f0f4f8;border-radius:18px;padding:10px;text-align:center}.fanLabel{display:block;font-size:11px;color:#60768a;letter-spacing:1px}#fan{width:100%;min-height:42px;background:transparent;color:#183b54;border:0;font-size:22px;font-weight:700;text-align:center;cursor:pointer}#fan:disabled{opacity:.45;cursor:default}
      form{border-top:1px solid #dbe5ed;margin-top:16px;padding-top:12px}label{display:block;font-size:12px;margin:10px 0}select,input{box-sizing:border-box;width:100%;padding:8px;border:1px solid #c7d5e1;border-radius:8px;background:white;color:#183b54}.hidden{display:none}
      .fanPicker summary{list-style:none;cursor:pointer;display:flex;align-items:center;justify-content:center;gap:12px;min-height:52px;font-size:22px;font-weight:700;border-radius:12px}.fanPicker summary::-webkit-details-marker{display:none}.fanPicker summary:after{content:'⌄';font-size:18px;color:#60768a}.fanPicker[open] summary{background:#e4f4fd}.fanMenu{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding-top:10px}.fanMenu button{display:flex;align-items:center;gap:10px;min-height:52px;border-radius:12px;padding:8px 12px;text-align:left;background:#fff;font-size:13px}.fanMenu .fanIcon{flex:0 0 46px;width:46px}.fanGlyphs{display:flex;align-items:center;justify-content:center;gap:1px;width:100%}.fanGlyphs svg{width:22px;height:22px;fill:currentColor;flex-shrink:0}.fanMenu .fanGlyphs svg{width:14px;height:18px}.fanGlyphs .partial{opacity:.35}.fanHub{fill:#f0f4f8;stroke:currentColor;stroke-width:1.5}.fanAuto{fill:currentColor;font:bold 8px Arial}.fanMenu button>span:last-child{min-width:0;overflow-wrap:anywhere}.fanMenu button{gap:5px;padding:8px}.fanIcon{font-size:26px;color:#1683b1;width:28px;text-align:center}.fanMenu button.active:after{content:'✓';margin-left:auto;color:#1683b1}.fanPicker summary:focus-visible,.fanMenu button:focus-visible{outline:3px solid #1683b1;outline-offset:2px}

    </style><div class="remote"><header><h3 id="name"></h3><span id="status"></span></header>
      <div class="display"><div id="target"></div><span class="caption" id="unit"></span></div>
      <div class="room"><div><span class="sensorLabel">Room temperature</span><strong id="temperature"></strong></div><div><span class="sensorLabel">Humidity</span><strong id="humidity"></strong></div></div>
      <div class="row"><button class="tempButton" id="cooler" aria-label="Decrease temperature">−</button><button class="tempButton" id="warmer" aria-label="Increase temperature">+</button></div>
      <div class="row"><button id="on">ON</button><button id="off">OFF</button></div>
      <div class="row" id="modes"></div><div class="fanControl"><span class="fanLabel">FAN SPEED</span><details class="fanPicker" id="fanPicker"><summary id="fan" aria-label="Fan speed"><span class="fanIcon" id="fanIcon"></span><span id="fanValue"></span></summary><div class="fanMenu" id="fanMenu" role="group" aria-label="Choose fan speed"></div></details></div>
      <p class="note" id="note"></p><div id="error" role="alert"></div>
      </div>`;
    const el=id=>this.shadowRoot.getElementById(id);
    el('cooler').onclick=()=>this.adjust(-1);el('warmer').onclick=()=>this.adjust(1);
    el('on').onclick=()=>this.call('climate','turn_on');el('off').onclick=()=>this.call('climate','turn_off');
    el('fanPicker').addEventListener('keydown',event=>{if(event.key==='Escape'){el('fanPicker').open=false;el('fan').focus();}});
    if(this._hass)this.update();
  }
  set hass(hass){this._hass=hass;if(this.config)this.update();}
  getCardSize(){return 7;}
  static getStubConfig(hass){const entity=Object.keys(hass.states).find(e=>e.startsWith('climate.')&&hass.states[e].attributes.remote_entity);return {entity:entity||'climate.choose_your_daikin'};}
  update(){
    const el=id=>this.shadowRoot.getElementById(id);this.state=this._hass.states[this.config.entity];
    if(!this.state){el('name').textContent='Climate entity not found';this.shadowRoot.querySelectorAll('button').forEach(b=>b.disabled=true);return;}
    const s=this.state,a=s.attributes,unit=a.temperature_unit||'°C';
    const ready=s.state!=='unavailable';
    el('name').textContent=this.config.name||a.friendly_name||'AC';el('status').textContent=s.state==='unknown'?'READY':s.state.toUpperCase();
    el('target').textContent=Number.isFinite(a.temperature)?`${a.temperature}°`:'—';el('unit').textContent=`Target temperature · ${unit}`;
    el('temperature').textContent=Number.isFinite(a.current_temperature)?a.current_temperature+' '+unit:'—';
    el('humidity').textContent=Number.isFinite(a.current_humidity)?a.current_humidity+'%':'—';
    const offline=s.state==='unavailable';
    el('note').textContent=offline?'IR device offline. Check its power and Wi-Fi.':a.power_command_type==='toggle'?'Assumed state · Toggle-power model':'Assumed IR state · Direct control';
    for(const id of ['cooler','warmer','on','off','fan'])el(id).disabled=!ready||this.busy;
    el('on').classList.toggle('active',ready&&!['off','unknown'].includes(s.state));el('off').classList.toggle('active',ready&&s.state==='off');
    const speeds=fanOptions(a.fan_modes||[]),speedSignature=JSON.stringify(speeds);
    if(this.speedSignature!==speedSignature){this.speedSignature=speedSignature;el('fanMenu').replaceChildren();for(const speed of speeds){const option=document.createElement('button');option.type='button';option.dataset.value=speed.value;const icon=document.createElement('span');icon.className='fanIcon';icon.setAttribute('aria-hidden','true');icon.appendChild(fanSymbol(speed.label));const name=document.createElement('span');name.textContent=speed.label;option.append(icon,name);option.onclick=()=>{el('fanPicker').open=false;el('fan').focus();this.call('climate','set_fan_mode',{fan_mode:speed.value});};el('fanMenu').appendChild(option);}}
    const selected=fanLabel(a.fan_mode,a.fan_modes||[]);el('fanValue').textContent=selected;el('fanIcon').replaceChildren(fanSymbol(selected));el('fanIcon').setAttribute('aria-hidden','true');
    for(const option of el('fanMenu').children){const active=option.dataset.value===a.fan_mode;option.classList.toggle('active',active);option.setAttribute('aria-pressed',String(active));option.disabled=!ready||this.busy;}
    el('fan').setAttribute('aria-disabled',String(!ready||!!this.busy));
    const modeOrder=['cool','dry','fan_only','heat','heat_cool','auto'];
    el('modes').replaceChildren();for(const mode of (a.hvac_modes||[]).filter(m=>m!=='off').sort((a,b)=>modeOrder.indexOf(a)-modeOrder.indexOf(b))){const b=document.createElement('button');b.textContent=mode==='fan_only'?'FAN':mode.replaceAll('_',' ').toUpperCase();b.disabled=!ready||this.busy;b.classList.toggle('active',s.state===mode);b.onclick=()=>this.call('climate','set_hvac_mode',{hvac_mode:mode});el('modes').appendChild(b);}
  }
  adjust(direction){const a=this.state.attributes;const target=Math.max(a.min_temp,Math.min(a.max_temp,a.temperature+direction*(a.target_temp_step||1)));return this.call('climate','set_temperature',{temperature:target});}
  async call(domain,service,data={}){if(this.busy)return false;this.busy=true;this.update();const err=this.shadowRoot.getElementById('error');err.textContent='';try{await this._hass.callService(domain,service,{entity_id:this.config.entity,...data});return true;}catch(error){err.textContent=error.message||String(error);return false;}finally{this.busy=false;this.update();}}
}
if(!customElements.get('daikin-ir-remote'))customElements.define('daikin-ir-remote',DaikinIRRemote);
window.customCards=window.customCards||[];
if(!window.customCards.some(c=>c.type==='daikin-ir-remote'))window.customCards.push({type:'daikin-ir-remote',name:'AC IR Remote',description:'Named AC remote with room temperature, humidity, modes and visual fan speed controls.'});

/* One dashboard card discovers only this integration's climate entities.
   Existing child cards are retained so incoming sensor readings do not reset
   an open fan speed picker. Registry refreshes never send device commands. */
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

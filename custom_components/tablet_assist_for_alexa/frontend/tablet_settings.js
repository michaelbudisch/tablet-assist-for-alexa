/* TAFA per-tablet settings — authenticated HA API, owner-scoped, no Supervisor credentials.
 * Frontend only: backend checks that each tablet belongs to the current HA user.
 * Embedded in TAFA: no duplicate sidebar, no Supervisor credentials.
 */
const API="tablet_assist_for_alexa/wake_devices";
const ACCESS="tablet_assist_for_alexa/tablet_settings_access";
const AMBIENT="/tablet_assist_for_alexa/ambient_profiles_client.js?v=0.5.24";
const FIELDS=[
 ["room","Tabletname","text",1,48],
 ["word","Rufwort","select",[["Jarvis","Jarvis"],["Hey Jarvis","Hey Jarvis"],["Alexa","Alexa"],["Alle drei","Alle drei"]]],
 ["voice_mode","Mikrofonmodus","select",[["mute","Aus"],["wake","Rufwort"],["continuous","Dauerbetrieb"]]],
 ["followup_limit","Anschlussantworten ohne Rufwort","number",-1,100,1],
 ["followup_wait_ms","Wartezeit auf Anschlussantwort (ms)","number",2000,6000,1000],
 ["mic_gain","Mikrofonverstärkung (%)","number",50,200,5],
 ["strict","Rufwort-Erkennung (1–3)","number",1,3,1],
 ["cooldown","Sperrzeit nach Aktivierung (s)","number",3,30,1],
 ["hold","Rufwort-Empfindlichkeit (%)","number",10,90,1],
 ["pause_ms","Ende der Sprechpause (ms)","number",900,3200,100],
 ["audio_output_mode","Audioausgabe","select",[["auto","Automatisch"],["bluetooth","Bluetooth"],["tablet","Tablet"]]],
 ["keepalive_enabled","Bluetooth Keep-Alive","check"],
 ["camera_refresh_seconds","Kameraintervall","select",[[1,"1 Sekunde"],[2,"2 Sekunden"],[3,"3 Sekunden"],[5,"5 Sekunden"],[10,"10 Sekunden"]]],
 ["camera_motion","Bewegungserkennung","check"],
 ["camera_approach","Annäherungserkennung","check"],
 ["approach_threshold","Annäherung Schwelle (%)","number",15,60,5],
 ["approach_hold","Annäherung Nachlauf (s)","number",2,10,1],
 ["camera_lens","Kameraseite","select",[["auto","Automatisch"],["front","Vorne"],["back","Hinten"]]],
 ["brightness","Helligkeit (%)","number",1,100,1],
 ["screen_awake","Bildschirm eingeschaltet halten","check"],
 ["display_control_enabled","Display-Steuerung durch TAFA","check"],
 ["ui_language","Sprache der App","select",[["system","System"],["de","Deutsch"],["en","Englisch"]]],
 ["voice_diagnostics_enabled","Lokale Sprachdiagnose","check"]
];
const GROUPS=[
 ["Gerät (Administrator)",["room"]],
 ["Sprache & Anschlussfragen",["word","voice_mode","followup_limit","followup_wait_ms","mic_gain","strict","cooldown","hold","pause_ms"]],
 ["Audio",["audio_output_mode","keepalive_enabled"]],
 ["Kamera & Annäherung",["camera_lens","camera_refresh_seconds","camera_motion","camera_approach","approach_threshold","approach_hold"]],
 ["Anzeige & App",["brightness","screen_awake","display_control_enabled","ui_language","voice_diagnostics_enabled"]]
];
const TEXT={de:{
 title:"TAFA · Tablet-Einstellungen",intro:"Einstellungen gelten nur für dein zugeordnetes Tablet. Andere Geräte, die Serverkonfiguration und Benutzerverwaltung bleiben geschützt.",
 none:"Diesem Home-Assistant-Benutzer ist noch kein TAFA-Tablet zugeordnet. Die erstmalige Kopplung erfolgt durch einen Administrator.",
 device:"Tablet auswählen",reload:"Aktualisieren",save:"Änderungen speichern",saved:"Einstellungen in Home Assistant gespeichert.",unchanged:"Keine Änderungen.",loading:"TAFA-Geräte werden geladen …",error:"TAFA-Geräte nicht erreichbar",ambient:"Ambient · Kalender und Annäherung",ambientIntro:"Kalender, Annäherungssensor, Anzeigezeit und Sensorknoten für dein Tablet verwalten.",
 admin:"Server-Einstellungen wie GPU, Integrationen und Raumzuordnung bleiben im Administrator-Control-Center.",
 mode:"-1 = bisherige App-Einstellung, 0 = keine Anschlussfragen. Die KI entscheidet über continue_conversation; dieser Wert ist nur die Obergrenze.",pending:"Einstellungen werden gespeichert …",offline:"Gerät offline · Einstellungen werden bei der nächsten Verbindung übernommen."},
 en:{
 title:"TAFA · Tablet settings",intro:"Settings apply only to your paired tablet. Other devices, server configuration and users remain protected.",
 none:"No TAFA tablet is assigned to this Home Assistant user. An administrator must first pair it.",
 device:"Select tablet",reload:"Refresh",save:"Save changes",saved:"Settings saved in Home Assistant.",unchanged:"No changes.",loading:"Loading TAFA devices …",error:"Cannot reach TAFA devices",ambient:"Ambient · Calendar and presence",ambientIntro:"Configure calendar, proximity sensor, display duration and sensor nodes for your tablet.",
 admin:"Server settings such as GPU, integrations and room assignments remain administrator-only.",
 mode:"-1 = legacy app fallback; 0 = disabled. HA decides when to listen; this is only the ceiling.",pending:"Saving settings …",offline:"Device offline · Settings apply on reconnect."}
};
const STYLE=[
 ":host{display:block;color:var(--primary-text-color,#e8f4fa);font:14px Roboto,Arial,sans-serif;--tafa-edge:var(--divider-color,#34465b);--tafa-card:var(--card-background-color,#1a2533)}",
 "*{box-sizing:border-box}.frame{max-width:1000px;margin:0 auto;padding:18px 14px 40px}.header{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;flex-wrap:wrap}",
 "h2{font-size:23px;margin:0 0 7px}h3{font-size:16px;margin:0 0 12px}.muted{color:var(--secondary-text-color,#9baeba);line-height:1.55}.section{border:1px solid var(--tafa-edge);background:var(--tafa-card);border-radius:14px;padding:17px;margin-top:16px}",
 ".fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:13px;margin:14px 0}.field{display:flex;flex-direction:column;gap:7px;min-width:0;font-size:13px}.field.check{flex-direction:row;align-items:center;margin-top:22px}",
 "select,input:not([type=checkbox]){background:var(--secondary-background-color,#16202d);color:inherit;border:1px solid var(--tafa-edge);border-radius:8px;min-width:0;width:100%;padding:11px;font:inherit;min-height:42px}",
 "input[type=checkbox]{width:19px;height:19px;accent-color:var(--primary-color,#38bfa8)}button{background:var(--secondary-background-color,#233447);color:inherit;border:1px solid var(--tafa-edge);border-radius:8px;padding:10px 15px;cursor:pointer;min-height:42px;font:inherit}button.primary{background:var(--primary-color,#137b6f);color:#fff}",
 "button:disabled{opacity:.5;cursor:default}.actions{display:flex;gap:10px;flex-wrap:wrap;align-items:center}.status{margin-top:13px;min-height:20px}.small{font-size:12px}.detail{margin-top:12px}summary{cursor:pointer;font-weight:600}summary:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid var(--primary-color,#38bfa8);outline-offset:3px}",
 "@media(max-width:600px){.frame{padding:10px 9px 26px}.section{padding:13px}.fields{grid-template-columns:1fr}}"
].join("");
function tag(name,classes,text){
 const element=document.createElement(name);
 if(classes)element.className=classes;
 if(text!==undefined)element.textContent=String(text);
 return element;
}
function bounded(key,value){
 const schema=FIELDS.find(f=>f[0]===key);
 if(!schema)throw Error("Unsupported field");
 if(schema[2]==="check")return Boolean(value);
 if(schema[2]==="text"){
  const trimmed=String(value).trim();
  if(trimmed.length<schema[3]||trimmed.length>schema[4])throw Error("Invalid "+key);
  return trimmed;
 }
 if(schema[2]==="select"){
  if(!schema[3].some(option=>String(option[0])===String(value)))throw Error("Invalid "+key);
  return key==="camera_refresh_seconds"?Number(value):value;
 }
 const n=Number(value);
 if(!Number.isInteger(n)||n<schema[3]||n>schema[4])throw Error("Invalid "+key);
 return n;
}
class TafaTabletSettingsCard extends HTMLElement {
 constructor(){
  super();this.attachShadow({mode:"open"});this._hass=null;this._devices=[];
  this._selected="";this._loading=false;this._saving=false;this._message="";
  this._loaded=false;this._connection=null;this._ambientEditor=null;this._allowed=null;
  this._onChange=this._onChange.bind(this);this._onClick=this._onClick.bind(this);
 }
 set hass(hass){
  const changed=this._connection!==hass?.connection;
  this._hass=hass;
  if(this._ambientEditor)this._ambientEditor.hass=hass;
  if(this.isConnected&&changed&&!this._loading){this._loaded=false;this._allowed=null;this._connection=hass?.connection;void this.load();}
 }
 get hass(){return this._hass;}
 setConfig(_config){}
 getCardSize(){return 9;}
 connectedCallback(){
  this.shadowRoot.addEventListener("change",this._onChange);
  this.shadowRoot.addEventListener("click",this._onClick);
  this.render();
  if(this._hass&&!this._loaded)void this.load();
 }
 disconnectedCallback(){
  this.shadowRoot.removeEventListener("change",this._onChange);
  this.shadowRoot.removeEventListener("click",this._onClick);
  this._ambientEditor=null;
 }
 async request(action,payload={}){
  if(!this._hass?.callApi)throw Error("Home Assistant API not ready");
  if(action==="configure"){
   if(!this._allowed)throw Error("Tablet settings not enabled");
   try{
    return await this._hass.callWS({type:ACCESS,action:"configure",...payload});
   }catch(error){
    // Compatibility only for administrators whose installed integration
    // predates the new dashboard-scoped WebSocket command.
    if(!this._hass.user?.is_admin)throw error;
    return this._hass.callApi("POST",API,{action,...payload});
   }
  }
  return this._hass.callApi("POST",API,{action,...payload});
 }
 async load(){
  if(this._loading||!this.isConnected)return;
  this._loading=true;this._message="";this.render();
  try{
   if(this._hass?.user?.is_admin){
    this._allowed=true;
   }else{
    const access=await this._hass.callWS({type:ACCESS,action:"get"});
    this._allowed=access?.allowed===true;
   }
   if(!this._allowed){
    this._devices=[];this._loaded=true;this._message="";
    return;
   }
   const result=await this.request("list");
   if(!Array.isArray(result?.devices))throw Error("Invalid TAFA response");
   this._devices=result.devices.filter(device=>/^[a-f0-9]{32}$/.test(device.device_id||""));
   if(!this._devices.some(device=>device.device_id===this._selected)){
    this._selected=this._devices[0]?.device_id||"";
   }
   this._loaded=true;this._message="";
  }catch(e){this._loaded=false;if(this._hass?.user?.is_admin!==true)this._allowed=false;this._message=String(e?.message||e).slice(0,200);}
  finally{this._loading=false;this.render();}
 }
 _lang(){return String(this._hass?.locale?.language||this._hass?.language||"de").startsWith("de")?"de":"en";}
 selected(){return this._devices.find(device=>device.device_id===this._selected)||null;}
 _onChange(event){
  const target=event.target;
  if(target?.dataset?.tafaDevice==="1"){this._selected=target.value;this.render();}
 }
 _onClick(event){
  const button=event.target.closest("button[data-tafa-action]");
  if(!button)return;
  if(button.dataset.tafaAction==="reload"){void this.load();return;}
  if(button.dataset.tafaAction==="save"){void this.save();}
 }
 collect(){
  const device=this.selected();
  if(!device)throw Error("No registered tablet");
  const settings={};
  for(const field of FIELDS){
   const key=field[0];
   if(key==="room"&&!this._hass?.user?.is_admin)continue;
   const input=this.shadowRoot.querySelector('[data-setting="'+key+'"]');
   if(!input)continue;
   const val=bounded(key,field[2]==="check"?input.checked:input.value);
   if(key==="voice_mode"){
    const muted=val==="mute";
    if(Boolean(device.muted)!==muted)settings.muted=muted;
    if(!muted&&val!==device.voice_mode)settings.voice_mode=val;
    continue;
   }
   if(val!==device[key])settings[key]=val;
  }
  return settings;
 }
 async save(){
  if(this._saving||!this.selected())return;
  let changes;
  try{changes=this.collect();}catch(e){this._message=String(e.message||e);this.status();return;}
  const t=TEXT[this._lang()];
  if(!Object.keys(changes).length){this._message=t.unchanged;this.status();return;}
  this._saving=true;this._message=t.pending;this.status();
  try{
   const deviceId=this._selected;
   const keys=Object.keys(changes);
   // Home Assistant bounds each write to 12 validated keys. Most writes are one request.
   for(let i=0;i<keys.length;i+=10){
    const patch=Object.fromEntries(keys.slice(i,i+10).map(k=>[k,changes[k]]));
    await this.request("configure",{device_id:deviceId,settings:patch});
   }
   const result=await this.request("list");
   this._devices=Array.isArray(result.devices)?result.devices:this._devices;
   this._message=t.saved;
  }catch(e){this._message=String(e?.message||e).slice(0,180)+" · "+t.error;}
  finally{this._saving=false;this.render();}
 }
 status(){
  const s=this.shadowRoot.querySelector('[data-tafa-status]');
  if(s)s.textContent=this._message;
 }
 async ambient(target){
  if(!target||!this._hass||!this._selected)return;
  try{
   await import(AMBIENT);
   if(!this.isConnected||!target.isConnected)return;
   const editor=document.createElement("tafa-ambient-profiles-editor");
   editor.hass=this._hass;target.replaceChildren(editor);this._ambientEditor=editor;
  }catch(e){target.textContent="Ambient-Editor nicht verfügbar: "+String(e.message||e).slice(0,130);}
 }
 render(){
  if(!this.isConnected)return;
  this._ambientEditor=null;
  // Do not display a second settings UI when the admin has disabled access.
  // The backend independently enforces the flag on dashboard configuration writes.
  const forbidden=this._allowed===false&&this._hass?.user?.is_admin!==true;
  this.style.display=forbidden?"none":"";
  const wrapper=this.closest("details");
  if(wrapper?.querySelector("tafa-tablet-settings-card")===this)wrapper.hidden=forbidden;
  const t=TEXT[this._lang()],device=this.selected(),root=this.shadowRoot;
  root.replaceChildren();
  const style=tag("style");style.textContent=STYLE;root.append(style);
  const frame=tag("div","frame"),header=tag("header","header");
  const heading=tag("div");heading.append(tag("h2","",t.title),tag("p","muted",t.intro));
  header.append(heading);const refresh=tag("button","",t.reload);
  refresh.type="button";refresh.dataset.tafaAction="reload";refresh.disabled=this._loading||this._saving;
  header.append(refresh);frame.append(header);
  if(this._loading||!this._loaded){
   frame.append(tag("p","muted",this._loading?t.loading:this._message||t.error));
   root.append(frame);return;
  }
  if(!device){frame.append(tag("section","section",t.none));root.append(frame);return;}
  const box=tag("section","section");
  box.append(tag("h3","",t.device));
  const select=tag("select");
  select.dataset.tafaDevice="1";
  for(const item of this._devices){
   const option=tag("option","",(item.room||item.device_name||"Tablet")+(item.online?" · online":" · offline"));
   option.value=item.device_id;option.selected=item.device_id===this._selected;select.append(option);
  }
  box.append(select);
  if(!device.online)box.append(tag("p","muted small",t.offline));
  for(const [sectionTitle,sectionKeys] of GROUPS){
   if(sectionKeys.length===1&&sectionKeys[0]==="room"&&!this._hass?.user?.is_admin)continue;
   const heading=tag("h3","",sectionTitle);heading.style.marginTop="18px";box.append(heading);
   const grid=tag("div","fields");
   for(const keyName of sectionKeys){
    if(keyName==="room"&&!this._hass?.user?.is_admin)continue;
    const f=FIELDS.find(field=>field[0]===keyName);
    if(!f)continue;
   const key=f[0],label=tag("label","field"+(f[2]==="check"?" check":"")),name=tag("span","",f[1]);
   let input;
   if(f[2]==="select"){
    input=tag("select");
    const value=key==="voice_mode"&&device.muted?"mute":device[key];
    for(const [v,title] of f[3]){const opt=tag("option","",title);opt.value=String(v);opt.selected=String(v)===String(value);input.append(opt);}
   }else if(f[2]==="check"){
    input=tag("input");input.type="checkbox";input.checked=Boolean(device[key]);
   }else if(f[2]==="text"){
    input=tag("input");input.type="text";input.maxLength=f[4];input.value=String(device[key]||"");
   }else{
    input=tag("input");input.type="number";input.min=String(f[3]);input.max=String(f[4]);input.step=String(f[5]);
    input.value=String(Number.isFinite(Number(device[key]))?device[key]:f[3]);
   }
   input.dataset.setting=key;
   if(f[2]==="check")label.append(input,name);else label.append(name,input);
   grid.append(label);
   }
   box.append(grid);
  }
  box.append(tag("p","muted small",t.mode));
  box.append(tag("p","muted small","Kamera-Aufnahme und Android-Berechtigungen müssen weiterhin direkt am Tablet aktiviert werden. Diese Einstellungen starten keine Kamera."));
  const actions=tag("div","actions"),save=tag("button","primary",t.save);
  save.type="button";save.dataset.tafaAction="save";save.disabled=this._saving;
  actions.append(save);box.append(actions);
  const status=tag("p","status muted");status.dataset.tafaStatus="1";status.setAttribute("role","status");status.textContent=this._message;box.append(status);
  frame.append(box);
  const ambient=tag("section","section");
  const details=tag("details","detail");
  const summary=tag("summary","",t.ambient);
  details.append(summary,tag("p","muted",t.ambientIntro));
  const ambientHost=tag("div");
  details.append(ambientHost);
  details.addEventListener("toggle",()=>{if(details.open&&!ambientHost.firstChild)void this.ambient(ambientHost);});
  ambient.append(details);frame.append(ambient);
  frame.append(tag("p","muted small",t.admin));
  root.append(frame);
 }
}
if(!customElements.get("tafa-tablet-settings-card"))customElements.define("tafa-tablet-settings-card",TafaTabletSettingsCard);

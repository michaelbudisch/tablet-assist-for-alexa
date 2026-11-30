/* TAFA Ambient standard infobox. Independent from the dashboard renderer.
 * Supplementary sensor values use lightweight, read-only glass tiles.
 */
import {appendCameraPreview} from "./camera.js?v=0.5.22";

const node=(tag,cls,text)=>{
  const el=document.createElement(tag);
  if(cls)el.className=cls;
  if(text!==undefined&&text!==null)el.textContent=String(text);
  return el;
};
const DETAILS={
  vorlauf:["Vorlauf","mdi:thermometer","heat"],
  ruecklauf:["Rücklauf","mdi:thermometer","heat"],
  spreizung:["Spreizung","mdi:thermometer-lines","heat"],
  preis:["Strompreis","mdi:currency-eur","price"],
  guenstig:["Günstigster Preis","mdi:currency-eur","price"],
  netz:["Netzleistung","mdi:transmission-tower","power"],
  solar:["Solarleistung","mdi:solar-power","solar"],
  prognose:["Solarprognose","mdi:weather-sunny","solar"],
  solarheute:["PV heute","mdi:solar-power","solar"],
  netzheute:["Netzbezug heute","mdi:transmission-tower","power"],
  einspeisungheute:["Einspeisung heute","mdi:transmission-tower","solar"],
  heizoel:["Heizölbestand","mdi:barrel","heat"],
  oelverbrauch:["Heizölverbrauch","mdi:barrel","heat"],
  waschmaschine:["Waschmaschine","mdi:washing-machine","power"],
  waschkosten:["Waschkosten","mdi:currency-eur","price"],
  waschenergie:["Waschverbrauch","mdi:washing-machine","power"],
  waermepumpe:["Wärmepumpe","mdi:heat-pump","heat"],
  wpheute:["Wärmepumpe heute","mdi:heat-pump","heat"],
  wpkosten:["Wärmepumpenkosten","mdi:currency-eur","price"],
  kuehlschrank:["Kühlschrank","mdi:fridge-outline","power"],
  kuehlschrankheute:["Kühlschrank heute","mdi:fridge-outline","power"],
};
const STYLE=`
/* Restrict styling to the general Ambient infobox. Feature templates stay untouched. */
.hz-ambient-info-content .tafa-details-caption{
  display:flex;align-items:center;gap:9px;margin:15px 0 8px;
  font-weight:700;font-size:10px;line-height:1.4;letter-spacing:.14em;text-transform:uppercase;color:#8bbad6;
}
.hz-ambient-info-content .tafa-details-caption::after{
  content:"";height:1px;min-width:16px;flex:1;
  background:linear-gradient(90deg,#8abbd844,transparent);
}
.hz-ambient-info-content .hz-ambient-items.tafa-details-grid{
  display:grid;grid-template-columns:repeat(auto-fit,minmax(165px,1fr));gap:9px;margin:0;
}
.hz-ambient-info-content .tafa-detail-tile{
  --tafa-detail-accent:#86d9ed;
  position:relative;display:flex;align-items:center;gap:11px;min-width:0;min-height:62px;
  padding:10px 12px;overflow:hidden;border-radius:12px;
  background:linear-gradient(132deg,#1e466360,#0b223a77);
  border:1px solid #83bedd3c;box-shadow:inset 0 1px #d2f3ff10,0 3px 12px #0311232e;
  color:#edf7ff;
}
.hz-ambient-info-content .tafa-detail-tile::before{
  content:"";position:absolute;inset:0 auto 0 0;width:2px;
  background:linear-gradient(180deg,transparent,var(--tafa-detail-accent),transparent);opacity:.9;
}
.hz-ambient-info-content .tafa-detail-tile[data-tone="solar"]{--tafa-detail-accent:#eac67d}
.hz-ambient-info-content .tafa-detail-tile[data-tone="heat"]{--tafa-detail-accent:#f5ab81}
.hz-ambient-info-content .tafa-detail-tile[data-tone="price"]{--tafa-detail-accent:#a6e1be}
.hz-ambient-info-content .tafa-detail-tile[data-tone="power"]{--tafa-detail-accent:#82c9fa}
.hz-ambient-info-content .tafa-detail-icon{
  flex:none;width:34px;height:34px;display:grid;place-items:center;border-radius:10px;
  background:color-mix(in srgb,var(--tafa-detail-accent) 12%,transparent);
  color:var(--tafa-detail-accent);border:1px solid color-mix(in srgb,var(--tafa-detail-accent) 20%,transparent);
}
.hz-ambient-info-content .tafa-detail-icon ha-icon{--mdc-icon-size:19px}
.hz-ambient-info-content .tafa-detail-copy{min-width:0;display:flex;flex-direction:column;gap:3px}
.hz-ambient-info-content .tafa-detail-label{font-size:10.5px;color:#adcadd;line-height:1.15}
.hz-ambient-info-content .tafa-detail-value{
  display:block;font-size:clamp(13px,1.55vw,17px);font-weight:650;line-height:1.2;
  letter-spacing:-.02em;color:#f1f9ff;font-variant-numeric:tabular-nums;
  overflow-wrap:anywhere;
}
.hz-ambient-info-content .tafa-detail-tile[data-missing="1"]{opacity:.70}
.hz-ambient-info-content .tafa-detail-tile[data-missing="1"] .tafa-detail-value{color:#a6bdce;font-size:12px;font-weight:500}
.hz-ambient-info-content .tafa-detail-result{
  border:1px solid #8aadd12f;background:#09203966;border-radius:9px;
  padding:9px 12px;min-width:0;color:#cde2f3;font-size:12px;line-height:1.4;overflow-wrap:anywhere;
}
@media(max-width:490px){
  .hz-ambient-info-content .hz-ambient-items.tafa-details-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}
  .hz-ambient-info-content .tafa-detail-tile{padding:9px;gap:7px;min-height:59px}
  .hz-ambient-info-content .tafa-detail-icon{width:27px;height:29px}
  .hz-ambient-info-content .tafa-detail-icon ha-icon{--mdc-icon-size:17px}
}
@media(max-width:350px){.hz-ambient-info-content .hz-ambient-items.tafa-details-grid{grid-template-columns:1fr}}
@media(prefers-reduced-motion:reduce){.hz-ambient-info-content .tafa-detail-tile{transition:none!important}}

.hz-ambient-info[data-layout="standard"][data-primary-metric="1"]{max-height:min(58dvh,480px)}
.hz-ambient-info[data-layout="standard"][data-primary-metric="1"] .hz-ambient-info-content{max-height:min(55dvh,450px)}
.hz-ambient-info-content .tafa-primary-reading{margin:4px 0 8px;padding:11px 14px 13px;border-radius:13px;border:1px solid #71cbe887;background:linear-gradient(125deg,#1e507b76,#0b2a466f);box-shadow:inset 0 1px #c1eaff23,0 0 18px #35bfe717}
.hz-ambient-info-content .tafa-primary-label{display:flex;align-items:center;gap:7px;color:#a9def0;font-size:11px;font-weight:650;letter-spacing:.05em}
.hz-ambient-info-content .tafa-primary-label ha-icon{--mdc-icon-size:18px;color:#7cdaeb}
.hz-ambient-info-content .tafa-primary-value-line{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap;margin-top:3px;font-variant-numeric:tabular-nums}
.hz-ambient-info-content .tafa-primary-value{font-size:clamp(34px,5.5vw,51px);font-weight:770;line-height:1.12;letter-spacing:-.045em;color:#f4fbff;text-shadow:0 0 20px #73d8ec31;overflow-wrap:anywhere}
.hz-ambient-info-content .tafa-primary-unit{font-size:clamp(14px,2vw,19px);font-weight:600;color:#9ed7e7}
.hz-ambient-info[data-layout="standard"][data-primary-metric="1"] .hz-ambient-info-message{font-size:clamp(12px,1.3vw,14px);line-height:1.4;color:#b8cddd}
.hz-ambient-info-content .hz-ambient-items.tafa-details-grid.tafa-sensor-rail{display:flex;flex-wrap:nowrap;overflow-x:auto;overflow-y:hidden;gap:7px;margin:0;padding:2px 2px 7px;max-width:100%;overscroll-behavior-x:contain;-webkit-overflow-scrolling:touch;scrollbar-width:thin;scrollbar-color:#78aeca65 transparent}
.hz-ambient-info-content .tafa-sensor-rail .tafa-detail-tile{flex:0 0 143px;min-height:48px;gap:8px;padding:7px 9px;opacity:.84;border-color:#78afd62a;background:#09253c67}
.hz-ambient-info-content .tafa-sensor-rail .tafa-detail-icon{width:26px;height:26px;border-radius:7px}
.hz-ambient-info-content .tafa-sensor-rail .tafa-detail-icon ha-icon{--mdc-icon-size:16px}
.hz-ambient-info-content .tafa-sensor-rail .tafa-detail-label{font-size:10px}
.hz-ambient-info-content .tafa-sensor-rail .tafa-detail-value{font-size:13px;font-weight:580}
@media(max-width:490px){
  .hz-ambient-info-content .hz-ambient-items.tafa-details-grid.tafa-sensor-rail{display:flex;grid-template-columns:none;gap:6px}
  .hz-ambient-info-content .tafa-sensor-rail .tafa-detail-tile{flex:0 0 131px;min-height:44px;padding:7px}
  .hz-ambient-info-content .tafa-primary-value{font-size:clamp(32px,9vw,44px)}
}
@media(max-width:350px){.hz-ambient-info-content .hz-ambient-items.tafa-details-grid.tafa-sensor-rail{display:flex;grid-template-columns:none}}
`;
const validSensor=id=>/^(?:sensor|binary_sensor|number|input_number|input_boolean|input_select|counter|select)\.[a-z0-9_]+$/.test(id);
const available=state=>state&&!["","unknown","unavailable","none"].includes(String(state.state??"").toLowerCase());
function displayValue(state,fmt){
  if(!available(state))return "Keine Daten";
  return String(fmt(state)||"—").slice(0,64);
}
function addCaption(root,text){root.append(node("div","tafa-details-caption",text));}

export function mountStandard(root,card,data,onClose,options={}){
  const style=node("style");style.textContent=STYLE;root.append(style);
  const title=String(data.title||data.primary_label||data.topic||"TAFA Antwort").slice(0,120);
  const message=String(data.message??data.reply??data.answer??"").slice(0,2500);
  const info=options.revealElement;
  const header=node("div","hz-ambient-info-head");
  const left=node("div"),kick=node("div","hz-ambient-info-kicker");
  const heading=node("div","hz-ambient-info-title",title);
  kick.textContent="TAFA / "+(data.topic==="search"?"INTERNETSUCHE":data.camera?"KAMERA":"ASSIST");
  left.append(kick,heading);
  const close=node("button","hz-ambient-info-x","✕");
  close.type="button";close.setAttribute("aria-label","Infobox schließen");
  close.onclick=()=>onClose?.();header.append(left,close);root.append(header);
  const fmt=typeof options.formatValue==="function"?options.formatValue:
    state=>String(state?.state??"—")+(state?.attributes?.unit_of_measurement?" "+state.attributes.unit_of_measurement:"");
  const sources=data.sources&&typeof data.sources==="object"?Object.entries(data.sources):[];
  const topicKey=String(data.topic||"").toLowerCase();
  // Only the specifically requested, configured sensor becomes the hero.
  const primary=sources.find(([key,id])=>key===topicKey&&typeof id==="string"&&
    validSensor(id)&&card.h?.states?.[id]);
  if(info)info.dataset.primaryMetric=primary?"1":"0";
  if(primary){
    const [key,id]=primary,state=card.h.states[id],definition=DETAILS[key];
    const hero=node("section","tafa-primary-reading");
    const label=node("div","tafa-primary-label");
    const glyph=node("ha-icon");glyph.setAttribute("icon",definition?.[1]||"mdi:gauge");
    label.append(glyph,node("span",null,data.primary_label||definition?.[0]||String(key).replace(/_/g," ")));
    const valueLine=node("div","tafa-primary-value-line");
    const text=displayValue(state,fmt),unit=available(state)?String(state.attributes?.unit_of_measurement||"").trim():"";
    if(unit&&text.endsWith(" "+unit)){
      valueLine.append(node("strong","tafa-primary-value",text.slice(0,-unit.length-1)),
        node("span","tafa-primary-unit",unit));
    }else valueLine.append(node("strong","tafa-primary-value",text));
    hero.append(label,valueLine);root.append(hero);
  }
  if(message)root.append(node("div","hz-ambient-info-message",message));
  const ring=appendCameraPreview(root,card,data,info);

  const readings=data.show_secondary===false?[]:
    sources.filter(([key,id])=>key!==topicKey&&typeof id==="string"&&
      validSensor(id)&&card.h?.states?.[id]).slice(0,6);
  if(readings.length){
    addCaption(root,"Weitere Sensorwerte");
    const items=node("div","hz-ambient-items tafa-details-grid tafa-sensor-rail");
    items.tabIndex=0;items.setAttribute("aria-label","Weitere Sensorwerte, horizontal scrollen");
    for(const [key,id] of readings){
      const state=card.h.states[id],def=DETAILS[key];
      const label=key==="sensor_secondary"?data.secondary_label||"Zusatzwert":def?.[0]||String(key).replace(/_/g," ").slice(0,36);
      const tile=node("div","hz-ambient-item tafa-detail-tile");
      tile.dataset.tone=def?.[2]||"default";
      if(!available(state))tile.dataset.missing="1";
      const icon=node("span","tafa-detail-icon");
      const glyph=node("ha-icon");glyph.setAttribute("icon",def?.[1]||"mdi:gauge");
      icon.append(glyph);
      const copy=node("span","tafa-detail-copy");
      copy.append(node("span","tafa-detail-label",label),node("strong","tafa-detail-value",displayValue(state,fmt)));
      tile.title=String(state.attributes?.friendly_name||label).slice(0,100);
      tile.append(icon,copy);items.append(tile);
    }
    root.append(items);
  }
  const others=[];
  if(Array.isArray(data.results))for(const row of data.results.slice(0,5)){
    const text=typeof row==="string"?row:row?.title||row?.name||row?.snippet;
    if(text)others.push(String(text).slice(0,220));
  }
  if(data.camera&&typeof data.camera==="string"&&!ring)
    others.push("Kamera: "+data.camera.replace(/^camera\./,"").replace(/_/g," "));
  if(others.length){
    if(!readings.length)addCaption(root,data.topic==="search"?"Suchergebnisse":"Weitere Informationen");
    const items=node("div","hz-ambient-items tafa-details-grid");
    for(const value of others)items.append(node("div","hz-ambient-item tafa-detail-result",value));
    root.append(items);
  }
  const topic=String(data.topic||"").toLowerCase(),hint=(title+" "+message).toLowerCase();
  let icon=null;
  if(typeof data.icon==="string"&&/^mdi:[a-z0-9-]{1,65}$/.test(data.icon))icon=data.icon;
  else if(topic==="search")icon="mdi:magnify";
  else if(data.camera||topic==="camera")icon="mdi:cctv";
  else if(/wetter|weather/.test(topic+" "+hint))icon="mdi:weather-partly-cloudy";
  else if(/licht|lampe|light|lamp/.test(topic+" "+hint))icon="mdi:lightbulb-outline";
  else if(/musik|music/.test(topic+" "+hint))icon="mdi:music-note";
  if(icon){
    const badge=node("span","hz-ambient-info-symbol");
    const glyph=node("ha-icon");glyph.setAttribute("icon",icon);
    badge.append(glyph);root.classList.add("has-symbol");root.append(badge);
  }
  return ()=>{close.onclick=null};
}

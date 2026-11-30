/* TAFA dashboard standard infobox.
 * Read-only supplemental data; visuals stay separate from Ambient mode.
 */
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
.tafa-standard-extras{margin-top:1px;color:var(--tafa-ib-fg,#edf5ff)}
.tafa-standard-extras .tafa-details-caption{
  display:flex;gap:9px;align-items:center;margin:10px 0 9px;
  font-size:10px;font-weight:750;letter-spacing:.13em;text-transform:uppercase;
  color:var(--tafa-ib-muted,#9eb9cc);
}
.tafa-standard-extras .tafa-details-caption::after{
  content:"";height:1px;flex:1;background:linear-gradient(90deg,var(--tafa-ib-line,#456179),transparent);
}
.tafa-standard-extras .tafa-details-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:9px}
.tafa-standard-extras .tafa-detail-tile{
  --tafa-detail-accent:#7bc9e5;display:flex;gap:10px;align-items:center;
  min-width:0;min-height:61px;padding:10px 12px;border:1px solid var(--tafa-ib-line,#416079);
  border-radius:12px;background:linear-gradient(140deg,var(--tafa-ib-surface,#1a3449),#0e2135);
  box-shadow:inset 0 1px #b7dfff0c;
}
.tafa-standard-extras .tafa-detail-tile[data-tone="solar"]{--tafa-detail-accent:#f0c57a}
.tafa-standard-extras .tafa-detail-tile[data-tone="heat"]{--tafa-detail-accent:#edaa8b}
.tafa-standard-extras .tafa-detail-tile[data-tone="price"]{--tafa-detail-accent:#96d8b5}
.tafa-standard-extras .tafa-detail-tile[data-tone="power"]{--tafa-detail-accent:#82c4f0}
.tafa-standard-extras .tafa-detail-icon{
  flex:none;display:grid;place-items:center;width:33px;height:33px;
  border-radius:9px;background:color-mix(in srgb,var(--tafa-detail-accent) 12%,transparent);
  color:var(--tafa-detail-accent);
}
.tafa-standard-extras .tafa-detail-icon ha-icon{--mdc-icon-size:19px}
.tafa-standard-extras .tafa-detail-copy{min-width:0;display:flex;flex-direction:column;gap:4px}
.tafa-standard-extras .tafa-detail-label{font-size:11px;line-height:1.1;color:var(--tafa-ib-muted,#a5bfd0)}
.tafa-standard-extras .tafa-detail-value{
  font-size:16px;line-height:1.2;font-weight:700;color:var(--tafa-ib-fg,#eaf5ff);
  font-variant-numeric:tabular-nums;letter-spacing:-.02em;overflow-wrap:anywhere;
}
.tafa-standard-extras .tafa-detail-tile[data-missing="1"]{opacity:.7}
.tafa-standard-extras .tafa-detail-tile[data-missing="1"] .tafa-detail-value{font-size:12px;font-weight:500}
.tafa-standard-extras .tafa-result-item{
  padding:9px 11px;background:var(--tafa-ib-surface,#162c40);
  border:1px solid var(--tafa-ib-line,#3d596e);border-radius:10px;
  font-size:12px;color:var(--tafa-ib-muted,#b2c9da);line-height:1.45;overflow-wrap:anywhere;
}
@media(max-width:440px){.tafa-standard-extras .tafa-details-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}
  .tafa-standard-extras .tafa-detail-tile{padding:9px;gap:7px}
  .tafa-standard-extras .tafa-detail-icon{width:27px;height:28px}
  .tafa-standard-extras .tafa-detail-icon ha-icon{--mdc-icon-size:17px}
}
@media(max-width:350px){.tafa-standard-extras .tafa-details-grid{grid-template-columns:1fr}}

.tafa-standard-extras .tafa-primary-reading{
  padding:12px 15px;margin:0 0 11px;border-radius:13px;
  background:linear-gradient(135deg,#23445b,#132a3d);
  border:1px solid #5b91a5;box-shadow:inset 0 1px #bdeaff18;
}
.tafa-standard-extras .tafa-primary-label{display:flex;align-items:center;gap:7px;color:#b2deed;font-size:11px;font-weight:650}
.tafa-standard-extras .tafa-primary-label ha-icon{--mdc-icon-size:19px;color:#83d8ee}
.tafa-standard-extras .tafa-primary-value-line{display:flex;align-items:baseline;flex-wrap:wrap;gap:8px;margin-top:4px;font-variant-numeric:tabular-nums}
.tafa-standard-extras .tafa-primary-value{font-size:clamp(32px,5vw,46px);font-weight:770;line-height:1.12;letter-spacing:-.04em;color:#f5fbff;overflow-wrap:anywhere}
.tafa-standard-extras .tafa-primary-unit{font-size:16px;font-weight:600;color:#a4d7e6}
.tafa-standard-extras .tafa-details-grid.tafa-sensor-rail{
  display:flex;flex-wrap:nowrap;overflow-x:auto;overflow-y:hidden;gap:7px;
  max-width:100%;padding:2px 2px 8px;overscroll-behavior-x:contain;
  -webkit-overflow-scrolling:touch;scrollbar-width:thin;scrollbar-color:#719cb477 transparent;
}
.tafa-standard-extras .tafa-sensor-rail .tafa-detail-tile{
  flex:0 0 147px;min-height:49px;gap:8px;padding:8px 9px;
  background:linear-gradient(140deg,#19374a,#102538);border-color:#476a7c;opacity:.86;
}
.tafa-standard-extras .tafa-sensor-rail .tafa-detail-icon{width:26px;height:26px}
.tafa-standard-extras .tafa-sensor-rail .tafa-detail-icon ha-icon{--mdc-icon-size:16px}
.tafa-standard-extras .tafa-sensor-rail .tafa-detail-label{font-size:10px}
.tafa-standard-extras .tafa-sensor-rail .tafa-detail-value{font-size:13px;font-weight:580}
@media(max-width:440px){
  .tafa-standard-extras .tafa-details-grid.tafa-sensor-rail{display:flex;grid-template-columns:none;gap:6px}
  .tafa-standard-extras .tafa-sensor-rail .tafa-detail-tile{flex:0 0 132px;min-height:44px;padding:7px}
  .tafa-standard-extras .tafa-primary-value{font-size:clamp(32px,9vw,44px)}
}
@media(max-width:350px){.tafa-standard-extras .tafa-details-grid.tafa-sensor-rail{display:flex;grid-template-columns:none}}
`;
const isSensor=id=>/^(?:sensor|binary_sensor|number|input_number|input_boolean|input_select|counter|select)\.[a-z0-9_]+$/.test(id);
const available=st=>st&&!["","unknown","unavailable","none"].includes(String(st.state??"").toLowerCase());
function valueFor(st,locale){
  if(!available(st))return "Keine Daten";
  const raw=String(st.state??"").trim();
  const unit=String(st.attributes?.unit_of_measurement||"").slice(0,18);
  const numeric=raw!==""&&Number.isFinite(Number(raw));
  const text=numeric?new Intl.NumberFormat(locale,{maximumFractionDigits:2}).format(Number(raw)):raw.slice(0,56);
  return (text+(unit?" "+unit:"")).slice(0,75);
}
export function mountDashboardStandard(root,card,data){
  if(!root||!card)return null;
  const locale=String(card.h?.locale?.language||"de-DE");
  const sources=data?.sources&&typeof data.sources==="object"?Object.entries(data.sources):[];
  const topicKey=String(data?.topic||"").toLowerCase();
  const primary=sources.find(([key,id])=>key===topicKey&&typeof id==="string"&&
    isSensor(id)&&card.h?.states?.[id]);
  const readings=data?.show_secondary===false?[]:
    sources.filter(([key,id])=>key!==topicKey&&typeof id==="string"&&
      isSensor(id)&&card.h?.states?.[id]).slice(0,6);
  const other=[];
  if(Array.isArray(data?.results))for(const row of data.results.slice(0,6)){
    const text=typeof row==="string"?row:row?.title||row?.name||row?.snippet;
    if(text)other.push(String(text).slice(0,220));
  }
  if(!primary&&!readings.length&&!other.length){root.replaceChildren();return ()=>{};}
  const style=node("style");style.textContent=STYLE;
  const wrap=node("section","tafa-standard-extras");
  if(primary){
    const [key,id]=primary,state=card.h.states[id],def=DETAILS[key];
    const hero=node("section","tafa-primary-reading");
    const heading=node("div","tafa-primary-label");
    const glyph=node("ha-icon");glyph.setAttribute("icon",def?.[1]||"mdi:gauge");
    heading.append(glyph,node("span",null,data.primary_label||def?.[0]||String(key).replace(/_/g," ")));
    const line=node("div","tafa-primary-value-line");
    const formatted=valueFor(state,locale),unit=available(state)?String(state.attributes?.unit_of_measurement||"").trim():"";
    if(unit&&formatted.endsWith(" "+unit)){
      line.append(node("strong","tafa-primary-value",formatted.slice(0,-unit.length-1)),
        node("span","tafa-primary-unit",unit));
    }else line.append(node("strong","tafa-primary-value",formatted));
    hero.append(heading,line);wrap.append(hero);
  }
  if(readings.length){
    wrap.append(node("div","tafa-details-caption","Weitere Sensorwerte"));
    const grid=node("div","tafa-details-grid tafa-sensor-rail");
    grid.tabIndex=0;grid.setAttribute("aria-label","Weitere Sensorwerte, horizontal scrollen");
    for(const [key,id] of readings){
      const state=card.h.states[id],def=DETAILS[key];
      const name=key==="sensor_secondary"?data.secondary_label||"Zusatzwert":def?.[0]||String(key).replace(/_/g," ").slice(0,40);
      const tile=node("div","tafa-detail-tile");tile.dataset.tone=def?.[2]||"default";
      if(!available(state))tile.dataset.missing="1";
      tile.title=String(state.attributes?.friendly_name||name).slice(0,100);
      const icon=node("span","tafa-detail-icon");
      const glyph=node("ha-icon");glyph.setAttribute("icon",def?.[1]||"mdi:gauge");icon.append(glyph);
      const copy=node("span","tafa-detail-copy");
      copy.append(node("span","tafa-detail-label",name),node("strong","tafa-detail-value",valueFor(state,locale)));
      tile.append(icon,copy);grid.append(tile);
    }
    wrap.append(grid);
  }
  if(other.length){
    wrap.append(node("div","tafa-details-caption",readings.length?"Weitere Informationen":"Zusatzinformationen"));
    const grid=node("div","tafa-details-grid");
    for(const value of other)grid.append(node("div","tafa-result-item",value));
    wrap.append(grid);
  }
  root.replaceChildren(style,wrap);
  return ()=>{};
}

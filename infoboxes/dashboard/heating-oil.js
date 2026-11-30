/* TAFA regular-dashboard heating & oil data panel.
 * Intentionally distinct from the Ambient sphere's animated glass card.
 * Only reads the sensor identifiers supplied by the scoped backend.
 */
const STYLE=`
.tafa-db-heat{width:100%;font:inherit;color:var(--tafa-ib-text,#eef6ff)}
.tafa-db-heat-lead{display:flex;gap:12px;align-items:center;padding:12px 14px;border-radius:13px;background:var(--tafa-ib-surface-soft,#202f40);border:1px solid var(--tafa-ib-border,#33465a)}
.tafa-db-heat-icon{display:grid;place-items:center;width:44px;height:44px;flex:none;color:var(--tafa-ib-accent,#76cfdf);border-radius:11px;background:color-mix(in srgb,var(--tafa-ib-accent,#76cfdf) 12%,transparent)}
.tafa-db-heat-icon ha-icon{--mdc-icon-size:26px}
.tafa-db-heat-lead-title{font-weight:700;font-size:15px}
.tafa-db-heat-lead-note{font-size:12px;line-height:1.5;opacity:.7;margin-top:3px}
.tafa-db-heat-grid{margin-top:12px;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.tafa-db-heat-tile{min-width:0;box-shadow:inset 0 1px 0 #e0f7ff08;border:1px solid var(--tafa-ib-border,#33465a);border-radius:12px;padding:12px 15px;background:var(--tafa-ib-surface,#1b2633)}
.tafa-db-heat-tile:first-child{border-color:var(--tafa-ib-accent,#76cfdf)}
.tafa-db-heat-label{font-size:12px;opacity:.78}
.tafa-db-heat-value{display:block;font-variant-numeric:tabular-nums;font-size:clamp(20px,3vw,27px);font-weight:700;margin-top:8px;line-height:1.16;overflow-wrap:anywhere}
.tafa-db-heat-unit{font-size:12px;font-weight:500;opacity:.66;margin-left:4px}
.tafa-db-heat-note{font-size:11px;opacity:.6;margin-top:6px}
.tafa-db-heat-footer{display:flex;align-items:center;gap:7px;font-size:12px;opacity:.7;margin-top:13px;line-height:1.4}
.tafa-db-heat-indicator{width:7px;height:7px;flex:none;border-radius:50%;background:var(--tafa-ib-success,#71d4b2)}
@media(max-width:450px){.tafa-db-heat-grid{gap:7px}.tafa-db-heat-tile{padding:10px}.tafa-db-heat-value{font-size:19px}}
`;
const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n;};
const DE={
 oil_volume:["Oil remaining","Heizölbestand","L","Estimated volume","Hochgerechneter Bestand"],
 oil_days:["Estimated range","Restlaufzeit","days","Consumption-based estimate","Verbrauchsprognose"],
 oil_daily:["Used today","Verbrauch heute","L","Estimated consumption","Geschätzter Verbrauch"],
 oil_reserve:["Reserve date","Reserve erreicht","","Forecast date","Prognosedatum"],
 flow:["Flow","Vorlauf","°C","Measured temperature","Temperaturmessung"],
 return:["Return","Rücklauf","°C","Measured temperature","Temperaturmessung"],
 outside:["Outside","Außen","°C","Measured temperature","Temperaturmessung"],
 spread:["Temperature spread","Spreizung","K","Difference","Temperaturdifferenz"]
};
const KEYS={heizoel:["oil_volume","oil_days","oil_daily","oil_reserve"],
 heizung:["flow","return","outside","spread"]};
function displayState(state,key,language){
  if(!state||["unknown","unavailable","none",""].includes(String(state.state).toLowerCase()))return ["—",""];
  if(key==="oil_reserve"){
    const raw=String(state.state);
    if(!/^\d{4}-\d{2}-\d{2}$/.test(raw))return ["—",""];
    const date=new Date(raw+"T12:00:00Z");
    return [new Intl.DateTimeFormat(language,{year:"numeric",month:"2-digit",day:"2-digit",timeZone:"UTC"}).format(date),""];
  }
  const n=Number(state.state);
  if(!Number.isFinite(n))return ["—",""];
  const unit=String(state.attributes?.unit_of_measurement||"").trim();
  const formatted=new Intl.NumberFormat(language,{maximumFractionDigits:key==="oil_days"?0:1}).format(n);
  return [formatted,unit];
}
export function mountDashboardHeatingOil(root,card,data,onClose){
  const topic=data?.topic;
  if(!root||!card||!Object.hasOwn(KEYS,topic))return null;
  const language=String(card.h?.locale?.language||navigator.language||"en-US");
  const de=language.toLowerCase().startsWith("de");
  const text=(g,e)=>de?g:e;
  const sources=data.sources&&typeof data.sources==="object"?data.sources:{};
  const style=el("style");style.textContent=STYLE;
  const panel=el("div","tafa-db-heat");
  const lead=el("div","tafa-db-heat-lead"),iconBox=el("div","tafa-db-heat-icon"),icon=el("ha-icon");
  icon.setAttribute("icon",topic==="heizoel"?"mdi:barrel":"mdi:radiator");
  iconBox.append(icon);
  const words=el("div"),title=el("div","tafa-db-heat-lead-title",
    typeof data.profile_title==="string"?data.profile_title.slice(0,80):
    (topic==="heizoel"?text("Heizöl-Übersicht","Heating oil overview"):text("Heizungstemperaturen","Heating temperatures")));
  const explanation=el("div","tafa-db-heat-lead-note",topic==="heizoel"?
    text("Prognose aus Messwerten und geschätztem Verbrauch","Forecast based on sensor readings and estimated consumption"):
    text("Aktuelle Temperaturen aus Home Assistant","Current readings from Home Assistant"));
  words.append(title,explanation);lead.append(iconBox,words);panel.append(lead);
  const grid=el("div","tafa-db-heat-grid"),fields=[];
  for(const key of KEYS[topic]){
    const [enLabel,deLabel,fallback,enNote,deNote]=DE[key];
    const tile=el("div","tafa-db-heat-tile");
    const value=el("div","tafa-db-heat-value","—"),unit=el("span","tafa-db-heat-unit");
    value.append(unit);
    tile.append(el("div","tafa-db-heat-label",de?deLabel:enLabel),value,
      el("div","tafa-db-heat-note",de?deNote:enNote));
    grid.append(tile);fields.push({key,value,unit,fallback});
  }
  const footer=el("div","tafa-db-heat-footer");
  footer.append(el("span","tafa-db-heat-indicator"),el("span","",
    text("Live-Werte · fehlende Sensoren erscheinen als —","Live values · unavailable sensors show —")));
  panel.append(grid,footer);root.replaceChildren(style,panel);
  let timer=null,cleaned=false;
  const update=()=>{
    if(cleaned||!root.isConnected)return;
    for(const field of fields){
      const id=String(sources[field.key]||"");
      const state=/^sensor\.[a-z0-9_]+$/.test(id)?card.h?.states?.[id]:null;
      const [value,unit]=displayState(state,field.key,language);
      field.value.firstChild.nodeValue=value;
      field.unit.textContent=value==="—"?"":unit||(field.key==="oil_reserve"?"":field.fallback);
    }
  };
  update();timer=setInterval(update,1500);
  return ()=>{cleaned=true;clearInterval(timer);timer=null;};
}

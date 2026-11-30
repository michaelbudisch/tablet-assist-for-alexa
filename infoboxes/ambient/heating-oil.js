/* TAFA Ambient · eigenständige Heizungs-/Heizöl-Infobox.
 * Pure presentation: reads the provided, permission-checked HA sensors.
 * No devices are controlled. Missing values are explicitly marked.
 */
const STYLE=[
  ".tafa-heat-card{--heat:#68dce5;position:relative;isolation:isolate;overflow:hidden;box-sizing:border-box;width:100%;border:1px solid #72a9ce68;border-radius:21px;background:radial-gradient(ellipse at 80% 0,#276b8b35,transparent 58%),linear-gradient(145deg,#0a1e35f5,#0a2339f5);padding:clamp(16px,2.8vw,24px);box-shadow:0 16px 52px #0008;color:#e9f6ff;font-family:inherit}",
  ".tafa-heat-card[data-topic='heizoel']{--heat:#9bd4ef}",
  ".tafa-heat-header{display:flex;align-items:flex-start;justify-content:space-between;gap:12px}",
  ".tafa-heat-eyebrow{color:#9acee4;font-size:11px;font-weight:750;letter-spacing:.15em}",
  ".tafa-heat-title{margin:8px 0 4px;font-size:clamp(22px,3.3vw,29px);line-height:1.18;font-weight:750}",
  ".tafa-heat-sub{font-size:12px;color:#a7c9df;line-height:1.5}",
  ".tafa-heat-close{cursor:pointer;background:#163752aa;border:1px solid #7badd165;border-radius:9px;color:#d8edff;font:inherit;padding:7px 11px}",
  ".tafa-heat-main{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin-top:17px}",
  ".tafa-heat-metric{min-width:0;border:1px solid #6fafd14a;border-radius:13px;background:#0e29426e;padding:12px 13px;transition:border-color .65s,background .65s}",
  ".tafa-heat-card[data-revealed='1'] .tafa-heat-metric{border-color:#85cedb66;background:#12354a84}",
  ".tafa-heat-metric-label{font-size:11px;color:#a7c9de;margin-bottom:6px}",
  ".tafa-heat-metric-value{display:block;font-size:clamp(18px,2.6vw,26px);font-weight:680;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}",
  ".tafa-heat-metric-unit{font-size:12px;font-weight:500;color:#b7d9e5;margin-left:4px}",
  ".tafa-heat-metric-note{font-size:10px;color:#8dacc3;margin-top:5px}",
  ".tafa-heat-message{font-size:12px;line-height:1.5;color:#c2ddec;margin-top:13px;overflow-wrap:anywhere}",
  ".tafa-heat-line{height:2px;margin-top:16px;border-radius:3px;overflow:hidden;background:#68b6d32c}",
  ".tafa-heat-line:before{content:'';display:block;height:100%;width:100%;transform-origin:0 50%;transform:scaleX(0);background:linear-gradient(90deg,#328ba4,var(--heat),#d8fcff);box-shadow:0 0 14px var(--heat)}",
  ".tafa-heat-card[data-revealed='1'] .tafa-heat-line:before{animation:tafa-heat-scan 1.4s cubic-bezier(.18,.78,.32,1) both}",
  ".tafa-heat-footer{margin-top:11px;display:flex;align-items:center;gap:7px;flex-wrap:wrap;font-size:11px;color:#8fb7cc}",
  ".tafa-heat-dot{width:7px;height:7px;border-radius:50%;background:var(--heat);box-shadow:0 0 11px var(--heat)}",
  "@keyframes tafa-heat-scan{0%{transform:scaleX(0);opacity:1}85%{transform:scaleX(1);opacity:1}100%{transform:scaleX(1);opacity:.6}}",
  "@media(max-width:470px){.tafa-heat-main{gap:7px}.tafa-heat-metric{padding:10px}.tafa-heat-card{padding:13px}}",
  "@media(prefers-reduced-motion:reduce){.tafa-heat-card *,.tafa-heat-card:before{animation:none!important;transition:none!important}.tafa-heat-line:before{transform:scaleX(1)!important}}"
].join("\n");
const spec={
  heizoel:[
    ["oil_volume","Heizölbestand","Liter","Hochgerechneter Bestand"],
    ["oil_days","Restlaufzeit","Tage","Dynamische Prognose"],
    ["oil_daily","Verbrauch heute","Liter","Geschätzter Verbrauch"],
    ["oil_reserve","Reserve erreicht","Datum","Voraussichtlicher Termin"]
  ],
  heizung:[
    ["flow","Vorlauf","°C","Aktuelle Temperatur"],
    ["return","Rücklauf","°C","Aktuelle Temperatur"],
    ["outside","Außen","°C","Aktuelle Temperatur"],
    ["spread","Spreizung","K","Vorlauf minus Rücklauf"]
  ]
};
function node(tag,cls,text){
  const el=document.createElement(tag);
  if(cls)el.className=cls;
  if(text!==undefined&&text!==null)el.textContent=String(text);
  return el;
}
function showValue(state,key){
  if(!state||["unavailable","unknown","none",""].includes(String(state.state).toLowerCase()))
    return ["—",""];
  if(key==="oil_reserve"){
    const date=/^\d{4}-\d{2}-\d{2}$/.test(String(state.state))
      ?String(state.state).split("-").reverse().join("."):null;
    return [date||"—",""];
  }
  const num=Number(state.state);
  if(!Number.isFinite(num))return ["—",""];
  const shown=new Intl.NumberFormat("de-DE",{
    minimumFractionDigits:0,maximumFractionDigits:key==="oil_days"?0:1
  }).format(num);
  const realUnit=String(state.attributes?.unit_of_measurement||"").trim();
  return [shown,realUnit||""];
}
export function mountHeatingOil(root,card,data,onClose,options={}){
  if(!root||!card||!["heizoel","heizung"].includes(data?.topic))return null;
  const topic=data.topic;
  const style=node("style");style.textContent=STYLE;
  const panel=node("section","tafa-heat-card");
  panel.dataset.topic=topic;panel.dataset.revealed="0";
  const header=node("div","tafa-heat-header"),titles=node("div");
  titles.append(node("div","tafa-heat-eyebrow","TAFA / "+(topic==="heizoel"?"HEIZÖL":"HEIZUNG")));
  titles.append(node("div","tafa-heat-title",
    typeof data.profile_title==="string"?data.profile_title.slice(0,80):
    (topic==="heizoel"?"Heizöl · Übersicht":"Heizung · Temperaturen")));
  titles.append(node("div","tafa-heat-sub",topic==="heizoel"
    ?"Bestand und Reichweite sind Schätzwerte – keine Tankmessung."
    :"Temperaturmesswerte aus Home Assistant, keine Heizkurvenbewertung."));
  const close=node("button","tafa-heat-close","✕");
  close.type="button";close.setAttribute("aria-label","Infobox schließen");
  close.onclick=()=>onClose?.();
  header.append(titles,close);panel.append(header);
  const grid=node("div","tafa-heat-main");
  const fields=[];
  for(const [key,label,unit,note] of spec[topic]){
    const tile=node("div","tafa-heat-metric");
    const reading=node("span","tafa-heat-metric-value","—");
    const unitEl=node("span","tafa-heat-metric-unit","");
    reading.append(unitEl);
    tile.append(node("div","tafa-heat-metric-label",label),reading,node("div","tafa-heat-metric-note",note));
    grid.append(tile);fields.push({key,reading,unitEl,unit});
  }
  panel.append(grid);
  const message=String(data.message||"").trim();
  if(message)panel.append(node("div","tafa-heat-message",message.slice(0,1100)));
  panel.append(node("div","tafa-heat-line"));
  const footer=node("div","tafa-heat-footer");
  footer.append(node("span","tafa-heat-dot"),node("span","", "LIVE · Home Assistant · keine Steueraktion"));
  panel.append(footer);
  root.replaceChildren(style,panel);
  const sources=data.sources&&typeof data.sources==="object"?data.sources:{};
  let closed=false,timer=null,revealTimer=null;
  const sync=()=>{
    if(closed||!root.isConnected)return;
    for(const field of fields){
      const id=String(sources[field.key]||"");
      const state=/^sensor\.[a-z0-9_]+$/.test(id)?card.h?.states?.[id]:null;
      const [text,reportedUnit]=showValue(state,field.key);
      const unit=text==="—"?"":field.key==="oil_reserve"?"":reportedUnit||field.unit;
      if(field.reading.firstChild?.nodeValue!==text){
        field.reading.firstChild.nodeValue=text;
      }
      field.unitEl.textContent=unit;
    }
  };
  sync();
  timer=setInterval(sync,900);
  const entrance=options.revealElement;
  const reduced=window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches;
  const finish=()=>{
    if(closed)return;
    clearTimeout(revealTimer);entrance?.removeEventListener("animationend",onEnd);
    panel.dataset.revealed="1";
  };
  const onEnd=e=>{
    if(e.target===entrance&&e.animationName==="hz-info-panel-materialize")finish();
  };
  if(reduced||!entrance)finish();
  else {
    entrance.addEventListener("animationend",onEnd);
    const expected=Number(options.readyAt);
    const due=Number.isFinite(expected)&&expected>0?expected:Date.now()+1600;
    revealTimer=setTimeout(finish,Math.max(0,due-Date.now()));
  }
  return ()=>{
    closed=true;clearInterval(timer);clearTimeout(revealTimer);
    entrance?.removeEventListener("animationend",onEnd);
    close.onclick=null;
  };
}

/* TAFA Ambient: waste collection overview; display-only.
 * Source entity IDs are permission-filtered by the TAFA notice transport.
 */
const CSS=`
.tafa-waste-ambient{background:radial-gradient(circle at 75% 0,#29788d30,transparent 64%),linear-gradient(145deg,#0b2138f5,#0a1729f5);border:1px solid #7ccde75b;border-radius:20px;padding:20px;color:#edf8ff;font:inherit}
.tafa-waste-ambient h3{font-size:22px;letter-spacing:.02em;margin:5px 0 14px}
.tafa-waste-ambient .eyebrow{font-size:10px;letter-spacing:.17em;color:#85cddd;font-weight:700}
.tafa-waste-ambient .grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.tafa-waste-ambient .tile{border:1px solid #4f869d66;border-radius:12px;padding:12px;background:#18304781;opacity:0;transform:translateY(12px)}
.tafa-waste-ambient[data-visible="1"] .tile{animation:tafa-waste-appear .5s ease both;animation-delay:calc(var(--index) * 90ms)}
.tafa-waste-ambient .label{color:#aacddd;font-size:12px;margin-bottom:7px}
.tafa-waste-ambient .date{font-size:17px;font-weight:700;font-variant-numeric:tabular-nums}
.tafa-waste-ambient .note{font-size:11px;color:#9bbbd0;margin-top:7px}
.tafa-waste-ambient .message{font-size:12px;line-height:1.5;color:#c0e0eb;margin-top:13px}
.tafa-waste-ambient button{float:right;background:#25455d99;border:1px solid #6794ae;border-radius:9px;padding:6px 10px;color:#edf8ff;cursor:pointer}
@keyframes tafa-waste-appear{to{opacity:1;transform:translateY(0)}}
@media(prefers-reduced-motion:reduce){.tafa-waste-ambient .tile{animation:none!important;opacity:1;transform:none}}
@media(max-width:440px){.tafa-waste-ambient{padding:14px}.tafa-waste-ambient .date{font-size:15px}}
`;
const NAMES={restmuell:["Restmüll","Residual waste"],bioabfall:["Biotonne","Organic waste"],papier:["Papier & Pappe","Paper"],wertstoff:["Wertstofftonne","Recycling"]};
function nextDate(state,locale){
  if(!state||state.state==="unavailable")return null;
  const d=new Date();const today=[d.getFullYear(),String(d.getMonth()+1).padStart(2,"0"),String(d.getDate()).padStart(2,"0")].join("-");
  const dates=Object.keys(state.attributes||{}).filter(x=>/^\d{4}-\d{2}-\d{2}$/.test(x)&&x>=today).sort();
  if(!dates.length)return null;
  const when=new Date(dates[0]+"T12:00:00");
  return new Intl.DateTimeFormat(locale,{weekday:"short",day:"numeric",month:"short"}).format(when);
}
export function mountAmbientWaste(root,card,data,onClose,options={}){
  const locale=String(card.h?.locale?.language||navigator.language||"de-DE");
  const de=locale.toLowerCase().startsWith("de");
  const panel=document.createElement("section");panel.className="tafa-waste-ambient";panel.dataset.visible="0";
  const style=document.createElement("style");style.textContent=CSS;
  const close=document.createElement("button");close.textContent="✕";close.onclick=()=>onClose?.();
  const eyebrow=document.createElement("div");eyebrow.className="eyebrow";eyebrow.textContent="TAFA / WASTE COLLECTION";
  const title=document.createElement("h3");title.textContent=de?"Abfallkalender":"Waste collection";
  const grid=document.createElement("div");grid.className="grid";
  const source=data?.sources&&typeof data.sources==="object"?data.sources:{};
  const fields=[];
  for(const [key,id] of Object.entries(source).filter(([k,v])=>Object.hasOwn(NAMES,k)&&/^sensor\.[a-z0-9_]+$/.test(v))){
    const tile=document.createElement("div");tile.className="tile";tile.style.setProperty("--index",fields.length);
    const label=document.createElement("div");label.className="label";label.textContent=NAMES[key][de?0:1];
    const value=document.createElement("div");value.className="date";value.textContent="—";
    const note=document.createElement("div");note.className="note";note.textContent=de?"Nächste Abholung":"Next collection";
    tile.append(label,value,note);grid.append(tile);fields.push({id,value});
  }
  const message=document.createElement("div");message.className="message";message.textContent=String(data.message||"").slice(0,1000);
  panel.append(close,eyebrow,title,grid,message);root.replaceChildren(style,panel);
  let disposed=false,timeout=null,interval=null;
  const refresh=()=>{if(disposed||!root.isConnected)return;for(const f of fields)f.value.textContent=nextDate(card.h?.states?.[f.id],locale)||"—";};
  refresh();interval=setInterval(refresh,3000);
  const ready=()=>{if(disposed)return;clearTimeout(timeout);options.revealElement?.removeEventListener("animationend",onEnd);panel.dataset.visible="1";};
  const onEnd=e=>{if(e.target===options.revealElement&&e.animationName==="hz-info-panel-materialize")ready();};
  const entrance=options.revealElement;
  if(entrance&&!(window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches)){
    entrance.addEventListener("animationend",onEnd);
    timeout=setTimeout(ready,Math.max(0,(Number(options.readyAt)||Date.now()+1600)-Date.now()));
  }else ready();
  return ()=>{disposed=true;clearTimeout(timeout);clearInterval(interval);entrance?.removeEventListener("animationend",onEnd);close.onclick=null;};
}

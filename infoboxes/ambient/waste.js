/* TAFA Ambient: illustrated waste bins with live HA pickup dates.
 * Display-only; the dedicated waste feature owns this Ambient surface.
 */
import {WASTE_TYPES,wasteLocale,wasteIsGerman,wasteItems,nextWaste,wasteRelative,binIllustration} from "../waste-shared.js?v=0.5.30";
const CSS="\n.tafa-waste-ambient{position:relative;isolation:isolate;overflow:hidden;border:1px solid #6cb4d170;border-radius:17px;background:radial-gradient(ellipse at 83% -12%,#3083a642,transparent 55%),linear-gradient(145deg,#0d2944fa,#091a2dfa);color:#edf8ff;padding:15px 17px 14px;font:inherit}\n.tafa-waste-ambient::before{content:\"\";position:absolute;inset:0 0 auto;height:2px;background:linear-gradient(90deg,transparent,#74dbed88,transparent);pointer-events:none}\n.tafa-waste-ambient .waste-head{display:flex;align-items:start;justify-content:space-between;gap:12px}\n.tafa-waste-ambient .eyebrow{font-size:10px;letter-spacing:.18em;font-weight:750;color:#8edcec}\n.tafa-waste-ambient h3{font-size:clamp(20px,3vw,25px);line-height:1.15;letter-spacing:-.03em;margin:5px 0 0;color:#f2faff}\n.tafa-waste-ambient button{display:grid;place-items:center;flex:none;width:32px;height:32px;border-radius:9px;border:1px solid #78b3c54f;background:#31566a66;color:#eefaff;cursor:pointer;font:inherit}\n.tafa-waste-ambient .next-panel{display:flex;justify-content:space-between;align-items:center;gap:12px;margin:12px 0 13px;padding:11px 13px;background:linear-gradient(105deg,#173e5aca,#0b2b45b5);border:1px solid #70b8cf55;border-radius:12px;box-shadow:inset 0 1px #c8f7ff10}\n.tafa-waste-ambient .next-label{font-size:10px;letter-spacing:.13em;font-weight:750;color:#93cddd;text-transform:uppercase}\n.tafa-waste-ambient .next-name{font-size:clamp(17px,2.8vw,23px);font-weight:780;letter-spacing:-.025em;line-height:1.2;margin-top:3px;color:#f3fbff}\n.tafa-waste-ambient .next-badges{text-align:right;flex:none}\n.tafa-waste-ambient .next-relative{display:inline-block;border-radius:100px;padding:5px 10px;background:#63cde61e;border:1px solid #78dbed64;color:#a0efff;font-size:12px;font-weight:800}\n.tafa-waste-ambient .next-date{margin-top:6px;color:#c8dce9;font-size:11px;white-space:nowrap}\n.tafa-waste-ambient .rail-caption{display:flex;gap:9px;align-items:center;color:#9fc3d8;font-size:10px;font-weight:730;letter-spacing:.1em;text-transform:uppercase;margin:0 0 8px}\n.tafa-waste-ambient .rail-caption::after{content:\"\";height:1px;flex:1;background:linear-gradient(90deg,#7eb0c84b,transparent)}\n.tafa-waste-ambient .rail{display:flex;flex-wrap:nowrap;gap:9px;overflow-x:auto;overflow-y:hidden;padding:2px 2px 11px;overscroll-behavior-x:contain;-webkit-overflow-scrolling:touch;scrollbar-width:thin;scrollbar-color:#8ed8ed80 transparent;scroll-snap-type:x proximity}\n.tafa-waste-ambient .tile{--bin:#b3c3d6;position:relative;flex:0 0 167px;min-width:0;scroll-snap-align:start;border:1px solid #547c9466;border-radius:13px;padding:10px 9px 11px;background:linear-gradient(165deg,#19354caa,#0d2238db);opacity:0;transform:translateY(9px);box-shadow:inset 0 1px #d2edff0c}\n.tafa-waste-ambient[data-visible=\"1\"] .tile{animation:tafa-waste-tile-in .42s cubic-bezier(.2,.7,.3,1) both;animation-delay:calc(var(--index) * 65ms)}\n.tafa-waste-ambient .tile[data-next=\"1\"]{border-color:var(--bin);background:linear-gradient(165deg,color-mix(in srgb,var(--bin) 15%,#142b41),#10263a);box-shadow:0 0 17px color-mix(in srgb,var(--bin) 17%,transparent),inset 0 1px #e1fbff12}\n.tafa-waste-ambient .tile[data-missing=\"1\"]{opacity:.62}\n.tafa-waste-ambient .bin-wrap{display:grid;place-items:center;position:relative;height:88px;color:var(--bin)}\n.tafa-waste-ambient .bin-wrap::before{content:\"\";position:absolute;width:88px;height:73px;border-radius:50%;background:radial-gradient(circle,color-mix(in srgb,var(--bin) 19%,transparent),transparent 70%);pointer-events:none}\n.tafa-waste-ambient .tafa-waste-bin{position:relative;width:81px;height:96px;filter:drop-shadow(0 7px 8px #020b1870)}\n.tafa-waste-ambient .label{font-size:12px;font-weight:750;letter-spacing:-.01em;color:#eff8ff;line-height:1.2;min-height:28px;margin-top:3px}\n.tafa-waste-ambient .date{font-size:15px;font-weight:730;line-height:1.2;color:#e0f3fc;font-variant-numeric:tabular-nums;white-space:nowrap;margin-top:5px}\n.tafa-waste-ambient .relative{font-size:11px;color:#a5c1d4;margin-top:4px;white-space:nowrap}\n.tafa-waste-ambient .tile[data-next=\"1\"] .relative{color:var(--bin);font-weight:780}\n.tafa-waste-ambient .tile[data-next=\"1\"] .relative::before{content:\"● \";font-size:8px;vertical-align:1px}\n.tafa-waste-ambient .footer{font-size:10px;line-height:1.4;color:#84aabd;margin-top:1px}\n.tafa-waste-ambient .rail:focus-visible{outline:2px solid #74d4ea;outline-offset:2px;border-radius:10px}\n@keyframes tafa-waste-tile-in{to{opacity:1;transform:translateY(0)}}\n@media(max-width:440px){.tafa-waste-ambient{padding:12px}.tafa-waste-ambient .next-panel{padding:10px;gap:6px}.tafa-waste-ambient .next-name{font-size:17px}.tafa-waste-ambient .next-relative{font-size:11px}.tafa-waste-ambient .tile{flex-basis:143px}.tafa-waste-ambient .bin-wrap{height:74px}.tafa-waste-ambient .tafa-waste-bin{width:70px;height:82px}.tafa-waste-ambient .date{font-size:13px}}\n@media(prefers-reduced-motion:reduce){.tafa-waste-ambient .tile{animation:none!important;opacity:1;transform:none}}\n";
function node(tag,cls,text){
  const el=document.createElement(tag);
  if(cls)el.className=cls;
  if(text!==undefined&&text!==null)el.textContent=String(text);
  return el;
}
export function mountAmbientWaste(root,card,data,onClose,options={}){
  const locale=wasteLocale(card),de=wasteIsGerman(locale);
  const style=node("style");style.textContent=CSS;
  const panel=node("section","tafa-waste-ambient");
  panel.dataset.visible="0";
  const head=node("div","waste-head"),headCopy=node("div");
  headCopy.append(node("div","eyebrow","TAFA / "+(de?"ABFALLKALENDER":"WASTE COLLECTION")),
    node("h3",null,typeof data.profile_title==="string"?data.profile_title.slice(0,80):(de?"Abfallkalender":"Waste collection")));
  const close=node("button",null,"✕");close.type="button";
  close.setAttribute("aria-label",de?"Infobox schließen":"Close infobox");
  close.onclick=()=>onClose?.();head.append(headCopy,close);

  const hero=node("div","next-panel"),heroText=node("div"),heroRight=node("div","next-badges");
  const headline=node("div","next-name",de?"Keine Termine verfügbar":"No collection dates");
  const nextTag=node("span","next-relative","—");
  const nextDate=node("div","next-date","—");
  heroText.append(node("div","next-label",de?"Nächste Abholung":"Next collection"),headline);
  heroRight.append(nextTag,nextDate);hero.append(heroText,heroRight);

  const caption=node("div","rail-caption",de?"Mülltonnen & Termine":"Bins & dates");
  const rail=node("div","rail");
  rail.tabIndex=0;
  rail.setAttribute("aria-label",de?"Mülltonnen und Termine, horizontal scrollen":"Bins and dates, scroll sideways");
  const cards=new Map();
  for(const [i,type] of WASTE_TYPES.entries()){
    const tile=node("article","tile");tile.dataset.type=type.key;
    tile.style.setProperty("--index",String(i));
    tile.style.setProperty("--bin",type.color);
    const bin=node("div","bin-wrap");bin.append(binIllustration());
    const label=node("div","label",de?type.de:type.en);
    const date=node("div","date","—"),relative=node("div","relative",de?"Keine Daten":"No data");
    tile.append(bin,label,date,relative);rail.append(tile);
    cards.set(type.key,{tile,date,relative});
  }
  const footer=node("div","footer",de?"Termine aus Home Assistant · nach Abholtag sortiert":"Dates from Home Assistant");
  panel.append(head,hero,caption,rail,footer);
  root.replaceChildren(style,panel);

  let disposed=false,interval=null,readyTimer=null;
  const refresh=()=>{
    if(disposed)return;
    const items=wasteItems(card,data,locale),next=nextWaste(items);
    if(next){
      headline.textContent=next.items.map(x=>de?x.de:x.en).join(" + ");
      nextTag.textContent=wasteRelative(next.days,de);
      nextDate.textContent=next.items[0].date||"—";
    }else{
      headline.textContent=de?"Keine Termine verfügbar":"No collection dates";
      nextTag.textContent="—";nextDate.textContent="—";
    }
    for(const item of items){
      const c=cards.get(item.key);if(!c)continue;
      c.date.textContent=item.date||(de?"Kein Termin":"No date");
      c.relative.textContent=wasteRelative(item.days,de);
      c.tile.dataset.next=next&&item.iso===next.iso?"1":"0";
      c.tile.dataset.missing=item.date?"0":"1";
    }
  };
  refresh();
  interval=setInterval(()=>{if(root.isConnected)refresh();},60000);

  const entrance=options.revealElement,ready=()=>{
    if(disposed)return;
    clearTimeout(readyTimer);
    entrance?.removeEventListener("animationend",onEnd);
    panel.dataset.visible="1";
  };
  const onEnd=e=>{
    if(e.target===entrance&&e.animationName==="hz-info-panel-materialize")ready();
  };
  if(entrance&&!window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches){
    entrance.addEventListener("animationend",onEnd);
    readyTimer=setTimeout(ready,Math.max(0,(Number(options.readyAt)||Date.now()+1600)-Date.now()));
  }else ready();
  return ()=>{
    disposed=true;clearInterval(interval);clearTimeout(readyTimer);
    entrance?.removeEventListener("animationend",onEnd);close.onclick=null;
  };
}

/* TAFA Dashboard: readable bin cards and pickup hero.
 * Presentation is distinct from the Ambient animation; source parsing is shared.
 */
import {WASTE_TYPES,wasteLocale,wasteIsGerman,wasteItems,nextWaste,wasteRelative,binIllustration} from "../waste-shared.js?v=0.5.30";
const CSS="\n.tafa-db-waste{font:inherit;color:var(--tafa-ib-text,#eef6ff);min-width:0}\n.tafa-db-waste .next{display:flex;align-items:center;justify-content:space-between;gap:14px;padding:13px 15px;margin:3px 0 12px;border:1px solid #609cbb7a;background:linear-gradient(135deg,#1e435d,#132d43);border-radius:13px}\n.tafa-db-waste .next-heading{color:#9ac9df;font-size:10px;font-weight:750;text-transform:uppercase;letter-spacing:.12em}\n.tafa-db-waste .next-names{color:#f0faff;font-size:clamp(19px,3vw,25px);line-height:1.2;font-weight:750;letter-spacing:-.035em;margin-top:4px}\n.tafa-db-waste .next-right{text-align:right;flex:none}\n.tafa-db-waste .next-relative{font-weight:800;color:#a8ebfa;background:#5bd2e61a;border:1px solid #62bad06c;border-radius:999px;padding:4px 9px;font-size:12px}\n.tafa-db-waste .next-date{font-size:12px;color:#b7d0e3;margin-top:8px;white-space:nowrap}\n.tafa-db-waste .caption{display:flex;align-items:center;gap:9px;margin:0 0 9px;color:var(--tafa-ib-muted,#a5bed0);font-size:10px;font-weight:750;letter-spacing:.13em;text-transform:uppercase}\n.tafa-db-waste .caption::after{content:\"\";height:1px;flex:1;background:linear-gradient(90deg,#718fa57a,transparent)}\n.tafa-db-waste .items{display:flex;flex-wrap:nowrap;overflow-x:auto;overflow-y:hidden;gap:10px;max-width:100%;padding:2px 2px 12px;scroll-snap-type:x proximity;overscroll-behavior-x:contain;-webkit-overflow-scrolling:touch;scrollbar-width:thin;scrollbar-color:#6f9fb988 transparent}\n.tafa-db-waste .item{--bin:#a2b4c7;position:relative;flex:0 0 168px;min-width:0;scroll-snap-align:start;display:flex;flex-direction:column;align-items:center;text-align:center;border:1px solid var(--tafa-ib-border,#3a586c);border-radius:13px;padding:10px 9px 11px;background:linear-gradient(160deg,var(--tafa-ib-surface,#1a3349),#11283b);box-shadow:inset 0 1px #d7f3ff0d}\n.tafa-db-waste .item[data-next=\"1\"]{border-color:var(--bin);background:linear-gradient(155deg,color-mix(in srgb,var(--bin) 16%,#172c40),#102638);box-shadow:0 0 14px color-mix(in srgb,var(--bin) 16%,transparent)}\n.tafa-db-waste .item[data-missing=\"1\"]{opacity:.65}\n.tafa-db-waste .bin-wrap{height:95px;display:grid;place-items:center;position:relative;color:var(--bin)}\n.tafa-db-waste .bin-wrap::before{content:\"\";position:absolute;width:83px;height:72px;border-radius:50%;background:radial-gradient(circle,color-mix(in srgb,var(--bin) 18%,transparent),transparent 70%)}\n.tafa-db-waste .tafa-waste-bin{position:relative;width:83px;height:94px;filter:drop-shadow(0 6px 7px #0006)}\n.tafa-db-waste .label{font-size:12px;font-weight:750;color:var(--tafa-ib-text,#eaf6ff);min-height:29px;line-height:1.2;display:flex;align-items:center}\n.tafa-db-waste .date{font-size:16px;font-weight:760;margin-top:3px;color:#e6f4ff;white-space:nowrap;font-variant-numeric:tabular-nums}\n.tafa-db-waste .hint{font-size:11px;margin-top:5px;color:var(--tafa-ib-muted,#a3b9cb);white-space:nowrap}\n.tafa-db-waste .item[data-next=\"1\"] .hint{font-weight:750;color:var(--bin)}\n.tafa-db-waste .item[data-next=\"1\"] .hint::before{content:\"● \";font-size:8px;vertical-align:1px}\n.tafa-db-waste .foot{font-size:11px;color:var(--tafa-ib-muted,#9eb6c7);margin-top:3px}\n.tafa-db-waste .items:focus-visible{outline:2px solid #6bd3e8;outline-offset:1px;border-radius:9px}\n@media(max-width:480px){.tafa-db-waste .next{padding:10px;gap:7px}.tafa-db-waste .next-names{font-size:18px}.tafa-db-waste .item{flex-basis:139px;padding:8px}.tafa-db-waste .bin-wrap{height:82px}.tafa-db-waste .tafa-waste-bin{width:71px;height:81px}.tafa-db-waste .date{font-size:13px}}\n";
function node(tag,cls,text){
  const el=document.createElement(tag);
  if(cls)el.className=cls;
  if(text!==undefined&&text!==null)el.textContent=String(text);
  return el;
}
export function mountDashboardWaste(root,card,data){
  if(!root||!card)return ()=>{};
  const locale=wasteLocale(card),de=wasteIsGerman(locale);
  const wrapper=node("section","tafa-db-waste"),style=node("style");
  style.textContent=CSS;
  const hero=node("div","next"),heroLeft=node("div"),heroRight=node("div","next-right");
  const nextNames=node("div","next-names",de?"Keine Termine verfügbar":"No collection dates");
  const nextRelative=node("span","next-relative","—"),nextDate=node("div","next-date","—");
  heroLeft.append(node("div","next-heading",de?"Nächste Abholung":"Next collection"),nextNames);
  heroRight.append(nextRelative,nextDate);
  hero.append(heroLeft,heroRight);
  const caption=node("div","caption",de?"Deine Mülltonnen":"Your bins");
  const rail=node("div","items");
  rail.tabIndex=0;rail.setAttribute("aria-label",de?"Weitere Abholtermine, horizontal scrollen":"Waste collection dates, scroll sideways");
  const cards=new Map();
  for(const type of WASTE_TYPES){
    const tile=node("article","item");
    tile.style.setProperty("--bin",type.color);
    tile.dataset.type=type.key;
    const bin=node("div","bin-wrap");bin.append(binIllustration());
    const label=node("div","label",de?type.de:type.en);
    const date=node("div","date","—"),relative=node("div","hint",de?"Keine Daten":"No data");
    tile.append(bin,label,date,relative);rail.append(tile);
    cards.set(type.key,{tile,date,relative});
  }
  if(typeof data.profile_title==="string"&&data.profile_title){
    wrapper.append(node("h3",null,data.profile_title.slice(0,80)));
  }
  wrapper.append(hero,caption,rail,node("div","foot",de?
    "Termine direkt aus deinem Abfallkalender":"Dates from Home Assistant"));
  root.replaceChildren(style,wrapper);
  let disposed=false,interval=null;
  const refresh=()=>{
    if(disposed)return;
    const items=wasteItems(card,data,locale),next=nextWaste(items);
    if(next){
      nextNames.textContent=next.items.map(x=>de?x.de:x.en).join(" + ");
      nextRelative.textContent=wasteRelative(next.days,de);
      nextDate.textContent=next.items[0].date||"—";
    }else{
      nextNames.textContent=de?"Keine Termine verfügbar":"No collection dates";
      nextRelative.textContent="—";nextDate.textContent="—";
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
  return ()=>{disposed=true;clearInterval(interval);};
}

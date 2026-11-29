/* TAFA Dashboard: native TAFA slate-blue waste collection card.
 * Backend supplies scoped source entity IDs. This does not create reminders.
 */
const CSS=`
.tafa-db-waste{font:inherit;color:var(--tafa-ib-text,#eef6ff)}
.tafa-db-waste .items{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.tafa-db-waste .item{background:var(--tafa-ib-surface,#1b2633);border:1px solid var(--tafa-ib-border,#33465a);border-radius:12px;padding:13px}
.tafa-db-waste .item:first-child{border-color:var(--tafa-ib-accent,#76cfdf)}
.tafa-db-waste .label{font-size:12px;color:var(--tafa-ib-muted,#a3b9cb)}
.tafa-db-waste .date{font-size:20px;font-weight:700;margin-top:8px}
.tafa-db-waste .hint{font-size:11px;margin-top:5px;color:var(--tafa-ib-muted,#a3b9cb)}
@media(max-width:440px){.tafa-db-waste .items{gap:7px}.tafa-db-waste .date{font-size:16px}}
`;
const NAMES={restmuell:["Restmüll","Residual waste"],bioabfall:["Biotonne","Organic waste"],papier:["Papier & Pappe","Paper"],wertstoff:["Wertstofftonne","Recycling"]};
export function mountDashboardWaste(root,card,data){
  const locale=String(card.h?.locale?.language||navigator.language||"de-DE");const de=locale.toLowerCase().startsWith("de");
  const wrapper=document.createElement("div");wrapper.className="tafa-db-waste";
  const items=document.createElement("div");items.className="items";wrapper.append(items);
  const fields=[];
  for(const [key,id] of Object.entries(data?.sources||{})){
    if(!Object.hasOwn(NAMES,key)||typeof id!=="string"||!/^sensor\.[a-z0-9_]+$/.test(id))continue;
    const tile=document.createElement("div");tile.className="item";
    const label=document.createElement("div");label.className="label";label.textContent=NAMES[key][de?0:1];
    const value=document.createElement("div");value.className="date";value.textContent="—";
    const hint=document.createElement("div");hint.className="hint";hint.textContent=de?"Nächster Termin":"Next collection";
    tile.append(label,value,hint);items.append(tile);fields.push({id,value});
  }
  const style=document.createElement("style");style.textContent=CSS;
  root.replaceChildren(style,wrapper);
  const formatter=new Intl.DateTimeFormat(locale,{weekday:"short",day:"numeric",month:"short"});
  let disposed=false,interval=null;
  const refresh=()=>{
    if(disposed||!root.isConnected)return;
    const d=new Date(),today=[d.getFullYear(),String(d.getMonth()+1).padStart(2,"0"),String(d.getDate()).padStart(2,"0")].join("-");
    for(const field of fields){
      const dates=Object.keys(card.h?.states?.[field.id]?.attributes||{})
        .filter(x=>/^\d{4}-\d{2}-\d{2}$/.test(x)&&x>=today).sort();
      field.value.textContent=dates.length?formatter.format(new Date(dates[0]+"T12:00:00")):"—";
    }
  };
  refresh();interval=setInterval(refresh,3000);
  return ()=>{disposed=true;clearInterval(interval);};
}

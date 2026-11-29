/* TAFA waste infobox - shared, read-only calendar parsing and bin illustration.
 * This file contains no household entity IDs: source mappings arrive scoped
 * through the existing TAFA infobox event.
 */
const DAY=86400000;
export const WASTE_TYPES=Object.freeze([
  {key:"restmuell",de:"Restmüll",en:"Residual waste",color:"#a2b4c7",tonne:"grey"},
  {key:"bioabfall",de:"Biotonne",en:"Organic waste",color:"#83d7a3",tonne:"green"},
  {key:"papier",de:"Papiertonne",en:"Paper",color:"#79b9ff",tonne:"blue"},
  {key:"wertstoff",de:"Wertstofftonne",en:"Recycling",color:"#f7d378",tonne:"yellow"}
]);
const validEntity=id=>typeof id==="string"&&/^sensor\.[a-z0-9_]+$/.test(id);
const validState=state=>state&&!["","unknown","unavailable","none"].includes(String(state.state??"").toLowerCase());
const dateKey=key=>/^\d{4}-\d{2}-\d{2}$/.test(key);
const utcDate=parts=>Date.UTC(Number(parts[0]),Number(parts[1])-1,Number(parts[2]));
function currentDate(){
  const now=new Date();
  const year=now.getFullYear(),month=now.getMonth()+1,day=now.getDate();
  return {key:String(year)+"-"+String(month).padStart(2,"0")+"-"+String(day).padStart(2,"0"),utc:Date.UTC(year,month-1,day)};
}
export function wasteIsGerman(locale){return String(locale||"de-DE").toLowerCase().startsWith("de");}
export function wasteLocale(card){return String(card?.h?.locale?.language||"de-DE");}
export function wasteRelative(days,de=true){
  if(!Number.isFinite(days))return de?"Kein Termin":"No date";
  if(days===0)return de?"Heute":"Today";
  if(days===1)return de?"Morgen":"Tomorrow";
  return de?"In "+days+" Tagen":"In "+days+" days";
}
export function wasteItems(card,data,locale){
  const map=data?.sources&&typeof data.sources==="object"&&!Array.isArray(data.sources)?data.sources:{};
  const today=currentDate(),formatter=new Intl.DateTimeFormat(locale,{weekday:"short",day:"2-digit",month:"short"});
  return WASTE_TYPES.map(type=>{
    const id=map[type.key],state=validEntity(id)?card?.h?.states?.[id]:null;
    const next=validState(state)?Object.keys(state.attributes||{}).filter(k=>dateKey(k)&&k>=today.key).sort()[0]:null;
    const date=next?new Date(next+"T12:00:00"):null;
    return {...type,id:validEntity(id)?id:null,iso:next||null,
      days:next?Math.round((utcDate(next.split("-"))-today.utc)/DAY):null,
      date:date&&!Number.isNaN(date.getTime())?formatter.format(date):null};
  });
}
export function nextWaste(items){
  const valid=items.filter(item=>Number.isFinite(item.days)&&item.days>=0);
  if(!valid.length)return null;
  const days=Math.min(...valid.map(item=>item.days));
  return {days,iso:valid.find(item=>item.days===days).iso,items:valid.filter(item=>item.days===days)};
}
export function binIllustration(){
  // All paths are constant markup, not HA data; accessible labels live on the cards.
  const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");
  svg.setAttribute("viewBox","0 0 100 120");
  svg.setAttribute("class","tafa-waste-bin");
  svg.setAttribute("aria-hidden","true");
  svg.setAttribute("focusable","false");
  svg.innerHTML=[
    '<ellipse cx="53" cy="111" rx="34" ry="6" fill="#000" opacity=".17"/>',
    '<path d="M79 39 L88 42 L83 104 L76 105Z" fill="#00101e" opacity=".24"/>',
    '<path d="M22 40 H82 L78 99 Q77 104 71 105 H33 Q27 104 26 99Z" fill="currentColor" opacity=".87"/>',
    '<path d="M22 40 H38 L38 103 H32 Q27 102 26 97Z" fill="#fff" opacity=".16"/>',
    '<path d="M39 48 L40 94 M53 48 L53 95 M67 48 L65 94" stroke="#00131d" stroke-opacity=".22" stroke-width="3.5" stroke-linecap="round"/>',
    '<path d="M19 34 L82 30 Q88 30 90 36 L90 41 L18 43Z" fill="currentColor"/>',
    '<path d="M22 32 L28 25 Q30 23 33 23 H80 Q84 23 84 29" fill="none" stroke="currentColor" stroke-width="5" stroke-linecap="round"/>',
    '<path d="M26 44 L80 42" fill="none" stroke="#fff" stroke-opacity=".32" stroke-width="2"/>',
    '<circle cx="73" cy="106" r="7" fill="#172537"/><circle cx="73" cy="106" r="3" fill="#a0aebb"/>',
    '<circle cx="36" cy="106" r="7" fill="#172537"/><circle cx="36" cy="106" r="3" fill="#a0aebb"/>'
  ].join("");
  return svg;
}

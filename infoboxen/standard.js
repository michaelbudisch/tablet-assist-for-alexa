/* TAFA Infobox · Standard/Wissen.
 * Kamera-Visualisierung ist als unabhängiger Baustein ausgelagert.
 */
import {appendCameraPreview} from "./kamera.js?v=0.5.20";
const node=(tag,cls,text)=>{
  const el=document.createElement(tag);if(cls)el.className=cls;
  if(text!==undefined&&text!==null)el.textContent=String(text);
  return el;
};
export function mountStandard(root,card,data,onClose,options={}){
  const title=String(data.title||data.topic||"TAFA Antwort").slice(0,120);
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
  if(message)root.append(node("div","hz-ambient-info-message",message));
  const ring=appendCameraPreview(root,card,data,info);
  const list=[];
  if(Array.isArray(data.results))for(const row of data.results.slice(0,5)){
    const text=typeof row==="string"?row:row?.title||row?.name||row?.snippet;
    if(text)list.push(String(text).slice(0,220));
  }
  const fmt=typeof options.formatValue==="function"?options.formatValue:
    (state=>String(state?.state??"—"));
  if(data.sources&&typeof data.sources==="object")for(const [key,id] of Object.entries(data.sources).slice(0,6)){
    if(typeof id==="string"&&card.h?.states?.[id])list.push(key+": "+fmt(card.h.states[id]));
  }
  if(data.camera&&typeof data.camera==="string"&&!ring)
    list.push("Kamera: "+data.camera.replace(/^camera\./,"").replace(/_/g," "));
  if(list.length){
    const items=node("div","hz-ambient-items");
    for(const value of list)items.append(node("div","hz-ambient-item",value));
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

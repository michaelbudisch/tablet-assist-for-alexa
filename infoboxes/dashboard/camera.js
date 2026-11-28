/* Independent regular-dashboard camera snapshot renderer.
 * Do not activate or fetch a live stream for a proactive notification.
 * Accept only recognized snapshot entities and HA-provided picture URLs.
 */
const SNAPSHOT=/^camera\.[a-z0-9_]*(?:letzte_aufnahme|last_snapshot|snapshot)$/;
export async function mountDashboardCamera(card,body,active){
  if(!card?.h||!body?.isConnected||card._jvActive!==active)return null;
  const language=String(card.h.locale?.language||navigator.language||"en");
  const de=language.toLowerCase().startsWith("de");
  const say=(g,e)=>de?g:e;
  const camera=String(active.camera||"");
  const frame=document.createElement("section");
  frame.style.cssText="border:1px solid var(--divider-color,#43566a);border-radius:13px;overflow:hidden;background:var(--secondary-background-color,#0d2236);color:var(--primary-text-color,#e7effa);";
  const label=document.createElement("div");
  label.style.cssText="padding:10px 14px;font-size:12px;border-top:1px solid var(--divider-color,#43566a);";
  if(!SNAPSHOT.test(camera)){
    const placeholder=document.createElement("div");
    placeholder.style.cssText="padding:25px 16px;text-align:center;font-size:14px;";
    placeholder.textContent=say("Kein gespeichertes Kamerabild verfügbar. Die Liveansicht kann im Kamerabereich geöffnet werden.","No stored camera image available. Open live view from the Cameras page.");
    frame.append(placeholder);
    label.textContent=say("Keine Live-Übertragung gestartet","No live stream started");
  }else{
    const picture=card.h.states?.[camera]?.attributes?.entity_picture;
    const allowed=typeof picture==="string"&&picture.startsWith("/api/camera_proxy/"+camera+"?");
    if(allowed){
      const img=document.createElement("img");
      img.alt=say("Letzte Kameraaufnahme","Last camera snapshot");
      img.style.cssText="display:block;width:100%;max-height:57vh;aspect-ratio:16/9;object-fit:contain;background:var(--secondary-background-color,#091728);";
      img.decoding="async";img.loading="eager";
      img.onerror=()=>{img.remove();label.textContent=say("Aufnahme momentan nicht verfügbar","Snapshot is currently unavailable");};
      img.src=picture;frame.append(img);
    }else{
      const fallback=document.createElement("div");
      fallback.style.cssText="padding:25px 16px;text-align:center;font-size:14px;";
      fallback.textContent=say("Letzte Aufnahme momentan nicht verfügbar","Last snapshot currently unavailable");
      frame.append(fallback);
    }
    label.textContent=say("Gespeicherte Aufnahme · kein Livebild","Recorded snapshot · not a live stream");
  }
  frame.append(label);
  if(card._jvActive===active&&body.isConnected)body.replaceChildren(frame);
  return ()=>{};
}

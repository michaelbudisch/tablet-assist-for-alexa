/* TAFA Infobox · Kamera: ausschließlich bereits vorhandene HA-Bilder.
 * Keine Bildanalyse, keine Kameraaktivierung, kein Livestream.
 */
export function appendCameraPreview(content,card,data,info){
  const camera=typeof data.camera==="string"?data.camera:"";
  if(!/^camera\.[a-z0-9_]*(?:letzte_aufnahme|last_snapshot|snapshot)$/.test(camera))
    return false;
  const picture=card.h?.states?.[camera]?.attributes?.entity_picture;
  const valid=typeof picture==="string"&&picture.startsWith("/api/camera_proxy/"+camera+"?");
  const wrap=document.createElement("div");wrap.className="hz-ambient-ring-wrap";
  const caption=document.createElement("div");caption.className="hz-ambient-ring-caption";
  caption.textContent=valid?"Letzte Kamera-Aufnahme · Kein Livebild":"Letzte Kamera-Aufnahme nicht verfügbar";
  if(valid){
    const image=document.createElement("img");
    image.className="hz-ambient-ring-image";image.alt="Letzte Kamera-Aufnahme";
    image.decoding="async";image.loading="eager";
    image.onerror=()=>{if(image.isConnected){image.remove();caption.textContent="Letzte Kamera-Aufnahme nicht verfügbar";}};
    image.src=picture;wrap.append(image);
  }
  wrap.append(caption);content.append(wrap);
  if(info)info.dataset.ringImage="1";
  return true;
}

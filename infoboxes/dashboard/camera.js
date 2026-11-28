/* Regular-dashboard camera notifications.
 * Use the proven Ring snapshot preview; never request a live stream.
 * Ambient has its own independent camera renderer.
 */
export async function mountDashboardCamera(card,body,active){
  if(!card||!body||!active)return null;
  const mod=await import("/local/tafa/ring-camera-preview.js?v=0.5.22");
  await mod.mountFastRingCamera(card,body,active);
  return ()=>{};
}

/* Regular HA dashboard infoboxes (no Ambient appearance or animations).
 * The shared backend event format is deliberately presentation-agnostic.
 */
const renderers=Object.freeze({
  switch:()=>import("./switch-status.js?v=0.5.22"),
  heating:()=>import("./heating-oil.js?v=0.5.22"),
  standard:()=>import("./standard.js?v=0.5.22"),
  camera:()=>import("./camera.js?v=0.5.22"),
});
export function loadInfobox(type){
  const load=renderers[type];
  if(!load)throw new Error("Unknown dashboard infobox type: "+String(type));
  return load();
}

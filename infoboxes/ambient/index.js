/* TAFA ambient-mode infobox registry.
 * Animated visuals are independent from the regular dashboard.
 * The event contract stays the same for both modes.
 */
const renderers=Object.freeze({
  switch:()=>import("./switch-status.js?v=0.5.22"),
  heating:()=>import("./heating-oil.js?v=0.5.22"),
  waste:()=>import("./waste.js?v=0.5.30"),
  standard:()=>import("./standard.js?v=0.5.31"),
});
export function loadInfobox(type){
  const loader=renderers[type];
  if(!loader)throw new Error("Unknown ambient infobox type: "+String(type));
  return loader();
}

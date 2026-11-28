/* TAFA · zentraler Loader für Ambient-Infoboxen.
 * Jeder Kartentyp besitzt seine eigene Datei und wird nur bei Bedarf geladen.
 * Neue Typen hier registrieren; bestehende generische Karten nicht verändern.
 */
const modules=Object.freeze({
  switch:()=>import("./schaltauftrag.js?v=0.5.20"),
  heating:()=>import("./heizung-heizoel.js?v=0.5.20"),
  standard:()=>import("./standard.js?v=0.5.20"),
});
export function loadInfobox(type){
  const loader=modules[type];
  if(!loader)return Promise.reject(new Error("Unknown TAFA infobox type"));
  return loader();
}
export const infoTypes=Object.freeze(Object.keys(modules));

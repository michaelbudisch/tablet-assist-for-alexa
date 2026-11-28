/* TAFA infobox module registry.
 * Each independent renderer lives in this directory and is loaded on demand.
 * Keep type IDs stable: events use "switch", "heating", and "standard".
 */
const modules=Object.freeze({
  switch:()=>import("./switch-status.js?v=0.5.21"),
  heating:()=>import("./heating-oil.js?v=0.5.21"),
  standard:()=>import("./standard.js?v=0.5.21"),
});
export function loadInfobox(type){
  const loader=modules[type];
  if(!loader)return Promise.reject(new Error("Unknown TAFA infobox type"));
  return loader();
}
export const infoTypes=Object.freeze(Object.keys(modules));

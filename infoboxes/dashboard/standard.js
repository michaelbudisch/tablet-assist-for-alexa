/* Regular dashboard: only supplemental details belong here.
 * The host HA dialog already displays the title and spoken answer.
 */
const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
export function mountDashboardStandard(root,card,data){
  if(!root||!card)return null;
  const entries=[];
  if(Array.isArray(data?.results)){
    for(const row of data.results.slice(0,6)){
      const line=typeof row==="string"?row:row?.title||row?.name||row?.snippet;
      if(line)entries.push(String(line).slice(0,220));
    }
  }
  if(data?.sources&&typeof data.sources==="object"){
    for(const [name,id] of Object.entries(data.sources).slice(0,6)){
      if(typeof id!=="string"||!/^sensor\.[a-z0-9_]+$/.test(id))continue;
      const state=card.h?.states?.[id];
      if(state)entries.push(String(name).slice(0,50)+": "+String(state.state).slice(0,80));
    }
  }
  if(!entries.length){root.replaceChildren();return ()=>{};}
  const ul=el("ul");ul.style.cssText="margin:0;padding:0 0 0 18px;font-size:14px;line-height:1.65;color:var(--secondary-text-color,var(--primary-text-color))";
  for(const value of entries)ul.append(el("li",value));
  root.replaceChildren(ul);
  return ()=>{};
}

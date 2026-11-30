/* TAFA regular-dashboard switching infobox.
 * TAFA-dashboard-themed detail row; deliberately NOT the ambient circuit card.
 * This module never switches a device. A confirmed HA state is required.
 */
const STYLE=`
.tafa-db-switch{color:var(--tafa-ib-text,#eef6ff);font:inherit}
.tafa-db-switch-summary{box-shadow:inset 0 1px 0 #e0f7ff09;display:flex;align-items:center;gap:15px;padding:16px;border:1px solid var(--tafa-ib-border,#33465a);border-radius:16px;background:var(--tafa-ib-surface-soft,#202f40)}
.tafa-db-switch-icon{display:grid;place-items:center;flex:none;width:48px;height:48px;border-radius:13px;background:color-mix(in srgb,var(--tafa-ib-accent,#76cfdf) 14%,transparent);color:var(--tafa-ib-accent,#76cfdf)}
.tafa-db-switch-icon ha-icon{--mdc-icon-size:26px}
.tafa-db-switch-text{min-width:0;flex:1}
.tafa-db-switch-name{font-size:17px;font-weight:700;overflow-wrap:anywhere}
.tafa-db-switch-entity{font-size:12px;opacity:.68;margin-top:4px;overflow-wrap:anywhere}
.tafa-db-switch-control{width:58px;height:32px;flex:none;border-radius:20px;position:relative;border:1px solid var(--tafa-ib-border-strong,#47657a);background:var(--tafa-ib-border-strong,#47657a);transition:background .45s}
.tafa-db-switch-control[data-state=on]{background:var(--tafa-ib-accent,#76cfdf)}
.tafa-db-switch-control:after{content:'';position:absolute;top:3px;left:3px;width:24px;height:24px;background:#fff;border-radius:50%;box-shadow:0 1px 5px #0005;transition:transform .44s cubic-bezier(.23,.78,.31,1)}
.tafa-db-switch-control[data-state=on]:after{transform:translateX(26px)}
.tafa-db-switch-status{display:flex;align-items:center;gap:9px;margin-top:13px;padding:9px 12px;border-radius:11px;border:1px solid var(--tafa-ib-border,#33465a);font-size:13px}
.tafa-db-switch-dot{flex:none;width:8px;height:8px;border-radius:50%;background:var(--tafa-ib-warning,#efbd79)}
.tafa-db-switch-status[data-status=confirmed] .tafa-db-switch-dot{background:var(--tafa-ib-success,#71d4b2)}
.tafa-db-switch-status[data-status=timeout] .tafa-db-switch-dot{background:var(--tafa-ib-error,#eb8e88)}
.tafa-db-switch-meta{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.tafa-db-switch-detail{border:1px solid var(--tafa-ib-border,#33465a);border-radius:9px;padding:6px 10px;font-size:12px;opacity:.9}
@media(max-width:440px){.tafa-db-switch-summary{padding:12px;gap:10px}.tafa-db-switch-control{transform:scale(.85);transform-origin:right center}}
@media(prefers-reduced-motion:reduce){.tafa-db-switch-control,.tafa-db-switch-control:after{transition:none}}
`;
const el=(tag,cls,text)=>{const x=document.createElement(tag);if(cls)x.className=cls;if(text!==undefined)x.textContent=text;return x;};
const isState=s=>s==="on"||s==="off";
export function mountDashboardSwitch(root,card,data,onClose){
  if(!root||!card||! /^(?:light|switch|input_boolean)\.[a-z0-9_]+$/.test(data?.entity_id||""))return null;
  const id=String(data.entity_id),domain=id.split(".")[0],target=isState(data.requested_state)?data.requested_state:null;
  const before=isState(data.previous_state)?data.previous_state:null,demo=data.demo===true;
  const language=String(card.h?.locale?.language||navigator.language||"en");
  const de=language.toLowerCase().startsWith("de");
  const txt=(ger,eng)=>de?ger:eng;
  const style=el("style");style.textContent=STYLE;
  const panel=el("div","tafa-db-switch"),summary=el("div","tafa-db-switch-summary");
  const iconBox=el("div","tafa-db-switch-icon"),icon=el("ha-icon");
  icon.setAttribute("icon",domain==="light"?"mdi:lightbulb-outline":domain==="switch"?"mdi:toggle-switch-outline":"mdi:toggle-switch");
  iconBox.append(icon);
  const names=el("div","tafa-db-switch-text"),title=el("div","tafa-db-switch-name"),entity=el("div","tafa-db-switch-entity",id);
  names.append(title,entity);
  const track=el("div","tafa-db-switch-control");track.setAttribute("aria-hidden","true");track.dataset.state=before||"off";
  summary.append(iconBox,names,track);
  const status=el("div","tafa-db-switch-status"),dot=el("span","tafa-db-switch-dot"),text=el("span");
  status.append(dot,text);
  const meta=el("div","tafa-db-switch-meta"),actual=el("span","tafa-db-switch-detail"),expected=el("span","tafa-db-switch-detail");
  meta.append(actual,expected);
  panel.append(summary,status,meta);root.replaceChildren(style,panel);
  let ended=false,timer=null,animation=null,confirmed=false;
  const started=Date.now();
  const label=s=>s==="on"?txt("EIN","ON"):s==="off"?txt("AUS","OFF"):txt("Unbekannt","Unknown");
  const update=()=>{
    if(ended||!root.isConnected)return;
    const state=card.h?.states?.[id],live=state?.state||"unavailable";
    title.textContent=typeof data.profile_title==="string"?data.profile_title.slice(0,80):String(state?.attributes?.friendly_name||id).slice(0,100);
    actual.textContent=txt("Aktuell: ","Current: ")+label(live);
    expected.textContent=txt("Ziel: ","Requested: ")+label(target);
    if(demo){
      status.dataset.status="demo";
      text.textContent=txt("Vorschau – kein Gerät geschaltet","Preview – no device was changed");
      if(!confirmed){confirmed=true;animation=setTimeout(()=>{if(!ended)track.dataset.state=target||"off";},160);}
      return;
    }
    if(target&&live===target){
      status.dataset.status="confirmed";
      text.textContent=txt("Zustand von Home Assistant bestätigt","Home Assistant confirmed the device state");
      if(!confirmed){confirmed=true;animation=setTimeout(()=>{if(!ended)track.dataset.state=target;},160);}
    }else if(Date.now()-started>=6500){
      status.dataset.status="timeout";
      text.textContent=txt("Zustandsänderung nicht bestätigt","State change not confirmed");
      track.dataset.state=isState(live)?live:before||"off";
      clearInterval(timer);timer=null;
    }else{
      status.dataset.status="pending";
      text.textContent=txt("Warte auf Gerätebestätigung …","Waiting for device confirmation …");
    }
  };
  update();timer=setInterval(update,350);
  return ()=>{ended=true;clearInterval(timer);clearTimeout(animation);timer=null;};
}

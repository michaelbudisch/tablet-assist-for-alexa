/* TAFA Ambient · dedicated switching card (stable module path).
 * Presentation only: never calls a service or toggles an entity.
 * A real switch order is confirmed solely by the live HA entity state.
 */
const SWITCH_STYLE = [
  ".tafa-switch-card{--sw-on:#68e7eb;--sw-off:#86a6c4;--sw-accent:var(--sw-off);position:relative;isolation:isolate;overflow:hidden;width:100%;border-radius:22px;border:1px solid #6aa9d655;background:radial-gradient(ellipse at 75% -15%,#39608b38,transparent 62%),linear-gradient(145deg,#0a1e35ed,#081528f5);box-shadow:0 15px 54px #0007,inset 0 1px #d0f1ff1c;padding:clamp(17px,3vw,26px);color:#eaf6ff;font-family:inherit;box-sizing:border-box}",
  ".tafa-switch-card[data-mode='on']{--sw-accent:var(--sw-on)}",
  ".tafa-switch-card:before{content:'';pointer-events:none;position:absolute;inset:-55% -15% auto;aspect-ratio:1;border-radius:50%;background:radial-gradient(circle,var(--sw-accent) 0,transparent 66%);opacity:.12;transform:translateY(-12%);transition:opacity .65s ease,transform 1s ease}",
  ".tafa-switch-card[data-result='confirmed']:before{opacity:.25;transform:translateY(7%)}",
  ".tafa-switch-eyebrow{color:#97cce3;font-size:11px;font-weight:750;letter-spacing:.16em;text-transform:uppercase}",
  ".tafa-switch-top{display:flex;justify-content:space-between;align-items:start;gap:14px}",
  ".tafa-switch-close{flex:none;align-self:start;cursor:pointer;border:1px solid #8dc3e455;border-radius:9px;color:#d8edfb;background:#1536538a;padding:7px 11px;font:inherit;font-size:16px}",
  ".tafa-switch-title{font-size:clamp(20px,3.5vw,29px);font-weight:700;line-height:1.18;margin:8px 0 5px;overflow-wrap:anywhere}",
  ".tafa-switch-subtitle{font-size:13px;color:#a9c9db;line-height:1.5;overflow-wrap:anywhere}",
  ".tafa-switch-main{display:grid;grid-template-columns:minmax(0,1fr) minmax(140px,205px);align-items:center;gap:clamp(12px,3vw,27px);margin-top:24px}",
  ".tafa-switch-action{font-size:clamp(20px,3.2vw,27px);font-weight:750;letter-spacing:.01em}",
  ".tafa-switch-state{margin-top:7px;font-size:13px;color:#b0cee0;line-height:1.5}",
  ".tafa-switch-foot{display:flex;align-items:center;gap:8px;flex-wrap:wrap;border-top:1px solid #7eb6db31;margin-top:19px;padding-top:13px;font-size:11px;letter-spacing:.015em;color:#a7c4d9}",
  ".tafa-switch-tag{display:inline-flex;align-items:center;gap:7px;border:1px solid #7ab9cf52;border-radius:999px;padding:5px 9px;color:#cce8f3;background:#14345277}",
  ".tafa-switch-tag i{width:6px;height:6px;border-radius:50%;background:var(--sw-accent);box-shadow:0 0 12px var(--sw-accent);display:inline-block}",
  ".tafa-switch-schematic{position:relative;display:flex;align-items:center;justify-content:center;min-height:132px;max-width:210px}",
  ".tafa-switch-circuit{position:absolute;left:6%;right:6%;height:1px;background:linear-gradient(90deg,transparent,#8baed17c,transparent);top:50%;z-index:0}",
  ".tafa-switch-circuit:after{content:'';position:absolute;inset:-1px 0;background:linear-gradient(90deg,transparent,var(--sw-accent),transparent);transform-origin:left;transform:scaleX(0);opacity:.2}",
  ".tafa-switch-card[data-result='confirmed'] .tafa-switch-circuit:after,.tafa-switch-card[data-result='demo'] .tafa-switch-circuit:after{animation:tafa-switch-trace .85s cubic-bezier(.17,.76,.21,1) both}",
  ".tafa-switch-node{position:absolute;top:calc(50% - 3px);width:6px;height:6px;z-index:2;border-radius:50%;background:#4d759b;box-shadow:0 0 0 2px #0b1c30}",
  ".tafa-switch-node[data-node='1']{left:8%}.tafa-switch-node[data-node='2']{left:50%}.tafa-switch-node[data-node='3']{right:8%}",
  ".tafa-switch-card[data-result='confirmed'] .tafa-switch-node,.tafa-switch-card[data-result='demo'] .tafa-switch-node{background:var(--sw-accent);box-shadow:0 0 12px var(--sw-accent),0 0 0 2px #0b1c30;transition:background .25s,box-shadow .25s}",
  ".tafa-switch-node[data-node='2']{transition-delay:.12s!important}.tafa-switch-node[data-node='3']{transition-delay:.22s!important}",
  ".tafa-switch-track{position:relative;z-index:4;width:132px;height:67px;border-radius:50px;border:1px solid #a0cae35c;background:linear-gradient(120deg,#0c233b,#17374e);box-shadow:inset 0 3px 15px #061426,inset 0 1px #ddf4ff18,0 8px 30px #0008;transition:border .45s,background .45s}",
  ".tafa-switch-card[data-mode='on'] .tafa-switch-track{border-color:#83e9e5a3;background:linear-gradient(115deg,#10334b,#166466)}",
  ".tafa-switch-track:before{content:'';position:absolute;inset:-11px;border-radius:99px;border:1px solid var(--sw-accent);opacity:.12;transition:opacity .5s}",
  ".tafa-switch-card[data-result='confirmed'] .tafa-switch-track:before,.tafa-switch-card[data-result='demo'] .tafa-switch-track:before{animation:tafa-switch-halo 1.3s ease-out both}",
  ".tafa-switch-thumb{position:absolute;top:7px;left:7px;width:51px;height:51px;border-radius:50%;display:grid;place-items:center;background:linear-gradient(145deg,#d1e7f5,#7899b8);box-shadow:0 2px 12px #030c1dbb,inset 0 2px 2px #fff8;transform:translateX(0);transition:transform .72s cubic-bezier(.15,.85,.24,1.18),background .45s,box-shadow .45s}",
  ".tafa-switch-card[data-mode='on'] .tafa-switch-thumb{transform:translateX(66px);background:linear-gradient(140deg,#edfffb,#57d8df);box-shadow:0 0 25px #56e6e082,0 2px 15px #021b23b3,inset 0 2px 2px #fff9}",
  ".tafa-switch-thumb ha-icon{color:#17334d;--mdc-icon-size:27px}",
  ".tafa-switch-track:after{content:'';position:absolute;left:14px;right:14px;top:50%;height:2px;border-top:1px dashed #bde9f444;transform:translateY(-50%)}",
  ".tafa-switch-track .tafa-switch-thumb{z-index:2}",
  ".tafa-switch-card[data-result='pending'] .tafa-switch-tag i{animation:tafa-switch-wait 1.1s ease-in-out infinite}",
  ".tafa-switch-card[data-result='timeout']{--sw-accent:#dfb77c}",
  "@keyframes tafa-switch-trace{0%{transform:scaleX(0);opacity:1}80%{transform:scaleX(1);opacity:1}100%{transform:scaleX(1);opacity:.25}}",
  "@keyframes tafa-switch-halo{0%{opacity:.8;transform:scale(.88)}100%{opacity:0;transform:scale(1.7)}}",
  "@keyframes tafa-switch-wait{0%,100%{opacity:.35}50%{opacity:1}}",
  "@media(max-width:500px){.tafa-switch-main{grid-template-columns:1fr;gap:16px}.tafa-switch-schematic{margin:auto;min-height:95px}.tafa-switch-top{gap:8px}}",
  "@media(prefers-reduced-motion:reduce){.tafa-switch-card *,.tafa-switch-card:before,.tafa-switch-card *:before,.tafa-switch-card *:after{animation:none!important;transition:none!important}}"
].join("\n");

const create=(tag,cls,text)=>{
  const node=document.createElement(tag);
  if(cls)node.className=cls;
  if(text!==undefined&&text!==null)node.textContent=String(text);
  return node;
};
const validEntity=id=>/^(?:light|switch|input_boolean)\.[a-z0-9_]+$/.test(String(id||""));
const allowedState=value=>value==="on"||value==="off";
const labelState=value=>value==="on"?"EIN":"AUS";

export function mountAmbientSwitch(root,card,data,onClose,options={}){
  if(!root||!card||!validEntity(data?.entity_id))return null;
  const id=String(data.entity_id),domain=id.split(".")[0];
  const expected=allowedState(data.requested_state)?data.requested_state:"";
  const before=allowedState(data.previous_state)?data.previous_state:"";
  const room=String(data.room||"").slice(0,48);
  const demo=data.demo===true;
  const started=Date.now();
  const style=create("style");style.textContent=SWITCH_STYLE;
  const panel=create("section","tafa-switch-card");panel.dataset.mode=before||"off";panel.dataset.result="pending";
  const top=create("div","tafa-switch-top"),titles=create("div");
  titles.append(create("div","tafa-switch-eyebrow","TAFA / SCHALTAUFTRAG"));
  const title=create("div","tafa-switch-title","Schalter");
  const subtitle=create("div","tafa-switch-subtitle");
  titles.append(title,subtitle);
  const close=create("button","tafa-switch-close","✕");close.type="button";close.setAttribute("aria-label","Infobox schließen");
  close.onclick=()=>onClose?.();
  top.append(titles,close);
  const main=create("div","tafa-switch-main"),info=create("div");
  const action=create("div","tafa-switch-action"),state=create("div","tafa-switch-state");
  info.append(action,state);
  const schematic=create("div","tafa-switch-schematic"),circuit=create("div","tafa-switch-circuit");
  schematic.append(circuit);
  for(let index=1;index<=3;index++){const dot=create("span","tafa-switch-node");dot.dataset.node=String(index);schematic.append(dot);}
  const track=create("div","tafa-switch-track"),thumb=create("div","tafa-switch-thumb"),icon=create("ha-icon");
  icon.setAttribute("icon",domain==="light"?"mdi:lightbulb-outline":domain==="input_boolean"?"mdi:toggle-switch-outline":"mdi:power");
  thumb.append(icon);track.append(thumb);schematic.append(track);main.append(info,schematic);
  const foot=create("div","tafa-switch-foot");
  const tag=create("span","tafa-switch-tag"),led=create("i"),status=create("span");
  tag.append(led,status);foot.append(tag);
  const details=create("span","tafa-switch-meta");
  foot.append(details);panel.append(top,main,foot);
  root.replaceChildren(style,panel);

  let done=false,timer=null,revealTimer=null,modeTimer=null,cleaned=false;
  const entrance=options.revealElement;
  const reducedMotion=window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches===true;
  let revealReady=!entrance||reducedMotion;
  const playConfirmation=()=>{
    if(cleaned||!revealReady||!done||!root.isConnected||panel.dataset.result!=="pending")return;
    // The parent card's materialization has finished: show the circuit
    // pulse while the switch remains in its old visual position.
    panel.dataset.result=demo?"demo":"confirmed";
    modeTimer=setTimeout(()=>{
      if(!cleaned&&root.isConnected)panel.dataset.mode=expected||"off";
    },180);
  };
  const finishReveal=()=>{
    if(cleaned||revealReady)return;
    revealReady=true;
    clearTimeout(revealTimer);revealTimer=null;
    entrance?.removeEventListener("animationend",onEntranceEnd);
    playConfirmation();
  };
  const onEntranceEnd=event=>{
    if(event.target===entrance&&event.animationName==="hz-info-panel-materialize")finishReveal();
  };
  if(entrance&&!reducedMotion){
    entrance.addEventListener("animationend",onEntranceEnd);
    // If WebView drops animationend, use the original show-time rather
    // than the (possibly late) dynamic-import time as the fallback.
    const readyAt=Number(options.readyAt);
    const fallbackAt=Number.isFinite(readyAt)&&readyAt>0?readyAt:Date.now()+1600;
    const hardStop=fallbackAt+1600;
    const fallback=()=>{
      if(cleaned||revealReady)return;
      const running=entrance.getAnimations?.().some(animation=>
        animation.effect?.target===entrance&&["pending","running"].includes(animation.playState));
      if(running&&Date.now()<hardStop){
        revealTimer=setTimeout(fallback,120);
        return;
      }
      finishReveal();
    };
    revealTimer=setTimeout(fallback,Math.max(0,fallbackAt-Date.now()));
  }
  const update=()=>{
    if(!root.isConnected){clearInterval(timer);timer=null;return;}
    const item=card.h?.states?.[id],live=item?.state||"unavailable";
    const friendly=String(item?.attributes?.friendly_name||id).slice(0,100);
    title.textContent=typeof data.profile_title==="string"?data.profile_title.slice(0,80):friendly;
    const part=domain==="light"?"Licht":domain==="switch"?"Schalter":"Helfer";
    subtitle.textContent=part+" · "+id+(room?" · Anzeige: "+room:"");
    const percentage=domain==="light"&&live==="on"&&Number.isFinite(Number(item?.attributes?.brightness))
      ?Math.max(0,Math.min(100,Math.round(Number(item.attributes.brightness)/255*100))):null;
    details.textContent=percentage!==null?"Helligkeit "+percentage+" %":"Live-Status aus Home Assistant";
    if(demo){
      if(!done){done=true;playConfirmation();}
      action.textContent="Vorschau · "+labelState(expected||"off");
      state.textContent="Nur eine Animation – kein Gerät wurde geschaltet.";
      status.textContent="DEMO";return;
    }
    if(!done&&expected&&live===expected){
      done=true;
      playConfirmation();
    }
    if(done){
      action.textContent=(domain==="light"?"Licht":"Schalter")+" "+(expected==="on"?"eingeschaltet":"ausgeschaltet");
      state.textContent="Zustand durch Home Assistant bestätigt.";
      status.textContent="BESTÄTIGT · "+labelState(expected);
    }else if(Date.now()-started>6500){
      panel.dataset.mode=allowedState(live)?live:(before||"off");
      panel.dataset.result="timeout";
      action.textContent="Schaltstatus nicht bestätigt";
      state.textContent=live==="unknown"||live==="unavailable"?"Gerät meldet keinen verfügbaren Zustand.":"Gemeldet: "+(allowedState(live)?labelState(live):"unbekannt");
      status.textContent="STATUS PRÜFEN";
      clearInterval(timer);timer=null;
    }else{
      action.textContent="Schalte "+(expected==="on"?"ein":"aus")+" …";
      state.textContent="Warte auf Bestätigung des Geräts.";
      status.textContent="WIRD AUSGEFÜHRT";
    }
  };
  update();
  timer=setInterval(update,350);
  return ()=>{
    cleaned=true;clearInterval(timer);clearTimeout(revealTimer);clearTimeout(modeTimer);
    entrance?.removeEventListener("animationend",onEntranceEnd);
    timer=null;revealTimer=null;modeTimer=null;close.onclick=null;
  };
}

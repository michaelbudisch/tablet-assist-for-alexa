/* TAFA Dashboard: automatic announcement recipients.
 * Discover Alexa announcers from the authenticated TAFA integration.
 * No speaker names, Alexa entity suffixes or HA room lists are hardcoded.
 */
// Notice cards are discovered from the automations that actually call TAFA.
// New event types require no frontend changes.
const t=(de,en)=>((navigator.language||"de").toLowerCase().startsWith("de")?de:en);
const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!=null)n.textContent=String(text);return n;};
const help=(cls,text)=>el("p",cls,text);
const style=`
.tafa-notices{display:grid;gap:14px;color:#eef6ff}
.tafa-notices *{box-sizing:border-box}
.tafa-notices .tn-card{border:1px solid #34465b;background:linear-gradient(145deg,#1c2938,#142231);border-radius:14px;padding:17px}
.tafa-notices .tn-top{display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap}
.tafa-notices h3{font-size:16px;line-height:1.4;margin:0;color:#eff8ff}
.tafa-notices p{font-size:12px;line-height:1.55;margin:6px 0;color:#a8c3d4}
.tafa-notices button{background:#23485a;color:#e9f9ff;border:1px solid #4d7a8d;border-radius:9px;padding:10px 13px;font:inherit;font-size:12px;cursor:pointer;min-height:40px}
.tafa-notices button:disabled{cursor:not-allowed;opacity:.45}
.tafa-notices button.tn-primary{background:#236c78;border-color:#369a9d;color:#f0fffb}
.tafa-notices .tn-list{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:9px;margin-top:12px}
.tafa-notices .tn-device{display:flex;align-items:flex-start;gap:9px;padding:10px 12px;border:1px solid #354b60;background:#192a3b;border-radius:10px;cursor:pointer;min-width:0}
.tafa-notices .tn-device:has(input:checked){border-color:#65c9cb;background:#19414b}
.tafa-notices input[type=checkbox]{accent-color:#6de2d0;width:17px;height:17px;flex:none;margin:2px 0}
.tafa-notices .tn-device strong{display:block;font-size:12px;overflow-wrap:anywhere}
.tafa-notices .tn-device small{display:block;margin-top:4px;font-size:11px;color:#a7bfd1;overflow-wrap:anywhere}
.tafa-notices .tn-controls{display:grid;grid-template-columns:repeat(3,minmax(130px,1fr));gap:10px;margin:14px 0 12px}
.tafa-notices .tn-controls label{display:grid;gap:5px;font-size:12px;color:#b3d0db}
.tafa-notices select,.tafa-notices input[type=time]{min-width:0;background:#10202f;color:#e4f4ff;border:1px solid #426073;border-radius:8px;padding:9px 10px;font:inherit}
.tafa-notices .tn-check{display:flex;align-items:center;gap:9px;font-size:13px}
.tafa-notices .tn-actions{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.tafa-notices .tn-status{font-size:12px;color:#a5d5d4;line-height:1.4}
.tafa-notices .tn-warning{color:#f1c88b}
.tafa-notices .tn-fail{color:#ffaaa3}
.tafa-notices .tn-history{display:grid;gap:7px;margin:10px 0 0;padding-left:18px;font-size:12px}
.tafa-notices .tn-history li{line-height:1.5;color:#c9dce9}
.tafa-notices .tn-history strong{color:#eafaff}
.tafa-notices .tn-history small{color:#9cc0d3}
.tafa-notices details>summary{cursor:pointer;font-size:13px;font-weight:650}
@media(max-width:480px){.tafa-notices .tn-controls{grid-template-columns:repeat(2,minmax(0,1fr))}.tafa-notices .tn-card{padding:12px}}
`;
function config(h,event){
  const raw=h.states?.["input_text.tafa_hinweis_"+event]?.state;
  try{
    const parsed=JSON.parse(raw);
    if(parsed&&typeof parsed==="object"&&!Array.isArray(parsed))return parsed;
  }catch{}
  return {enabled:false,rooms:[],start:"08:00",end:"21:00",priority:"Normal"};
}
function time(value,alt){return /^(?:[01]\d|2[0-3]):[0-5]\d$/.test(value||"")?value:alt;}
function discover(root,card,detail){
  root.replaceChildren();
  const css=el("style");css.textContent=style;root.append(css);
  const wrap=el("div","tafa-notices");root.append(wrap);
  const header=el("section","tn-card"),heading=el("div","tn-top");
  heading.append(el("h3",null,t("Automatische Hinweise · Alexa-Empfänger","Automatic notices · Alexa recipients")));
  const refresh=el("button",null,t("Geräte neu einlesen","Refresh devices"));
  const master=el("label","tn-check"),masterInput=el("input");
  masterInput.type="checkbox";masterInput.checked=card.h.states?.["input_boolean.tafa_automatische_hinweise"]?.state==="on";
  master.append(masterInput,el("span",null,t("Automatische Hinweise aktivieren","Enable automatic notices")));
  const status=el("span","tn-status");
  refresh.onclick=()=>{if(!root.isConnected)return;void mountNoticeSettings(card,root);};
  masterInput.onchange=async()=>{
    masterInput.disabled=true;
    try{
      await card.h.callService("input_boolean",masterInput.checked?"turn_on":"turn_off",
        {entity_id:"input_boolean.tafa_automatische_hinweise"});
      status.textContent=t("Hauptschalter gespeichert","Master setting saved");
    }catch(err){
      masterInput.checked=!masterInput.checked;
      status.textContent=t("Speichern fehlgeschlagen: ","Saving failed: ")+String(err.message||err);
    }finally{masterInput.disabled=false;}
  };
  heading.append(refresh);header.append(heading,master,
    help("",t("Automationen mit TAFA-Hinweisaktionen erscheinen automatisch. Neue Alexa-Geräte sind zunächst nicht ausgewählt; Ruhezeiten und Bitte nicht stören werden beim Senden geprüft.","Automations using TAFA notices appear automatically. Newly discovered Alexa devices are not opted in; quiet hours and Do Not Disturb are respected.")),status);
  wrap.append(header);
  const available=Array.isArray(detail.targets)?detail.targets:[];
  if(!available.length)wrap.append(help("tn-warning",t("Keine Alexa-Durchsagegeräte in Home Assistant gefunden. Bitte zuerst eine Alexa-Integration mit Durchsage-Entitäten einrichten.","No Alexa announcement devices found in Home Assistant. Set up an Alexa integration providing announcement entities first.")));
  const notices=Array.isArray(detail.notices)?detail.notices:[];
  if(!notices.length)wrap.append(help("tn-warning",t("Keine mit TAFA-Hinweisen verknüpfte HA-Automation gefunden. Lege eine Automation an, die script.tafa_automatischer_hinweis mit einem festen Ereignisschlüssel aufruft.","No HA automation linked to TAFA notices was found. Create an automation calling script.tafa_automatischer_hinweis with a literal event key.")));
  for(const notice of notices){
    const event=notice.event;
    const conf={...config(card.h,event),...(detail.settings?.[event]||{})};
    const item=el("section","tn-card");item.dataset.tafaEvent=event;
    const head=el("div","tn-top");head.append(el("h3",null,notice.name||event));
    const linked=el("a",null,t("Automation bearbeiten","Edit automation"));
    linked.href=notice.automation_id?"/config/automation/edit/"+encodeURIComponent(notice.automation_id):"#";
    linked.target="_blank";linked.rel="noopener noreferrer";
    linked.style.cssText="font-size:11px;color:#79d5dc;text-decoration:underline";
    if(!notice.automation_id){linked.removeAttribute("href");linked.style.opacity=".5";}
    const meta=el("small",null,event+" · "+(notice.enabled?t("Automation aktiv","Automation enabled"):t("Automation deaktiviert","Automation disabled")));
    meta.style.cssText="color:#9ac1cc;font-size:11px;line-height:1.4";
    head.append(meta,linked);
    const enabled=el("label","tn-check"),box=el("input");box.type="checkbox";box.checked=conf.enabled===true;
    enabled.append(box,el("span",null,t("Einschalten","Enabled")));head.append(enabled);item.append(head);
    const controls=el("div","tn-controls");
    const from=el("input");from.type="time";from.value=time(conf.start,"08:00");
    const until=el("input");until.type="time";until.value=time(conf.end,"21:00");
    const priority=el("select");
    for(const [value,label] of [["Normal",t("Normal","Normal")],["Hoch",t("Hoch","High")]]){
      const o=el("option",null,label);o.value=value;priority.append(o);
    }
    priority.value=conf.priority==="Hoch"?"Hoch":"Normal";
    for(const [label,field] of [[t("Von","From"),from],[t("Bis","Until"),until],[t("Priorität","Priority"),priority]]){
      const l=el("label",null,label);l.append(field);controls.append(l);
    }
    item.append(controls,help("",t("Alexa-Zielgeräte auswählen:","Select announcement devices:")));
    const grid=el("div","tn-list");
    const selection=new Set(detail.selected?.[event]||[]);
    for(const device of available){
      const label=el("label","tn-device");
      const checkbox=el("input");checkbox.type="checkbox";checkbox.value=device.entity_id;checkbox.checked=selection.has(device.entity_id);
      const info=el("div"),title=el("strong",null,device.name||device.entity_id);
      const subtitle=el("small",null,[device.area_name,
        device.available?t("Erreichbar","Available"):t("Offline","Offline"),
        device.dnd_active?t("Bitte nicht stören aktiv","Do not disturb active"):null,
        device.quiet_active?t("Ruhezeit aktiv","Quiet hours active"):null,
        !device.quiet_entity?t("Kein eigener Ruheplan","No dedicated quiet schedule"):null
      ].filter(Boolean).join(" · "));
      info.append(title,subtitle);label.append(checkbox,info);grid.append(label);
    }
    item.append(grid);
    const actions=el("div","tn-actions"),save=el("button","tn-primary",t("Einstellungen speichern","Save settings")),message=el("span","tn-status");
    // New event keys are stored directly in the TAFA integration options.
    // The legacy input_text helper is optional and only synchronized when present.
    save.onclick=async()=>{
      const targets=[...grid.querySelectorAll("input:checked")].map(x=>x.value);
      if(box.checked&&!targets.length){
        message.classList.add("tn-warning");
        message.textContent=t("Bitte mindestens ein Alexa-Ziel auswählen oder den Hinweis deaktivieren.","Select at least one Alexa or disable this notice.");
        return;
      }
      save.disabled=true;message.classList.remove("tn-fail","tn-warning");message.textContent=t("Speichere …","Saving …");
      try{
        // Store Alexa selection first; enabling the notice only happens if
        // its recipients have been accepted by the integration.
        const settings={enabled:box.checked,start:from.value,end:until.value,priority:priority.value};
        const helper="input_text.tafa_hinweis_"+event;
        const hasLegacy=Boolean(card.h.states?.[helper]);
        const legacyJson=hasLegacy?JSON.stringify({...config(card.h,event),...settings}):"";
        if(legacyJson.length>255)throw new Error("Home Assistant helper would exceed 255 characters");
        await card.h.callWS({type:"tablet_assist_for_alexa/automatic_notice_targets",
          action:"save",event,targets,settings});
        if(hasLegacy)await card.h.callService("input_text","set_value",{
          entity_id:helper,value:legacyJson});
        message.textContent=t("Gespeichert · ","Saved · ")+targets.length+
          t(" Alexa-Ziele"," Alexa targets");
      }catch(error){
        message.classList.add("tn-fail");
        message.textContent=t("Speichern fehlgeschlagen: ","Save failed: ")+String(error.message||error);
      }finally{save.disabled=false;}
    };
    const test=el("button",null,t("Testansage senden","Send test announcement"));
    test.onclick=async()=>{
      if(!window.confirm(t("Eine hörbare TAFA-Testansage an die aktuell gespeicherten Alexa-Empfänger senden?",
        "Send an audible TAFA test to the currently saved Alexa recipients?")))return;
      test.disabled=true;
      message.classList.remove("tn-fail","tn-warning");
      message.textContent=t("Testansage wird übergeben …","Submitting test announcement …");
      try{
        const outcome=await card.h.callWS({
          type:"tablet_assist_for_alexa/automatic_notice_targets",action:"test",event});
        message.textContent=outcome?.accepted_by_ha
          ?t("Test an Home Assistant übergeben – Wiedergabe noch nicht bestätigt.",
              "Test accepted by Home Assistant – playback is not confirmed.")
          :t("Test nicht bestätigt","Test not confirmed");
      }catch(error){
        message.classList.add("tn-fail");
        message.textContent=t("Test fehlgeschlagen: ","Test failed: ")+String(error.message||error);
      }finally{test.disabled=false;}
    };
    actions.append(save,test,message);item.append(actions);wrap.append(item);
  }

  // Read-only, ephemeral service handoff history. These entries do not
  // contain notification text and are not Alexa device playback receipts.
  const history=Array.isArray(detail.history?.items)?detail.history.items.slice(0,24):[];
  const panel=el("details","tn-card");
  panel.append(el("summary",null,t("Letzte Zustellversuche","Recent notification attempts")));
  panel.append(help("",t("Nur TAFA-Durchsageaufträge, maximal 24 Stunden. „An HA übergeben“ bedeutet nicht, dass Alexa den Ton abgespielt hat. Direkte ältere HA-Skripte sind nicht enthalten.",
    "Only TAFA announcement service calls, up to 24 hours. 'Accepted by HA' does not confirm Alexa playback. Legacy direct HA scripts are not included.")));
  if(!history.length)panel.append(help("tn-warning",t("Noch keine protokollierten Durchsageaufträge.","No recorded announcement service calls yet.")));
  else {
    const list=el("ol","tn-history");
    for(const row of history){
      if(!row||typeof row!=="object")continue;
      const state=row.status==="accepted"?t("An HA übergeben","Accepted by HA"):
        row.status==="rejected"?t("Abgewiesen","Rejected"):t("Fehlgeschlagen","Failed");
      const line=el("li");
      line.append(el("strong",null,state+" · "+String(row.event||"manual")+
        (row.kind==="test"?t(" (Test)"," (test)"):"")));
      line.append(el("small",null," · "+String(row.at||"").replace("T"," ").slice(0,19)+
        " · "+String(row.target_count??0)+" "+t("Ziele","targets")+
        " · "+String(row.duration_ms??0)+" ms · "+String(row.stage||"")));
      list.append(line);
    }
    panel.append(list);
  }
  wrap.append(panel);
}
export async function mountNoticeSettings(card,root){
  if(!root||!root.isConnected)return;
  const token=(card._noticeMountToken=(card._noticeMountToken||0)+1);
  root.textContent=t("Alexa-Durchsagegeräte werden aus Home Assistant ermittelt …","Discovering Alexa announcement devices …");
  try{
    const details=await card.h.callWS({type:"tablet_assist_for_alexa/automatic_notice_targets",action:"list"});
    if(!root.isConnected||card._noticeMountToken!==token)return;
    discover(root,card,details||{});
  }catch(error){
    if(!root.isConnected||card._noticeMountToken!==token)return;
    root.replaceChildren(help("tn-fail",t("Empfängerliste konnte nicht geladen werden. Für Änderungen ist ein HA-Administratorkonto erforderlich: ","Unable to load targets. An HA administrator account is required to change these settings: ")+String(error.message||error)));
  }
}

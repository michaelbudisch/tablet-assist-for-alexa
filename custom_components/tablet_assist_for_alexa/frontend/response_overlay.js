import {subscribeTafaVisual} from './visual_client.js?v=0.5.2';
/* TAFA shared visual response layer. No browser microphone. */
const HEAT=["vorlauf","ruecklauf","spreizung"], ENERGY=["netz","solar","preis","netzheute","solarheute"], HEATPUMP=["waermepumpe","wpheute","wpkosten"];
const LABELS={vorlauf:"Vorlauf",ruecklauf:"Rücklauf",spreizung:"Spreizung",preis:"Strompreis",guenstig:"Günstigster Tarif",netz:"Netzleistung",solar:"PV-Leistung",prognose:"PV-Prognose",solarheute:"PV heute",netzheute:"Netzbezug heute",einspeisungheute:"Einspeisung heute",waermepumpe:"Wärmepumpe",wpheute:"Wärmepumpe heute",wpkosten:"Wärmepumpenkosten",heizoel:"Heizöl",oelverbrauch:"Heizölverbrauch",waschmaschine:"Waschmaschine",waschenergie:"Waschverbrauch",waschkosten:"Waschkosten",kuehlschrank:"Kühlschrank",kuehlschrankheute:"Kühlschrank heute",weather:"Wetter",shopping:"Einkaufsliste"};
const DETAIL_ICONS={vorlauf:"mdi:thermometer",ruecklauf:"mdi:thermometer",spreizung:"mdi:thermometer-lines",preis:"mdi:currency-eur",netz:"mdi:transmission-tower",solar:"mdi:solar-power",solarheute:"mdi:solar-power",netzheute:"mdi:transmission-tower",einspeisungheute:"mdi:transmission-tower",waermepumpe:"mdi:heat-pump",wpheute:"mdi:heat-pump",wpkosten:"mdi:currency-eur",heizoel:"mdi:barrel",oelverbrauch:"mdi:barrel",waschmaschine:"mdi:washing-machine",waschenergie:"mdi:washing-machine",waschkosten:"mdi:currency-eur",kuehlschrank:"mdi:fridge-outline",kuehlschrankheute:"mdi:fridge-outline"};
const DETAIL_TONES={vorlauf:"heat",ruecklauf:"heat",spreizung:"heat",heizoel:"heat",oelverbrauch:"heat",waermepumpe:"heat",wpheute:"heat",solar:"solar",solarheute:"solar",einspeisungheute:"solar",preis:"price",wpkosten:"price",waschkosten:"price",netz:"power",netzheute:"power",waschmaschine:"power",waschenergie:"power",kuehlschrank:"power",kuehlschrankheute:"power"};
const TITLES={vorlauf:"Heizung",ruecklauf:"Heizung",spreizung:"Heizung",netz:"Energie",solar:"Energie",preis:"Strompreis",waermepumpe:"Wärmepumpe",shopping:"Einkaufsliste",weather:"Wetter",search:"Internetsuche",knowledge:"Wissen"};
const DEFAULT={captions:true,houseCards:true,knowledge:true,knowledgeMedia:false,contextNav:true,returnTarget:"previous",returnSeconds:20,infoSeconds:30,search:true};
function el(tag,text,klass){const n=document.createElement(tag);if(klass)n.className=klass;if(text!==undefined&&text!==null)n.textContent=String(text);return n;}
function validLink(raw){try{const u=new URL(raw);if(u.protocol!=="https:"||u.username||u.password)return null;return u.href;}catch{return null;}}
function numberText(st){if(!st||["unknown","unavailable","none",""].includes(String(st.state)))return null;const n=Number(st.state);const v=Number.isFinite(n)?new Intl.NumberFormat("de-DE",{maximumFractionDigits:2}).format(n):String(st.state);return v+(st.attributes?.unit_of_measurement?" "+st.attributes.unit_of_measurement:"");}
function publicSubject(question){
  const q=String(question||"").trim().replace(/^(?:hey\s+)?(?:jarvis|tafa)[,:\s]+/i,"");
  if(/\b(?:mein|meine|meiner|unsere|unser|zuhause|adresse|telefon|passwort|konto|kind|familie)\b/i.test(q))return "";
  const m=/^(?:wer|was)\s+(?:ist|war|sind)\s+(?:(?:ein|eine|der|die|das)\s+)?(.{3,75}?)[?.!]?$/i.exec(q);
  return m?m[1].trim().replace(/[?.!]+$/,""):"";
}
export class TafaResponseOverlay extends HTMLElement {
  constructor(){
    super();this.attachShadow({mode:"open"});this.settings={...DEFAULT};this._hass=null;this._unsubscribe=null;this._subscribePending=false;this._subscriptionConnection=null;this._generation=0;this._timer=null;this._last=null;this._options={};this._searchBusy=false;
  }
  connectedCallback(){this.subscribe();}
  disconnectedCallback(){this._unsubscribe?.();this._unsubscribe=null;this._subscriptionConnection=null;this._subscribePending=false;clearTimeout(this._timer);}
  set hass(value){
    if(this._hass?.connection!==value?.connection){
      this._unsubscribe?.();this._unsubscribe=null;
      this._subscriptionConnection=null;this._subscribePending=false;
    }
    this._hass=value;this.subscribe();if(this._last)this.updateValues();
  }
  get hass(){return this._hass;}
  set options(value){this._options=value||{};this.settings={...DEFAULT,...(value?.presentation||value?.settings||{})};}
  subscribe(){
    const conn=this._hass?.connection;
    if(this._unsubscribe||this._subscribePending||!this.isConnected||!conn||!this._owner)return;
    this._subscribePending=true;this._subscriptionConnection=conn;
    const binding=this._owner?._tafaLocalVoice?.status||null;
    Promise.resolve(subscribeTafaVisual(this._hass,data=>this.receive(data),{binding}))
      .then(unsubscribe=>{
        if(this._subscriptionConnection===conn)this._subscribePending=false;
        if(this.isConnected&&this._subscriptionConnection===conn)this._unsubscribe=unsubscribe;
        else unsubscribe?.();
      })
      .catch(err=>{
        if(this._subscriptionConnection===conn){
          this._subscribePending=false;this._unsubscribe=null;
        }
        console.debug("TAFA: gerätebezogener Visualstream nicht verfügbar",err);
      });
  }
  receive(data){
    if(!data||typeof data!=="object")return;
    const wanted=data.user_id,owner=this._hass?.user?.id;
    if(wanted&&owner&&wanted!==owner)return;
    if(!String(data.reply||"").trim())return;
    const topic=String(data.topic||"knowledge");
    const metric=(data.sources&&Object.hasOwn(data.sources,topic))||["vorlauf","ruecklauf","spreizung"].includes(topic);
    this._last={...data,topic:metric?topic:topic};
    this.show();
    if(topic==="search"&&Number.isInteger(data.selected_index)&&data.selected_index>=0
        &&Array.isArray(data.results)&&!data.article){
      void this.selectResult(data.selected_index);
    }
    if(this.settings.contextNav&&metric&&topic!=="sensor_custom"&&typeof this._options.onNavigate==="function"){
      try{this._options.onNavigate(topic);}catch{}
    }
    if(this.settings.knowledgeMedia&&topic==="knowledge")void this.wiki(data.question);
  }
  show(){
    this._generation++;this.render();clearTimeout(this._timer);
    // Search sessions remain on the backend; only the visible card expires.
    const incoming=Number(this._last?.seconds);
    const configured=Number(this.settings.infoSeconds);
    const seconds=Number.isFinite(incoming)&&incoming>=5&&incoming<=180?incoming:
      Number.isFinite(configured)&&configured>=5&&configured<=180?configured:30;
    this._timer=setTimeout(()=>this.close(),seconds*1000);
  }
  close(){this._last=null;this._generation++;clearTimeout(this._timer);this.shadowRoot.replaceChildren();}
  setLive(hass){this._hass=hass;if(this._last)this.updateValues();}
  updateValues(){
    const d=this._last;if(!d||!this._hass)return;
    for(const item of this.shadowRoot.querySelectorAll("[data-source]")){
      const id=d.sources?.[item.dataset.source]||this.sourceFromBindings(item.dataset.source);
      const val=numberText(this._hass.states?.[id]);item.textContent=val||"Keine Daten";
    }
  }
  sourceFromBindings(key){
    const b=this._options.bindings||{};
    const role={vorlauf:"heating_temperature",ruecklauf:"heating_temperature",spreizung:"heating_temperature",preis:"price",netz:"grid_power",solar:"solar_power",waermepumpe:"heatpump_power",heizoel:"fuel_volume",waschmaschine:"appliance_power",shopping:"shopping_lists"}[key];
    const rows=b[role]||[];return Array.isArray(rows)?rows[key==="ruecklauf"?1:key==="spreizung"?2:0]:null;
  }
  presentationCategory(topic){return TITLES[topic]||LABELS[topic]||"TAFA Antwort";}
  metrics(topic){
    const group=topic==="sensor_custom"?["sensor_custom","sensor_secondary"]:HEAT.includes(topic)?HEAT:ENERGY.includes(topic)?ENERGY:HEATPUMP.includes(topic)?HEATPUMP:[topic];
    const sources=this._last?.sources||{};
    return group.filter(k=>sources[k]||this.sourceFromBindings(k)).slice(0,6);
  }
  async wiki(question){
    const subject=publicSubject(question);if(!subject)return;
    const stamp=this._generation;
    try{
      const u=new URL("https://de.wikipedia.org/w/api.php");
      u.search=new URLSearchParams({action:"query",format:"json",formatversion:"2",origin:"*",prop:"extracts|pageimages|info|pageprops",inprop:"url",exintro:"1",explaintext:"1",exchars:"550",piprop:"thumbnail",pithumbsize:"420",titles:subject,redirects:"1"}).toString();
      const response=await fetch(u.href,{credentials:"omit",referrerPolicy:"no-referrer"});
      if(!response.ok)return;
      const json=await response.json();const p=json?.query?.pages?.[0];
      if(stamp!==this._generation||p?.missing||p?.pageprops?.disambiguation!==undefined||!p?.extract)return;
      this._last.wiki={title:String(p.title).slice(0,100),extract:String(p.extract).slice(0,550),url:validLink(p.fullurl),image:validLink(p.thumbnail?.source)};
      this.render();
    }catch{}
  }
  async search(query){
    if(!this._hass?.callWS||this._searchBusy)return;
    const term=String(query||"").trim().slice(0,160);
    if(!term)return;
    this._searchBusy=true;this._last={question:term,reply:"Suche läuft …",topic:"search",sources:{}};this.show();
    try{
      const results=await this._hass.callWS({type:"tablet_assist_for_alexa/search",query:term});
      this._last={question:term,reply:results?.message||"Suchergebnisse",topic:"search",results:results?.results||[],sources:{}};
      this.show();
    }catch{this._last={question:term,reply:"Internetsuche nicht eingerichtet oder momentan nicht erreichbar. SearXNG ist eine optionale Erweiterung.",topic:"search",sources:{}};this.show();}
    finally{this._searchBusy=false;}
  }
  async selectResult(index){
    const data=this._last;
    if(data?.topic!=="search"||!Array.isArray(data.results)||!Number.isInteger(index)
       ||index<0||index>=data.results.length)return;
    const row=data.results[index],url=validLink(row?.url);
    if(!url){data.articleError="Der Treffer hat keine gültige HTTPS-Quelle.";return this.render();}
    data.selected_index=index;data.article=null;data.articleError=null;data.readerLoading=true;
    this.show();
    try{
      if(!this._hass?.callWS)throw Error("HA nicht verbunden");
      const article=await this._hass.callWS({type:"tablet_assist_for_alexa/article_read",url});
      if(this._last!==data||data.selected_index!==index)return;
      if(article?.error)data.articleError=String(article.error).slice(0,220);
      else if(article?.recipe||article?.text)data.article=article;
      else data.articleError="Die Quelle enthält keinen lesbaren Artikel.";
    }catch{
      if(this._last===data)data.articleError="Artikel momentan nicht abrufbar. Der Suchauszug bleibt verfügbar.";
    }finally{
      if(this._last===data&&data.selected_index===index){data.readerLoading=false;this.show();}
    }
  }
  backToResults(){
    const data=this._last;if(data?.topic!=="search")return;
    data.selected_index=-1;data.readerLoading=false;data.article=null;data.articleError=null;this.show();
  }
  render(){
    const data=this._last;if(!data||!this.isConnected)return;
    const root=this.shadowRoot;root.replaceChildren();
    const css=el("style");css.textContent=":host{position:fixed;inset:0;z-index:10020;display:grid;place-items:center;padding:16px;box-sizing:border-box;pointer-events:none;color:#edf7fa;font:14px/1.45 Inter,Roboto,Arial,sans-serif}.veil{position:absolute;inset:0;background:#020a14a6;pointer-events:auto}.dialog{position:relative;z-index:1;width:min(650px,100%);max-height:min(85vh,790px);overflow:auto;pointer-events:auto;background:#142031;border:1px solid #36566c;border-radius:18px;padding:22px;box-shadow:0 20px 70px #000b}.head{display:flex;align-items:center;justify-content:space-between;gap:12px}.pill{font-size:11px;letter-spacing:.09em;color:#66dfcf;font-weight:750}.title{font-size:22px;font-weight:700;margin:6px 0 12px}.reply{font-size:15px;line-height:1.5;white-space:pre-wrap}.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(165px,1fr));gap:9px;margin-top:16px}.metric{--metric-accent:#86d9ed;display:flex;align-items:center;gap:10px;min-width:0;min-height:62px;padding:11px 12px;background:linear-gradient(140deg,#1a3b53,#112738);border:1px solid #47708a;border-radius:12px;box-shadow:inset 0 1px #d0f0ff12}.metric[data-tone=solar]{--metric-accent:#eac67d}.metric[data-tone=heat]{--metric-accent:#efa989}.metric[data-tone=price]{--metric-accent:#9dd9b8}.metric[data-tone=power]{--metric-accent:#88c7f5}.metric-icon{display:grid;place-items:center;flex:none;width:33px;height:33px;color:var(--metric-accent);background:color-mix(in srgb,var(--metric-accent) 12%,transparent);border-radius:9px}.metric-icon ha-icon{--mdc-icon-size:19px}.metric-copy{display:flex;flex-direction:column;gap:3px;min-width:0}.metric small{color:#afcada;font-size:11px;display:block;line-height:1.15}.metric strong{font-size:16px;display:block;line-height:1.25;color:#f0f9ff;letter-spacing:-.02em;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}.primary-metric{margin:13px 0 9px;padding:14px 17px 16px;border:1px solid #6badc4;border-radius:15px;background:linear-gradient(125deg,#214960,#102c41);box-shadow:inset 0 1px #dbf7ff26,0 0 26px #45b8d313}.primary-kicker{font-size:10px;letter-spacing:.13em;text-transform:uppercase;font-weight:700;color:#9bd5e5}.primary-label{display:flex;gap:9px;align-items:center;margin-top:5px;color:#cae6f1;font-size:12px}.primary-label ha-icon{--mdc-icon-size:19px;color:#7cd9ea}.primary-value{display:block;margin-top:5px;font-size:clamp(36px,5.8vw,51px);font-weight:760;line-height:1.12;letter-spacing:-.045em;font-variant-numeric:tabular-nums;color:#f5fcff;overflow-wrap:anywhere;text-shadow:0 0 20px #67d6ee28}.reply.primary-answer{font-size:13px;color:#b5cadb;line-height:1.4}.metrics-hint{margin:12px 0 7px;color:#9ebccf;font-size:10px;font-weight:680;letter-spacing:.1em;text-transform:uppercase}.metrics{display:flex;flex-wrap:nowrap;overflow-x:auto;overflow-y:hidden;max-width:100%;gap:8px;margin-top:0;padding:2px 2px 9px;-webkit-overflow-scrolling:touch;overscroll-behavior-x:contain;scrollbar-width:thin;scrollbar-color:#6b9dc05e transparent}.metric{flex:0 0 146px;min-height:48px;gap:8px;padding:8px 9px;opacity:.84;border-color:#45687c;background:linear-gradient(140deg,#1b394d,#10263a)}.metric-icon{width:26px;height:26px;border-radius:7px}.metric-icon ha-icon{--mdc-icon-size:16px}.metric small{font-size:10px}.metric strong{font-size:13px;font-weight:580}@media(max-width:540px){.primary-metric{padding:12px 14px}.primary-value{font-size:clamp(33px,9vw,46px)}.metric{flex:0 0 132px;min-height:44px;padding:7px}.metrics{display:flex;flex-wrap:nowrap}}.actions{display:flex;gap:9px;flex-wrap:wrap;margin-top:18px}.actions button,.actions a,form button{border:1px solid #3a786e;background:#23584f;color:#f0fffc;border-radius:10px;padding:9px 12px;font:inherit;text-decoration:none;cursor:pointer}.muted{color:#a8c2cc;font-size:12px;margin-top:14px}.result{padding:12px 0;border-bottom:1px solid #2e495a}.result a{color:#8debdc;font-weight:700;overflow-wrap:anywhere}.result p{margin:5px 0;font-size:12px;color:#b5cbd7}.result-heading{display:flex;align-items:flex-start;gap:10px}.result-number{display:grid;place-items:center;min-width:30px;height:30px;background:#276d67;color:#fff;border-radius:8px}.search-prompt{padding:11px 13px;border:1px solid #385d6c;border-radius:11px;color:#aaf1df}.search-results{display:grid;gap:11px;margin-top:14px}.search-results button{padding:9px 12px;border:1px solid #3a786e;background:#23584f;color:#fff;border-radius:9px;font:inherit;cursor:pointer}.article-title{font-size:18px;margin:4px 0}.article-summary{line-height:1.55}.article-text{white-space:pre-wrap;font-size:13px;line-height:1.55}.recipe{border:1px solid #395b6c;border-radius:13px;padding:12px;background:#1b2b3b}.recipe h3{margin:0}.recipe h4{margin:12px 0 5px}.recipe li{margin:5px 0}.wiki{display:flex;gap:14px;margin-top:15px}.wiki img{max-width:36%;max-height:185px;object-fit:contain;border-radius:10px}.search{display:flex;gap:8px;margin-top:12px}.search input{flex:1;min-width:0;padding:10px;background:#101a28;color:#fff;border:1px solid #527381;border-radius:9px}@media(max-width:540px){.dialog{padding:15px}.wiki{display:block}.wiki img{max-width:100%;max-height:155px}}";
    const veil=el("div",null,"veil");veil.onclick=()=>this.close();root.append(css,veil);
    const dialog=el("section",null,"dialog");dialog.setAttribute("role","dialog");dialog.setAttribute("aria-label","TAFA Antwort");const head=el("div",null,"head");head.append(el("span","TAFA · "+(this.metrics(data.topic).length?"LIVE · HOME ASSISTANT":data.topic==="search"?"INTERNET":"WISSEN"),"pill"));
    const close=el("button","✕");close.type="button";close.title="Schließen";close.onclick=()=>this.close();head.append(close);dialog.append(head,el("h2",typeof data.profile_title==="string"?data.profile_title:this.presentationCategory(data.topic),"title"));
    if(this.settings.captions)dialog.append(el("p",data.question,"muted"));
    if(this.settings.houseCards){
      const metrics=this.metrics(data.topic);
      const primaryKey=metrics.includes(data.topic)?data.topic:null;
      if(primaryKey){
        const hero=el("section",null,"primary-metric");
        hero.append(el("div","ABGEFRAGTER MESSWERT","primary-kicker"));
        const label=el("div",null,"primary-label"),icon=el("ha-icon");
        icon.setAttribute("icon",DETAIL_ICONS[primaryKey]||"mdi:gauge");
        label.append(icon,el("span",data.primary_label||LABELS[primaryKey]||primaryKey));
        const value=el("strong","Keine Daten","primary-value");value.dataset.source=primaryKey;
        hero.append(label,value);dialog.append(hero);
      }
      dialog.append(el("div",data.reply,primaryKey?"reply primary-answer":"reply"));
      const extras=data.show_secondary===false?[]:metrics.filter(key=>key!==primaryKey);
      if(extras.length){
        dialog.append(el("div","Weitere Messwerte · seitlich wischen","metrics-hint"));
        const grid=el("div",null,"metrics");
        grid.tabIndex=0;grid.setAttribute("aria-label","Weitere Messwerte, horizontal scrollen");
        for(const key of extras){
          const item=el("div",null,"metric");item.dataset.tone=DETAIL_TONES[key]||"default";
          const icon=el("span",null,"metric-icon"),glyph=el("ha-icon");
          glyph.setAttribute("icon",DETAIL_ICONS[key]||"mdi:gauge");icon.append(glyph);
          const copy=el("span",null,"metric-copy");copy.append(el("small",key==="sensor_secondary"?data.secondary_label||"Zusatzwert":LABELS[key]||key));
          const strong=el("strong","Keine Daten");strong.dataset.source=key;copy.append(strong);
          item.append(icon,copy);grid.append(item);
        }
        dialog.append(grid);
      }
    }else dialog.append(el("div",data.reply,"reply"));
    if(data.topic==="search"&&Array.isArray(data.results)){
      const selected=Number.isInteger(data.selected_index)?data.selected_index:-1;
      const results=el("section",null,"search-results");
      if(selected>=0&&selected<data.results.length){
        const back=el("button","‹ Zurück zu den Treffern");
        back.type="button";back.onclick=()=>this.backToResults();results.append(back);
        const row=data.results[selected];
        results.append(el("h3","Treffer "+(selected+1)+": "+String(row.title||"Artikel").slice(0,170),"article-title"));
        if(data.readerLoading)results.append(el("p","Artikel wird sicher im Lesemodus geladen …","muted"));
        else if(data.articleError){results.append(el("p",data.articleError,"muted"));if(row.snippet)results.append(el("p",String(row.snippet).slice(0,400)));}
        else if(data.article){
          const article=data.article;
          results.append(el("small","LESEMODUS · EXTRAHIERTER WEBTEXT","pill"));
          if(article.summary)results.append(el("p",String(article.summary).slice(0,1100),"article-summary"));
          const recipe=article.recipe;
          if(recipe&&(Array.isArray(recipe.ingredients)||Array.isArray(recipe.steps))){
            const box=el("section",null,"recipe");
            box.append(el("h3",String(recipe.name||"Rezept").slice(0,160)));
            if(recipe.yield)box.append(el("p","Menge/Portionen: "+String(recipe.yield).slice(0,80),"muted"));
            if(Array.isArray(recipe.ingredients)&&recipe.ingredients.length){
              box.append(el("h4","Zutaten"));
              const ul=el("ul");for(const ingredient of recipe.ingredients.slice(0,35))ul.append(el("li",String(ingredient).slice(0,230)));box.append(ul);
            }
            if(Array.isArray(recipe.steps)&&recipe.steps.length){
              box.append(el("h4","Zubereitung"));
              const ol=el("ol");for(const step of recipe.steps.slice(0,18))ol.append(el("li",String(step).slice(0,700)));box.append(ol);
            }
            results.append(box);
          }
          if(article.text){
            const details=el("details");details.append(el("summary","Ausgelesenen Artikeltext anzeigen"),el("p",String(article.text).slice(0,10000),"article-text"));results.append(details);
          }
          results.append(el("small","Die Angaben stammen von der geöffneten Quelle; fehlende Zutaten oder Schritte werden nicht erfunden.","muted"));
        }
        const safe=validLink(row.url);
        if(safe){const a=el("a","Originalquelle (extern)");a.href=safe;a.target="_blank";a.rel="noopener noreferrer";results.append(a);}
      }else{
        if(data.results.length)results.append(el("p","Welchen Treffer soll ich öffnen? Sage zum Beispiel: „Öffne Nummer eins“. Oder tippe unten auf einen Treffer.","search-prompt"));
        for(const [index,entry] of data.results.slice(0,10).entries()){
          const url=validLink(entry.url);if(!url)continue;
          const item=el("div",null,"result"),head=el("div",null,"result-heading");
          head.append(el("strong",String(index+1),"result-number"),el("strong",String(entry.title||url).slice(0,170)));
          item.append(head);if(entry.snippet)item.append(el("p",String(entry.snippet).slice(0,300)));
          const b=el("button","Treffer "+(index+1)+" im Dashboard öffnen");b.type="button";b.onclick=()=>void this.selectResult(index);item.append(b);
          results.append(item);
        }
      }
      dialog.append(results);
    }
    if(data.wiki&&this.settings.knowledge){const card=el("section",null,"wiki");if(data.wiki.image){const img=el("img");img.src=data.wiki.image;img.alt=data.wiki.title;card.append(img);}const p=el("div");p.append(el("strong",data.wiki.title),el("p",data.wiki.extract,"muted"));if(data.wiki.url){const a=el("a","Wikipedia-Artikel");a.href=data.wiki.url;a.target="_blank";a.rel="noopener noreferrer";p.append(a);}card.append(p);dialog.append(card);}
    const actions=el("div",null,"actions");
    if(data.topic!=="sensor_custom"&&this.metrics(data.topic).length&&typeof this._options.onNavigate==="function"){const b=el("button","Passende Hausansicht öffnen");b.onclick=()=>{this._options.onNavigate(data.topic);this.close();};actions.append(b);}
    if(data.topic==="search"&&this.settings.search){const form=el("form",null,"search");const input=el("input");input.type="search";input.placeholder="Im Internet suchen";input.maxLength=160;const btn=el("button","Suchen");form.append(input,btn);form.onsubmit=e=>{e.preventDefault();void this.search(input.value)};dialog.append(form);}
    const more=el("button","Länger anzeigen");more.onclick=()=>{clearTimeout(this._timer);this._timer=setTimeout(()=>this.close(),60000);};actions.append(more);
    dialog.append(actions,el("p","Datenquelle: Home Assistant. Inhalte aus externen Quellen können Fehler enthalten.","muted"));root.append(dialog);this.updateValues();
  }
}
if(!customElements.get("tafa-response-overlay"))customElements.define("tafa-response-overlay",TafaResponseOverlay);
export function installTafaResponseOverlay(host,hass,options={}){
  if(!document.body)return null;
  let overlay=document.querySelector("tafa-response-overlay");
  if(!overlay){overlay=document.createElement("tafa-response-overlay");document.body.append(overlay);}
  if(overlay._owner!==host){
    overlay._unsubscribe?.();overlay._unsubscribe=null;
    overlay._subscriptionConnection=null;overlay._subscribePending=false;
  }
  overlay._owner=host;overlay.options=options;overlay.hass=hass;
  return overlay;
}

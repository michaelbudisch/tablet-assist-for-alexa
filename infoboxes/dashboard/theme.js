/* TAFA Dashboard infobox visual tokens.
 * Scoped to the infobox dialog; independent of the global Home Assistant
 * theme, and deliberately separate from Ambient-mode presentation.
 *
 * Palette follows TAFA Dashboard's night design in modules/styles.js:
 * near-black canvas, slate blue panels, understated borders, cyan accent.
 */
export const TAFA_DASHBOARD_INFOBOX_TOKENS=Object.freeze({
  "--tafa-ib-canvas":"#101720",
  "--tafa-ib-surface":"#1b2633",
  "--tafa-ib-surface-soft":"#202f40",
  "--tafa-ib-surface-raised":"#233448",
  "--tafa-ib-border":"#33465a",
  "--tafa-ib-border-strong":"#47657a",
  "--tafa-ib-text":"#eef6ff",
  "--tafa-ib-muted":"#a3b9cb",
  "--tafa-ib-accent":"#76cfdf",
  "--tafa-ib-accent-soft":"#76cfdf21",
  "--tafa-ib-success":"#71d4b2",
  "--tafa-ib-warning":"#efbd79",
  "--tafa-ib-error":"#eb8e88",
});
export function applyDashboardInfoboxTheme(elements={}){
  const {overlay,panel,heading,close,title,reply,foot}=elements;
  if(!overlay||!panel)return;
  for(const [key,value] of Object.entries(TAFA_DASHBOARD_INFOBOX_TOKENS))
    overlay.style.setProperty(key,value);
  overlay.style.background="rgba(5,11,19,.72)";
  panel.style.background="linear-gradient(155deg,var(--tafa-ib-surface),var(--tafa-ib-canvas))";
  panel.style.borderColor="var(--tafa-ib-border)";
  panel.style.color="var(--tafa-ib-text)";
  panel.style.boxShadow="0 24px 84px #030a1499";
  if(heading)heading.style.color="var(--tafa-ib-accent)";
  if(title)title.style.color="var(--tafa-ib-text)";
  if(reply)reply.style.color="var(--tafa-ib-muted)";
  if(foot)foot.style.color="var(--tafa-ib-muted)";
  if(close){
    close.style.color="var(--tafa-ib-text)";
    close.style.background="var(--tafa-ib-surface-raised)";
    close.style.borderColor="var(--tafa-ib-border-strong)";
  }
}

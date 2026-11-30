# TAFA Infoboxes

TAFA has two intentionally independent UI renderers for each infobox
type. The backend service, event format and sensor source mapping stay
shared, but the **regular Home Assistant dashboard** and the animated
**Ambient mode** have separate code, styles and timing.

```text
infoboxes/
├── ambient/
│   ├── index.js
│   ├── switch-status.js
│   ├── heating-oil.js
│   ├── standard.js
│   └── camera.js
├── dashboard/
│   ├── index.js
│   ├── switch-status.js
│   ├── heating-oil.js
│   ├── standard.js
│   └── camera.js
└── README.md
```

The public repository stores these portable renderer sources at
`infoboxes/`. A private Home Assistant instance serves them from
`/config/www/tafa/infoboxes/`.

## Rendering modes

| | Regular dashboard | Ambient mode |
| --- | --- | --- |
| Entry point | `dashboard/index.js` | `ambient/index.js` |
| Switch | HA-themed compact status row, small moving toggle | Animated circuit and switch, delayed until after the Ambient entrance |
| Heating / oil | Native-HA-style sensor tiles | Glass-panel metrics and entrance scan |
| Standard | Additional facts inside the existing HA dialog | Standalone translucent infobox |
| Camera | Existing Ring snapshot in HA dialog, never an automatic live stream | Ambient image preview |

**Do not import an Ambient renderer in the regular dashboard or vice
versa.** A future UI change in one mode must not silently change the other.

Both modes consume the same scoped event. Existing wire values stay
compatible: `template: "switch"`, `template: "heating"`,
`template: ""` for standard, and `topic: "heizoel"` or
`topic: "heizung"` for the heating types. These established wire
identifiers are intentionally unchanged; they are not filenames or
user-facing labels.

Named heating sensor keys: `oil_volume`, `oil_days`, `oil_daily`,
`oil_reserve`, `flow`, `return`, `outside`, `spread`. The backend
checks entity read permissions for the receiving Home Assistant user.
Neither renderer controls a device or supplies arbitrary sensor IDs.

## Queried sensor values vs supplemental values

General sensor infoboxes (the voice response overlay and the portable
`standard.js` renderers) keep the **requested sensor's value as the
primary reading**. Only an explicitly identified, readable source matching
`data.topic` may be promoted; do not infer the main value from the first
entry of an arbitrary `sources` dictionary.

- Primary reading: large text and accessible label; keep the unit and
  use Home Assistant's current entity state.
- Supplemental readings: smaller, quieter cards in one non-wrapping,
  horizontally scrollable row. Portrait tablets must not display a
  second row. The focused rail also supports keyboard scrolling.
- Remove the primary sensor from the supplementary cards. Do not display
  a fabricated value if the requested source is missing.
- Dashboard and Ambient styles stay independent; switch, heating/oil,
  waste and camera feature templates retain their own layout.

The distributable voice overlay is also mirrored in
`tafa_app/bundle/tablet_assist_for_alexa/frontend/response_overlay.js`.
Update both copies whenever changing their shared sensor presentation.

## International reuse

Use English for paths, filenames, function names, developer comments,
and the public repository docs. Visible labels may be localized;
regular-dashboard infoboxes currently use HA's selected language with a
German/English fallback. The current private Ambient wording is German
and should be translated independently as the localization catalog
expands. Do not rename existing HA configuration identities just to
translate a UI.

**Private German automations remain unchanged**, e.g.:

- `automation.tafa_infobox_heizung_heizol`
- `script.tafa_infobox_heizung_heizoel`
- `script.tafa_infobox`

New sentence patterns belong in the first automation; the sensor mapping
belongs in the second script. Those IDs are examples from a private
installation, not required names in the public TAFA integration.

## Adding a new infobox

1. Add `ambient/<type>.js` and `dashboard/<type>.js` with independent UI.
2. Register the new type in **both** index files.
3. If the wire contract grows, validate the type and permissions in the
   service and scoped notice transport, not in UI-only checks.
4. Extend the local language's automation and sensor mapping, without
   creating competing triggers in the legacy sentence router.
5. Update both main dashboard imports and Ambient imports, bump the
   frontend build, run source/CI checks and test both views.

## Dashboard visual tokens

The regular-dashboard renderer is styled to match **TAFA Dashboard's own**
dark navy/slate surfaces and cyan details, not the active Home Assistant
theme or its default `--primary-color` variables.

The tokens live in `dashboard/theme.js` and are scoped to TAFA's
infobox dialog (`--tafa-ib-*`). Extend this palette when creating new
dashboard infoboxes. Ambient mode maintains its independent glass/sphere
appearance. The dashboard host loads `dashboard/index.js` and calls
`applyDashboardInfoboxTheme` before displaying a renderer.

Private dashboard waste renderer revision: **0.5.30**. This is a
frontend-only update; existing TAFA integration and Android app interfaces
remain compatible.

## Waste collection (two independent renderers)

The `waste` card uses `infoboxes/ambient/waste.js` and
`infoboxes/dashboard/waste.js`. These independently styled, display-only
components receive already authorized sensor sources from the backend,
never a hardcoded household sensor. Add questions and phrasings in the
user's own Home Assistant conversation automation, and use the
`tablet_assist_for_alexa.waste_collection_read` service for accurate
read-only answers.


### Illustrated wheelie bins (0.5.30)

The new `infoboxes/waste-shared.js` module provides the same colour-coded
SVG bin drawing and date parsing to both independent waste renderers.
Each renderer displays **four bins** (residual, organic, paper and
recycling) in a **single horizontal swipeable row** on portrait tablets,
plus a large **next collection** panel. When two bins are due on the
same earliest date, **both** are highlighted. Reduced-motion settings
are respected by the Ambient entrance animations.

Dates are not invented. The renderer uses only approved `sources` keys
(`restmuell`, `bioabfall`, `papier`, `wertstoff`) and future ISO-date
attributes found on the matching Home Assistant sensors. Missing or
unavailable sensor data shows "No date" instead of a guess. No backend
services, automations or household-specific entity IDs are changed.

## Admin-configured presentation profiles (TAFA App 0.4.91)

The Control Center's **Features & sources → Configure infobox templates**
editor persists validated, non-executable presentation metadata in Home
Assistant. Custom titles, optional 5–180 second display times and the
standard sensor card's optional secondary metric rail are supported. A
server-side profile is added only after the existing authorization filtering.
Unchanged profile settings do not override a device's normal title.

Preview cards in the Control Center are **schematic**, not an exact browser
render of the portable sources. To see the updated independent Ambient and
Dashboard renderers in a private instance, install the repository's current
`infoboxes/` files separately under `/config/www/tafa/infoboxes/` and clear
or bump any private HTML importer cache as needed. The TAFA App installer
does not overwrite these custom dashboard files.

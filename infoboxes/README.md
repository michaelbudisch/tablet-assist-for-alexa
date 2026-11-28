# TAFA / Infoboxes

Reusable, presentation-only infobox renderers for TAFA dashboards.

**Source directory:** `infoboxes/` in the public TAFA repository.
**Private Home Assistant deployment:** `/config/www/tafa/infoboxes/`.
File and directory names are English so the same modules can be shared
internationally. Existing local Home Assistant automation names can remain
in German (or any other user language).

| File | Responsibility |
| --- | --- |
| `index.js` | Registry and lazy loading for infobox types |
| `switch-status.js` | Animated, state-confirmed light/switch status |
| `heating-oil.js` | Heating temperatures and heating-oil metrics |
| `standard.js` | General knowledge, search and standard answers |
| `camera.js` | Existing captured camera image, without activating a camera |

## Extension contract

The Home Assistant service `tablet_assist_for_alexa.infobox_anzeigen`
emits `tafa_infobox_show` events. Existing type identifiers such as
`template: "switch"`, `template: "heating"`, and
`template: ""` (standard) remain **backward compatible**. In particular,
the historical `topic: "heizoel"` identifier is an established wire value:
it is not a filename, folder or user-facing label and must not be renamed
without a protocol migration.

Infobox modules only display data. Device control lives in separate TAFA
backend services; a switch infobox confirms the actual Home Assistant
state before showing success. The scoped notice channel checks access
to sensors and camera entities for each receiving user.

For the heating template, the named, permission-checked sensor keys are
`oil_volume`, `oil_days`, `oil_daily`, `oil_reserve`, `flow`,
`return`, `outside` and `spread`.
A private Home Assistant installation may have the following **German**
automation and script display names:
- **TAFA · Infobox · Heizung / Heizöl** — its editable German conversation
  patterns and routing (`automation.tafa_infobox_heizung_heizol`).
- **TAFA · Infobox · Heizung / Heizöl** — its sensor-mapping script
  (`script.tafa_infobox_heizung_heizoel`).
- **TAFA · Infobox** — the common presentation service wrapper
  (`script.tafa_infobox`).

These are local examples, not required public integration entity IDs.

## Adding another template

1. Add an English-named renderer file under `infoboxes/`.
2. Register the type and versioned import in `index.js`.
3. Extend the validated service and scoped notice contract as needed.
4. Add the local language's automation patterns and a separate sensor
   mapping script in Home Assistant.
5. Update the dashboard and ambient import paths together, increment the
   frontend asset version, and verify real-device rendering.

Use English for source filenames, folder names, API documentation and
developer comments. Translate end-user interface text separately from
the implementation; preserve the user's own automation labels.

Frontend asset version: **0.5.21**. TAFA app **0.4.78** and HA
integration **0.5.12** remain unchanged by this file migration.

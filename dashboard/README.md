# TAFA Dashboard · Automatic Notices

This optional dashboard module is a reusable administrative UI for
per-event Alexa announcement recipients. Source names and identifiers
are English; user-facing labels are offered in German and English.

## Integration

Copy `notice-settings.js` to `/config/www/tafa/modules/notice-settings.js`
in the private TAFA dashboard. The dashboard settings router loads this
module when the **Automatic notices** tab is opened:

```js
import("/local/tafa/modules/notice-settings.js?v=0.5.24")
  .then(module => module.mountNoticeSettings(card, container));
```

The module uses the authenticated WebSocket
`tablet_assist_for_alexa/automatic_notice_targets` command and does
not embed OAuth tokens, private addresses, device names, speaker IDs,
or a predefined list of Alexa models or rooms.

## Discovery and privacy

The TAFA integration identifies devices by Home Assistant registry
metadata: the `alexa_devices` platform and a related `notify` entity
with `translation_key: speak` (preferred for existing TAFA MP3 playback)
or `announce` as a fallback. Device names, areas, DND switches and
optional quiet hours are read from Home Assistant, not guessed from
German entity name suffixes. New devices appear on every list request
but are **never automatically enabled** as announcement destinations.

A `save` WebSocket command stores the explicitly selected notify
entity IDs per event in TAFA integration options. The existing 255-byte
`input_text.tafa_hinweis_*` helpers retain only event activation, time
window and priority (and legacy room settings for compatibility).

Automatic notice events: `abfall`, `waschen`, `spuelen`, `solar`,
`wallbox`, `regen`. They are internal wire identifiers compatible
with previous local user automations. Custom German automation display
names are not renamed.

The central HA script `script.tafa_automatischer_hinweis` calls
`tablet_assist_for_alexa.announce` with `event` and `rooms`. For
explicitly configured events, the integration chooses only selected
and currently permitted Alexa targets, checks DND and quiet hours,
and uses the existing configured Qwen/MP3 announcement pipeline.
Unmigrated events use their previous room mapping.

Regular users may view current automation status; only an
authenticated HA administrator may edit recipients. If an installation
does not have the private TAFA dashboard, recipients can still be
managed by using the supported websocket command in an administrator
UI. No device control or announcement occurs during discovery.

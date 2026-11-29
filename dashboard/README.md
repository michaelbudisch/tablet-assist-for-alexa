# Dynamically discovered TAFA automatic notices

**Step-by-step:** [Create a custom notice (English)](../docs/en/automatic-notices.md) · [Eigene Benachrichtigung erstellen (Deutsch)](../docs/automatic-notices.md)

TAFA Dashboard renders a card for each UI-managed Home Assistant automation
in `automations.yaml` that explicitly calls either:

- `script.tafa_automatischer_hinweis` with the literal `ereignis` key
- `tablet_assist_for_alexa.announce` with the literal `event` key

Nested `choose` and `if` actions are scanned as well. The index contains
only automation ID/name, enabled state and the literal event key. It never
transmits secrets, trigger conditions or announcement content.

The frontend contains **no fixed list of six notice categories**.
New keys, such as `water_leak`, appear automatically after creating
an automation with a matching action. New keys are initially disabled
and cannot announce until the user explicitly sets recipients, time
window, priority and enabled state. The integration validates the event
name and the live Alexa entity registry; DND and quiet schedules still
apply. Local legacy notices remain compatible with existing helpers.

This discovery indexes UI-managed `automations.yaml`; packages and
Jinja-templated event names are not auto-indexed. Custom automations
using direct `tablet_assist_for_alexa.announce` calls should use a
literal `event` key to qualify. Avoid sending events outside their own
declared settings. The TAFA API does not turn off underlying HA
automations: 'Enabled' controls the announcement delivery only.

For private German Home Assistant automations such as
`TAFA Hinweis · Müllabholung morgen`, the action may stay German and
its `ereignis: abfall` value remains stable.

Frontend module: `dashboard/notice-settings.js` on GitHub and
`/config/www/tafa/modules/notice-settings.js` in a private HA dashboard.


Camera-based announcements can use the same automatic notice service; see [Post/parcel example (English)](../docs/en/automatic-notices.md#example-post-or-parcel-alerts-from-a-camera-automation) or [Post-Erkennung (Deutsch)](../docs/automatic-notices.md#beispiel-post-erkennung-aus-einer-kamera-automation).

# Confirmed switch changes: automation-friendly TAFA event

TAFA's native Home Assistant Assist compatibility layer **never controls a
device**. It watches genuine state transitions following a recent paired and
authenticated tablet wake. When a Home Assistant automation listens for
`tafa_switch_confirmed`, the backend forwards a scoped confirmation event
instead of opening an infobox itself.

## Event contract

```yaml
event_type: tafa_switch_confirmed
event_data:
  source: native_assist  # or tafa_script from a user-authored HA script
  entity_id: light.example
  previous_state: "off"
  requested_state: "on"
  device_id: "<paired 32-character device identifier>" # optional in scripts
  room: "<configured internal room key>"                # optional in scripts
  seconds: 12
  request_id: "native-<state-context>-<entity>"
```

The event is raised only on a confirmed transition. The HA automation should
validate the current state again before emitting the standard
`tafa_infobox_show` presentation event or calling its own presentation
script. Do not infer successful switching merely from a service call.

**One presenter:** If the bus has at least one listener for
`tafa_switch_confirmed`, TAFA does not directly emit
`tafa_infobox_show` for the same native state change. Otherwise the public
integration keeps a conservative default infobox as a backward-compatible
fallback. The public integration does **not** require a private German
automation name. Device and room scope are preserved across either path.

## Private Home Assistant example (not part of the public installation)

The private installation uses the German automation
`automation.tafa_infobox_schaltauftrage` (display title
"TAFA · Infobox · Schaltaufträge"). The event trigger calls
`script.tafa_infobox`, which forwards typed switch data to the respective
Ambient or dashboard renderer. The separate local script
`script.tafa_geraet_schalten` performs manual switch requests, waits
up to five seconds for a real state transition, and emits the same event.

For further spoken phrases, customize local HA Assist intent handling or
add explicit phrase triggers in a user-owned automation. Avoid duplicating
the built-in Home Assistant Assist light intents in another sentence router.

Public code, filenames, event keys and technical documentation remain in
English. User-owned automation display names and speech patterns may be in
any language.

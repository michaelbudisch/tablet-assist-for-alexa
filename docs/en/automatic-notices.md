# Create custom TAFA automatic notifications

[Deutsch](../automatic-notices.md) · [Dashboard notice API](../../dashboard/README.md) · [Optional HA automations](ha-automations.md)

This guide shows how to add your own Home Assistant automation to TAFA's **Automatic notices** dashboard without editing TAFA code or maintaining lists of Alexa devices.

## Requirements

- The TAFA Home Assistant integration is installed and loaded (integration **0.5.17+** for dynamically discovered notices).
- An optional Alexa setup exposes supported **Alexa Devices** entities with the \`notify\` channel \`speak\` or \`announce\`. Configure TAFA's MP3 generation and public HTTPS audio URL first. These announcements are **not** the normal tablet-to-Bluetooth conversation stream.
- Access to **TAFA Dashboard → Settings → Automatic notices** as a Home Assistant administrator to select recipients and save preferences.
- A real Home Assistant trigger entity or event relevant to what you want to announce.

**Safety:** A newly discovered notice is not automatically permitted to play. Keep its underlying HA automation disabled while configuring recipients. New Alexa devices are discovered but are not automatically opted in.

## 1. Create the automation in Home Assistant

Open **Settings → Automations & scenes → Create automation → Edit in YAML**. Replace the example trigger entity with your actual entity. This is an illustrative example, not a preconfigured household entity.

~~~yaml
alias: "TAFA Notice · Appliance finished"
description: "Say when the selected appliance becomes finished."
triggers:
  - trigger: state
    entity_id: binary_sensor.example_appliance_finished
    from: "off"
    to: "on"
conditions: []
actions:
  - action: tablet_assist_for_alexa.announce
    data:
      event: appliance_finished
      text: "The appliance has finished."
      rooms: []
mode: single
~~~

Save the automation **disabled initially**. \`appliance_finished\` is the **event key** connecting this automation to TAFA's settings. The key must be literal (not a Jinja template), start with a lowercase a–z letter, contain only lowercase letters, digits and underscores, and be at most 48 characters. Do not put a speaker name or room name in this key.

**Do not omit the event key.** \`rooms: []\` is intentional: for a configured custom event, TAFA resolves the saved Alexa recipients dynamically. You do not need to enumerate the Echo devices in the automation.

## 2. Select Alexa recipients and settings

1. Open **TAFA Dashboard → Settings → Automatic notices**.
2. Click **Refresh devices** if needed. The newly saved automation appears with its actual HA name and event key. Its card links to the original HA automation.
3. Select one or more Alexa devices, set the allowed time window and priority, and enable the **notice**.
4. Click **Save settings**.
5. Check the top-level **Enable automatic notices** toggle (if your installation has this global helper), then enable the new HA automation itself.

Three switches are independent:

- **HA automation state:** whether the trigger and actions execute at all.
- **TAFA notice enabled:** whether this event may play to saved recipients.
- **Global automatic-notices helper:** if installed, it must be on too.

A new custom event is blocked until its settings are enabled and at least one recipient is selected. DND and configured TAFA quiet schedules are checked at send time. Priority uses the backend's per-event repeat cooldown (Normal 30 min; High 10 min). The time window is local to Home Assistant; equal start and end means an unrestricted clock window.

## 3. Alternative: call a user-created TAFA script

An existing *private* installation may have \`script.tafa_automatischer_hinweis\`. It is **not required by the public TAFA integration**. If you own that script and want it to centralize notice logic, replace the action above with:

~~~yaml
actions:
  - action: script.turn_on
    target:
      entity_id: script.tafa_automatischer_hinweis
    data:
      variables:
        ereignis: appliance_finished
        nachricht: "The appliance has finished."
~~~

The literal \`ereignis\` key makes the automation discoverable. Your script must forward that event to \`tablet_assist_for_alexa.announce\`; merely naming a script like TAFA does not activate notification delivery. If this script is absent, use the direct service example in step 1.

## 4. Test without unexpected announcements

After saving and selecting a device, use a controlled HA test: make the real trigger transition once while within the allowed time and outside quiet hours. Check the HA automation **Traces** and TAFA's status, then confirm playback on the selected Alexa. Do not test by enabling all Echo devices or using a recurring trigger before the setup is complete.

If the card does not appear, check:

- The automation was created in the UI and is stored in \`automations.yaml\`. The current discovery scans this file, not package automations or imported blueprints stored elsewhere.
- The automation calls \`tablet_assist_for_alexa.announce\` with a **literal** \`data.event\` or the private script with literal \`data.variables.ereignis\`. Calls inside \`choose\`, \`if\` and nested sequences are recognized.
- The event key is unique if you want independent settings. **Two automations using the same key share recipient, schedule and priority settings.**
- You can see the actual Alexa device's \`notify\` entity in Home Assistant. Devices without an available supported notification entity cannot receive an announcement.
- The selected devices are available, DND is off, the quiet schedule permits playback, and the optional MP3/HTTPS generator is correctly configured.
- The HA automation, TAFA notice and global helper (when present) are all enabled.

**Current limitation:** The dynamic UI discovers UI-managed automations with a literal event key in \`automations.yaml\`. Package automations and event keys built dynamically using Jinja are not indexed. A new speaker becomes *visible* automatically, never automatically *selected*.

## 5. Separation from spoken questions and infoboxes

An **automatic notice** is an unsolicited scheduled or state-triggered announcement through Alexa. It is **not** the same as asking TAFA a spoken question. To implement a custom spoken question, create a separate HA conversation automation and return a conversation response, optionally using a read-only TAFA data service and a separate infobox renderer. For example, the private waste-collection setup uses \`tablet_assist_for_alexa.waste_collection_read\` and an editable HA conversation automation; the proactive waste pickup reminder is a different automation.

The core TAFA integration does not install, rename or enable user-owned household automations. Device IDs and notification credentials should never be committed to this public repository.


## Example: post or parcel alerts from a camera automation

A post/parcel detector is **not a separate Alexa output pipeline**.
Your camera or vision automation must first assess the captured scene and
decide whether carrying or placing a parcel is sufficiently supported.
Only an approved match calls TAFA's central announcement service:

~~~yaml
# Action inside the confirmed-detection branch of your own
# camera/vision automation; this is not a complete automation.
- action: tablet_assist_for_alexa.announce
  data:
    event: post
    text: "It looks like a delivery has arrived."
    rooms: []
~~~

Keep the detection logic in its own HA automation. **Do not assert a delivery
solely because a yellow vehicle appeared or the vision model was unsure.**
A robust automation checks structured parcel evidence, corroborating
description, explicit negations, test-event exclusions, and duplicate
camera events *before* this action.

The literal \`post\` key makes the automation appear in **TAFA Dashboard →
Settings → Automatic notices**. TAFA then manages discovered Alexa
recipients, permitted time window, opt-in and repeat cooldown. Do not
add a second hardcoded clock restriction in the camera automation if
you want the dashboard time window to be authoritative.

A separate manual-test script can call the same \`event: post\`. It then
respects recipient selection, DND, quiet hours and cooldown, rather than
bypassing those safeguards with a second direct notification route.

This camera automation is **not installed by TAFA** and depends on the
user's actual camera/vision integrations and their available events.
No private camera IDs, authentication tokens or hardcoded Echo targets
belong in the public example.

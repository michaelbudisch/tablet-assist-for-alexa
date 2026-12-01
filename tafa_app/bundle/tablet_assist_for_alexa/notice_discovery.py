"""Read-only discovery of automations that actually use TAFA notices.

UI-authored Home Assistant automations are stored in automations.yaml.
Only automation metadata and literal TAFA notice keys are returned, never
triggers, speech content, credentials, secrets, or arbitrary YAML values.
"""
from collections import defaultdict
from pathlib import Path

from homeassistant.util.yaml import load_yaml

from .automatic_notice_targets import EVENT_KEY


def _event_actions(node):
    """Visit nested HA choose/if/parallel/repeat action structures."""
    if isinstance(node, list):
        for item in node:
            yield from _event_actions(item)
        return
    if not isinstance(node, dict):
        return
    service = node.get("action") or node.get("service")
    event = None
    if service in ("script.turn_on", "script.tafa_automatischer_hinweis"):
        target = node.get("target", {}).get("entity_id") if isinstance(node.get("target"), dict) else None
        target_ids = [target] if isinstance(target, str) else target if isinstance(target, list) else []
        if service == "script.tafa_automatischer_hinweis" or "script.tafa_automatischer_hinweis" in target_ids:
            data = node.get("data", {})
            if isinstance(data, dict):
                variables = data.get("variables", data)
                if isinstance(variables, dict):
                    event = variables.get("ereignis")
    elif service in ("tablet_assist_for_alexa.announce", "tablet_assist_for_alexa.ask"):
        data = node.get("data", {})
        if isinstance(data, dict):
            event = data.get("event")
    if isinstance(event, str) and EVENT_KEY.fullmatch(event):
        yield event
    for key in ("sequence", "actions", "choose", "default", "then", "else", "if", "parallel", "repeat"):
        child = node.get(key)
        if child is not None:
            yield from _event_actions(child)


async def discover_notice_automations(hass):
    """Return current UI automations with a literal TAFA event key.

    Automations in external packages are not automatically indexed; they can
    be exposed by adding a corresponding UI-managed automation wrapper.
    """
    path = Path(hass.config.path("automations.yaml"))
    try:
        data = await hass.async_add_executor_job(load_yaml, str(path))
    except (OSError, ValueError, TypeError):
        return []
    if not isinstance(data, list):
        return []
    entities_by_id = {
        str(state.attributes.get("id")): state
        for state in hass.states.async_all("automation")
        if state.attributes.get("id") is not None
    }
    found = []
    for automation in data[:2000]:
        if not isinstance(automation, dict):
            continue
        identifier = str(automation.get("id") or "")
        alias = automation.get("alias")
        if not identifier or not isinstance(alias, str):
            continue
        state = entities_by_id.get(identifier)
        for event in sorted(set(_event_actions(automation.get("actions", automation.get("action", []))))):
            found.append({
                "event": event,
                "automation_id": identifier,
                "entity_id": state.entity_id if state else "",
                "name": alias[:160],
                "enabled": state.state == "on" if state else False,
            })
    return sorted(found, key=lambda item: (item["name"].casefold(), item["event"]))

"""Read-only audit of TAFA Home Assistant conversation sentence triggers."""
from pathlib import Path

def analyse_legacy(automations, manager, expand_pattern, classify):
    groups = []
    touched = set()
    if not isinstance(automations, list):
        return {"groups": groups, "total": 0, "automations": 0}
    for auto in automations[:2000]:
        if not isinstance(auto, dict):
            continue
        alias = auto.get("alias", "")
        if not isinstance(alias, str) or "tafa" not in alias.casefold():
            continue
        triggers = auto.get("triggers", auto.get("trigger", []))
        if not isinstance(triggers, list):
            continue
        for trig in triggers[:100]:
            if not isinstance(trig, dict) or trig.get("trigger", trig.get("platform")) != "conversation":
                continue
            commands = trig.get("command", [])
            if isinstance(commands, str):
                commands = [commands]
            if not isinstance(commands, list):
                continue
            strings = [v for v in commands[:36] if isinstance(v, str) and 0 < len(v) <= 140]
            if not strings:
                continue
            custom, built_in, unsupported = 0, 0, 0
            for pattern in strings:
                try:
                    variants = expand_pattern(pattern)
                except (ValueError, TypeError):
                    unsupported += 1
                    continue
                if not variants:
                    unsupported += 1
                    continue
                if all(variant in manager.index for variant in variants):
                    custom += 1
                if all(classify(variant) == trig.get("id") for variant in variants):
                    built_in += 1
            groups.append({
                "automation": alias[:120],
                "id": str(trig.get("id") or "")[:60],
                "patterns": len(strings),
                "custom_patterns": custom,
                "builtin_candidates": built_in,
                "unsupported": unsupported,
                "status": ("custom_candidate" if custom == len(strings) else
                           "partial" if custom or built_in else "pending"),
                "samples": strings[:3],
            })
            touched.add(str(auto.get("id", alias))[:80])
            if len(groups) >= 80:
                break
        if len(groups) >= 80:
            break
    return {"groups": groups, "total": len(groups), "automations": len(touched),
            "scope": "read_only", "deletions": 0}

async def legacy_audit(hass, manager):
    from homeassistant.util.yaml import load_yaml
    from .sensor_intents import expand_sentence_pattern
    from .local_intents import classify
    try:
        data = await hass.async_add_executor_job(load_yaml, str(Path(hass.config.path("automations.yaml"))))
    except (OSError, ValueError, TypeError):
        data = []
    return analyse_legacy(data, manager, expand_sentence_pattern, classify)

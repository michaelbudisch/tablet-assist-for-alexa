"""Read-only audit of TAFA Home Assistant conversation sentence triggers."""
from pathlib import Path
import re

_ENTITY_REF = re.compile(
    r"\b(?:states|state_attr|is_state)\s*\(\s*['\"]"
    r"((?:sensor|binary_sensor|input_number|input_boolean|input_select|counter|number|select)\.[a-z0-9_]+)['\"]"
    r"|\bstates\.((?:sensor|binary_sensor|input_number|input_boolean|input_select|counter|number|select)\.[a-z0-9_]+)"
)


def source_candidates(automation, trigger_id):
    """Read literal HA source names only from the chosen trigger's action branch.

    These are hints, not equivalent replacements or permission grants.
    """
    if not isinstance(trigger_id, str) or not trigger_id:
        return []
    actions = automation.get("actions", automation.get("action", []))
    found = []

    def visit(node, depth=0, matched=False):
        if depth > 16 or len(found) >= 12:
            return
        if isinstance(node, str) and matched:
            for hit in _ENTITY_REF.finditer(node[:5000]):
                entity = hit.group(1) or hit.group(2)
                if entity not in found:
                    found.append(entity)
                    if len(found) >= 12:
                        return
        elif isinstance(node, list):
            for child in node[:150]:
                visit(child, depth+1, matched)
        elif isinstance(node, dict):
            branches = node.get("choose")
            if isinstance(branches, list):
                for choice in branches[:100]:
                    if not isinstance(choice, dict):
                        continue
                    conditions = choice.get("conditions", [])
                    if isinstance(conditions, dict):
                        conditions = [conditions]
                    matching = any(
                        isinstance(c, dict) and c.get("condition") == "trigger"
                        and trigger_id in (c.get("id") if isinstance(c.get("id"), list)
                                           else [c.get("id")])
                        for c in conditions
                    ) if isinstance(conditions, list) else False
                    if matching:
                        visit(choice.get("sequence", []), depth+1, True)
            for key, value in list(node.items())[:60]:
                if key in ("choose", "conditions", "triggers", "trigger"):
                    continue
                visit(value, depth+1, matched)
    visit(actions)
    return found[:12]


def branch_behavior_hints(automation, trigger_id):
    """Read-only flags for branch-specific reply logic; never expose templates."""
    flags = {"conditional_reply": False, "numeric_comparison": False,
             "visual_script": False}
    if not isinstance(trigger_id, str) or not trigger_id:
        return flags
    sequences = []
    actions = automation.get("actions", automation.get("action", []))

    def visit(node, depth=0):
        if depth > 16 or len(sequences) >= 12:
            return
        if isinstance(node, list):
            for item in node[:150]:
                visit(item, depth + 1)
        elif isinstance(node, dict):
            for choice in node.get("choose", []) if isinstance(node.get("choose"), list) else []:
                if not isinstance(choice, dict):
                    continue
                conditions = choice.get("conditions", [])
                if isinstance(conditions, dict):
                    conditions = [conditions]
                if not isinstance(conditions, list):
                    continue
                matched = False
                for condition in conditions:
                    if not isinstance(condition, dict) or condition.get("condition") != "trigger":
                        continue
                    ids = condition.get("id")
                    ids = ids if isinstance(ids, list) else [ids]
                    if trigger_id in ids:
                        matched = True
                        break
                if matched:
                    sequences.append(choice.get("sequence", []))
            for key, value in list(node.items())[:60]:
                if key not in ("choose", "conditions", "trigger", "triggers"):
                    visit(value, depth + 1)
    visit(actions)

    # This string exists only during analysis: return booleans, not action data,
    # user-authored text, Jinja templates, service parameters or secrets.
    def strings(node, depth=0):
        if depth > 16:
            return []
        if isinstance(node, str):
            return [node[:5000]]
        if isinstance(node, list):
            return [part for item in node[:150] for part in strings(item, depth + 1)]
        if isinstance(node, dict):
            return [str(key)[:100] for key in list(node)[:60]] + [
                part for value in list(node.values())[:60]
                for part in strings(value, depth + 1)]
        return []

    text = " ".join(part for sequence in sequences for part in strings(sequence))[:50000]
    flags["conditional_reply"] = bool(re.search(r"{%\s*(?:if|elif|for)\b", text))
    flags["numeric_comparison"] = bool(re.search(
        r"\b[a-zA-Z_]\w*\s*(?:[<>]=?)\s*[-+]?\d+(?:\.\d+)?\b", text))
    flags["visual_script"] = "script.tafa_visual_antwort_anzeigen" in text
    return flags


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
                "source_candidates": source_candidates(auto, trig.get("id")),
                "behavior_hints": branch_behavior_hints(auto, trig.get("id")),
                "source_note": "Literal references only; equivalence not validated",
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

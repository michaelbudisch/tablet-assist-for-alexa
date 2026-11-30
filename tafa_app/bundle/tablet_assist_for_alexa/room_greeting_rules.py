"""Strict, reusable privacy-conscious rules for each TAFA tablet greeting."""
import re

DEFAULTS = {
    "enabled": False, "start": "06:00", "end": "10:00",
    "max_per_day": 1, "personal_names": True, "weather": True,
}
TIME = re.compile(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]\Z")


def validate_settings(value):
    if not isinstance(value, dict) or set(value) != set(DEFAULTS):
        raise ValueError("Invalid greeting settings")
    for key in ("enabled", "personal_names", "weather"):
        if type(value[key]) is not bool:
            raise ValueError("Invalid greeting switch: " + key)
    for key in ("start", "end"):
        if type(value[key]) is not str or TIME.fullmatch(value[key]) is None:
            raise ValueError("Invalid greeting time: " + key)
    if type(value["max_per_day"]) is not int or not 1 <= value["max_per_day"] <= 3:
        raise ValueError("Invalid daily greeting limit")
    if value["start"] == value["end"]:
        raise ValueError("Greeting window must not span the entire day")
    return dict(value)


def in_window(start, end, now):
    """Support early-morning windows that cross midnight."""
    return start <= now < end if start < end else now >= start or now < end


def greeting_name(detection, labels, names):
    """Heuristic CATEGORY wording, never a face/name identification."""
    if not isinstance(detection, dict) or detection.get("uncertain") is not False:
        return ""
    if detection.get("person_count") != 1 or "person" not in labels:
        return ""
    if "child" in labels:
        return names.get("child", "")
    if "woman" in labels and "man" not in labels:
        return names.get("woman", "")
    if "man" in labels and "woman" not in labels:
        return names.get("man", "")
    return ""


def daily_due(record, today, maximum):
    return record.get("date") != today or record.get("count", 0) < maximum


def greeting_text(name, rain=False):
    return ("Guten Morgen" + (", " + name if name else "") +
            "! Ich wünsche dir einen guten Start in den Tag." +
            (" In den nächsten Stunden könnte es regnen." if rain else ""))

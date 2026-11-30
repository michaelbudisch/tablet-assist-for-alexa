"""Validated, persistent and deliberately non-executable infobox metadata.

Settings alter only presentation. Both renderers keep independent visual code.
No device control, sensor mapping, or arbitrary CSS/JS is accepted.
"""
import asyncio
import json
from pathlib import Path

from .const import DOMAIN

_CATALOG = json.loads(Path(__file__).with_name("infobox_catalog.json").read_text(encoding="utf-8"))
_TEMPLATES = {row["id"]: row for row in _CATALOG["templates"]}


def validate_profile(template_id, profile):
    template = _TEMPLATES.get(template_id)
    if template is None or not isinstance(profile, dict):
        raise ValueError("Unbekannte Infobox-Vorlage.")
    allowed = set(template["editable_fields"])
    if set(profile) - allowed:
        raise ValueError("Ungültiges Infobox-Feld.")
    result = {}
    if "title" in profile:
        title = profile["title"]
        if (not isinstance(title, str) or len(title) > 80
                or any(ord(char) < 32 or char in "<>" for char in title)):
            raise ValueError("Infobox-Titel muss ein kurzer Klartext sein.")
        if title.strip():
            result["title"] = title.strip()
    if "duration_seconds" in profile:
        duration = profile["duration_seconds"]
        if type(duration) is not int or not 5 <= duration <= 180:
            raise ValueError("Anzeigedauer muss zwischen 5 und 180 Sekunden liegen.")
        result["duration_seconds"] = duration
    if "show_secondary" in profile:
        if type(profile["show_secondary"]) is not bool:
            raise ValueError("Zusatzwerte müssen wahr oder falsch sein.")
        result["show_secondary"] = profile["show_secondary"]
    return result


def apply_profile(presentation, template_id, profiles):
    """Return a decorated *copy* after entity read permissions were checked."""
    data = dict(presentation)
    if not isinstance(profiles, dict):
        return data
    try:
        profile = validate_profile(template_id, profiles.get(template_id))
    except ValueError:
        return data
    if "title" in profile:
        data["title"] = profile["title"]
        # Feature renderers use this only for an explicitly configured
        # heading; the normal wire title may describe a different event.
        data["profile_title"] = profile["title"]
    if "duration_seconds" in profile:
        data["seconds"] = profile["duration_seconds"]
    if "show_secondary" in profile:
        data["show_secondary"] = profile["show_secondary"]
    return data


class InfoboxProfiles:
    def __init__(self, hass, entry):
        from homeassistant.helpers.storage import Store
        self.store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.infobox_profiles")
        self.lock = asyncio.Lock()
        self.profiles = {}

    async def load(self):
        raw = await self.store.async_load()
        rows = raw.get("items", {}) if isinstance(raw, dict) else {}
        if isinstance(rows, dict):
            for key, value in rows.items():
                try:
                    self.profiles[key] = validate_profile(key, value)
                except ValueError:
                    continue

    def snapshot(self):
        return {"schema_version": _CATALOG["schema_version"],
                "templates": [dict(row) for row in _CATALOG["templates"]],
                "profiles": {key: dict(value) for key, value in self.profiles.items()}}

    async def edit(self, action, template_id, value=None):
        if template_id not in _TEMPLATES:
            raise ValueError("Infobox-Vorlage unbekannt.")
        async with self.lock:
            updated = dict(self.profiles)
            if action == "save":
                parsed = validate_profile(template_id, value)
                if parsed:
                    updated[template_id] = parsed
                else:
                    updated.pop(template_id, None)
            elif action == "reset":
                updated.pop(template_id, None)
            else:
                raise ValueError("Ungültige Infobox-Aktion.")
            await self.store.async_save({"items": updated})
            self.profiles = updated
            return self.snapshot()

    def decorate(self, presentation, template_id):
        return apply_profile(presentation, template_id, self.profiles)

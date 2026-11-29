"""Admin-managed, read-only sensor intents without regex or executable templates.

Stored separately from system aliases and App settings so users can add
utterances at runtime without replacing the native TAFA classifier.
"""
import asyncio
import math
import re
from uuid import uuid4

from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .local_intents import normalize

MAX_ITEMS = 40
MAX_PHRASES = 12
DEFAULT_RESPONSE = "{name}: {wert} {einheit}."
ENTITY = re.compile(r"^sensor\.[a-z0-9_]+$")
VALID_ID = re.compile(r"^[0-9a-f]{32}$")
TOKEN = re.compile(r"\{(?:wert|einheit|name)\}")
# Exactly matched read-only requests. Mutations, commands, locations, history
# and explanatory questions must never be silently hijacked.
UNSAFE = re.compile(
    r"\b(?:nicht|kein\w*|schalt\w*|einschalt\w*|ausschalt\w*|"
    r"stell\w*|setz\w*|steuer\w*|regel\w*|aktiviere\w*|"
    r"deaktiviere\w*|starte\w*|stoppe\w*|loesch\w*|"
    r"schreib\w*|entfern\w*|erinner\w*|durchsage\w*|"
    r"benachrichtig\w*|kauf\w*|bestell\w*|"
    r"morgen|gestern|vorgestern|uebermorgen|naechste\w*|"
    r"letzte\w*|vergangen\w*|historisch\w*|"
    r"warum|weshalb|wieso|erklaer\w*|bedeut\w*|"
    r"definition|formel|berechne\w*|passwort|geheimnis)\b"
)


def clean_phrase(value):
    if not isinstance(value, str) or len(value) > 140:
        raise ValueError("Sprachbefehl muss Text mit maximal 140 Zeichen sein.")
    text = normalize(value)
    text = re.sub(r"^(?:(?:hey )?(?:jarvis|jervis|tafa) |bitte )+", "", text)
    if (not 3 <= len(text) <= 140 or len(text.split()) > 22
            or UNSAFE.search(text)):
        raise ValueError("Nur eindeutige, aktuelle Leseabfragen sind erlaubt.")
    return text


def validate_row(value):
    if not isinstance(value, dict):
        raise ValueError("Ungültiger Sensor-Intent.")
    name = value.get("name", "")
    entity_id = value.get("entity_id", "")
    phrases = value.get("phrases", [])
    template = value.get("response", DEFAULT_RESPONSE)
    if (not isinstance(name, str) or not 2 <= len(name.strip()) <= 70
            or "\n" in name or "\r" in name):
        raise ValueError("Bezeichnung muss 2 bis 70 Zeichen haben.")
    if not isinstance(entity_id, str) or not ENTITY.fullmatch(entity_id):
        raise ValueError("Es muss ein Home-Assistant-Sensor ausgewählt werden.")
    if not isinstance(phrases, list) or not 1 <= len(phrases) <= MAX_PHRASES:
        raise ValueError("1 bis 12 Sprachvarianten sind erlaubt.")
    cleaned = [clean_phrase(phrase) for phrase in phrases]
    if len(set(cleaned)) != len(cleaned):
        raise ValueError("Doppelte Sprachvarianten sind nicht erlaubt.")
    if (not isinstance(template, str) or not 1 <= len(template) <= 220
            or "\n" in template or "\r" in template
            or "{" in TOKEN.sub("", template)
            or "}" in TOKEN.sub("", template)):
        raise ValueError("Nur {wert}, {einheit} und {name} sind als Platzhalter erlaubt.")
    if not isinstance(value.get("enabled", True), bool) or not isinstance(value.get("infobox", True), bool):
        raise ValueError("Aktivierung und Infobox müssen boolesch sein.")
    return {
        "name": name.strip(),
        "entity_id": entity_id,
        "phrases": cleaned,
        "response": template,
        "enabled": value.get("enabled", True),
        "infobox": value.get("infobox", True),
    }


def display_value(state):
    raw = str(state.state).strip()
    try:
        value = float(raw)
        if math.isfinite(value):
            number = f"{value:.2f}".rstrip("0").rstrip(".")
            return number.replace(".", ",")
    except (TypeError, ValueError, OverflowError):
        pass
    return raw[:100]


def render_response(row, state):
    if not state or str(state.state).lower() in ("", "unknown", "unavailable", "none"):
        return row["name"] + ": Der Sensor ist momentan nicht verfügbar."
    unit = str(state.attributes.get("unit_of_measurement") or "")[:24]
    fields = {
        "wert": display_value(state), "einheit": unit, "name": row["name"]
    }
    return TOKEN.sub(lambda match: fields[match.group(0)[1:-1]],
                     row["response"]).strip()[:500]


class SensorIntents:
    def __init__(self, hass, entry):
        self.hass = hass
        self.store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.sensor_intents")
        self.rows = []
        self.lock = asyncio.Lock()

    async def load(self):
        saved = await self.store.async_load()
        data = saved.get("items", []) if isinstance(saved, dict) else []
        valid = []
        for row in data[:MAX_ITEMS] if isinstance(data, list) else []:
            try:
                if not isinstance(row, dict) or not VALID_ID.fullmatch(str(row.get("id", ""))):
                    continue
                validated = validate_row(row)
                valid.append({"id": row["id"], **validated})
            except (ValueError, TypeError):
                continue
        self.rows = valid

    def snapshot(self):
        return {"items": [dict(row, phrases=list(row["phrases"])) for row in self.rows],
                "limit": MAX_ITEMS, "phrase_limit": MAX_PHRASES}

    def match(self, phrase):
        try:
            normalized = clean_phrase(phrase)
        except ValueError:
            return None
        for row in self.rows:
            if row["enabled"] and normalized in row["phrases"]:
                return row
        return None

    async def answer(self, row, context):
        entity = row["entity_id"]
        if context.user_id is not None:
            user = await self.hass.auth.async_get_user(context.user_id)
            if not user or not user.permissions.check_entity(entity, POLICY_READ):
                return row["name"] + ": Zugriff auf den Sensor nicht erlaubt."
        return render_response(row, self.hass.states.get(entity))

    async def edit(self, action, identifier="", data=None):
        async with self.lock:
            rows = [dict(row) for row in self.rows]
            current = next((i for i, row in enumerate(rows) if row["id"] == identifier), None)
            if action == "upsert":
                validated = validate_row(data)
                if current is None and identifier:
                    raise ValueError("Der Sensor-Intent existiert nicht.")
                if not self.hass.states.get(validated["entity_id"]):
                    raise ValueError("Der ausgewählte Home-Assistant-Sensor ist nicht vorhanden.")
                occupied = {p for row in rows if row["id"] != identifier for p in row["phrases"]}
                if any(p in occupied for p in validated["phrases"]):
                    raise ValueError("Ein Sprachbefehl wird bereits von einem anderen Intent verwendet.")
                if current is None:
                    if len(rows) >= MAX_ITEMS:
                        raise ValueError("Maximale Anzahl Sensor-Intents erreicht.")
                    rows.append({"id": uuid4().hex, **validated})
                else:
                    rows[current] = {"id": identifier, **validated}
            elif action in ("delete", "toggle"):
                if current is None:
                    raise ValueError("Der Sensor-Intent existiert nicht.")
                if action == "delete":
                    rows.pop(current)
                else:
                    rows[current]["enabled"] = not rows[current]["enabled"]
            else:
                raise ValueError("Unbekannte Sensor-Intent-Aktion.")
            await self.store.async_save({"items": rows})
            self.rows = rows
            return self.snapshot()

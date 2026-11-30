"""Admin-managed, read-only sensor intents.

Exact phrases and a fixed {zeitraum} slot (today/week/month/year) can read
one or two pre-aggregated Home Assistant sensors. No arbitrary regex, Jinja,
code evaluation, service calls, Recorder calculations or inferred entities.
Data is stored independently of built-in TAFA intents and App options.
"""
import asyncio
import math
import re
from datetime import datetime, timezone
from uuid import uuid4

from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .local_intents import normalize, classify

MAX_ITEMS = 40
MAX_PHRASES = 12
DEFAULT_RESPONSE = "{name}: {wert} {einheit}."
ENTITY = re.compile(r"^(?:sensor|binary_sensor|input_number|input_boolean|input_select|counter|number|select)\.[a-z0-9_]+$")
VALID_ID = re.compile(r"^[0-9a-f]{32}$")
PERIODS = ("heute", "woche", "monat", "jahr")
PERIOD_LABELS = {
    "heute": "heute",
    "woche": "diese Woche",
    "monat": "diesen Monat",
    "jahr": "dieses Jahr",
}
PERIOD_SYNONYMS = {
    "heute": ("heute", "am heutigen tag", "heute bisher"),
    "woche": ("diese woche", "dieser woche", "in dieser woche",
              "in der aktuellen woche", "diese woche bisher"),
    "monat": ("diesen monat", "diesem monat", "in diesem monat",
              "im laufenden monat", "im aktuellen monat",
              "diesen monat bisher"),
    "jahr": ("dieses jahr", "diesem jahr", "in diesem jahr",
             "im laufenden jahr", "im aktuellen jahr", "dieses jahr bisher"),
}
ALLOWED_TOKENS = frozenset(("wert", "einheit", "name", "wert2", "einheit2",
                            "name2", "zeitraum", "status"))
TOKEN = re.compile(r"\{(wert2|einheit2|name2|wert|einheit|name|zeitraum|status)\}")
SLOT = "{zeitraum}"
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
DETECT = (
    ("heute", re.compile(r"\b(?:heute|tagesverbrauch|tageskosten)\b")),
    ("woche", re.compile(r"\b(?:woche\w*|wochenverbrauch|wochenkosten)\b")),
    ("monat", re.compile(r"\b(?:monat\w*|monatsverbrauch|monatskosten|monatsbilanz)\b")),
    ("jahr", re.compile(r"\b(?:jahr\w*|jahresverbrauch|jahreskosten|jahresbilanz)\b")),
)



# Bounded Home Assistant-style sentence grammar: (a|b) required and [word] optional.
# No nesting, regular expressions, executable templates or HA service calls.
_PATTERN_PART = re.compile(r"\(([^()\[\]]+)\)|\[([^\[\]()]+)\]")
MAX_PATTERN_EXPANSIONS = 192
MAX_ROW_EXPANSIONS = 1024


def expand_sentence_pattern(value):
    """Expand only literal alternatives and optional text, with strict limits."""
    if not isinstance(value, str) or not 3 <= len(value.strip()) <= 140:
        raise ValueError("Sprachvariante muss 3 bis 140 Zeichen lang sein.")
    if any(char in value for char in ("\\", "*", "^", "$", "\n", "\r")):
        raise ValueError("Nur (A|B), [Wort] und {zeitraum} sind erlaubt.")
    variants = [""]
    cursor = 0
    for group in _PATTERN_PART.finditer(value):
        literal = value[cursor:group.start()]
        if any(c in literal for c in "()[]|"):
            raise ValueError("Ungültige oder verschachtelte Satzklammer.")
        options = (group.group(1).split("|") if group.group(1) is not None
                   else [""] + group.group(2).split("|"))
        if any(not alternative.strip() for alternative in options if alternative != ""):
            raise ValueError("Leere Alternativen sind nicht zulässig.")
        if any(alternative == "" for alternative in options[1:]):
            raise ValueError("Leere Alternativen sind nicht zulässig.")
        if len(variants) * len(options) > MAX_PATTERN_EXPANSIONS:
            raise ValueError("Zu viele Satzvarianten (maximal 192 pro Zeile).")
        variants = [prefix + literal + alternative for prefix in variants
                    for alternative in options]
        cursor = group.end()
    tail = value[cursor:]
    if any(c in tail for c in "()[]|"):
        raise ValueError("Ungültige oder nicht geschlossene Satzklammer.")
    seen, normalized = set(), []
    for text in variants:
        phrase = clean_phrase(text + tail, allow_slot=True)
        if phrase not in seen:
            seen.add(phrase)
            normalized.append(phrase)
    return tuple(normalized)


def clean_phrase(value, allow_slot=False):
    if not isinstance(value, str) or len(value) > 140:
        raise ValueError("Sprachbefehl muss Text mit maximal 140 Zeichen sein.")
    lowered = value.casefold()
    if allow_slot and SLOT in lowered:
        if lowered.count(SLOT) != 1:
            raise ValueError("Nur ein {zeitraum}-Platzhalter pro Sprachvariante.")
        raw = lowered.replace(SLOT, " tafazeitraumslot ")
        if "{" in raw or "}" in raw:
            raise ValueError("Unbekannter Platzhalter im Sprachbefehl.")
        s = normalize(raw).replace("tafazeitraumslot", SLOT)
    else:
        if "{" in value or "}" in value:
            raise ValueError("Nur {zeitraum} ist als Sprach-Platzhalter erlaubt.")
        s = normalize(value)
    s = re.sub(r"^(?:(?:hey )?(?:jarvis|jervis|tafa) |bitte )+", "", s)
    if (not 3 <= len(s) <= 140 or len(s.split()) > 22
            or UNSAFE.search(s.replace(SLOT, ""))):
        raise ValueError("Nur eindeutige, aktuelle Leseabfragen sind erlaubt.")
    return s


def period_from_phrase(phrase):
    hits = [period for period, pat in DETECT if pat.search(phrase)]
    return hits[0] if len(hits) == 1 else None


def validate_entity(raw, optional=False):
    if raw == "" and optional:
        return ""
    if not isinstance(raw, str) or not ENTITY.fullmatch(raw):
        raise ValueError("Es muss eine gültige sensor.*-Entität ausgewählt werden.")
    return raw


def validate_answer(text, *, allow_empty=False):
    if not isinstance(text, str) or len(text) > 320 or ("\n" in text or "\r" in text):
        raise ValueError("Antwortvorlage darf höchstens 320 Zeichen ohne Zeilenumbruch haben.")
    if not text and allow_empty:
        return ""
    if not text or "{" in TOKEN.sub("", text) or "}" in TOKEN.sub("", text):
        raise ValueError("Nur feste TAFA-Platzhalter sind erlaubt (kein Jinja oder Python).")
    return text

def validate_rules(value):
    if not isinstance(value, list) or len(value) > 4:
        raise ValueError("Maximal vier Zustandsregeln sind erlaubt.")
    items, used = [], set()
    for item in value:
        if not isinstance(item, dict) or set(item) - {"state", "response"}:
            raise ValueError("Zustandsregel hat ungültige Felder.")
        state = item.get("state", "")
        if not isinstance(state, str) or not 1 <= len(state) <= 48 or state.strip() != state:
            raise ValueError("Zustandsregel benötigt einen gültigen Status.")
        if any(c in state for c in ("{", "}", "\n", "\r", "|")):
            raise ValueError("Ungültiger Zustandswert.")
        key = state.casefold()
        if key in used or key in ("unknown", "unavailable", "none"):
            raise ValueError("Doppelte oder reservierte Zustandsregel.")
        used.add(key)
        items.append({"state": state, "response": validate_answer(item.get("response", ""))})
    return items

def validate_row(value):
    if not isinstance(value, dict):
        raise ValueError("Ungültiger Sensor-Intent.")
    name = value.get("name", "")
    phrases = value.get("phrases", [])
    template = value.get("response", DEFAULT_RESPONSE)
    if (not isinstance(name, str) or not 2 <= len(name.strip()) <= 70
            or "\n" in name or "\r" in name):
        raise ValueError("Bezeichnung muss 2 bis 70 Zeichen haben.")
    primary = validate_entity(value.get("entity_id", ""), optional=True)
    secondary = validate_entity(value.get("secondary_entity_id", ""), optional=True)
    if secondary and not primary:
        raise ValueError("Zweiten Sensor nur zusammen mit dem ersten zuordnen.")
    periods = value.get("periods", {})
    if not isinstance(periods, dict) or set(periods) - set(PERIODS):
        raise ValueError("Ungültige Zeiträume. Erlaubt: heute, woche, monat, jahr.")
    clean_periods = {}
    for period, pair in periods.items():
        if not isinstance(pair, dict) or set(pair) - {"entity_id", "secondary_entity_id"}:
            raise ValueError("Ein Zeitraum enthält ungültige Sensorfelder.")
        first = validate_entity(pair.get("entity_id", ""), optional=True)
        second = validate_entity(pair.get("secondary_entity_id", ""), optional=True)
        if second and not first:
            raise ValueError("Zeitbereich benötigt zuerst einen Hauptsensor.")
        if first:
            clean_periods[period] = {"entity_id": first, "secondary_entity_id": second}
    if not primary and not clean_periods:
        raise ValueError("Mindestens einen Sensor oder einen Zeitbereich zuordnen.")
    if not isinstance(phrases, list) or not 1 <= len(phrases) <= MAX_PHRASES:
        raise ValueError("1 bis 12 Sprachvarianten sind erlaubt.")
    cleaned = []
    for raw in phrases:
        expand_sentence_pattern(raw)  # Validation covers every expanded variant.
        # Preserve the syntax on editable records; plain phrases remain normalized.
        cleaned.append(clean_phrase(raw, allow_slot=True)
                       if not any(c in raw for c in "()[]|") else raw.strip())
    if len(set(cleaned)) != len(cleaned):
        raise ValueError("Doppelte Sprachvarianten sind nicht erlaubt.")
    if any(SLOT in x for x in cleaned) and not clean_periods:
        raise ValueError("Für {zeitraum} muss mindestens ein Zeitraum konfiguriert sein.")
    template = validate_answer(template)
    rules = validate_rules(value.get("state_rules", []))
    unavailable = validate_answer(value.get("unavailable_response", ""), allow_empty=True)
    stale_response = validate_answer(value.get("stale_response", ""), allow_empty=True)
    freshness = value.get("stale_after_minutes", 0)
    if not isinstance(freshness, int) or isinstance(freshness, bool) or not 0 <= freshness <= 1440:
        raise ValueError("Messwert-Aktualität muss 0 bis 1440 Minuten betragen.")
    if any(token in reply for reply in ([template, unavailable, stale_response] + [rule["response"] for rule in rules]) for token in ("{wert2}", "{einheit2}", "{name2}")):
        pairs = ([{"entity_id": primary, "secondary_entity_id": secondary}] if primary else [])
        pairs += list(clean_periods.values())
        if not all(pair["secondary_entity_id"] for pair in pairs):
            raise ValueError("Antwort enthält zweite Sensorwerte, aber ein zweiter Sensor fehlt.")
    if not isinstance(value.get("enabled", True), bool) or not isinstance(value.get("infobox", True), bool):
        raise ValueError("Aktivierung und Infobox müssen boolesch sein.")
    return {
        "name": name.strip(), "entity_id": primary, "secondary_entity_id": secondary,
        "periods": clean_periods, "phrases": cleaned, "response": template,
        "state_rules": rules, "unavailable_response": unavailable,
        "stale_after_minutes": freshness, "stale_response": stale_response,
        "enabled": value.get("enabled", True), "infobox": value.get("infobox", True),
    }


def expanded_phrases(row):
    for authored_phrase in row["phrases"]:
        for phrase in expand_sentence_pattern(authored_phrase):
            if SLOT in phrase:
                for period, variants in PERIOD_SYNONYMS.items():
                    for variant in variants:
                        yield clean_phrase(phrase.replace(SLOT, variant)), period
            else:
                yield phrase, period_from_phrase(phrase) if row["periods"] else None


def index_rows(rows):
    result = {}
    for row in rows:
        if not row["enabled"]:
            continue
        unique_for_row = set()
        for phrase, period in expanded_phrases(row):
            unique_for_row.add(phrase)
            if len(unique_for_row) > MAX_ROW_EXPANSIONS:
                raise ValueError("Zu viele Satzvarianten pro Intent (maximal 1024).")
            previous = result.get(phrase)
            if previous and previous[0]["id"] != row["id"]:
                raise ValueError("Eine Sprachvariante wird bereits von einem anderen Intent benutzt.")
            result[phrase] = (row, period)
    return result


def display_value(state):
    raw = str(state.state).strip()
    try:
        val = float(raw)
        if math.isfinite(val):
            return f"{val:.2f}".rstrip("0").rstrip(".").replace(".", ",")
    except (TypeError, ValueError, OverflowError):
        pass
    return raw[:100]


def valid_state(state):
    return (state is not None and str(state.state).lower() not in
            ("", "unknown", "unavailable", "none"))


def choose_pair(row, period):
    if period:
        return row["periods"].get(period)
    if row["entity_id"]:
        return {"entity_id": row["entity_id"],
                "secondary_entity_id": row["secondary_entity_id"]}
    return None


def render_response(row, states, period=None):
    if not states or not valid_state(states[0]):
        return row.get("unavailable_response") or (row["name"] + ": Der Sensor ist momentan nicht verfügbar.")
    secondary = states[1] if len(states) > 1 else None
    if len(states) > 1 and not valid_state(secondary):
        return row.get("unavailable_response") or (row["name"] + ": Der zweite Sensor ist momentan nicht verfügbar.")
    response = next((rule["response"] for rule in row.get("state_rules", [])
                     if rule["state"].casefold() == str(states[0].state).casefold()), row["response"])
    fields = {
        "name": row["name"],
        "status": str(states[0].state)[:100],
        "zeitraum": PERIOD_LABELS.get(period, "aktuell"),
        "wert": display_value(states[0]),
        "einheit": str(states[0].attributes.get("unit_of_measurement") or "")[:24],
        "wert2": display_value(secondary) if secondary else "",
        "einheit2": str(secondary.attributes.get("unit_of_measurement") or "")[:24] if secondary else "",
        "name2": str(secondary.name)[:80] if secondary else "",
    }
    return TOKEN.sub(lambda match: fields[match.group(1)], response).strip()[:700]


class SensorIntents:
    def __init__(self, hass, entry):
        self.hass = hass
        self.store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.sensor_intents")
        self.rows = []
        self.index = {}
        self.lock = asyncio.Lock()

    async def load(self):
        saved = await self.store.async_load()
        data = saved.get("items", []) if isinstance(saved, dict) else []
        valid = []
        for row in data[:MAX_ITEMS] if isinstance(data, list) else []:
            try:
                if not isinstance(row, dict) or not VALID_ID.fullmatch(str(row.get("id", ""))):
                    continue
                valid.append({"id": row["id"], **validate_row(row)})
            except (ValueError, TypeError):
                continue
        self.rows = valid
        self.index = index_rows(valid)

    def snapshot(self):
        from .sensor_quality import intent_quality
        return {"items": [dict(row, phrases=list(row["phrases"]),
                               periods={k:dict(v) for k,v in row["periods"].items()})
                          for row in self.rows],
                "quality": {row["id"]: intent_quality(row, self.hass.states.get)
                            for row in self.rows},
                "limit": MAX_ITEMS, "phrase_limit": MAX_PHRASES, "periods": list(PERIODS)}

    def preview(self, *, pattern="", phrase="", ignore_id=""):
        """Read-only expansion and conflict check, no services or entity reads."""
        if not isinstance(pattern, str) or len(pattern) > 140:
            raise ValueError("Satzmuster darf höchstens 140 Zeichen lang sein.")
        if not isinstance(phrase, str) or len(phrase) > 140:
            raise ValueError("Testsatz darf höchstens 140 Zeichen lang sein.")
        if not isinstance(ignore_id, str) or len(ignore_id) > 32:
            raise ValueError("Ungültige Intent-Kennung.")
        result = {"samples": [], "variant_count": 0, "conflicts": [],
                  "conflict_count": 0, "built_in": [], "built_in_count": 0,
                  "match": None, "classifier": None}
        if pattern.strip():
            candidate = {"phrases": [pattern], "periods": {}}
            variants = list(dict.fromkeys(p for p, _ in expanded_phrases(candidate)))
            if len(variants) > MAX_ROW_EXPANSIONS:
                raise ValueError("Zu viele Satzvarianten.")
            result["variant_count"] = len(variants)
            result["samples"] = variants[:32]
            for variant in variants:
                existing = self.index.get(variant)
                if existing and existing[0]["id"] != ignore_id:
                    result["conflict_count"] += 1
                    if len(result["conflicts"]) < 12:
                        result["conflicts"].append({
                            "phrase": variant,
                            "intent": existing[0]["name"][:70],
                        })
                builtin = classify(variant)
                if builtin not in (None, "ambiguous"):
                    result["built_in_count"] += 1
                    if len(result["built_in"]) < 12:
                        result["built_in"].append({"phrase": variant, "route": builtin})
        if phrase.strip():
            # The tester is intentionally passive: do not dispatch a command.
            normalized = normalize(phrase)
            normalized = re.sub(r"^(?:(?:hey )?(?:jarvis|jervis|tafa) |bitte )+", "", normalized)
            matched = self.index.get(normalized)
            result["match"] = ({"id": matched[0]["id"],
                                 "name": matched[0]["name"][:70],
                                 "period": matched[1]}
                                if matched else None)
            result["classifier"] = classify(phrase)
        return result

    def match_details(self, phrase):
        try:
            return self.index.get(clean_phrase(phrase))
        except ValueError:
            return None

    def match(self, phrase):
        match = self.match_details(phrase)
        return match[0] if match else None

    def source_info(self, row, phrase):
        details = self.match_details(phrase)
        period = details[1] if details else None
        pair = choose_pair(row, period)
        if pair is None:
            return {"period": period, "sources": {}}
        sources = {"sensor_custom":pair["entity_id"]}
        if pair.get("secondary_entity_id"):
            sources["sensor_secondary"] = pair["secondary_entity_id"]
        return {"period": period, "sources": sources}

    async def answer(self, row, context, phrase=None):
        selection = self.source_info(row, phrase or row["phrases"][0])
        period = selection["period"]
        sources = selection["sources"]
        if not sources:
            return ("Für " + PERIOD_LABELS.get(period, "diese Abfrage") +
                    " ist noch keine Datenquelle konfiguriert.")
        ids = list(sources.values())
        if context.user_id is not None:
            user = await self.hass.auth.async_get_user(context.user_id)
            if not user or any(not user.permissions.check_entity(entity, POLICY_READ)
                               for entity in ids):
                return row["name"] + ": Zugriff auf die Sensoren nicht erlaubt."
        states = [self.hass.states.get(entity) for entity in ids]
        if any(not valid_state(state) for state in states):
            return row.get("unavailable_response") or (row["name"] + ": Der Sensor ist momentan nicht verfügbar.")
        freshness = row.get("stale_after_minutes", 0)
        if freshness:
            state_time = getattr(states[0], "last_updated", None)
            try:
                is_stale = (state_time is None or
                            (datetime.now(timezone.utc) - state_time).total_seconds() > freshness * 60)
            except (TypeError, ValueError):
                is_stale = True
            if is_stale:
                return row.get("stale_response") or (row["name"] + ": Der Messwert ist nicht mehr aktuell.")
        return render_response(row, states, period)

    async def edit(self, action, identifier="", data=None):
        async with self.lock:
            rows = [dict(row) for row in self.rows]
            current = next((i for i,row in enumerate(rows) if row["id"] == identifier), None)
            if action == "upsert":
                validated = validate_row(data)
                if current is None and identifier:
                    raise ValueError("Der Sensor-Intent existiert nicht.")
                all_ids = [x for pair in ([validated] + list(validated["periods"].values()))
                           for x in (pair["entity_id"], pair["secondary_entity_id"]) if x]
                if any(self.hass.states.get(entity) is None for entity in all_ids):
                    raise ValueError("Ein ausgewählter Home-Assistant-Sensor existiert nicht.")
                if current is None:
                    if len(rows) >= MAX_ITEMS:
                        raise ValueError("Maximale Anzahl Sensor-Intents erreicht.")
                    rows.append({"id":uuid4().hex, **validated})
                else:
                    rows[current] = {"id":identifier, **validated}
            elif action in ("delete", "toggle"):
                if current is None:
                    raise ValueError("Der Sensor-Intent existiert nicht.")
                if action == "delete":
                    rows.pop(current)
                else:
                    rows[current]["enabled"] = not rows[current]["enabled"]
            else:
                raise ValueError("Unbekannte Sensor-Intent-Aktion.")
            index = index_rows(rows)
            await self.store.async_save({"items":rows})
            self.rows, self.index = rows, index
            return self.snapshot()

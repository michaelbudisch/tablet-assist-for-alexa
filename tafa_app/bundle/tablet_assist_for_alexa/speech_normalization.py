"""Deterministic German speech formatting; do not modify displayed text."""
import re

_SMALL = ("null", "eins", "zwei", "drei", "vier", "fünf", "sechs", "sieben",
          "acht", "neun", "zehn", "elf", "zwölf", "dreizehn", "vierzehn",
          "fünfzehn", "sechzehn", "siebzehn", "achtzehn", "neunzehn")
_TENS = ("", "", "zwanzig", "dreißig", "vierzig", "fünfzig",
         "sechzig", "siebzig", "achtzig", "neunzig")


def cardinal(n, standalone=True):
    if n < 20:
        return "ein" if n == 1 and not standalone else _SMALL[n]
    if n < 100:
        return (cardinal(n % 10, False) + "und" if n % 10 else "") + _TENS[n // 10]
    if n < 1000:
        return cardinal(n // 100, False) + "hundert" + (cardinal(n % 100, standalone) if n % 100 else "")
    return cardinal(n // 1000, False) + "tausend" + (cardinal(n % 1000, standalone) if n % 1000 else "")


# Protect technical tokens (URLs, addresses, dates, versions, entity IDs).
# Numeric quantities must be complete tokens; leading-zero IDs stay unchanged.
_PATTERN = re.compile(
    r"(?P<protected>https?://\S+|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|"
    r"\b\d{1,4}[-./]\d{1,4}[-./]\d{1,4}(?:[-./]\d{1,4})*\b|"
    r"\b[vV]\d+(?:\.\d+)+\b|"
    r"\b[\w]+(?:[._-][\w]+)+\b(?<!\d))|"
    r"(?P<clock>(?<![\w:./-])(?:[01]?\d|2[0-3]):[0-5]\d"
    r"(?:[ \t]*Uhr\b)?(?![\w:/-]|\.\d))|"
    r"(?P<number>(?<![\w.,:/-])[-−+]?(?:0|[1-9]\d{0,5})(?:,\d{1,4})?"
    r"(?![\w:/-]|[.,]\d))",
    re.IGNORECASE,
)


def _spoken_number(raw, following):
    sign = ""
    if raw[0] in "-−+":
        sign = "plus " if raw[0] == "+" else "minus "
        raw = raw[1:]
    whole, sep, fraction = raw.partition(",")
    # Keep years in their familiar German spoken form; cardinal also works.
    one = int(whole) == 1 and not sep
    unit = re.match(r"\s*(?:Uhr|Cent|Euro|Grad|Watt|Kilowatt|Prozent|Liter|Meter|Sekunden?|Minuten?|Stunden?|kWh|kW|W|°C|%)\b", following, re.I)
    spoken = cardinal(int(whole), not (one and unit))
    if sep:
        spoken += " Komma " + " ".join(_SMALL[int(d)] for d in fraction)
    return sign + spoken


def normalize_speech(text, limit=500):
    """Expand ordinary numbers and 24h times within the existing API limit.

    Keep technical tokens intact. Never truncate the requested utterance.
    When expansion exceeds the budget, prioritize clock expressions.
    """
    matches = list(_PATTERN.finditer(text))
    changes = {}
    remaining = limit - len(text)
    for clock_pass in (True, False):
        for m in matches:
            if m.lastgroup == "protected" or (m.lastgroup == "clock") != clock_pass:
                continue
            raw = m.group()
            if clock_pass:
                h, minute = map(int, re.match(r"(\d+):(\d+)", raw).groups())
                spoken = cardinal(h, False) + " Uhr"
                if minute:
                    spoken += " " + cardinal(minute)
            else:
                spoken = _spoken_number(raw, text[m.end():])
            delta = len(spoken) - len(raw)
            if delta <= remaining:
                changes[m.start()] = (m.end(), spoken)
                remaining -= delta
    out, start = [], 0
    for pos, (end, spoken) in sorted(changes.items()):
        out.extend((text[start:pos], spoken))
        start = end
    out.append(text[start:])
    return "".join(out)

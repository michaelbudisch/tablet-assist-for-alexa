"""Read-only quality labels for explicitly configured HA sensor intents.

Statistics validity is deliberately not inferred from a sensor's live state.
"""
from datetime import datetime, timezone

UNKNOWN = {"unknown", "unavailable", "none"}


def source_quality(state, freshness_minutes=0, now=None):
    if state is None:
        return "missing"
    value = str(getattr(state, "state", "unavailable")).casefold()
    if value in UNKNOWN:
        return "unavailable"
    if not freshness_minutes:
        return "available"
    updated = getattr(state, "last_updated", None)
    if updated is None:
        return "stale"
    try:
        instant = now or datetime.now(timezone.utc)
        seconds = (instant - updated).total_seconds()
        if seconds < -60 or seconds > freshness_minutes * 60:
            return "stale"
    except (ValueError, TypeError):
        return "stale"
    return "available"


def intent_quality(row, get_state):
    freshness = row.get("stale_after_minutes", 0)
    sources = {}
    primary = row.get("entity_id")
    if primary:
        sources["primary"] = source_quality(get_state(primary), freshness)
    secondary = row.get("secondary_entity_id")
    if secondary:
        sources["secondary"] = source_quality(get_state(secondary), freshness)
    for period, pair in row.get("periods", {}).items():
        if not isinstance(pair, dict):
            continue
        key = pair.get("entity_id")
        if key:
            sources[period] = source_quality(get_state(key), freshness)
        extra = pair.get("secondary_entity_id")
        if extra:
            sources[period + "_secondary"] = source_quality(get_state(extra), freshness)
    if not sources:
        state = "missing"
    elif "missing" in sources.values() or "unavailable" in sources.values():
        state = "unavailable"
    elif "stale" in sources.values():
        state = "stale"
    else:
        state = "available"
    return {"status": state, "sources": sources, "statistics_checked": False}

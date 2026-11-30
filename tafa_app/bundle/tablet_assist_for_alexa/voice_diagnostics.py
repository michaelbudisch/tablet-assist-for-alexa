"""Bounded, private, in-memory TAFA voice diagnostics.

The HA Assist STT/TTS APIs do not always expose a shared request/device ID.
Uncorrelated stages deliberately stay separate instead of being guessed by time.
No audio, transcripts, generated speech, auth identifiers or URLs are stored.
"""
from collections import deque
from contextvars import ContextVar
from datetime import datetime, timezone
from time import monotonic
from uuid import uuid4

_ACTIVE = ContextVar("tafa_active_voice_trace", default=None)
_ALLOWED = frozenset(("conversation", "stt", "tts_stream", "announcement",
                      "reminder", "ha_sentences", "local_data", "llm",
                      "response", "infobox_event", "routing", "wakeword", "action"))
_REASONS = frozenset(("", "accepted", "stale", "wrong_phrase", "muted",
                      "cooldown", "other_device_won", "state_confirmed"))


def _label(value, limit=80):
    """Keep only bounded diagnostic metadata, never arbitrary exception text."""
    if not isinstance(value, str):
        return ""
    return value[:limit]


class VoiceTrace:
    def __init__(self, store, kind, device_id="", route=""):
        self.store = store
        self.started = store.clock()
        self.created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        self.id = uuid4().hex
        self.kind = kind if kind in _ALLOWED else "conversation"
        self.device_id = _label(device_id)
        self.route = _label(route)
        self.steps = []
        self.closed = False

    def mark(self, stage, duration_ms=0, status="ok"):
        if self.closed or stage not in _ALLOWED or len(self.steps) >= 16:
            return
        self.steps.append({"stage": stage, "duration_ms": max(0, int(duration_ms)),
                           "status": status if status in ("ok", "miss", "error", "published",
                                                          "disabled") else "error"})

    def finish(self, status="ok", *, backend="", fallback=False, reason=""):
        if self.closed:
            return
        self.closed = True
        if status == "ok" and any(step["status"] == "error" for step in self.steps):
            status = "error"
        elapsed = max(0, round((self.store.clock() - self.started) * 1000))
        # Select a handler only from an observed successful stage. No
        # STT/TTS/wake event is ever joined by clock proximity.
        resolved_by = next((step["stage"] for step in self.steps
                            if step["stage"] in ("announcement", "reminder",
                                               "ha_sentences", "local_data", "llm")
                            and step["status"] == "ok"), "")
        self.store._save({
            "id": self.id, "created_at": self.created_at,
            "kind": self.kind, "device_id": self.device_id, "route": self.route,
            "status": status if status in ("ok", "error", "miss") else "error",
            "duration_ms": elapsed, "backend": _label(backend, 40),
            "fallback": bool(fallback), "steps": list(self.steps),
            "reason": reason if reason in _REASONS else "",
            "resolved_by": resolved_by,
            "correlated": self.kind == "conversation",
        })


class VoiceDiagnostics:
    """Finished traces only, max 48 and 15 minutes, scoped to one HA process."""
    def __init__(self, clock=monotonic, capacity=48, ttl_seconds=900):
        self.clock = clock
        self.capacity = min(48, max(1, int(capacity)))
        self.ttl_seconds = min(900, max(1, int(ttl_seconds)))
        self._items = deque(maxlen=self.capacity)
        self._started_at = self.clock()
        self._observed_total = 0
        self._last_observed_at = None

    def begin(self, kind, *, device_id="", route=""):
        return VoiceTrace(self, kind, device_id=device_id, route=route)

    def record(self, kind, *, backend="", status="ok", duration_ms=0,
               fallback=False, device_id="", reason=""):
        trace = self.begin(kind, device_id=device_id, route=backend)
        trace.started -= max(0, float(duration_ms)) / 1000
        trace.mark(kind, duration_ms, status if status in ("ok", "miss", "error") else "error")
        # No arbitrary request or spoken text is part of the trace.
        trace.finish(status, backend=backend, fallback=fallback, reason=reason)

    def _save(self, record):
        now = self.clock()
        self._observed_total += 1
        self._last_observed_at = now
        self._items.append((now, record))
        self._prune()

    def statistics(self):
        """Counts only, never persisted. Expired events are not 'since restart'."""
        now = self.clock()
        return {
            "observed_total": self._observed_total,
            "uptime_seconds": max(0, int(now - self._started_at)),
            "last_event_seconds_ago": (
                max(0, int(now - self._last_observed_at))
                if self._last_observed_at is not None else None
            ),
        }

    def _prune(self):
        cutoff = self.clock() - self.ttl_seconds
        while self._items and self._items[0][0] <= cutoff:
            self._items.popleft()

    def snapshot(self, limit=20):
        self._prune()
        amount = min(self.capacity, max(1, int(limit)))
        # Return copies: caller cannot mutate stored traces.
        return [
            {**item, "steps": [dict(step) for step in item["steps"]]}
            for _, item in list(self._items)[-amount:][::-1]
        ]


def active_trace():
    return _ACTIVE.get()


def enter_trace(trace):
    return _ACTIVE.set(trace)


def exit_trace(token):
    _ACTIVE.reset(token)


async def timed(stage, operation):
    trace = active_trace()
    if trace is None:
        return await operation
    start = trace.store.clock()
    try:
        result = await operation
    except Exception:
        trace.mark(stage, (trace.store.clock() - start) * 1000, "error")
        raise
    trace.mark(stage, (trace.store.clock() - start) * 1000,
               "ok" if result is not None else "miss")
    return result

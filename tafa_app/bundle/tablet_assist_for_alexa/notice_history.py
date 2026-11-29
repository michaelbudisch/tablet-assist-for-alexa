"""Privacy-preserving, bounded in-memory history of TAFA announce service calls.

No spoken text, generated URLs, audio, credentials or full HA contexts are stored.
An accepted HA notify service call is NOT a device playback receipt.
"""
from collections import deque
from datetime import datetime, timezone
from time import monotonic
import re

_EVENT = re.compile(r"^[a-z][a-z0-9_]{0,47}$")
_STAGES = frozenset(("validate", "select", "generate", "delivery", "accepted"))
_STATUSES = frozenset(("accepted", "failed", "rejected"))
_KINDS = frozenset(("automatic", "test"))


class NoticeHistory:
    def __init__(self, clock=monotonic, capacity=64, ttl_seconds=86400):
        self.clock = clock
        self.capacity = min(64, max(1, int(capacity)))
        self.ttl_seconds = min(86400, max(1, int(ttl_seconds)))
        self._records = deque(maxlen=self.capacity)

    def record(self, *, event="", stage="validate", status="rejected",
               kind="automatic",
               target_count=0, duration_ms=0):
        label = event if isinstance(event, str) and _EVENT.fullmatch(event) else "manual"
        entry = {
            "event": label,
            "kind": kind if kind in _KINDS else "automatic",
            "stage": stage if stage in _STAGES else "validate",
            "status": status if status in _STATUSES else "failed",
            "target_count": max(0, min(32, int(target_count))),
            "duration_ms": max(0, int(duration_ms)),
            "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        self._records.append((self.clock(), entry))
        self._prune()

    def _prune(self):
        cutoff = self.clock() - self.ttl_seconds
        while self._records and self._records[0][0] <= cutoff:
            self._records.popleft()

    def snapshot(self, limit=24):
        self._prune()
        n = min(self.capacity, max(1, int(limit)))
        return {
            "items": [dict(row) for _, row in list(self._records)[-n:][::-1]],
            "retention_seconds": self.ttl_seconds,
            "capacity": self.capacity,
            "delivery_receipts": False,
            "scope": "tablet_assist_for_alexa.announce",
        }

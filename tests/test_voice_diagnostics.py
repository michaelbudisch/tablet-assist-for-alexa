"""Regression checks for the opt-in-free, non-persistent diagnostics buffer."""
import importlib.util
import unittest
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "custom_components" / "tablet_assist_for_alexa" / "voice_diagnostics.py"
spec = importlib.util.spec_from_file_location("voice_diagnostics_standalone", PATH)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class VoiceDiagnosticsTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.now = 2000.0
        self.store = module.VoiceDiagnostics(clock=lambda: self.now,
                                             capacity=2, ttl_seconds=10)

    def test_capacity_expiry_and_metadata_only(self):
        for kind in ("stt", "conversation", "tts_stream"):
            trace = self.store.begin(kind, device_id="tablet-123", route="local")
            trace.mark("local_data", 14, "ok")
            trace.finish()
            self.now += 1
        records = self.store.snapshot()
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["kind"], "tts_stream")
        self.assertFalse(records[0]["correlated"])
        self.assertTrue(records[1]["correlated"])
        self.assertNotIn("transcript", str(records))
        self.assertNotIn("audio", str(records))
        records[0]["steps"][0]["status"] = "changed"
        self.assertEqual(self.store.snapshot()[0]["steps"][0]["status"], "ok")
        self.now += 11
        self.assertEqual(self.store.snapshot(), [])

    async def test_stage_timings_and_failure_do_not_swallow_errors(self):
        trace = self.store.begin("conversation", device_id="office", route="sensor")
        token = module.enter_trace(trace)
        async def success():
            return 42
        async def failure():
            raise ValueError("Never record arbitrary exception payload")
        try:
            self.assertEqual(await module.timed("local_data", success()), 42)
            with self.assertRaises(ValueError):
                await module.timed("llm", failure())
        finally:
            module.exit_trace(token)
        trace.finish("error")
        item = self.store.snapshot()[0]
        self.assertEqual(item["status"], "error")
        self.assertEqual([s["status"] for s in item["steps"]], ["ok", "error"])
        self.assertNotIn("Never record", str(item))
        self.assertIsNone(module.active_trace())

    def test_anonymous_stt_keeps_unknown_device(self):
        self.store.record("stt", backend="homeserver", fallback=True)
        item = self.store.snapshot()[0]
        self.assertEqual(item["device_id"], "")
        self.assertFalse(item["correlated"])
        self.assertTrue(item["fallback"])


if __name__ == "__main__":
    unittest.main()

"""TAFA notice history: bounded, private, no false playback claims."""
import importlib.util
import unittest
from pathlib import Path

PATH=(Path(__file__).resolve().parents[1] / "custom_components" /
      "tablet_assist_for_alexa" / "notice_history.py")
spec=importlib.util.spec_from_file_location("tafa_notice_history_test",PATH)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class NoticeHistoryTests(unittest.TestCase):
    def setUp(self):
        self.now = 30.0
        self.hist = module.NoticeHistory(clock=lambda: self.now,
                                         capacity=2, ttl_seconds=10)

    def test_accepted_is_not_a_device_delivery_receipt(self):
        self.hist.record(event="post", status="accepted", stage="accepted",
                         target_count=2, duration_ms=500)
        snap=self.hist.snapshot()
        self.assertEqual(snap["items"][0]["target_count"], 2)
        self.assertFalse(snap["delivery_receipts"])
        self.assertEqual(snap["scope"], "tablet_assist_for_alexa.announce")
        self.assertNotIn("text", str(snap))
        self.assertNotIn("audio", str(snap))

    def test_capacity_expiry_and_copy_on_read(self):
        for event in ("post", "abfall", "solar"):
            self.hist.record(event=event,stage="select",status="rejected")
            self.now+=1
        self.assertEqual(len(self.hist.snapshot()["items"]), 2)
        view=self.hist.snapshot()
        view["items"][0]["status"]="accepted"
        self.assertEqual(self.hist.snapshot()["items"][0]["status"], "rejected")
        self.now+=11
        self.assertEqual(self.hist.snapshot()["items"], [])

    def test_reject_untrusted_event_and_never_expose_messages(self):
        self.hist.record(event="<script>alert(1)</script>",stage="arbitrary",
                         status="played",target_count=200)
        item=self.hist.snapshot()["items"][0]
        self.assertEqual(item["event"],"manual")
        self.assertEqual(item["stage"],"validate")
        self.assertEqual(item["status"],"failed")
        self.assertEqual(item["target_count"],32)


if __name__=="__main__":
    unittest.main()

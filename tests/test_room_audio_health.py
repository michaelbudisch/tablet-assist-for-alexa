"""Pure multiroom playback isolation and expired-device regression tests."""
import importlib.util
import sys
import unittest
from pathlib import Path

PATH = (Path(__file__).resolve().parents[1] / "custom_components" /
        "tablet_assist_for_alexa" / "relay" / "relay_room_audio.py")
spec = importlib.util.spec_from_file_location("tafa_room_audio_health", PATH)
audio = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audio
spec.loader.exec_module(audio)


class MultiroomHealthTests(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.transport = audio.RoomAudioTransport(clock=lambda: self.now)
        self.transport.provision("tafa_buero", "user-a")
        self.transport.provision("tafa_wohnzimmer", "user-b")
        self.first = self.transport.connect("user-a")["session"]
        self.second = self.transport.connect("user-b")["session"]
        self.transport.poll("user-a", self.first, True)
        self.transport.poll("user-b", self.second, True)

    def test_two_tablets_keep_independent_audio_jobs(self):
        job = self.transport.submit("user-a", "/api/tts_proxy/a.wav")
        self.assertTrue(job)
        self.assertFalse(self.transport.status("user-a")["ready"])
        self.assertTrue(self.transport.status("user-b")["ready"])
        self.assertEqual(self.transport.status("user-b", job)["stage"], "unknown")
        self.assertFalse(self.transport.report("user-b", self.second, job, "playing"))
        self.assertFalse(self.transport.cancel("user-b", job))
        delivered = self.transport.poll("user-a", self.first, True)
        self.assertEqual(delivered["id"], job)
        self.assertEqual(delivered["path"], "/api/tts_proxy/a.wav")
        self.assertTrue(self.transport.report("user-a", self.first, job, "done"))
        self.assertEqual(self.transport.status("user-a", job)["stage"], "done")

    def test_stale_player_and_jobs_expire_without_cross_room_delivery(self):
        job = self.transport.submit("user-a", "/api/tts_proxy/test.wav")
        self.now += audio.HEARTBEAT_TTL + 1
        self.assertFalse(self.transport.status("user-a")["online"])
        self.assertEqual(self.transport.status("user-a", job)["stage"], "expired")
        self.assertFalse(self.transport.status("user-b")["online"])
        with self.assertRaises(PermissionError):
            self.transport.poll("user-a", self.first, True)
        with self.assertRaises(PermissionError):
            self.transport.poll("user-b", self.second, True)
        replacement = self.transport.connect("user-a")
        self.assertNotEqual(replacement["session"], self.first)

    def test_invalid_proxy_path_and_second_connection_are_denied(self):
        with self.assertRaises(RuntimeError):
            self.transport.connect("user-a")
        with self.assertRaises(ValueError):
            self.transport.submit("user-a", "https://example.org/audio")
        with self.assertRaises(PermissionError):
            self.transport.status("unknown-user")
        self.assertEqual(len(self.transport.sessions), 2)


if __name__ == "__main__":
    unittest.main()

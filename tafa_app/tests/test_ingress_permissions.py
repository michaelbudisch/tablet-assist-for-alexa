"""Regression tests: authenticated Supervisor Ingress groups, not per-request WS."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ingress_permissions as p

PEER = "172.30.32.2"
USER = "1234567890abcdef1234567890abcdef"


class IngressAccessTests(unittest.TestCase):
    def test_only_authenticated_users_from_supervisor_peer(self):
        with patch.object(p, "load_supervisor_options", return_value={"allow_user_tablet_settings": True}):
            self.assertTrue(p.ingress_allowed(PEER, USER, "system-users", "token"))
            self.assertTrue(p.ingress_allowed(PEER, USER, "", "token"))
            for peer, identifier in [
                ("192.168.1.1", USER), (PEER, ""), (PEER, "not-a-user"),
                (PEER, "anything\n" + USER), (PEER, USER.upper() + "z"),
            ]:
                self.assertFalse(p.ingress_allowed(peer, identifier, "system-admin", "token"))
            self.assertFalse(p.ingress_allowed(PEER, USER, "system-admin", ""))
            self.assertFalse(p.ingress_allowed(PEER, USER, None, "token"))

    def test_checkbox_controls_non_admin_and_never_uses_websocket(self):
        with patch.object(p, "load_supervisor_options", return_value={"allow_user_tablet_settings": False}) as opts:
            self.assertFalse(p.ingress_allowed(PEER, USER, "system-users", "token"))
            opts.assert_called_once_with("token")
        with patch.object(p, "load_supervisor_options", return_value={"allow_user_tablet_settings": True}):
            self.assertTrue(p.ingress_allowed(PEER, USER, "system-users", "token"))
        with patch.object(p, "load_supervisor_options", return_value={}):
            self.assertFalse(p.ingress_allowed(PEER, USER, "system-users", "token"))
        self.assertNotIn("websocket", p.ingress_allowed.__code__.co_names)

    def test_admin_signed_group_does_not_depend_on_core_or_supervisor_options(self):
        with patch.object(p, "load_supervisor_options", side_effect=RuntimeError("Core WS 502")) as opts:
            self.assertTrue(p.ingress_allowed(PEER, USER, "system-users,system-admin", "token"))
            self.assertFalse(p.ingress_allowed(PEER, USER, "system-admin-other", "token"))
            opts.assert_called_once_with("token")
        self.assertTrue(p.ingress_allowed("127.0.0.1", "", "", ""))
        self.assertFalse(p.ingress_allowed(PEER, "", "system-admin", "token"))

    def test_missing_or_unavailable_options_fail_closed_for_non_admins(self):
        for exception in (OSError("502"), RuntimeError("unavailable"), TimeoutError("timeout")):
            with patch.object(p, "load_supervisor_options", side_effect=exception):
                self.assertFalse(p.ingress_allowed(PEER, USER, "", "token"))

    def test_handler_protects_every_get_and_post_and_passes_signed_groups(self):
        import server
        handler = server.Handler
        self.assertIn("X-Remote-User-Id", handler.allowed.__code__.co_consts)
        self.assertIn("X-Remote-User-Groups", handler.allowed.__code__.co_consts)
        self.assertIn("ingress_allowed", handler.allowed.__code__.co_names)
        self.assertIn("allowed", handler.do_GET.__code__.co_names)
        self.assertIn("allowed", handler.do_POST.__code__.co_names)
        with patch.object(server, "ingress_allowed", return_value=False) as allow:
            from email.message import Message
            headers = Message()
            headers["X-Remote-User-Id"] = USER
            headers["X-Remote-User-Groups"] = "system-admin"
            from types import SimpleNamespace
            fake = SimpleNamespace(client_address=(PEER, 12345), headers=headers)
            self.assertFalse(handler.allowed(fake))
            allow.assert_called_once_with(PEER, USER, "system-admin", server.TOKEN)


if __name__ == "__main__":
    unittest.main()

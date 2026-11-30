"""Security contracts of TAFA Ingress user authorization."""
import unittest
from unittest.mock import patch
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import ingress_permissions as p

ADMIN={"active":True,"admin":True}
USER={"active":True,"admin":False}
PEER="172.30.32.2"
ID="1234567890abcdef1234567890abcdef"

class IngressAccessTests(unittest.TestCase):
    def test_only_authenticated_users_from_supervisor(self):
        with patch.object(p,"_lookup_user",return_value=USER), patch.object(p,"load_supervisor_options",return_value={"allow_user_tablet_settings":True}):
            self.assertTrue(p.ingress_allowed(PEER,ID,"secret"))
            for peer,identifier in (("192.168.1.1",ID),(PEER,""),(PEER,"not-a-user"),(PEER,"anything\\n" + ID)):
                self.assertFalse(p.ingress_allowed(peer,identifier,"secret"))
            self.assertFalse(p.ingress_allowed(PEER,ID,""))
    def test_checkbox_grants_full_center_only_to_known_active_users(self):
        with patch.object(p,"_lookup_user",return_value=USER), patch.object(p,"load_supervisor_options",return_value={"allow_user_tablet_settings":False}):
            self.assertFalse(p.ingress_allowed(PEER,ID,"secret"))
        with patch.object(p,"_lookup_user",return_value=USER), patch.object(p,"load_supervisor_options",return_value={"allow_user_tablet_settings":True}):
            self.assertTrue(p.ingress_allowed(PEER,ID,"secret"))
        with patch.object(p,"_lookup_user",return_value={"active":False,"admin":False}):
            self.assertFalse(p.ingress_allowed(PEER,ID,"secret"))
        with patch.object(p,"_lookup_user",return_value=None):
            self.assertFalse(p.ingress_allowed(PEER,ID,"secret"))
    def test_admin_stays_authorized_when_checkbox_off(self):
        with patch.object(p,"_lookup_user",return_value=ADMIN), patch.object(p,"load_supervisor_options",side_effect=AssertionError("Admin should not need checkbox")):
            self.assertTrue(p.ingress_allowed(PEER,ID,"secret"))
    def test_fail_closed_if_supervisor_lookup_fails(self):
        with patch.object(p,"_lookup_user",side_effect=RuntimeError("unavailable")):
            self.assertFalse(p.ingress_allowed(PEER,ID,"secret"))
    def test_handler_protects_all_get_post_and_voice_actions(self):
        import server
        handler=server.Handler
        self.assertIn("X-Remote-User-Id",handler.allowed.__code__.co_consts)
        self.assertIn("ingress_allowed",handler.allowed.__code__.co_names)
        self.assertIn("allowed",handler.do_GET.__code__.co_names)
        self.assertIn("allowed",handler.do_POST.__code__.co_names)
        self.assertFalse(p.ingress_allowed("192.168.1.55",ID,"secret"))
    def test_user_id_without_ownership_cannot_impersonate_admin(self):
        with patch.object(p,"_lookup_user",return_value=USER), patch.object(p,"load_supervisor_options",return_value={}):
            self.assertFalse(p.ingress_allowed(PEER,ID,"secret"))

if __name__=="__main__":
    unittest.main()

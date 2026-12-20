import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location(
    "prepare_local_nextid_account", Path(__file__).with_name("prepare-local-nextid-account.py")
)
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)


def demo_realm():
    return {
        "realm": "nextlife", "sslRequired": "none",
        "clients": [{"clientId": "nextlife-web", "publicClient": True,
                     "redirectUris": ["http://nextlife.localhost/auth/callback"]}],
        "users": [
            {"username": "demo", "enabled": True, "realmRoles": ["nextid.view"],
             "clientRoles": {"account": ["view-profile"]}},
            {"username": "other", "enabled": True},
        ],
    }


class LocalAccountSeedTest(unittest.TestCase):
    def test_only_the_requested_self_service_role_is_added(self):
        source = demo_realm()
        result = prepare.restore_self_service(source, "demo")
        self.assertEqual(result["users"][0]["clientRoles"],
                         {"account": ["view-profile", "manage-account"]})
        self.assertEqual(result["users"][0]["realmRoles"], ["nextid.view"])
        self.assertEqual(result["users"][1], source["users"][1])
        self.assertEqual(source["users"][0]["clientRoles"], {"account": ["view-profile"]})
        self.assertEqual(prepare.restore_self_service(result, "demo"), result)

    def test_rejects_missing_accounts_and_non_local_realms(self):
        with self.assertRaises(ValueError):
            prepare.restore_self_service(demo_realm(), "not-present")
        source = demo_realm()
        source["sslRequired"] = "external"
        with self.assertRaises(ValueError):
            prepare.restore_self_service(source, "demo")
        source = demo_realm()
        source["clients"][0]["redirectUris"] = ["https://example.invalid/auth/callback"]
        with self.assertRaises(ValueError):
            prepare.restore_self_service(source, "demo")

    def test_developer_view_only_on_explicitly_selected_local_superadmin(self):
        source = demo_realm()
        user = source["users"][0]
        user.update(username="superadmin", realmRoles=["nextlife.admin"])
        default = prepare.restore_self_service(source, "superadmin")
        self.assertNotIn("realm-management", default["users"][0]["clientRoles"])
        result = prepare.restore_self_service(source, "superadmin", developer_admin_view=True)
        self.assertEqual(result["users"][0]["clientRoles"]["realm-management"],
                         ["view-realm", "view-users", "query-users"])
        self.assertEqual(result["users"][1], source["users"][1])
        self.assertEqual(prepare.restore_self_service(result, "superadmin", developer_admin_view=True), result)
        with self.assertRaises(ValueError):
            prepare.restore_self_service(source, "other", developer_admin_view=True)
        user["realmRoles"] = []
        with self.assertRaises(ValueError):
            prepare.restore_self_service(source, "superadmin", developer_admin_view=True)

    def test_rejects_service_accounts_and_disabled_users(self):
        for settings in ({"serviceAccountClientId": "service"}, {"enabled": False}):
            source = demo_realm()
            source["users"][0].update(settings)
            with self.assertRaises(ValueError):
                prepare.restore_self_service(source, "demo")


if __name__ == "__main__":
    unittest.main()

import unittest
from profile_catalog import profiles_from_entries

class ProfileCatalogTests(unittest.TestCase):
    def test_only_distinct_institution_directory_names_reach_browser(self):
        def entry(name, kind="dir"):
            return {"name": name, "type": kind, "ignored": "private fixture"}
        self.assertEqual(profiles_from_entries([
            entry("muratdelen.com"), entry("harran.edu.tr"), entry("sanliurfa.bel.tr"),
            entry("harran.edu.tr"), entry("bad..test"), entry("lookslike.test","file"),
            entry("src"),
        ]), [{"domain":"harran.edu.tr"},{"domain":"sanliurfa.bel.tr"}])

    def test_bad_catalog_does_not_become_an_empty_success(self):
        with self.assertRaises(ValueError):
            profiles_from_entries({"error":"synthetic"})

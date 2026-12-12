import json
from pathlib import Path
import tempfile
import unittest
from profile_catalog import localized_catalog, profiles_from_entries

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


    def test_country_labels_are_localized_without_changing_membership(self):
        bundle = Path(__file__).with_name("catalog.json")
        for locale, country_name in (("en", "Germany"), ("de", "Deutschland"), ("tr", "Almanya"), ("ar", "ألمانيا")):
            with self.subTest(locale=locale):
                result = localized_catalog(bundle, locale)
                self.assertEqual(result["defaultCountry"], "tr")
                self.assertEqual(result["countries"][1], {"id": "de", "name": country_name})
                self.assertEqual({p["domain"]: p["country"] for p in result["profiles"]},
                                 {"harran.edu.tr": "tr", "sanliurfa.bel.tr": "tr", "hs-rm.de": "de",
                                  "hacettepe.edu.tr": "tr", "siverek.bel.tr": "tr"})
                self.assertTrue(all(set(p) == {"domain", "country", "name", "description"} for p in result["profiles"]))

    def test_unknown_country_id_fails_instead_of_leaking_an_unfiltered_profile(self):
        bundle = json.loads(Path(__file__).with_name("catalog.json").read_text(encoding="utf-8"))
        bundle["profiles"][0]["country"] = "xx"
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "test.json"
            file.write_text(json.dumps(bundle), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "CATALOG_UNAVAILABLE"):
                localized_catalog(file, "en")

    def test_legacy_test_fixture_without_countries_still_loads(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "test.json"
            file.write_text(json.dumps({"schemaVersion": 1, "profiles": [{"domain": "example.test"}]}))
            result = localized_catalog(file, "en")
        self.assertIsNone(result["defaultCountry"])
        self.assertEqual(result["countries"], [])
        self.assertEqual(result["profiles"][0]["domain"], "example.test")

import io
from pathlib import Path
import tempfile
import unittest
from profile_catalog import PUBLIC_CATALOG_URL, localized_catalog, public_catalog_snapshot

class Response(io.BytesIO):
    def geturl(self):
        return PUBLIC_CATALOG_URL

class PublicCatalogTests(unittest.TestCase):
    def test_public_country_data_is_preferred(self):
        bundled = Path(__file__).with_name("catalog.json")
        with tempfile.TemporaryDirectory() as root:
            target = Path(root) / "catalog.json"
            def fetch(url, timeout):
                self.assertEqual(url, PUBLIC_CATALOG_URL)
                self.assertEqual(timeout, 3)
                return Response(bundled.read_bytes().replace(b"Hacettepe University", b"Updated Hacettepe"))
            result = localized_catalog(public_catalog_snapshot(target, bundled, opener=fetch), "en")
            self.assertEqual({p["name"] for p in result["profiles"] if p["domain"] == "hacettepe.edu.tr"}, {"Updated Hacettepe"})

    def test_invalid_network_response_or_outage_uses_bundled_catalog(self):
        bundled = Path(__file__).with_name("catalog.json")
        with tempfile.TemporaryDirectory() as root:
            target = Path(root) / "catalog.json"
            def unavailable(url, timeout):
                raise TimeoutError()
            for fetch in (unavailable, lambda *_a, **_k: Response(b'{"schemaVersion":2,"profiles":[]}'),
                          lambda *_a, **_k: Response(b' ' * 65_537)):
                self.assertEqual(public_catalog_snapshot(target, bundled, opener=fetch), bundled)
                self.assertFalse(target.exists())

    def test_redirected_catalog_is_rejected(self):
        bundled = Path(__file__).with_name("catalog.json")
        with tempfile.TemporaryDirectory() as root:
            target = Path(root) / "catalog.json"
            class Redirect(Response):
                def geturl(self):
                    return "https://example.test/catalog.json"
            self.assertEqual(public_catalog_snapshot(target, bundled, opener=lambda *_a, **_k: Redirect(bundled.read_bytes())), bundled)

if __name__ == "__main__":
    unittest.main()

import base64
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

from institution_preflight import APPROVED, REQUIRED, institution_preflight
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples" / "institution"))
from resolve import resolve

class InstitutionPreflightTests(unittest.TestCase):
    def run_probe(self, *outputs, profile="harran.edu.tr"):
        runner = Mock(side_effect=outputs)
        result = institution_preflight(profile, {}, resolve, run=runner)
        return result, runner

    def test_reference_never_calls_github(self):
        state, runner = self.run_probe(profile="siverek.bel.tr")
        self.assertEqual(state, "REFERENCE_ONLY")
        runner.assert_not_called()

    def test_missing_and_inaccessible_are_distinct(self):
        missing = subprocess.CompletedProcess([], 1, "", "HTTP 404")
        good = subprocess.CompletedProcess([], 0, "human-centered-computing/nextconfig", "")
        self.assertEqual(self.run_probe(missing, good)[0], "PACKAGE_MISSING")
        self.assertEqual(self.run_probe(missing, missing)[0], "NEXTCONFIG_UNAVAILABLE")

    def test_invalid_and_incomplete_fail_closed(self):
        bad = subprocess.CompletedProcess([], 0, "not*base64", "")
        self.assertEqual(self.run_probe(bad)[0], "PACKAGE_INVALID")
        self.assertEqual(self.run_probe(self.manifest({"nextlife","nextid"}))[0], "PACKAGE_INCOMPLETE")

    def test_full_image_list_does_not_claim_installation(self):
        self.assertEqual(self.run_probe(self.manifest(REQUIRED))[0], "RUNTIME_NOT_VERIFIED")

    def manifest(self, modules):
        profile, = APPROVED
        body = {"schemaVersion":1,"kind":"institution","deploymentEnabled":True,
                "profileKey":profile,"baseDomain":profile,"defaultLocale":"tr",
                "origins":{k:"https://"+k+"."+profile for k in ("nextlife","nextid")},
                "modules":[{"id":k,"image":"ghcr.io/human-centered-computing/"+k+"@sha256:"+"a"*64} for k in modules]}
        return subprocess.CompletedProcess([], 0, base64.b64encode(json.dumps(body).encode()).decode(), "")

import hashlib
import io
import json
import unittest
from base64 import b64decode
from prepare import read_operator

class OperatorEnrollmentTest(unittest.TestCase):
    def test_salted_keycloak_credential_never_contains_cleartext(self):
        password = "SyntheticOnly!321Xyz"
        payload = json.dumps({"username": "pilot-operator", "password": password})
        username, credential = read_operator(io.StringIO(payload))
        self.assertEqual(username, "pilot-operator")
        self.assertNotIn(password, json.dumps(credential))
        secret = json.loads(credential["secretData"])
        settings = json.loads(credential["credentialData"])
        expected = hashlib.pbkdf2_hmac("sha256", password.encode(), b64decode(secret["salt"]), settings["hashIterations"])
        self.assertEqual(expected, b64decode(secret["value"]))
        self.assertNotEqual(read_operator(io.StringIO(payload))[1]["secretData"], credential["secretData"])

    def test_errors_never_echo_the_operator_input(self):
        with self.assertRaisesRegex(ValueError, "^Invalid initial operator credentials\\.$"):
            read_operator(io.StringIO('{"username":"pilot","password":"too-short-secret"}'))

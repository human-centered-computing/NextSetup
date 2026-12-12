"""Open only the disposable loopback pilot in a separate macOS Chrome profile."""
import base64
from pathlib import Path
import subprocess
import sys

CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
PORTAL = "https://nextlife.example.test/"
RESOLVER = "MAP nextlife.example.test 127.0.0.1, MAP nextid.example.test 127.0.0.1"

def available():
    return sys.platform == "darwin" and CHROME.is_file()

def chrome_arguments(certificate, directory, command, env):
    public_key = command(["openssl", "x509", "-in", str(certificate), "-noout", "-pubkey"], env,
                         capture_output=True, timeout=5).stdout
    digest = command(["openssl", "pkey", "-pubin", "-outform", "der"], env, input=public_key,
                     capture_output=True, timeout=5).stdout
    from hashlib import sha256
    pin = base64.b64encode(sha256(digest).digest()).decode("ascii")
    return [str(CHROME), f"--user-data-dir={directory / 'test-chrome'}", "--incognito",
            "--no-first-run", "--no-default-browser-check", "--disable-background-networking",
            "--no-proxy-server", "--host-resolver-rules=" + RESOLVER,
            "--ignore-certificate-errors-spki-list=" + pin, PORTAL]

def open_pilot(certificate, directory, command, env):
    if not available() or not certificate.is_file():
        raise RuntimeError("Local Chrome pilot unavailable")
    arguments = chrome_arguments(certificate, directory, command, env)
    subprocess.Popen(arguments, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)

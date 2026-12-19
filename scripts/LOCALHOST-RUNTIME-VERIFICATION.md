# NextLife local runtime verification

From the NextSetup directory, run:

```sh
python3 scripts/verify-localhost-runtime.py
python3 -m unittest discover -s scripts -p 'test_verify_localhost_runtime.py'
```

The verifier sends only anonymous GET requests to the local gateway, directly via 127.0.0.1. It needs Python 3 and curl. It neither follows redirects nor invokes Docker or any launcher. It does not print API bodies, cookies, authentication material, absolute filesystem paths or data record contents.

The JSON output deliberately separates:

- an HTTP 200 HTML entry page from a tested signed-in module workflow;
- NextID discovery from a check of the exact local issuer;
- JSON registry entries from installed or healthy applications;
- an anonymous 401/403 from a healthy application or failed access control;
- a 200 HTML fallback from a valid JSON API; and
- a NextCode answer that matches the Home gateway response from an actual Forgejo route.

A JSON health endpoint response proves only reachability and a valid JSON representation; this script does not interpret every module’s health contract. An unauthenticated check neither validates permissions for authorized users nor demonstrates a human outcome. Compare a separate Docker inventory and exact local profile for any integration or authorized smoke test; do not run standalone module recipes to bypass missing identity, routing or data prerequisites.

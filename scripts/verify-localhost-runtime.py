#!/usr/bin/env python3
"""Read-only triage for localhost; never log response payloads or alter service state."""
import hashlib
import json
import subprocess
from datetime import datetime, timezone

ORIGIN = "http://nextlife.localhost"
ISSUER = ORIGIN + "/id/realms/nextlife"
HEALTH = (
    "nextlife", "nextdeveloper", "nextrole", "nextsupport", "nextnotify", "nextai",
    "nextlog", "nextorg", "nextvoice", "nextproject", "nextresult", "nextcontribution", "nextdesign"
)

def classify(code, ctype, body, expected):
    if code in (401, 403):
        return "protected-without-session"
    if code != 200:
        return f"http-{code}" if code else "unreachable"
    if b"application/json" not in ctype:
        return "html-or-non-json-not-api" if expected != "html" else (
            "html-entry-available" if b"text/html" in ctype else "unexpected-non-html")
    try:
        obj = json.loads(body)
    except ValueError:
        return "invalid-json"
    if expected == "oidc":
        return "issuer-matches" if isinstance(obj, dict) and obj.get("issuer") == ISSUER else "issuer-mismatch"
    if expected == "registry":
        return "registry-json" if isinstance(obj, list) or (
            isinstance(obj, dict) and isinstance(obj.get("modules"), list)) else "invalid-registry-shape"
    return "json-endpoint-available"

def request(route, expect):
    p = subprocess.run(["curl", "--noproxy", "*", "--resolve",
                        "nextlife.localhost:80:127.0.0.1", "-sS", "-m", "5",
                        "-w", "\n%{http_code}\t%{content_type}", ORIGIN + route],
                       capture_output=True, check=False)
    body, _, suffix = p.stdout.rpartition(b"\n")
    fields = suffix.split(b"\t", 1)
    code = int(fields[0]) if len(fields) == 2 and fields[0].isdigit() else 0
    ctype = fields[1] if len(fields) == 2 else b""
    return {"route": route, "status": code, "result": classify(code, ctype, body, expect)}, body

def main():
    home, home_body = request("/home", "html")
    oidc, _ = request("/id/realms/nextlife/.well-known/openid-configuration", "oidc")
    registry, reg_body = request("/api/modules", "registry")
    nextcode, nc_body = request("/nextcode/", "html")
    nextcode["same_body_as_home"] = bool(home_body and hashlib.sha256(home_body).digest() == hashlib.sha256(nc_body).digest())
    ids = []
    if registry["result"] == "registry-json":
        raw = json.loads(reg_body)
        for item in raw if isinstance(raw, list) else raw.get("modules", []) if isinstance(raw,dict) else []:
            k = item if isinstance(item,str) else item.get("id") if isinstance(item,dict) else None
            if (isinstance(k,str) and k.lower().startswith("next") and
                    k.replace("-","").isalnum() and k not in ids):
                ids.append(k)
    print(json.dumps({"generated_utc":datetime.now(timezone.utc).isoformat(),"scope":"read-only unauthenticated localhost probes; JSON and registry are not signed-in business transaction tests","home":home,"nextid_discovery":oidc,"registry":dict(registry, ids=ids),"nextcode":nextcode,"health":[request(f"/api/{m}/health", "json")[0] for m in HEALTH]},ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()

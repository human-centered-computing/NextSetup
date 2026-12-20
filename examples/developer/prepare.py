#!/usr/bin/env python3
"""Prepare a fresh, private, loopback-only NextLife developer installation."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets

HERE = Path(__file__).resolve().parent
PERMISSION = re.compile(r"next[a-z0-9]+(?:-[a-z0-9]+)*\.[a-z0-9_-]+(?:\.[a-z0-9_-]+)*")
BASE_ROLES = {"nextlife.admin", "nextid.view", "nextrole.view", "nextdeveloper.view"}


def implemented_roles(role_catalog):
    roles = set()
    for file in sorted(role_catalog.glob("Next*/roles.json")):
        data = json.loads(file.read_text(encoding="utf-8"))
        for item in data["roles"]:
            code = item["code"]
            if not PERMISSION.fullmatch(code) or not code.startswith(data["module"]+"."):
                raise ValueError("Invalid module-role declaration.")
            if item["enforcement"] == "IMPLEMENTED":
                roles.add(code)
    if not roles:
        raise ValueError("Select the NextRole checkout with implemented module permissions.")
    return sorted(roles | BASE_ROLES)


def configuration(origin, roles):
    issuer = origin + "/id"
    return {
        "realm": "nextlife", "enabled": True, "sslRequired": "none",
        "displayName": "NextLife Developer", "loginTheme": "nextid",
        "accountTheme": "nextid", "adminTheme": "nextid",
        "registrationAllowed": False, "resetPasswordAllowed": False,
        "roles": {"realm": [{"name": role} for role in roles]},
        "clients": [{
            "clientId": "nextlife-web", "protocol": "openid-connect",
            "publicClient": True, "enabled": True, "standardFlowEnabled": True,
            "directAccessGrantsEnabled": False, "implicitFlowEnabled": False,
            "redirectUris": [origin + "/auth/callback"],
            "webOrigins": [origin],
            "attributes": {"pkce.code.challenge.method": "S256",
                           "post.logout.redirect.uris": origin + "/*"},
        }],
        "users": [{
            "username": "superadmin", "enabled": True, "emailVerified": True,
            "firstName": "Local", "lastName": "Developer",
            "email": "superadmin@example.invalid", "realmRoles": roles,
            "clientRoles": {"account": ["manage-account"], "realm-management": ["realm-admin"]},
            "credentials": [{"type": "password", "temporary": False,
                             "value": "${NEXTLIFE_DEV_USER_PASSWORD}"}],
        }],
    }, {
        "appName": "NextLife Developer", "production": False, "apiBaseUrl": "/api",
        "auth": {"url": issuer, "realm": "nextlife", "clientId": "nextlife-web"},
        "features": {"localUser": False, "globalSearch": False, "nextRoleMock": False},
    }


def provision(state, nextdesign, nextlife, nextrole, port):
    if not 1024 <= port <= 65535 and port != 80:
        raise ValueError("Use an unprivileged loopback port or port 80.")
    if state.is_symlink() or state.exists():
        raise ValueError("Developer state already exists. Reuse it; do not overwrite its credentials or database.")
    state = state.resolve()
    if any((parent / ".git").exists() for parent in (state, *state.parents)):
        raise ValueError("Keep developer credentials and state outside Git checkouts.")
    modules = [nextdesign.resolve(strict=True), nextlife.resolve(strict=True), nextrole.resolve(strict=True)]
    if not all((p / "Dockerfile").is_file() for p in modules[:2]):
        raise ValueError("Select the downloaded NextDesign and NextLife checkouts.")
    if any(not re.fullmatch(r"[^'\r\n]+", str(p)) for p in modules):
        raise ValueError("Unsupported characters in the checkout path.")
    roles = implemented_roles(modules[2] / "Modules")
    origin = "http://nextlife.localhost" + (f":{port}" if port != 80 else "")
    realm, runtime = configuration(origin, roles)
    state.mkdir(mode=0o700, parents=False, exist_ok=False)

    def private_file(name, content):
        fd = os.open(state / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(content)

    private_file("realm.json", json.dumps(realm, ensure_ascii=False, indent=2) + "\n")
    private_file("runtime-config.json", json.dumps(runtime, indent=2) + "\n")
    private_file("compose.yaml", (HERE / "compose.yaml").read_text())
    private_file("developer-routes.conf", (HERE / "routes.conf").read_text().replace("@PORT@", str(port)))
    password = secrets.token_urlsafe(30)
    private_file("credentials.txt", f"Username: superadmin\nPassword: {password}\n")
    private_file("compose.env", "\n".join((
        f"COMPOSE_PROJECT_NAME=nextlife-developer-{port}",
        f"NEXTLIFE_DEV_PORT={port}", f"NEXTLIFE_DEV_ORIGIN={origin}",
        f"NEXTLIFE_DEV_DESIGN='{modules[0]}'", f"NEXTLIFE_DEV_CORE='{modules[1]}'",
        f"NEXTLIFE_DEV_DB_PASSWORD={secrets.token_urlsafe(30)}",
        f"NEXTLIFE_DEV_USER_PASSWORD={password}", "",
    )))
    return origin


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("state", "nextdesign", "nextlife", "nextrole"):
        parser.add_argument("--" + flag, type=Path, required=True)
    parser.add_argument("--port", type=int, default=18089)
    args = parser.parse_args()
    try:
        origin = provision(args.state, args.nextdesign, args.nextlife, args.nextrole, args.port)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Local developer profile: {origin}")
    print("The superadmin password is in credentials.txt inside the private state directory.")


if __name__ == "__main__":
    main()

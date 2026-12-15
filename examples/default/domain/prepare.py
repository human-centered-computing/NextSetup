#!/usr/bin/env python3
"""Write a private HTTPS Compose bundle without starting any services."""

import argparse
import base64
import hashlib
import ipaddress
import json
from pathlib import Path
import re
import secrets
import subprocess
import sys

from render import DEFAULT_DOMAIN, base_domain, render

HERE = Path(__file__).resolve().parent
CORE_IMAGE = "ghcr.io/human-centered-computing/nextlife-java@sha256:ec4515918d2dd221f9a43030771d6d4a92a1369a1ad522d79f63db6a5e35ccea"


def write_json(state, filename, value):
    (state / filename).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def check_certificate(certificate, key, hostnames):
    cert_key = subprocess.run(
        ["openssl", "x509", "-in", str(certificate), "-noout", "-pubkey"],
        capture_output=True, check=True,
    ).stdout
    provided_key = subprocess.run(
        ["openssl", "pkey", "-in", str(key), "-pubout", "-passin", "pass:"],
        capture_output=True, check=True,
    ).stdout
    if cert_key != provided_key:
        raise ValueError("Certificate and TLS private key do not match.")
    for hostname in hostnames:
        result = subprocess.run(
            ["openssl", "x509", "-in", str(certificate), "-noout", "-checkhost", hostname],
            capture_output=True, check=True, text=True,
        )
        if "does match certificate" not in result.stdout:
            raise ValueError(f"The certificate does not cover {hostname}.")
    if subprocess.run(
        ["openssl", "x509", "-in", str(certificate), "-noout", "-checkend", "0"],
        capture_output=True,
    ).returncode:
        raise ValueError("The certificate has expired.")


PRIVATE_IPV4 = tuple(ipaddress.IPv4Network(cidr) for cidr in (
    "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
))


def private_network(value):
    try:
        network = ipaddress.IPv4Network(value, strict=True)
    except ValueError:
        raise argparse.ArgumentTypeError("Use an aligned private IPv4 /24 CIDR.") from None
    if network.prefixlen != 24 or not any(network.subnet_of(block) for block in PRIVATE_IPV4):
        raise argparse.ArgumentTypeError("Use a /24 entirely within RFC 1918 private IPv4 space.")
    return network


def network_override(state, subnet, stage1=False):
    lines = [f"# NEXTLIFE_NETWORK_CIDR={subnet}", "networks:"]
    networks = ("edge", "identity", "database", "audit") if stage1 else ("edge", "identity", "database")
    for name, child in zip(networks, subnet.subnets(new_prefix=26)):
        lines.extend((f"  {name}:", "    ipam:", "      config:", f"        - subnet: {child}",
                      "    labels:", "      org.nextlife.state: ${NEXTLIFE_STATE_ID}"))
    # This file is write-once. It leaves the original Compose bundle and secrets intact.
    with (state / "network.override.yaml").open("x", encoding="utf-8") as out:
        out.write("\n".join(lines) + "\n")


def project_name(value):
    if value in ("hc-nextlife", "hc-nextlife-domain", "test-nextlife-setup") or re.fullmatch(r"test-nextlife-session-[0-9a-f]{12}", value):
        return value
    raise argparse.ArgumentTypeError("Invalid project name.")


def read_operator(stream):
    try:
        raw = stream.read(2049)
        if len(raw) > 2048:
            raise ValueError
        value = json.loads(raw)
        if not isinstance(value, dict) or set(value) != {"username", "password"}:
            raise ValueError
        username, password = value["username"], value["password"]
        if (not isinstance(username, str) or not re.fullmatch(r"[a-z][a-z0-9._-]{2,63}", username)
                or username in {"nextlife-local-admin", "nextlife-local-viewer"}
                or not isinstance(password, str) or not 16 <= len(password) <= 128
                or any(not 33 <= ord(ch) <= 126 for ch in password)
                or not all(re.search(pattern, password) for pattern in (r"[A-Z]", r"[a-z]", r"[0-9]", r"[^a-zA-Z0-9]"))
                or username in password.lower()):
            raise ValueError
    except (ValueError, UnicodeError):
        raise ValueError("Invalid initial operator credentials.") from None
    salt = secrets.token_bytes(16)
    iterations = 600_000
    key = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return username, {"type": "password", "temporary": False,
                      "credentialData": json.dumps({"algorithm": "pbkdf2-sha256", "hashIterations": iterations,
                                                    "additionalParameters": {}}),
                      "secretData": json.dumps({"value": base64.b64encode(key).decode(),
                                                "salt": base64.b64encode(salt).decode(),
                                                "additionalParameters": {}})}


def prepare(state, domain, certificate, key, listen_ip, subnet, project, stage1=False, operator=None, *, guided_local=False, core_only=False):
    project_name(project)
    domain = base_domain(domain)
    if core_only and (stage1 or guided_local or not domain.endswith(".test") or str(listen_ip) != "127.0.0.1"
                      or not project.startswith("test-nextlife-session-") or subnet is None):
        raise ValueError("Core-only requires a fresh loopback session, a .test domain, and a private /24.")
    if guided_local and (not stage1 or not project.startswith("test-nextlife-session-") or str(listen_ip) != "127.0.0.1"):
        raise ValueError("Guided local setup requires a fresh loopback pilot.")
    if project.startswith("test-nextlife-") and (str(listen_ip) != "127.0.0.1" or (not domain.endswith(".test") and not guided_local)):
        raise ValueError("Test mode requires 127.0.0.1 and a reserved .test domain.")
    if stage1 and (not project.startswith("test-nextlife-session-") or subnet is None):
        raise ValueError("Stage 1 requires a fresh named loopback test project and explicit test subnet.")
    if operator is not None and not (stage1 or core_only):
        raise ValueError("Initial operator enrollment is limited to a fresh Stage 1 test.")
    plan = render(domain)
    check_certificate(certificate, key, plan["proxy"]["tlsHostnames"])
    compose = (HERE / "compose.yaml").read_text(encoding="utf-8")
    images = re.findall(r"^[ \t]+image:[ \t]+(\S+)[ \t]*$", compose, re.MULTILINE)
    if len(images) != 3 or any(not re.fullmatch(r"[a-z0-9./_-]+@sha256:[a-f0-9]{64}", x)
                               for x in images):
        raise ValueError("All three Compose image references must have literal SHA-256 pins.")
    template = (HERE / "gateway.conf").read_text(encoding="utf-8")
    config = (
        template.replace("__PORTAL_HOST__", plan["hosts"]["nextlife"])
        .replace("__IDENTITY_HOST__", plan["hosts"]["nextid"])
        .replace("__IDENTITY_ORIGIN__", plan["portal"]["auth"]["url"])
    )
    if core_only:
        backend = (
            "  nextlife:\n"
            f"    image: {CORE_IMAGE}\n"
            "    platform: linux/amd64\n"
            "    environment:\n"
            "      NEXTLIFE_DOMAIN: nextlife.${NEXTLIFE_DOMAIN:?Run prepare.py first}\n"
            '      NEXTLIFE_BACKEND_PORT: "8080"\n'
            "    networks: [identity]\n"
        )
        compose = compose.replace("  gateway:\n", backend + "  gateway:\n")
        compose = compose.replace("    depends_on: [nextid]", "    depends_on: [nextid, nextlife]")
        routes = "".join(
            f"  location = /api/nextlife/{key} {{ proxy_pass http://nextlife:8080; }}\n"
            for key in ("health", "config")
        )
        config = config.replace("  location /api/ {", routes + "  location /api/ {")
    realm = plan["identity"]["realmPatch"]
    realm["clients"] = [{
        **realm.pop("client"),
        "enabled": True,
        "publicClient": True,
        "protocol": "openid-connect",
        "standardFlowEnabled": True,
        "implicitFlowEnabled": False,
        "directAccessGrantsEnabled": False,
    }]
    realm.update({
        "enabled": True,
        "displayName": "NextLife",
        "loginTheme": "nextid",
        "registrationAllowed": False,
        "resetPasswordAllowed": False,
        "roles": {"realm": [{"name": "nextid.view"}]},
        "users": [{
            "username": "nextlife-local-viewer",
            "enabled": True,
            "emailVerified": True,
            "firstName": "NextLife",
            "lastName": "Viewer",
            "email": "viewer@example.invalid",
            "realmRoles": ["nextid.view"],
            "credentials": [{"type": "password", "value": "${NEXTLIFE_VIEWER_PASSWORD}",
                             "temporary": False}],
        }],
    })
    if stage1 or core_only:
        realm["roles"]["realm"].extend({"name": name} for name in ("nextrole.view", "nextlog.audit.view"))
        realm["users"][0]["realmRoles"].extend(("nextrole.view", "nextlog.audit.view"))
        realm["clients"].append({
            "clientId": "nextrole-service", "publicClient": False, "enabled": True,
            "protocol": "openid-connect", "clientAuthenticatorType": "client-secret",
            "secret": "${NEXTLIFE_ROLE_SERVICE_SECRET}", "serviceAccountsEnabled": True,
            "standardFlowEnabled": False, "implicitFlowEnabled": False, "directAccessGrantsEnabled": False,
        })
        realm["users"].append({
            "username": "service-account-nextrole-service", "enabled": True,
            "serviceAccountClientId": "nextrole-service",
            "clientRoles": {"realm-management": ["view-realm", "view-clients", "view-users"]},
        })
    if operator is not None:
        username, credential = operator
        realm["users"].append({
            "username": username, "enabled": True, "emailVerified": True,
            "firstName": "Local", "lastName": "Operator",
            "email": f"{username}@example.invalid",
            "realmRoles": ["nextid.view", "nextrole.view", "nextlog.audit.view"] if stage1 or core_only else ["nextid.view"],
            "credentials": [credential],
        })
    runtime = {
        **plan["portal"],
        "appName": "NextLife",
        "production": True,
        "apiBaseUrl": "/api",
        "features": {"localUser": False, "globalSearch": False, "nextRoleMock": False},
        "theme": {"provider": "nextdesign", "manifestUrl": "/api/nextdesign/theme",
                  "fallbackManifestUrl": "/assets/nextdesign/theme-manifest.json"},
    }
    if guided_local or core_only:
        # NextDesign already ships the shared landing and shell; do not select the minimal pilot UI.
        runtime.pop("deploymentMode", None)
    catalog = {
        "institution": None,
        "identity": "NextID",
        "routing": {"portalBaseUrl": runtime["portalHomeUrl"], "homePath": "/home",
                    "identityIssuer": plan["identity"]["issuer"]},
        "modules": [],
    }
    # Never reuse an identity volume with a differently rendered hostname/credential set.
    state.mkdir(mode=0o700, parents=False, exist_ok=False)
    (state / "compose.yaml").write_text(compose, encoding="utf-8")
    (state / "gateway.conf").write_text(config, encoding="utf-8")
    (state / "fullchain.pem").write_bytes(certificate.read_bytes())
    (state / "privkey.pem").write_bytes(key.read_bytes())
    (state / "privkey.pem").chmod(0o600)
    write_json(state, "runtime-config.json", runtime)
    write_json(state, "realm.json", realm)
    write_json(state, "module-catalog.json", catalog)
    secret_keys = ("NEXTLIFE_DB_PASSWORD", "NEXTLIFE_ADMIN_PASSWORD", "NEXTLIFE_VIEWER_PASSWORD")
    if stage1 or core_only:
        overlay = (HERE / "compose.stage1.yaml").read_text(encoding="utf-8")
        refs = re.findall(r"^[ \t]+image:[ \t]+(\S+)[ \t]*$", overlay, re.MULTILINE)
        if len(refs) != 3 or any(not re.fullmatch(r"[a-z0-9./_-]+@sha256:[a-f0-9]{64}", ref) for ref in refs):
            raise ValueError("Stage 1 requires immutable image references.")
        (state / "compose.stage1.yaml").write_text(overlay, encoding="utf-8")
        secret_keys += ("NEXTLIFE_ROLE_SERVICE_SECRET", "NEXTLIFE_LOG_INGEST_KEY", "NEXTLIFE_LOG_DB_PASSWORD")
    env = [f"NEXTLIFE_DOMAIN={domain}", f"NEXTLIFE_LISTEN_IP={listen_ip}",
           f"NEXTLIFE_STATE_ID={secrets.token_hex(16)}"]
    env += [f"{name}={secrets.token_hex(24)}" for name in secret_keys]
    (state / "compose.env").write_text("\n".join(env) + "\n", encoding="utf-8")
    (state / "compose.env").chmod(0o600)
    if subnet is not None:
        network_override(state, subnet, stage1 or core_only)
    if core_only:
        (state / "core-only.bundle").touch(mode=0o600, exist_ok=False)
    if guided_local:
        (state / "guided-local-domain").write_text(domain+"\n", encoding="ascii")
    if project.startswith("test-nextlife-"):
        (state / "test-nextlife.bundle").touch(mode=0o600, exist_ok=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--domain", default=DEFAULT_DOMAIN, type=base_domain)
    parser.add_argument("--state", type=Path, required=True, help="new private folder, outside Git")
    parser.add_argument("--cert", type=Path, required=True, help="full TLS chain, PEM")
    parser.add_argument("--key", type=Path, required=True, help="TLS private key, PEM")
    parser.add_argument("--listen-ip", type=ipaddress.IPv4Address, default="127.0.0.1",
                        help="host interface; default 127.0.0.1")
    parser.add_argument("--network-cidr", type=private_network, metavar="PRIVATE_IPV4_24")
    parser.add_argument("--project", default="hc-nextlife-domain",
                        type=project_name)
    parser.add_argument("--stage1", action="store_true")
    parser.add_argument("--core-only", action="store_true", help="isolated exact-five candidate; no optional modules")
    parser.add_argument("--operator-stdin", action="store_true", help="test-only initial operator JSON on stdin")
    args = parser.parse_args()
    try:
        if args.operator_stdin and not (args.stage1 or args.core_only):
            raise ValueError("Operator enrollment requires --stage1 or --core-only.")
        operator = read_operator(sys.stdin) if args.operator_stdin else None
        prepare(args.state, args.domain, args.cert, args.key, args.listen_ip, args.network_cidr, args.project, args.stage1, operator, core_only=args.core_only)
    except subprocess.CalledProcessError:
        parser.exit(1, "OpenSSL could not validate the supplied TLS files. See README.\n")
    except (ValueError, OSError) as err:
        parser.exit(1, f"Could not prepare a new HTTPS bundle: {err}\n")
    print(f"Prepared NextLife HTTPS settings for {args.domain}; no services started.")


if __name__ == "__main__":
    main()

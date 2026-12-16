#!/usr/bin/env python3
"""Prepare the pinned NextLife/Docker bootstrap for one institution."""
import argparse
from datetime import datetime, timezone
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import ssl
import subprocess
import sys
import tempfile
import time

SOURCE = "https://github.com/human-centered-computing/nextlife.git"
REVISION = "007d712d12a050c4ea0a838c7a2b623b23fb7baf"
# Update to the merged NextLife commit before publishing NextSetup.
ISOLATION_REVISION = "e31b859458fb11606462c4b75d83e4d22e8fc6b0"
REGISTRY = "ghcr.io/human-centered-computing/"
BACKEND = "nextlife-java@sha256:ec4515918d2dd221f9a43030771d6d4a92a1369a1ad522d79f63db6a5e35ccea"
FRONTENDS = {
    "default": "nextdesign-frontend@sha256:a2314f397ed627b94030ecd7a049c005bd84fadbdf3a13f07edc1104fe752c8d",
    "harran": "nextdesign-frontend@sha256:806df31a092fa88f6b9dd09ea2bc7bd81a25b21921bf6763137c45af03cf7227",
}
LANGUAGES = ["en", "tr", "de", "ar", "ku", "es", "ja", "zh-CN", "fr", "ru"]
MODULES = (
    "NextID", "NextRole", "NextLog", "NextSupport", "NextVoice", "NextOrg",
    "NextProject", "NextResult", "NextAI", "NextShield", "NextDeveloper",
    "NextHuman", "NextContribution", "NextLedger", "NextNotify", "NextStorage", "NextVote",
)
# Harran's full product baseline includes storage, voting and the Agora.
HARRAN_REQUIRED = ("NextLife", "NextDesign", *MODULES, "NextAgora")
HARRAN_INSTALLER_BLOCKERS = {"NextAgora": "REGISTRY_IMAGE_UNVERIFIED",
                             "NextShield": "JAVA_RUNTIME_UNVERIFIED"}
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
DNS = re.compile(rf"(?=.{{1,253}}\Z)(?:{LABEL}\.)+{LABEL}\Z")


def domain_name(value):
    value = value.strip().lower().rstrip(".")
    if not DNS.fullmatch(value) or not re.search(r"[a-z]", value.split(".")[-1]):
        raise ValueError("Enter a DNS name, without a URL, port or path.")
    return value


def build_plan(domain, institution, server=False):
    entered = domain_name(domain)
    root = entered.removeprefix("nextlife.")
    if root == "localhost":
        if server:
            raise ValueError("nextlife.localhost is reserved for local development.")
    else:
        root = domain_name(root)
    portal = domain_name("nextlife." + root)
    identity = domain_name("nextid." + root)
    institution = institution.strip()
    if not 1 <= len(institution) <= 120 or not institution.isprintable():
        raise ValueError("Enter a printable institution name (1–120 characters).")
    profile = "harran" if root == "harran.edu.tr" else "default"
    return {
        "schemaVersion": 1,
        "institutionName": institution,
        "institutionDomain": root,
        "portalDomain": portal,
        "identityDomain": identity,
        "profile": profile,
        "deployment": "server" if server else "local",
        "installerCommit": REVISION,
        "language": {"default": "en", "standardLanguages": LANGUAGES},
        "identity": {"realm": "nextlife", "portalClient": "nextlife-web", "automaticOperatorEnrollment": False},
        "images": {"NextLife": REGISTRY + BACKEND, "NextDesign": REGISTRY + FRONTENDS[profile]},
        "modules": {**dict.fromkeys(MODULES, "requires-verified-institution-profile"),
                    "NextLife": "bootstrap-enabled", "NextDesign": "bootstrap-enabled"},
        "operations": {"install": "NextSetup", "addModule": "NextSetup", "update": "NextSetup",
                       "monitor": "NextMonitor", "monitorCanModify": False},
        "moduleSelection": {"defaults": ["NextLife", "NextDesign", *MODULES[:-2]],
                            "optional": list(MODULES[-2:]), "requested": []},
        "data": {"reuseExistingVolumes": True, "copyInstitutionData": False, "externalAiEnabled": False},
    }


def isolate(plan, http_port, https_port, bind):
    if plan["deployment"] != "local":
        raise ValueError("Isolated profiles are local only.")
    ip = ipaddress.IPv4Address(bind)
    if not ip.is_loopback:
        raise ValueError("Isolated profiles must bind to loopback.")
    if not (1024 <= http_port <= 65535 and 1024 <= https_port <= 65535 and http_port != https_port):
        raise ValueError("Choose two distinct unprivileged HTTP and HTTPS ports.")
    host_id = hashlib.sha256(plan["portalDomain"].encode("ascii")).hexdigest()[:24]
    plan["installerCommit"] = ISOLATION_REVISION
    plan["isolation"] = {"project": "nextlife-" + host_id, "httpPort": http_port,
                         "httpsPort": https_port, "bind": str(ip)}


def run(args, **kwargs):
    return subprocess.run(args, check=True, text=True, **kwargs)


def certificate_paths(cert, key, host, server):
    if bool(cert) != bool(key) or (server and not cert):
        raise ValueError("Supply both the TLS certificate and its private key; server mode requires HTTPS.")
    if not cert:
        return None
    paths = [str(Path(p).expanduser().resolve(strict=True)) for p in (cert, key)]
    if any(not Path(p).is_file() or not p.isprintable() or "$" in p or any(x in p for x in ('"', "'", "#", "\\")) for p in paths):
        raise ValueError("Use regular TLS files with uncomplicated absolute paths.")
    ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER).load_cert_chain(*paths)
    run(["openssl", "x509", "-in", paths[0], "-noout", "-checkend", "0"], capture_output=True)
    details = run(["openssl", "x509", "-in", paths[0], "-noout", "-text"], capture_output=True).stdout
    ext = re.search(r"X509v3 Subject Alternative Name:\s*\n\s*([^\n]+)", details)
    names = [name.lower() for name in re.findall(r"DNS:([^,\s]+)", ext[1], re.IGNORECASE)] if ext else []
    if host not in names and "*." + host.partition(".")[2] not in names:
        raise ValueError("The certificate does not cover the portal hostname.")
    return paths


def configure(plan, tls):
    env = {
        "NEXTLIFE_DOMAIN": plan["portalDomain"],
        "NEXTLIFE_NEXTID_DOMAIN": plan["identityDomain"],
        "NEXTLIFE_HTTP_PORT": "18088",
        "NEXTDESIGN_BRANDING": plan["profile"],
        "NEXTLIFE_BACKEND_IMAGE": plan["images"]["NextLife"],
        "NEXTDESIGN_FRONTEND_IMAGE": plan["images"]["NextDesign"],
    }
    if tls:
        env.update(NEXTLIFE_TLS_BIND="0.0.0.0" if plan["deployment"] == "server" else "127.0.0.1",
                   NEXTLIFE_TLS_PORT="443", NEXTLIFE_TLS_CERT=tls[0], NEXTLIFE_TLS_KEY=tls[1])
    isolation = plan.get("isolation")
    if isolation:
        env.update(NEXTLIFE_PROJECT_NAME=isolation["project"], NEXTLIFE_HTTP_PORT=isolation["httpPort"],
                   NEXTLIFE_HTTP_BIND=isolation["bind"])
        if tls:
            env.update(NEXTLIFE_TLS_PORT=isolation["httpsPort"], NEXTLIFE_TLS_BIND=isolation["bind"])
    return "".join(f"{key}={value}\n" for key, value in env.items())


def verified_checkout(path, revision=REVISION):
    head = run(["git", "-C", str(path), "rev-parse", "HEAD"], capture_output=True).stdout.strip()
    dirty = run(["git", "-C", str(path), "status", "--porcelain", "--untracked-files=no"], capture_output=True).stdout
    if head != revision or dirty or not (path / "run.sh").is_file():
        raise ValueError("An unchanged, pinned NextLife installer checkout is required.")
    return path


def checkout(state, explicit, revision=REVISION):
    if explicit:
        return verified_checkout(Path(explicit).resolve(strict=True), revision)
    dest = state / "installers" / revision
    dest.parent.mkdir(mode=0o700, exist_ok=True)
    if not dest.exists():
        with tempfile.TemporaryDirectory(dir=state) as temp:
            work = Path(temp) / "installer"
            run(["git", "init", "-q", str(work)])
            run(["git", "-C", str(work), "fetch", "--depth=1", SOURCE, revision])
            run(["git", "-C", str(work), "checkout", "--detach", "FETCH_HEAD"])
            verified_checkout(work, revision).rename(dest)
    return verified_checkout(dest, revision)


def selected_url(plan, use_tls):
    scheme = "https" if use_tls else "http"
    ports = plan.get("isolation", {})
    port = ports.get("httpsPort", 443) if use_tls else ports.get("httpPort", 18088)
    suffix = "" if (scheme, port) in (("http", 80), ("https", 443)) else f":{port}"
    return f"{scheme}://{plan['portalDomain']}{suffix}/"


def resolved_addresses(host):
    try:
        return {ipaddress.ip_address(row[4][0]) for row in socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)}
    except socket.gaierror as error:
        if error.errno in (socket.EAI_NONAME, getattr(socket, "EAI_NODATA", socket.EAI_NONAME)):
            return set()
        raise ValueError(f"The operating system could not resolve {host}; retry DNS before continuing.") from error


def local_hosts_mapping(plan):
    if plan["deployment"] != "local" or sys.platform not in ("darwin", "linux") or "microsoft" in os.uname().release.lower():
        raise ValueError("Automatic local mapping is available only for explicitly selected local Mac/Linux installs.")
    host = domain_name(plan["portalDomain"])
    bind = ipaddress.IPv4Address(plan.get("isolation", {}).get("bind", "127.0.0.1"))
    if not bind.is_loopback or not host.startswith("nextlife."):
        raise ValueError("Only the local NextLife portal may be mapped.")
    existing = resolved_addresses(host)
    if existing == {bind}:
        return
    if existing:
        raise ValueError(f"Refusing to override an existing address for {host}. Choose a separate test hostname or fix the existing DNS record.")
    for line in Path("/etc/hosts").read_text(encoding="utf-8", errors="replace").splitlines():
        if host in (item.lower().rstrip(".") for item in line.partition("#")[0].split()[1:]):
            raise ValueError(f"An existing local hosts entry names {host}. It was not replaced.")
    mapping = f"\n{bind} {host} # NextSetup local portal\n"
    try:
        run(["/usr/bin/sudo", "/usr/bin/tee", "-a", "/etc/hosts"], input=mapping,
            stdout=subprocess.DEVNULL)
    except subprocess.CalledProcessError as error:
        raise ValueError("Local address mapping needs the operator's administrator authorization.") from error
    if resolved_addresses(host) != {bind}:
        raise ValueError(f"Local mapping was written, but {host} is not resolving yet. Retry verification after the operating system refreshes DNS.")


def verify_resolution(plan, server_address=None):
    host = plan["portalDomain"]
    server = plan["deployment"] == "server"
    if server and not server_address:
        raise ValueError("Provide --server-address with the authorized public IPv4 address expected in DNS.")
    expected = ipaddress.IPv4Address(server_address if server else plan.get("isolation", {}).get("bind", "127.0.0.1"))
    if server and (expected.is_loopback or expected.is_unspecified or expected.is_link_local or expected.is_multicast):
        raise ValueError("The expected server address cannot be a loopback, link-local or multicast address.")
    if not server and server_address is not None:
        raise ValueError("--server-address is only for server mode.")
    resolved = resolved_addresses(host)
    if host == "nextlife.localhost" and not server:
        # macOS getaddrinfo may not synthesize .localhost, unlike browsers
        # and curl. The actual HTTP probe below still has to succeed.
        if not resolved or resolved <= {expected, ipaddress.ip_address("::1")}:
            return expected
    if resolved != {expected}:
        if server:
            raise ValueError(f"DNS not ready: resolve {host} only to the approved address {expected}. No containers were changed.")
        raise ValueError(f"Local hostname not ready: map {host} to {expected} on this computer and rerun. No containers were changed.")
    return expected


def verify_browser_address(url, plan, attempts=5, require_current_frontend=False):
    expected_identity = "https://" + plan["identityDomain"]
    for attempt in range(attempts):
        try:
            def get(relative):
                return run(["curl", "--fail", "--silent", "--show-error", "--noproxy", "*",
                            "--max-time", "6", url + relative], capture_output=True).stdout
            html = get("")
            health = json.loads(get("api/nextlife/health"))
            runtime = json.loads(get("assets/runtime-config.json"))
            frontend = json.loads(get("assets/frontend-version.json"))
            if ("<html" in html.lower() and health.get("service") == "nextlife"
                    and health.get("status") == "ok" and runtime.get("auth", {}).get("url") == expected_identity
                    and frontend.get("provider") == "nextdesign"
                    and (not require_current_frontend or frontend.get("revision") == "30e23243998cd5e204d947ff7d83d8bf27572445")):
                return
        except subprocess.CalledProcessError as error:
            if error.returncode in (51, 60, 77, 83, 90, 91):
                raise ValueError(f"HTTPS trust failed for {url}. Use a valid certificate trusted by the target browser; no certificate check was bypassed.") from error
        except ValueError:
            pass
        if attempt + 1 < attempts:
            time.sleep(2)
    raise ValueError(f"Portal address not verified in ordinary DNS/TLS: {url}. Check HTTPS trust, DNS and the NextLife response.")


def write_private(path, content):
    if path.is_symlink():
        raise ValueError("Refusing a symbolic link for a setup file.")
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as temp:
        temp_path = Path(temp.name)
        try:
            temp.write(content)
            temp.flush()
            temp_path.replace(path)
        finally:
            temp_path.unlink(missing_ok=True)


def ensure_same_stack(portal, managed=False, project="nextlife-java-split"):
    existing = run(["docker", "ps", "-a", "--filter", f"name=^/{project}-nextlife-1$",
                    "--format", "{{.ID}}"], capture_output=True).stdout.strip()
    if existing:
        current = run(["docker", "inspect", "--format", "{{range .Config.Env}}{{println .}}{{end}}",
                       existing], capture_output=True).stdout
        if f"NEXTLIFE_DOMAIN={portal}" not in current.splitlines():
            raise ValueError("A different NextLife domain already uses this Docker stack. It was not changed.")
        if not managed:
            raise ValueError("An existing NextLife stack is not managed by this profile. It was not changed.")


def installed_module_record(plan):
    """Observe the two bootstrap services without certifying the full profile."""
    project = plan.get("isolation", {}).get("project", "nextlife-java-split")
    inspect_format = (
        '{{json .Config.Image}}\n{{json .Image}}\n'
        '{{json (index .Config.Labels "com.docker.compose.project")}}\n'
        '{{json (index .Config.Labels "com.docker.compose.service")}}\n'
        '{{json .State.Running}}\n'
        '{{if .State.Health}}{{json .State.Health.Status}}{{else}}null{{end}}'
    )
    image_id_pattern = r"sha256:[0-9a-f]{64}"
    confirmed, unverified = [], []
    for module, service in (("NextLife", "nextlife"), ("NextDesign", "nextdesign")):
        pinned = plan["images"].get(module, "")
        try:
            if not re.fullmatch(
                re.escape(REGISTRY) + r"[a-z0-9][a-z0-9._-]*@" + image_id_pattern, pinned,
            ):
                raise ValueError("No immutable image pin.")
            image_id = run(["docker", "image", "inspect", "--format", "{{.Id}}", pinned],
                           capture_output=True, timeout=3).stdout.strip()
            fields = run(["docker", "container", "inspect", "--format", inspect_format,
                          f"{project}-{service}-1"], capture_output=True, timeout=3).stdout
            expected = [pinned, image_id, project, service, True, "healthy"]
            observed = [json.loads(line) for line in fields.splitlines()]
            if not re.fullmatch(image_id_pattern, image_id) or observed != expected or observed[4] is not True:
                raise ValueError("Could not confirm exact image, ownership and health.")
        except (OSError, ValueError, subprocess.SubprocessError):
            unverified.append(service)
        else:
            confirmed.append({"id": service, "image": pinned})
    return {"schemaVersion": 1, "scope": "portal-bootstrap-observation",
            "observedAt": datetime.now(timezone.utc).isoformat(),
            "project": project, "portalDomain": plan["portalDomain"],
            "modules": confirmed, "unverifiedModules": unverified}


def execute(args):
    plan = build_plan(args.domain, args.institution, args.server)
    if plan["institutionDomain"] == "localhost":
        if any((args.cert, args.key, args.configure_local_hosts, args.bind, args.http_port, args.https_port)):
            raise ValueError("The development address uses HTTP on 127.0.0.1:18089 without host mapping.")
        args.isolated = True
        args.http_port, args.https_port = 18089, 18449
    if args.isolated:
        if args.http_port is None or args.https_port is None:
            raise ValueError("Supply explicit --http-port and --https-port for each isolated institution.")
        isolate(plan, args.http_port, args.https_port, args.bind or "127.0.0.1")
    elif any(value is not None for value in (args.bind, args.http_port, args.https_port)):
        raise ValueError("Use --isolated to change the local ports or bind address.")
    plan["moduleSelection"]["requested"] = list(dict.fromkeys(args.module))
    plan["browserUrl"] = selected_url(plan, bool(args.cert) or args.server)
    required = (plan["moduleSelection"]["defaults"] if args.require_complete
                else list(plan["images"]))
    if args.require_complete and plan["profile"] == "harran":
        required = HARRAN_REQUIRED
        plan["moduleSelection"]["defaults"] = list(HARRAN_REQUIRED)
        plan["moduleSelection"]["optional"] = []
        plan["modules"].setdefault("NextAgora", "requires-verified-institution-profile")
    required = list(dict.fromkeys([*required, *plan["moduleSelection"]["requested"]]))
    blocked = [module for module in required if plan["modules"].get(module) != "bootstrap-enabled"]
    plan["execution"] = {
        "scope": "complete-profile" if args.require_complete else "portal-bootstrap",
        "requiredModules": required,
        "blockedModules": blocked,
        "moduleBlockers": {
            module: (HARRAN_INSTALLER_BLOCKERS.get(module, "INSTALLER_NOT_VERIFIED")
                     if plan["profile"] == "harran" else "INSTALLER_NOT_VERIFIED")
            for module in blocked
        },
        "eligibleForPreflight": not blocked,
    }
    if args.plan:
        plan["localHostsOptIn"] = args.configure_local_hosts
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return
    if blocked:
        raise ValueError("The requested scope is missing verified module installers: " +
                         ", ".join(blocked) + ". No services were changed; use --plan.")
    state = Path(args.state).expanduser() if args.state else Path.home() / ".config" / "nextlife" / plan["institutionDomain"]
    if args.isolated and args.state is None:
        state = state / "isolated"
    state = state.absolute()
    prior = state / "institution.json"
    if state.is_symlink() or prior.is_symlink():
        raise ValueError("Use a private, real state directory.")
    if prior.exists():
        saved = json.loads(prior.read_text())
        if saved["portalDomain"] != plan["portalDomain"] or bool(saved.get("isolation")) != args.isolated:
            raise ValueError("The state directory belongs to a different institution or project mode.")
    profile = state / "install.env"
    if profile.is_symlink():
        raise ValueError("Refusing a symbolic link for the existing installation profile.")
    if args.update and not (prior.is_file() and profile.is_file()):
        raise ValueError("Update requires an existing NextSetup profile for this domain.")
    tls = certificate_paths(args.cert, args.key, plan["portalDomain"], args.server)
    if args.configure_local_hosts:
        if args.check or args.verify or args.server:
            raise ValueError("Local hosts changes require an explicit local install, not plan/check/verify or server mode.")
        local_hosts_mapping(plan)
    verify_resolution(plan, args.server_address)
    if args.verify:
        verify_browser_address(plan["browserUrl"], plan)
        print("Verified browser address: " + plan["browserUrl"])
        return
    run(["docker", "compose", "version"], capture_output=True)
    endpoint = os.environ.get("DOCKER_HOST") or run(
        ["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"],
        capture_output=True,
    ).stdout.strip()
    if not endpoint.startswith(("unix://", "npipe://")):
        raise ValueError("Choose the Docker context on the machine where you run this installer.")
    if not args.check:
        ensure_same_stack(plan["portalDomain"], prior.is_file() and profile.is_file(),
                          plan.get("isolation", {}).get("project", "nextlife-java-split"))
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    if state.stat().st_uid != os.getuid() or state.stat().st_mode & 0o077:
        raise ValueError("The state directory must belong to you with mode 0700.")
    src = checkout(state, args.nextlife, plan["installerCommit"])
    new_profile = configure(plan, tls)
    current = profile.read_text() if profile.exists() else None
    if current is not None and current != new_profile and not (args.update or args.check):
        raise ValueError("An installation profile already exists. Use --update to change it.")
    with tempfile.TemporaryDirectory(prefix="candidate-", dir=state) as tmp:
        staged = Path(tmp) / "install.env"
        write_private(staged, new_profile)
        env = {**os.environ, "NEXTLIFE_INSTALL_FILE": str(staged)}
        run(["bash", str(src / "run.sh"), "check"], cwd=src, env=env)
        if args.check and current is not None:
            write_private(state / "candidate-install.env", new_profile)
            print("Existing profile unchanged. Checked candidate: " + str(state / "candidate-install.env"))
            return
        if args.update and current != new_profile:
            write_private(state / "previous-install.env", current)
            write_private(state / "previous-institution.json", prior.read_text())
        if not args.check:
            pending = {**plan, "addressVerified": False}
            write_private(state / "pending-institution.json", json.dumps(pending, ensure_ascii=False, indent=2) + "\n")
            if current is None:
                # Keep first-run ownership on retry without marking the address verified.
                write_private(prior, json.dumps(pending, ensure_ascii=False, indent=2) + "\n")
                write_private(profile, new_profile)
            run(["bash", str(src / "run.sh"), "up"], cwd=src, env=env)
            verify_browser_address(plan["browserUrl"], plan, require_current_frontend=True)
            plan["addressVerified"] = True
            (state / "pending-institution.json").unlink(missing_ok=True)
            print("Verified browser address: " + plan["browserUrl"])
        write_private(prior, json.dumps(plan, ensure_ascii=False, indent=2) + "\n")
        write_private(profile, new_profile)
    if not args.check:
        # Do not turn an inventory observation into a new installation gate.
        record = installed_module_record(plan)
        try:
            write_private(state / "installed-modules.json", json.dumps(record, indent=2) + "\n")
        except (OSError, ValueError):
            print("Could not update the private bootstrap inventory.", file=sys.stderr)
        if record["unverifiedModules"]:
            print("Bootstrap inventory could not confirm: " + ", ".join(record["unverifiedModules"]),
                  file=sys.stderr)
    print("Core profile: " + str(profile))
    print("Institution defaults: " + str(prior))
    if not args.server and plan["institutionDomain"] != "localhost":
        print("Local host mapping (configure separately): " +
              plan.get("isolation", {}).get("bind", "127.0.0.1") + " " + plan["portalDomain"])
    print("NextID and module routes require independent acceptance.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--domain", required=True, help="Institution base domain (or nextlife.<base>)")
    p.add_argument("--institution", required=True, help="Institution display name saved in the private profile")
    p.add_argument("--state")
    p.add_argument("--nextlife", help="Use an existing checkout at the pinned installer commit")
    p.add_argument("--cert")
    p.add_argument("--key")
    p.add_argument("--isolated", action="store_true", help="Use an institution-specific local Docker project")
    p.add_argument("--http-port", type=int)
    p.add_argument("--https-port", type=int)
    p.add_argument("--bind", help="Optional local IPv4 loopback address (default: 127.0.0.1)")
    p.add_argument("--server", action="store_true")
    p.add_argument("--configure-local-hosts", action="store_true", help="On explicit local install, ask sudo to add only the unused portal hostname")
    p.add_argument("--server-address", help="Approved IPv4 address expected in institutional DNS")
    p.add_argument("--require-complete", action="store_true",
                   help="Require all default profile modules, not just the two-service portal bootstrap")
    p.add_argument("--module", action="append", choices=MODULES[-2:], default=[],
                   help="Select an optional module to include in the plan")

    modes = p.add_mutually_exclusive_group()
    modes.add_argument("--verify", action="store_true", help="Only verify the normal portal URL; do not change containers")
    modes.add_argument("--plan", action="store_true", help="Print the plan without Docker or filesystem writes")
    modes.add_argument("--check", action="store_true", help="Prepare and validate without starting services")
    modes.add_argument("--update", action="store_true", help="Apply the pinned core release to an existing installation")
    try:
        execute(p.parse_args())
    except (KeyError, ValueError, OSError, subprocess.CalledProcessError) as error:
        p.exit(1, f"NextSetup: {error}\n")


if __name__ == "__main__":
    main()

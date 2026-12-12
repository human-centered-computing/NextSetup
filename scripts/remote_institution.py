"""Dispatch a selected institution's operator-reviewed native Linux release."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples" / "institution"))
from resolve import InvalidProfile, exact, no_duplicate_keys, resolve

SHA256 = re.compile("[a-f0-9]{64}")
RELEASE = "remote-linux-release.json"
COMPOSE = "remote-linux.compose.json"


def load_reviewed(path, expected, limit=1024 * 1024):
    if not isinstance(expected, str) or not SHA256.fullmatch(expected):
        raise InvalidProfile("an approved SHA-256 pin is required")
    if path.is_symlink() or not path.is_file():
        raise InvalidProfile("selected institution has no approved native Linux release package")
    with path.open("rb") as file:
        raw = file.read(limit + 1)
    if len(raw) > limit or sha256(raw).hexdigest() != expected:
        raise InvalidProfile("native Linux release does not match its approved SHA-256")
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=no_duplicate_keys)
    except (UnicodeError, json.JSONDecodeError):
        raise InvalidProfile("invalid pinned Linux release JSON") from None


def release(profile, root, approval):
    if profile.endswith((".test", ".invalid", ".localhost", ".example", ".local")):
        raise InvalidProfile("use the real selected institution domain for remote setup")
    plan = resolve(root, profile)
    folder = root / profile
    metadata = exact(load_reviewed(folder / RELEASE, approval), {
        "schemaVersion", "target", "profileKey", "linuxAcceptance", "composeSha256", "profileSha256",
    }, "unexpected native Linux release fields")
    if (type(metadata["schemaVersion"]) is not int or metadata["schemaVersion"] != 1
            or metadata["target"] != "linux/amd64"
            or metadata["profileKey"] != profile or metadata["linuxAcceptance"] != "approved"):
        raise InvalidProfile("selected institution has no approved native Linux release")
    load_reviewed(folder / "install-profile.json", metadata["profileSha256"])
    compose = folder / COMPOSE
    graph = load_reviewed(compose, metadata["composeSha256"])
    if not isinstance(graph, dict) or set(graph) - {"services", "networks", "volumes"}:
        raise InvalidProfile("unexpected Compose top-level keys")
    return plan, compose, graph


def project_for(profile):
    return "hc-nextlife-" + sha256(profile.encode()).hexdigest()[:12]


def validate_graph(graph, plan, listen, cert, key, project):
    allowed_service = {"image", "platform", "command", "entrypoint", "environment", "depends_on", "networks",
                       "healthcheck", "ports", "volumes", "init", "read_only", "restart", "user", "cap_drop",
                       "security_opt", "tmpfs", "labels", "working_dir"}
    services = graph.get("services")
    approved = {row["id"]: row["image"] for row in plan["modules"]}
    if not isinstance(services, dict) or set(services) != set(approved) or "gateway" not in services:
        raise InvalidProfile("native graph must contain exactly the selected profile’s approved services, including gateway")
    mounts = set()
    for name, service in services.items():
        if not isinstance(service, dict) or set(service) - allowed_service - {"pull_policy"}:
            raise InvalidProfile("unsupported service isolation setting in native graph")
        if service.get("image") != approved[name] or service.get("platform") != "linux/amd64":
            raise InvalidProfile("service must use its selected institution’s exact Linux digest")
        if service.get("security_opt") not in (None, [], ["no-new-privileges:true"]):
            raise InvalidProfile("unsupported service security overrides")
        exposed = service.get("ports", [])
        if name != "gateway" and exposed:
            raise InvalidProfile("only the selected institution’s gateway may publish ports")
        if name == "gateway" and (len(exposed) != 1 or not isinstance(exposed[0], dict)
                or exposed[0].get("target") != 443 or str(exposed[0].get("published")) != "443"
                or exposed[0].get("host_ip") != listen or exposed[0].get("protocol", "tcp") != "tcp"):
            raise InvalidProfile("gateway must publish exactly the selected server IPv4 on TCP 443")
        for mount in service.get("volumes", []):
            if not isinstance(mount, dict):
                raise InvalidProfile("mounts must use explicit Compose syntax")
            spec = mount.get("source")
            if mount.get("type") == "volume":
                if spec not in graph.get("volumes", {}) or not mount.get("target", "").startswith("/"):
                    raise InvalidProfile("named storage must belong to the selected institution project")
            elif (name == "gateway" and mount.get("type") == "bind" and mount.get("read_only") is True
                    and isinstance(spec, str) and Path(spec) in (cert, key)
                    and "/" in mount.get("target", "").strip("/")):
                mounts.add(Path(spec))
            else:
                raise InvalidProfile("only read-only gateway certificate and key bind mounts are supported")
    if mounts != {cert, key}:
        raise InvalidProfile("gateway must use the operator’s selected certificate and key")
    for kind in ("networks", "volumes"):
        for name, item in graph.get(kind, {}).items():
            if not isinstance(item, dict) or item.get("external") or item.get("driver_opts") or item.get("name") != f"{project}_{name}":
                raise InvalidProfile("external resources and driver overrides are not supported")
            if item.get("driver", "bridge" if kind == "networks" else "local") != ("bridge" if kind == "networks" else "local"):
                raise InvalidProfile("only local bridge networks and local volumes are supported")
    return approved


def compose_config(compose, args, project, env):
    # Known empty env is used unless the authorized operator supplied an explicit
    # private secrets file. Never print docker compose config output or errors.
    prefix = ["docker", "compose", "-p", project, "--env-file",
              str(args.env_file or Path("/dev/null")), "-f", str(compose)]
    try:
        result = subprocess.run(prefix + ["config", "--format", "json"], env=env, check=True,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30)
        graph = json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError):
        raise InvalidProfile("selected release cannot be composed; inspect the private inputs on the server") from None
    return prefix, graph

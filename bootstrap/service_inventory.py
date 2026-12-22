"""Verify only existing, loopback-scoped NextLife Compose service groups."""
import json
import re
import subprocess

CORE = (("preview-nextid-db", False), ("preview-nextid", True),
        ("nextlife", True), ("nextdesign", True), ("gateway", True))
MODULES = {
    "nextai": ("api",), "nextcontribution": ("db", "nextcontribution-api"),
    "nextdeveloper": ("postgres", "nextdeveloper-api"),
    "nextlog": ("db", "api"), "nextnotify": ("nextnotify",),
    "nextorg": ("db", "api"), "nextproject": ("db", "api"),
    "nextresult": ("db", "api"), "nextrole": ("api",),
    "nextsupport": ("api",), "nextvoice": ("db", "api"),
}

INSPECT = ('{{json .Config.Labels}}\t{{json .State.Status}}\t'
           '{{json .NetworkSettings.Networks}}\t{{json .HostConfig.PortBindings}}')
PS = '{{.ID}}\t{{.Label "com.docker.compose.project"}}\t{{.Label "com.docker.compose.service"}}'


def plan(rows, project):
    """Return known valid groups and faults. Do not accept service-name matches alone."""
    edge = project + "_stack"
    groups = {"nextlife-core": (project, CORE)}
    groups.update({module: (
        "nextlife-local-" + module,
        tuple((svc, i == len(services) - 1) for i, svc in enumerate(services)),
    ) for module, services in MODULES.items()})
    accepted, faults = {}, {}
    for group, (stack, services) in groups.items():
        entries, issues = [], []
        for service, ingress in services:
            matches = [r for r in rows if r["project"] == stack and r["service"] == service]
            if len(matches) != 1:
                issues.append(f"{service}: " + ("kurulu değil" if not matches else "birden fazla örnek"))
                continue
            r = matches[0]
            bindings = [entry for items in (r["bindings"] or {}).values() for entry in (items or [])]
            if any(entry.get("HostIp") not in ("127.0.0.1", "::1") for entry in bindings):
                issues.append(service + ": yerel olmayan port")
            if service == "gateway" and not any(
                v.get("HostIp") == "127.0.0.1" and v.get("HostPort") == "80"
                for v in (r["bindings"] or {}).get("80/tcp", [])
            ):
                issues.append(service + ": NextLife loopback yönlendirmesi yok")
            if ingress != (edge in r["networks"]):
                issues.append(service + (": ortak ağ eksik" if ingress else ": özel veri ağı ihlali"))
            if r["state"] not in ("running", "created", "exited"):
                issues.append(service + ": desteklenmeyen konteyner durumu")
            entries.append(r)
        if issues:
            faults[group] = issues
        else:
            accepted[group] = entries
    return accepted, faults


def command(args, timeout=12):
    return subprocess.run(args, check=True, capture_output=True, text=True, timeout=timeout).stdout


def find_project(run=command):
    candidates = {}
    for line in run(["docker", "ps", "-a", "--no-trunc", "--format", PS]).splitlines():
        parts = line.split("\t")
        if len(parts) == 3 and re.fullmatch(r"nextlife-[a-f0-9]{8,64}", parts[1]):
            candidates.setdefault(parts[1], set()).add(parts[2])
    matches = [name for name, services in candidates.items()
               if {"gateway", "nextlife", "nextdesign"} <= services]
    if len(matches) != 1:
        raise RuntimeError("Yerel çekirdek seçilemedi; NEXTLIFE_LOCAL_PROJECT ile doğrulanmış projeyi belirtin.")
    return matches[0]


def inventory(project, run=command):
    stacks = {project} | {"nextlife-local-" + name for name in MODULES}
    rows = []
    for line in run(["docker", "ps", "-a", "--no-trunc", "--format", PS]).splitlines():
        parts = line.split("\t")
        if len(parts) != 3 or parts[1] not in stacks:
            continue
        cid, proj, svc = parts
        if not re.fullmatch(r"[a-f0-9]{64}", cid):
            raise RuntimeError("Konteyner kimliği doğrulanamadı.")
        labels, state, nets, bindings = map(json.loads, run(
            ["docker", "inspect", "--format", INSPECT, cid]).strip("\n").split("\t"))
        if labels.get("com.docker.compose.project") != proj or labels.get("com.docker.compose.service") != svc:
            raise RuntimeError("Konteyner etiketleri işlem sırasında değişti.")
        rows.append(dict(id=cid, project=proj, service=svc, state=state,
                         networks=set(nets or {}), bindings=bindings))
    return rows

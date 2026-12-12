#!/usr/bin/env python3
"""Check, then explicitly apply, NextLife Default on the authorized Linux host."""
import argparse
from ipaddress import IPv4Address
import os
from pathlib import Path
import platform
import shutil
import socket
import subprocess
from urllib.parse import urlsplit
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples" / "default" / "domain"))
from prepare import check_certificate
from render import base_domain
from remote_institution import compose_config, project_for, release, validate_graph

def nonlocal_ipv4(value):
    try:
        address = IPv4Address(value)
        if address.is_unspecified or address.is_loopback or address.is_multicast or address.is_link_local or address.is_reserved or str(address) == "255.255.255.255":
            raise ValueError
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Use the specific IPv4 address of the Linux server interface.") from exc
    return str(address)

def docker(*args):
    return subprocess.check_output(["docker", *args], text=True, timeout=15).strip()

def check(args, project="hc-nextlife", names=None):
    if platform.system() != "Linux" or platform.machine() not in {"x86_64", "amd64"}:
        raise ValueError("Run this command over SSH on the authorized Linux amd64 server, not on your workstation.")
    for binary in ("bash", "docker", "curl", "openssl", "ip", "ss"):
        if not shutil.which(binary):
            raise ValueError(f"Required dependency missing: {binary}")
    if os.environ.get("DOCKER_HOST") or os.environ.get("DOCKER_CONTEXT"):
        raise ValueError("Unset DOCKER_HOST and DOCKER_CONTEXT and select the server's local Docker context.")
    endpoint = docker("context", "inspect", "--format", "{{.Endpoints.docker.Host}}")
    if not endpoint.startswith("unix:///"):
        raise ValueError("Use the server's local Unix-socket Docker context, not another host.")
    if docker("version", "--format", "{{.Server.Os}}/{{.Server.Arch}}") not in {"linux/amd64", "linux/x86_64"}:
        raise ValueError("A Linux amd64 Docker Engine is required.")
    docker("compose", "version")
    if args.profile == "default" and (args.state / "compose.env").exists():
        raise ValueError("An existing installer bundle is present. Follow the resume instructions from the same bundle; nothing was changed.")
    for noun, subcommand in (("container", "ls"), ("network", "ls"), ("volume", "ls")):
        if docker(noun, subcommand, *(['-a'] if noun == 'container' else []), "--filter", f"label=com.docker.compose.project={project}", "--format", "{{.ID}}" if noun != "volume" else "{{.Name}}"):
            raise ValueError("The selected Docker project already exists. Follow the resume instructions; nothing was changed.")
    for filename in (args.cert, args.key):
        if not filename.is_file():
            raise ValueError("Prepare the matching HTTPS full chain and private key on the server first.")
    names = names or [f"{service}.{args.domain}" for service in ("nextlife", "nextid")]
    check_certificate(args.cert, args.key, names)
    for name in names:
        try:
            records = sorted(set(socket.gethostbyname_ex(name)[2]))
        except socket.gaierror as exc:
            raise ValueError(f"No IPv4 resolution for {name}. Check the DNS records.") from exc
        if not records:
            raise ValueError(f"No IPv4 resolution for {name}. Check the DNS records.")
        print(f"DNS: {name} → {', '.join(records)}")
    addresses = subprocess.check_output(["ip", "-o", "-4", "addr", "show"], text=True, timeout=10)
    if not any(len(row.split()) > 3 and row.split()[3].partition("/")[0] == args.listen_ip
               for row in addresses.splitlines()):
        raise ValueError("The selected IPv4 is not assigned to a server interface.")
    listeners = subprocess.check_output(["ss", "-H", "-ltn", "sport", "=", ":443"], text=True, timeout=10)
    if listeners.strip():
        raise ValueError("TCP port 443 already has a listener. Do not stop or replace another service automatically.")
    print("Preflight passed. Verify DNS addresses route to this server, certificate trust, registry access and approved ingress before deploying.", flush=True)

def deploy_institution(args):
    try:
        plan, compose, _ = release(args.profile, args.nextconfig, args.release_sha256)
        project = project_for(args.profile)
        names = [urlsplit(plan["origins"][service]).hostname for service in ("nextlife", "nextid")]
        args.cert, args.key = args.cert.resolve(strict=True), args.key.resolve(strict=True)
        if args.key == args.cert or args.key.stat().st_mode & 0o077:
            raise ValueError("Use a separate owner-only TLS private key file.")
        if args.env_file:
            if args.env_file.is_symlink() or not args.env_file.is_file() or args.env_file.stat().st_mode & 0o077:
                raise ValueError("The environment file must be a non-linked owner-only regular file.")
            args.env_file = args.env_file.resolve(strict=True)
        check(args, project, names)
        retained = {"PATH", "HOME", "USER", "XDG_CONFIG_HOME", "XDG_RUNTIME_DIR", "DOCKER_CONFIG"}
        env = {name: value for name, value in os.environ.items() if name in retained}
        env.update(NEXTSETUP_LISTEN_IP=args.listen_ip, NEXTSETUP_TLS_CERT=str(args.cert), NEXTSETUP_TLS_KEY=str(args.key))
        prefix, graph = compose_config(compose, args, project, env)
        validate_graph(graph, plan, args.listen_ip, args.cert, args.key, project)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        print(f"Institution preflight stopped: {exc}", file=sys.stderr)
        return 1
    if not args.apply:
        print("Selected institution's native Linux plan passed. No images pulled or services started.")
        return 0
    try:
        for arguments in (["pull"], ["up", "-d", "--no-build", "--pull", "never", "--wait", "--wait-timeout", "150"]):
            subprocess.run(prefix + arguments, env=env, check=True, timeout=600)
        for name in names:
            subprocess.run(["curl", "-fsS", "--noproxy", "*", "--max-time", "10", "--resolve",
                            f"{name}:443:{args.listen_ip}", f"https://{name}/"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=12)
    except (OSError, subprocess.SubprocessError):
        print("Selected institution did not pass runtime HTTPS checks. Inspect the authorized host; no automatic fallback or cleanup ran.", file=sys.stderr)
        return 1
    print("Selected institution's services and HTTPS responded; verify DNS and browser sign-in/sign-out separately.")
    return 0


def main():
    config = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "nextlife" / "tls"
    state = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "nextlife" / "default"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", default="default", help="Default or the exact selected institution domain")
    parser.add_argument("--domain", type=base_domain)
    parser.add_argument("--nextconfig", type=Path, help="authorized private NextConfig checkout on the server")
    parser.add_argument("--release-sha256", help="operator-approved SHA-256 of the exact remote release metadata")
    parser.add_argument("--env-file", type=Path, help="optional operator-owned private environment file")
    parser.add_argument("--listen-ip", required=True, type=nonlocal_ipv4)
    parser.add_argument("--cert", type=Path, default=config / "fullchain.pem")
    parser.add_argument("--key", type=Path, default=config / "privkey.pem")
    parser.add_argument("--state", type=Path, default=state)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="perform read-only preflight and never start services")
    mode.add_argument("--apply", action="store_true", help="explicitly run the installer after repeating preflight")
    args = parser.parse_args()
    if args.profile != "default":
        if args.domain or not args.nextconfig or not args.release_sha256:
            parser.error("Institution setup reads only the selected profile; specify --nextconfig and --release-sha256, never --domain.")
        return deploy_institution(args)
    if not args.domain or args.nextconfig or args.release_sha256 or args.env_file:
        parser.error("Default requires --domain and does not take institution release settings.")
    if args.domain.endswith((".test", ".invalid", ".localhost", ".example", ".local")):
        parser.error("Use a real DNS domain you control, not a test or local name.")
    try:
        check(args)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        print(f"Remote preflight stopped: {exc}", file=sys.stderr)
        return 1
    if not args.apply:
        print("No services started. Review the checks before rerunning with --apply.")
        return 0
    clean_keys = {"NEXTLIFE_TEST_CA", "NEXTSETUP_GUIDED_LOCAL", "NEXTLIFE_SETUP_PROJECT", "NEXTSETUP_PROGRESS"}
    environment = {key: value for key, value in os.environ.items() if key not in clean_keys}
    return subprocess.call([
        "bash", str(ROOT / "scripts" / "setup.sh"), "--profile", "default", "--non-interactive",
        "--domain", args.domain, "--listen-ip", args.listen_ip, "--cert", str(args.cert),
        "--key", str(args.key), "--state", str(args.state),
    ], env=environment)

if __name__ == "__main__":
    sys.exit(main())

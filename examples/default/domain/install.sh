#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "First run: bash install.sh STATE [--ca-file TEST_CA_PEM] --cert FULLCHAIN --key KEY [--domain DOMAIN] [--listen-ip IP]" >&2
  echo "Resume:    bash install.sh STATE [--ca-file TEST_CA_PEM]" >&2
  exit 2
}
[[ $# -ge 1 ]] || usage
for cmd in docker curl python3; do command -v "$cmd" >/dev/null || { echo "Missing: $cmd" >&2; exit 1; }; done
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
state=$1
shift
project=${NEXTLIFE_SETUP_PROJECT:-hc-nextlife-domain}
case "$project" in
  hc-nextlife|hc-nextlife-domain|test-nextlife-setup) ;;
  test-nextlife-session-*) [[ "$project" =~ ^test-nextlife-session-[0-9a-f]{12}$ ]] || exit 2 ;;
  *) echo "Unsupported NextLife Compose project name." >&2; exit 2 ;;
esac
if [[ "$project" == test-nextlife-* ]]; then
  if [[ ( -e "$state" || -L "$state" ) && ! -f "$state/test-nextlife.bundle" ]]; then
    echo "Test mode refuses existing state not created by test-nextlife-setup." >&2
    exit 1
  fi
elif [[ -e "$state/test-nextlife.bundle" ]]; then
  echo "Normal setup cannot reuse the test-nextlife-setup bundle." >&2
  exit 1
fi
ca_file=
if [[ ${1:-} == "--ca-file" ]]; then
  [[ $# -ge 2 && -f "$2" ]] || usage
  ca_file=$2
  shift 2
fi
recover_cidr=
if [[ -f "$state/compose.env" && $# -eq 2 && "$1" == --network-cidr ]]; then
  recover_cidr=$2
elif [[ $# -gt 0 ]]; then
  python3 "$here/prepare.py" --state "$state" --project "$project" "$@"
elif [[ ! -f "$state/compose.env" ]]; then
  usage
fi
state=$(cd -- "$state" && pwd -P)
curl_https() {
  if [[ -n "$ca_file" ]]; then
    curl --cacert "$ca_file" "$@"
  else
    curl "$@"
  fi
}
unset NEXTLIFE_DOMAIN NEXTLIFE_LISTEN_IP NEXTLIFE_STATE_ID NEXTLIFE_DB_PASSWORD
unset NEXTLIFE_ADMIN_PASSWORD NEXTLIFE_VIEWER_PASSWORD NEXTLIFE_ROLE_SERVICE_SECRET NEXTLIFE_LOG_INGEST_KEY NEXTLIFE_LOG_DB_PASSWORD
arch=$(docker version --format '{{.Server.Os}}/{{.Server.Arch}}')
case "$arch" in linux/amd64|linux/x86_64) ;; *) echo "Requires a linux/amd64 Docker server." >&2; exit 1;; esac
docker compose version >/dev/null
config="$state/compose.env"
state_id=$(sed -n 's/^NEXTLIFE_STATE_ID=//p' "$config")
domain=$(sed -n 's/^NEXTLIFE_DOMAIN=//p' "$config")
bind=$(sed -n 's/^NEXTLIFE_LISTEN_IP=//p' "$config")
[[ "$state_id" =~ ^[0-9a-f]{32}$ ]] || { echo "Invalid private Compose bundle." >&2; exit 1; }
[[ "$domain" =~ ^[a-z0-9.-]+$ && "$bind" =~ ^[0-9.]+$ ]] || { echo "Invalid generated host settings." >&2; exit 1; }
core_only=false
if [[ -f "$state/core-only.bundle" ]]; then
  [[ "$project" =~ ^test-nextlife-session-[0-9a-f]{12}$ && "$bind" == 127.0.0.1 && "$domain" == *.test &&
     -f "$state/network.override.yaml" && -f "$state/compose.stage1.yaml" ]] || {
    echo "Core-only bundle is not an isolated loopback session." >&2; exit 2;
  }
  core_only=true
fi
guided_local=false
if [[ ${NEXTSETUP_GUIDED_LOCAL:-0} == 1 && "$project" == test-nextlife-session-* && "$bind" == 127.0.0.1 &&
      -f "$state/compose.stage1.yaml" && -f "$state/guided-local-domain" &&
      "$domain" == "$(cat "$state/guided-local-domain")" ]]; then
  guided_local=true
fi
if [[ "$project" == test-nextlife-* && ( "$bind" != 127.0.0.1 || ( "$domain" != *.test && "$guided_local" != true ) ) ]]; then
  echo "Test mode requires 127.0.0.1 and a reserved .test domain." >&2
  exit 2
fi
if [[ "$bind" != "127.0.0.1" ]]; then
  python3 - "$domain" <<'PY'
import socket
import sys

for prefix in ("nextlife", "nextid"):
    host = f"{prefix}.{sys.argv[1]}"
    try:
        addresses = socket.gethostbyname_ex(host)[2]
    except socket.gaierror:
        addresses = []
    if not addresses:
        raise SystemExit(f"DNS prerequisite not met: {host} has no IPv4 address.")
PY
fi
volumes=$(docker volume ls --filter "name=${project}_identity_data" --format '{{.Name}}')
containers=$(docker ps -aq --filter "label=com.docker.compose.project=$project")
networks=$(docker network ls --filter "label=com.docker.compose.project=$project" --format '{{.Name}}')
owned_volume=false
if grep -Fxq "${project}_identity_data" <<<"$volumes"; then
  owner=$(docker volume inspect --format '{{ index .Labels "org.nextlife.state" }}' "${project}_identity_data")
  [[ "$owner" == "$state_id" ]] || { echo "Existing project volume has different settings. Use its original bundle; no changes made." >&2; exit 1; }
  owned_volume=true
elif [[ -n "$containers" ]]; then
  echo "Existing project containers have no matching identity volume; no changes made." >&2
  exit 1
fi
override="$state/network.override.yaml"
if [[ -n "$recover_cidr" && ! -f "$override" ]]; then
  if [[ "$owned_volume" != true || -n "$containers" || -n "$networks" ]]; then
    echo "CIDR recovery requires the original matching identity volume and no project containers or networks; no changes made." >&2
    exit 1
  fi
  python3 - "$here" "$state" "$recover_cidr" <<'PY'
import argparse
from pathlib import Path
import sys

sys.path.insert(0, sys.argv[1])
from prepare import network_override, private_network

try:
    network_override(Path(sys.argv[2]), private_network(sys.argv[3]))
except (argparse.ArgumentTypeError, OSError) as error:
    raise SystemExit(f"Could not persist network recovery: {error}")
PY
fi
if [[ -f "$override" && -n "$recover_cidr" ]]; then
  saved=$(sed -n 's/^# NEXTLIFE_NETWORK_CIDR=//p' "$override")
  [[ "$saved" == "$recover_cidr" ]] || {
    echo "This bundle already uses network CIDR $saved. It was not changed." >&2
    exit 1
  }
fi
while IFS= read -r network; do
  if [[ -n "$network" ]]; then
    owner=$(docker network inspect --format '{{ index .Labels "org.nextlife.state" }}' "$network")
    [[ "$owner" == "$state_id" ]] || {
      echo "Existing project network has different settings; no changes made." >&2
      exit 1
    }
  fi
done <<<"$networks"
compose=(docker compose -p "$project" --env-file "$config" -f "$state/compose.yaml")
if [[ "$core_only" == true ]]; then
  audit_volume="${project}_audit_data"
  if docker volume ls --filter "name=$audit_volume" --format '{{.Name}}' | grep -Fxq "$audit_volume"; then
    owner=$(docker volume inspect --format '{{ index .Labels "org.nextlife.state" }}' "$audit_volume")
    [[ "$owner" == "$state_id" ]] || { echo "Existing audit volume has different settings; no changes made." >&2; exit 1; }
  fi
fi
if [[ -f "$state/compose.stage1.yaml" ]]; then
  [[ "$project" == test-nextlife-session-* && "$bind" == 127.0.0.1 && ( "$domain" == *.test || "$guided_local" == true ) ]] || exit 2
  compose+=(-f "$state/compose.stage1.yaml")
fi
if [[ -f "$override" ]]; then compose+=(-f "$override"); fi
"${compose[@]}" config --quiet
progress() {
  if [[ ${NEXTSETUP_PROGRESS:-0} == 1 && "$project" == test-nextlife-session-* ]]; then
    printf 'NEXTSETUP_PROGRESS %s
' "$1"
  fi
}
progress pull
if [[ ${NEXTSETUP_PROGRESS:-0} == 1 && "$project" == test-nextlife-session-* ]]; then
  "${compose[@]}" pull --policy missing
else
  "${compose[@]}" pull
fi
progress start
"${compose[@]}" up -d --no-build --pull never --wait --wait-timeout 150
progress verify
if [[ "$bind" == "0.0.0.0" ]]; then bind=127.0.0.1; fi
portal="nextlife.$domain"
identity="nextid.$domain"
issuer="https://$identity/realms/nextlife-local"

portal_reported=false
identity_reported=false
for ((attempt=0;attempt<30;attempt++)); do
  portal_ok=false
  identity_ok=false
  if curl_https -fsS --noproxy '*' --max-time 4 --resolve "$portal:443:$bind" "https://$portal/health" 2>/dev/null | grep -qx ok; then
    portal_ok=true
    if [[ "$portal_reported" == false ]]; then progress "https passed"; portal_reported=true; fi
  fi
  if curl_https -fsS --noproxy '*' --max-time 4 --resolve "$identity:443:$bind" "$issuer/.well-known/openid-configuration" 2>/dev/null |
         python3 -c 'import json,sys
try: sys.exit(json.load(sys.stdin).get("issuer") != sys.argv[1])
except (ValueError, AttributeError): sys.exit(1)' "$issuer"; then
    identity_ok=true
    if [[ "$identity_reported" == false ]]; then progress "identity passed"; identity_reported=true; fi
  fi
  backend_ok=true
  if [[ "$core_only" == true ]]; then
    backend_ok=false
    if curl_https -fsS --noproxy '*' --max-time 4 --resolve "$portal:443:$bind" "https://$portal/api/nextlife/config" 2>/dev/null |
         python3 -c 'import json,sys
try: sys.exit(json.load(sys.stdin) != {"service":"nextlife","domain":sys.argv[1],"scope":"bootstrap"})
except ValueError: sys.exit(1)' "$portal"; then
      backend_ok=true
    fi
  fi
  if [[ "$portal_ok" == true && "$identity_ok" == true && "$backend_ok" == true ]]; then
    if [[ "$core_only" == true ]]; then
      printf '%s\n' "NextLife Java bootstrap configuration verified through the local NextDesign gateway."
    fi
    printf '%s\n' "HTTPS portal and NextID issuer verified locally: https://$portal"
    printf '%s\n' "Next: verify browser sign-in and sign-out; DNS is not verified by this check."
    exit 0
  fi
  sleep 2
done
echo "HTTPS smoke check did not pass. No cleanup or data removal performed." >&2
exit 1

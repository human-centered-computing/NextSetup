#!/usr/bin/env bash
# Host only. Browser may suggest this exact command; it never authorizes it.
set -euo pipefail

if [[ ${1:-} == --help && $# -eq 1 ]]; then
  printf '%s\n' 'Usage: bash bootstrap/nextdocker.sh default-core-test'
  exit 0
fi
if [[ $# -ne 1 || $1 != default-core-test ]]; then
  printf '%s\n' 'Only default-core-test is available. Institutions and production are closed.' >&2
  exit 2
fi
if [[ ! -t 0 || ! -t 1 ]]; then
  printf '%s\n' 'Run directly in a local terminal; piped or non-interactive authorization is refused.' >&2
  exit 2
fi

root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
printf '%s\n' "Plan: Default core pilot, example.test, 127.0.0.1:443 only." \
  "Starts exactly NextLife Gateway, NextID and PostgreSQL in test-nextlife-setup." \
  "Uses registry-pinned images. An authorized GHCR session is required." \
  "Leaves other Docker projects, production, DNS and system trust unchanged."
read -r -p 'Type START DEFAULT CORE to approve this local pilot: ' confirmation
if [[ "$confirmation" != 'START DEFAULT CORE' ]]; then
  printf '\n%s\n' 'Cancelled. No Docker commands ran.'
  exit 0
fi

for cmd in docker openssl mktemp curl python3; do
  if ! command -v "$cmd" >/dev/null; then
    printf 'Missing required command: %s\n' "$cmd" >&2
    exit 1
  fi
done

# Do not let site/browser data or ambient Compose/NextLife overrides choose a
# different project, file, domain, bind address, daemon, or private profile.
unset DOCKER_HOST DOCKER_API_VERSION BASH_ENV ENV
while IFS= read -r var; do unset "$var"; done < <(compgen -v NEXTLIFE_ || true)
while IFS= read -r var; do unset "$var"; done < <(compgen -v COMPOSE_ || true)
export COMPOSE_DISABLE_ENV_FILE=1
context=$(docker context show)
endpoint=$(docker context inspect --format '{{.Endpoints.docker.Host}}' "$context")
if [[ "$endpoint" != unix:///* || ! -S "${endpoint#unix://}" ]]; then
  printf '%s\n' 'The pilot requires a local Unix-socket Docker context; no services were started.' >&2
  exit 1
fi
export DOCKER_CONTEXT="$context"
cd -- "$root"
umask 077
test_dir=$(mktemp -d "${TMPDIR:-/tmp}/nextsetup-dispatch.XXXXXXXX")
printf 'Private test workspace: %s\n' "$test_dir"
if ! openssl req -x509 -newkey rsa:2048 -nodes -days 1 \
  -keyout "$test_dir/key.pem" -out "$test_dir/cert.pem" \
  -subj /CN=nextlife.example.test \
  -addext subjectAltName=DNS:nextlife.example.test,DNS:nextid.example.test >/dev/null 2>&1; then
  printf '%s\n' 'Could not generate the local test certificate; no services were started.' >&2
  exit 1
fi
exec bash scripts/setup.sh --profile default --non-interactive --domain example.test \
  --test --listen-ip 127.0.0.1 --state "$test_dir/state" \
  --ca-file "$test_dir/cert.pem" --cert "$test_dir/cert.pem" --key "$test_dir/key.pem"

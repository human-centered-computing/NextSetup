#!/bin/bash
# Prepare reviewed sources and open the paired local wizard. This does not start modules.
set -euo pipefail
umask 077
root="$(cd "$(dirname "$0")/.." && pwd)"
prepare_only=0
if [[ "${1:-}" == "--prepare-only" && "$#" == 2 ]]; then
  prepare_only=1
  workspace="$2"
  mkdir -m 0700 "$workspace"
elif [[ "$#" != 0 ]]; then
  echo "Unsupported Harran launcher arguments." >&2; exit 2
fi
[[ "$(uname -s)" == Darwin ]] || { echo "This Harran preview is for macOS."; exit 2; }
for tool in git gh docker python3; do
  command -v "$tool" >/dev/null || { echo "$tool is required for the Harran preview."; exit 2; }
done
docker info --format '{{.ServerVersion}}' >/dev/null 2>&1 || { echo "Start Docker Desktop first."; exit 2; }
gh auth status --hostname github.com >/dev/null 2>&1 || {
  echo "Sign in with GitHub CLI using an account authorized to read private NextConfig, then retry."
  exit 2
}
# Enforce GitHub-only HTTPS and use gh's configured credential helper without
# changing the user's Git settings or pasting any token.
export GIT_TERMINAL_PROMPT=0 GIT_CONFIG_COUNT=4
export GIT_CONFIG_KEY_0=credential.helper GIT_CONFIG_VALUE_0=''
export GIT_CONFIG_KEY_1=credential.https://github.com.helper GIT_CONFIG_VALUE_1='!gh auth git-credential'
export GIT_CONFIG_KEY_2=url.https://github.com/.insteadOf GIT_CONFIG_VALUE_2='git@github.com:'
export GIT_CONFIG_KEY_3=protocol.file.allow GIT_CONFIG_VALUE_3=never
config_pin="$(python3 - "$root/bootstrap/harran_source.py" <<'PY'
import ast, re, sys
tree = ast.parse(open(sys.argv[1]).read())
pin = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
           and any(isinstance(t, ast.Name) and t.id == "APPROVED_CONFIG" for t in n.targets))
assert re.fullmatch("[a-f0-9]{40}", pin)
print(pin)
PY
)"
if [[ "$prepare_only" == 0 ]]; then
  workspace="$(mktemp -d "${TMPDIR:-/tmp}/nextsetup-harran-mac.XXXXXX")"
fi
checkout() {
  local repo="$1" revision="$2" destination="$3"
  git init -q "$destination"
  git -C "$destination" remote add origin "$repo"
  if [[ "${4:-}" == "skip-backups" ]]; then
    git -C "$destination" config remote.origin.promisor true
    git -C "$destination" config remote.origin.partialclonefilter blob:none
    git -C "$destination" fetch --filter=blob:none --depth=1 origin "$revision"
    # Keep the reviewed tree and commit, but do not materialize or download archive backups.
    git -C "$destination" sparse-checkout init --no-cone
    printf '%s\n' '/*' '!/harran.edu.tr/backups/' | git -C "$destination" sparse-checkout set --no-cone --stdin
  else
    git -C "$destination" fetch --depth=1 origin "$revision"
  fi
  [[ "$(git -C "$destination" rev-parse FETCH_HEAD)" == "$revision" ]]
  git -C "$destination" checkout -q --detach "$revision"
  if [[ "${4:-}" == "skip-backups" && -e "$destination/harran.edu.tr/backups" ]]; then
    echo "Harran backup material must not be present in an install checkout." >&2
    exit 2
  fi
}
echo "Fetching the reviewed Harran configuration from GitHub…"
checkout https://github.com/human-centered-computing/nextconfig.git "$config_pin" "$workspace/config" skip-backups
design_pin="$(python3 - "$workspace/config/harran.edu.tr/deployment/nextdesign-source.lock.json" <<'PY'
import json,re,sys
lock=json.load(open(sys.argv[1]))
assert lock["repository"] == "https://github.com/human-centered-computing/nextdesign.git"
assert re.fullmatch("[a-f0-9]{40}",lock["revision"])
print(lock["revision"])
PY
)"
echo "Fetching the reviewed NextDesign source from GitHub…"
checkout https://github.com/human-centered-computing/nextdesign.git "$design_pin" "$workspace/design"
if [[ "$prepare_only" == 1 ]]; then
  exit 0
fi
tls=()
if [[ -n "${HARRAN_TRUSTED_TLS_DIR:-}" ]]; then tls=(--harran-local-tls "$HARRAN_TRUSTED_TLS_DIR"); fi
cd "$root"
if [[ "${#tls[@]}" -gt 0 ]]; then
  exec python3 bootstrap/guided.py --harran-local-config "$workspace/config" --harran-local-design "$workspace/design" "${tls[@]}"
else
  exec python3 bootstrap/guided.py --harran-local-config "$workspace/config" --harran-local-design "$workspace/design"
fi

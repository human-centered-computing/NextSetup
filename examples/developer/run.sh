#!/usr/bin/env bash
set -euo pipefail
script_dir="$(cd "$(dirname "$0")" && pwd)"
if (( $# < 3 || $# > 5 )); then
  printf 'Usage: %s NEXTLIFE NEXTDESIGN NEXTROLE [STATE_DIR] [PORT]\n' "$0" >&2
  exit 64
fi
state="${4:-$HOME/.local/state/nextlife-developer}"
port="${5:-18090}"
if [[ ! -e "$state" && ! -L "$state" ]]; then
  mkdir -p "$(dirname "$state")"
  python3 "$script_dir/prepare.py" --state "$state" --nextlife "$1" \
      --nextdesign "$2" --nextrole "$3" --port "$port"
fi
if [[ -L "$state" || -L "$state/compose.yaml" || -L "$state/compose.env" ||
      ! -O "$state" || ! -f "$state/compose.yaml" || ! -f "$state/compose.env" ]]; then
  echo 'Expected a private developer state directory created by prepare.py.' >&2
  exit 2
fi
state="$(cd "$state" && pwd)"
unset COMPOSE_PROJECT_NAME NEXTLIFE_DEV_PORT NEXTLIFE_DEV_ORIGIN NEXTLIFE_DEV_DESIGN NEXTLIFE_DEV_CORE NEXTLIFE_DEV_DB_PASSWORD NEXTLIFE_DEV_USER_PASSWORD

docker compose --project-directory "$state" --env-file "$state/compose.env" -f "$state/compose.yaml" up -d --build
echo "The existing local superadmin credentials are in your private state directory (credentials.txt)."

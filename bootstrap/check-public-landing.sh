#!/usr/bin/env bash
set -euo pipefail
domain=${1:-muratdelen.com}
if [[ ! "$domain" =~ ^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$ || ${#domain} -gt 240 ]]; then
  printf '%s\n' 'Choose a valid local test domain.' >&2
  exit 2
fi
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
host="nextlife.$domain"
echo "Local landing preview: http://$host:18624/ (browser-local hostname mapping required; no DNS records changed)"
unset DOCKER_HOST DOCKER_CONTEXT
context=$(docker context show)
endpoint=$(docker context inspect --format '{{.Endpoints.docker.Host}}' "$context")
[[ "$endpoint" == unix:///* && -S "${endpoint#unix://}" ]] || { echo 'Use local Docker only.' >&2; exit 2; }
docker --context "$context" compose -f "$here/public-landing.compose.yaml" -p test-nextsetup-public-landing up -d --no-build --pull missing --wait --wait-timeout 60
curl -fsS --noproxy '*' --resolve "$host:18624:127.0.0.1" "http://$host:18624/" | grep -qi NextLife
for route in home api/health; do
  code=$(curl -sS --noproxy '*' --resolve "$host:18624:127.0.0.1" -o /dev/null -w '%{http_code}' "http://$host:18624/$route")
  [[ "$code" == 404 ]] || { echo "Unexpected route enabled: /$route" >&2; exit 1; }
done
echo "Stage 1 passed: public root responds; /home and module APIs are disabled."

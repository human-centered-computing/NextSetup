#!/usr/bin/env bash
# Single post-Docker entry point for NextLife profiles.
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
profile=${NEXTLIFE_PROFILE:-}
domain=${NEXTLIFE_DOMAIN:-}
config_base=${XDG_CONFIG_HOME:-"$HOME/.config"}/nextlife
tls_dir=${NEXTLIFE_TLS_DIRECTORY:-"$config_base/tls"}
state_base=${XDG_DATA_HOME:-"$HOME/.local/share"}/nextlife
state=${NEXTLIFE_STATE_DIR:-}
cert=${NEXTLIFE_TLS_CERT:-"$tls_dir/fullchain.pem"}
key=${NEXTLIFE_TLS_KEY:-"$tls_dir/privkey.pem"}
config_checkout=${NEXTLIFE_NEXTCONFIG_CHECKOUT:-}
listen_ip=${NEXTLIFE_LISTEN_IP:-}
ca=${NEXTLIFE_TEST_CA:-}
network_cidr=
non_interactive=false
test_mode=false
with_stage1=false
operator_stdin=false
test_project=
explicit_state=
explicit_cert=
explicit_key=
explicit_domain=
explicit_listen_ip=

usage() {
  cat <<'HELP'
Usage: bash scripts/setup.sh [--profile default|harran] [--domain DNS_NAME]
       [--state PRIVATE_DIRECTORY] [--cert FULLCHAIN] [--key PRIVATE_KEY]
       [--listen-ip IPv4] [--network-cidr SAFE_PRIVATE_IPV4_24]
       [--nextconfig PRIVATE_CHECKOUT] [--non-interactive] [--test]
--test: isolate a local Default check, example.test, loopback only.
--test-project NAME: unique test-nextlife-session- followed by 12 lowercase hex digits.
Default domain: muratdelen.com. TLS files and optional explicit overrides are
documented under examples/default/domain. This command never prints secrets.
HELP
}
while (( $# )); do
  option=$1
  case "$option" in
    -h|--help) usage; exit 0;;
    --test) test_mode=true; shift; continue;;
    --with-stage1) with_stage1=true; shift; continue;;
    --operator-stdin) operator_stdin=true; shift; continue;;
    --non-interactive) non_interactive=true; shift; continue;;
    --profile|--domain|--state|--cert|--key|--listen-ip|--nextconfig|--ca-file|--network-cidr|--test-project)
      [[ $# -ge 2 && -n "$2" ]] || { echo "Missing value for $option" >&2; exit 2; }
      case "$option" in
        --profile) profile=$2;; --domain) domain=$2; explicit_domain=$2;;
        --state) state=$2; explicit_state=$2;;
        --cert) cert=$2; explicit_cert=$2;; --key) key=$2; explicit_key=$2;;
        --listen-ip) listen_ip=$2; explicit_listen_ip=$2;;
        --nextconfig) config_checkout=$2;; --ca-file) ca=$2;;
        --network-cidr) network_cidr=$2;;
        --test-project) test_project=$2;;
      esac
      shift 2;;
    *) echo "Unrecognized setup argument" >&2; usage >&2; exit 2;;
  esac
done

if [[ -z "$profile" ]]; then
  if [[ "$non_interactive" == true || ! -t 0 ]]; then
    echo "Select --profile default or --profile harran when running without a terminal." >&2
    exit 2
  fi
  echo '1) NextLife Default'
  echo '2) Harran (authorized NextConfig checkout required)'
  read -r -p 'Choose a profile [1]: ' profile
  profile=${profile:-1}
fi
case "$profile" in
  1|default) profile=default;;
  2|harran) profile=harran;;
  *) echo "Choose Default (1) or Harran (2)." >&2; exit 2;;
esac

if [[ "$test_mode" == true && "$profile" != default ]]; then
  echo "--test is available for the Default profile only." >&2
  exit 2
fi

if [[ "$with_stage1" == true && ( "$test_mode" != true || -z "$test_project" || -z "$network_cidr" ) ]]; then
  echo "Stage 1 requires a fresh named test project and explicit private network CIDR." >&2
  exit 2
fi

if [[ "$operator_stdin" == true && "$with_stage1" != true ]]; then
  echo "Initial operator enrollment requires a fresh Stage 1 test." >&2
  exit 2
fi

if [[ -n "$test_project" ]] && { [[ "$test_mode" != true ]] || [[ ! "$test_project" =~ ^test-nextlife-session-[0-9a-f]{12}$ ]]; }; then
  echo "Invalid isolated test project name." >&2
  exit 2
fi

if [[ "$profile" == default ]]; then
  project=hc-nextlife
  default_domain=muratdelen.com
  if [[ "$test_mode" == true ]]; then
    project=${test_project:-test-nextlife-setup}
    default_domain=example.test
    state=${explicit_state:-"${NEXTLIFE_TEST_STATE_DIR:-"$state_base/test-default"}"}
    cert=${explicit_cert:-"${NEXTLIFE_TEST_TLS_CERT:-"$config_base/test-tls/fullchain.pem"}"}
    key=${explicit_key:-"${NEXTLIFE_TEST_TLS_KEY:-"$config_base/test-tls/privkey.pem"}"}
    if [[ -n "$test_project" && -z "$explicit_state" ]]; then
      echo "An explicit private --state is required for a custom test project." >&2
      exit 2
    fi
    domain=$explicit_domain
    if [[ -n "$explicit_listen_ip" && "$explicit_listen_ip" != 127.0.0.1 ]]; then
      echo "Test mode requires 127.0.0.1; no services were started." >&2
      exit 2
    fi
    listen_ip=127.0.0.1
    if [[ ( -e "$state" || -L "$state" ) && ! -f "$state/test-nextlife.bundle" ]]; then
      echo "Test mode refuses existing state not created by test-nextlife-setup." >&2
      exit 1
    fi
  elif [[ -e "${state:-"$state_base/default"}/test-nextlife.bundle" ]]; then
    echo "Normal setup cannot reuse the test-nextlife-setup bundle." >&2
    exit 1
  fi
  state=${state:-"$state_base/default"}
  entry="$root/examples/default/domain/install.sh"
  options=("$state")
  if [[ "$with_stage1" == true && -f "$state/compose.env" ]]; then
    echo "Stage 1 requires a new state directory; existing data is not changed." >&2
    exit 2
  fi
  if [[ -n "$ca" ]]; then options+=(--ca-file "$ca"); fi
  if [[ -f "$state/compose.env" ]]; then
    # Do not silently ignore a request to switch a persisted installation's domain.
    saved_domain=$(sed -n 's/^NEXTLIFE_DOMAIN=//p' "$state/compose.env")
    [[ -z "$domain" || "$saved_domain" == "$domain" ]] || {
      echo "This bundle belongs to $saved_domain; use its original domain." >&2
      exit 1
    }
    if [[ -n "$network_cidr" ]]; then options+=(--network-cidr "$network_cidr"); fi
    echo 'Resuming NextLife Default with its existing private settings.'
    NEXTLIFE_SETUP_PROJECT="$project" exec bash "$entry" "${options[@]}"
  fi
  if [[ -z "$domain" && "$non_interactive" != true && -t 0 ]]; then
    read -r -p "Base domain [$default_domain]: " domain
  fi
  domain=${domain:-$default_domain}
  if [[ "$test_mode" == true && "$domain" != *.test ]]; then
    echo "Test mode requires a reserved .test domain; no services were started." >&2
    exit 2
  fi
  if [[ ! -r "$cert" || ! -r "$key" ]]; then
    echo "HTTPS prerequisite not met: put the matching certificate chain and key in the documented TLS location, or pass --cert and --key paths." >&2
    exit 1
  fi
  umask 077
  mkdir -p -- "$(dirname -- "$state")"
  options+=(--domain "$domain" --cert "$cert" --key "$key")
  if [[ -n "$network_cidr" ]]; then options+=(--network-cidr "$network_cidr"); fi
  if [[ -n "$listen_ip" ]]; then options+=(--listen-ip "$listen_ip"); fi
  if [[ "$with_stage1" == true ]]; then options+=(--stage1); fi
  if [[ "$operator_stdin" == true ]]; then options+=(--operator-stdin); fi
  NEXTLIFE_SETUP_PROJECT="$project" exec bash "$entry" "${options[@]}"
fi

if [[ -n "$network_cidr" ]]; then
  echo "--network-cidr is available for the Default profile only." >&2
  exit 2
fi
if [[ -n "$domain" ]]; then
  echo "Harran's domain must come from its authorized profile; omit --domain." >&2
  exit 2
fi
if [[ -z "$config_checkout" && "$non_interactive" != true && -t 0 ]]; then
  read -r -p 'Path to the authorized NextConfig checkout: ' config_checkout
fi
if [[ -z "$config_checkout" ]]; then
  echo "Harran requires --nextconfig pointing to your authorized private checkout." >&2
  exit 1
fi
resolver="$root/examples/institution/resolve.py"
if [[ ! -f "$resolver" ]]; then
  echo "This source release does not include Harran profile validation. No services were started." >&2
  exit 1
fi
python3 "$resolver" --nextconfig "$config_checkout" --profile harran.edu.tr >/dev/null
echo "Harran profile validated, but its registry-only release is not verified. No services were started." >&2
exit 1

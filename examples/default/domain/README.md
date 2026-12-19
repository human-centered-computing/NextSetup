# NextLife Default: custom domain plan

One setting, `--domain`, derives the NextLife portal and NextID addresses together. The default base is `muratdelen.com`.

| Base domain | NextLife | NextID |
| --- | --- | --- |
| `muratdelen.com` (default) | `https://nextlife.muratdelen.com` | `https://nextid.muratdelen.com` |
| `example.test` (example override) | `https://nextlife.example.test` | `https://nextid.example.test` |

From the NextLife repository root, with Python 3:

```sh
# Show the default plan
python3 examples/default/domain/render.py

# Save a plan for another domain. Substitute a domain you control for a real deployment.
python3 examples/default/domain/render.py --domain example.test > nextlife-domain-plan.json

# Check defaults, custom domains and rejection of malformed input.
python3 examples/default/domain/test_render.py
```

The renderer generates JSON only. It makes no network calls, reads no institution profile, accepts no secrets, changes no DNS, and does not start Docker. It accepts a bare DNS domain, not a URL, path, port, or wildcard; use ASCII IDNA notation for international domains. `example.test` is for configuration tests only.

## How to use this plan when the domain deployment is ready

1. At your DNS provider, point **both** hostnames in `hosts` at your chosen reverse proxy. Configure trusted HTTPS certificates for both. The default output is not proof that these records or certificates already exist.
2. Use the `portal` keys as overrides in the portal runtime configuration. The release must support the institution-neutral `local-default` mode. Route each hostname to its own service. The portal CSP must allow the exact NextID origin in `connect-src` and `frame-src` without accepting arbitrary origins.
3. Use `identity.environment` for NextID and apply `identity.realmPatch` to the matching Keycloak realm/client. It is a settings overlay, **not** a complete realm import. Apply the exact HTTPS callback, web origin and post-logout URL together. If the proxy terminates TLS, configure NextID to accept forwarded headers only from that trusted proxy, and have the proxy overwrite incoming forwarded headers. Keep the NextID/database upstream ports private.
4. Check that OIDC discovery reports the exact generated issuer. Test sign-in, protected-page redirect and sign-out over HTTPS before routing real users. Do not enable insecure HTTP or wildcard redirects to bypass failures.

The renderer is not the installer. Use the separate HTTPS Compose candidate below to start services after satisfying operator prerequisites; this profile does not replace the localhost pilot or set up DNS, issue certificates, or provision real accounts. Public source visibility does not guarantee anonymous registry access for the NextID and NextDesign images; use approved published digests and verify pull access before deployment. This document changes neither package visibility nor institutional configuration.

## Türkçe

Varsayılan `muratdelen.com` alanı için NextLife adresi `https://nextlife.muratdelen.com`, NextID adresi `https://nextid.muratdelen.com` olarak üretilir. `--domain` ile kendi alan adınızı verdiğinizde iki adresle birlikte oturum açma dönüş adresi, oturum kapatma adresi, izinli tarayıcı kaynağı ve NextID kimlik adresi de değişir. Komut yalnızca JSON üretir; DNS kaydı açmaz, sertifika almaz ve Docker başlatmaz.

Gerçek kurulum için iki alt alanın DNS kaydını ve HTTPS sertifikasını hazırlayın. Planı portal ve NextID yapılandırmasına birlikte uygulayın, yayımlanmış imajları indirme yetkinizi ve HTTPS giriş/çıkış akışını doğrulayın. Yerel pilot, bu İnternet kurulumundan ayrıdır.

## Install NextLife Default from published images (Intel Mac / Linux amd64)

Requirements: Docker with Compose, Bash, Python 3, curl, and OpenSSL with
`x509 -checkhost` support. Both hostnames need trusted HTTPS certificates; supply
one PEM chain and matching unencrypted private key covering both names. Port 443
must be free. Sign in to GHCR first if you have package pull permission; registry
credentials are not passed to this installer. Check that your Docker context is
the machine you intend to install on. Do not commit the private state directory.

From the root of a reviewed NextLife release checkout, use the same command for
all profiles:

```sh
bash scripts/setup.sh
```

Choose **1) NextLife Default** and type your base domain, or press Enter to use
`muratdelen.com`. The two HTTPS addresses and identity settings are generated
from that one input. By default the installer reads your prepared
`fullchain.pem` and `privkey.pem` from `${XDG_CONFIG_HOME:-$HOME/.config}/nextlife/tls/`.
The production Compose project is `hc-nextlife`; it is distinct from the prior
pilot projects. For an automated run with explicit TLS paths:

```sh
bash scripts/setup.sh --profile default --non-interactive \
  --cert /path/to/fullchain.pem --key /path/to/privkey.pem
```

It defaults to binding `127.0.0.1:443` and smoke-tests the actual HTTPS portal
and discovery issuer against that address. The default state directory is the private folder `${XDG_DATA_HOME:-$HOME/.local/share}/nextlife/default`. Use `--state` for a different new folder. Keep the same bundle for every resume of this Compose project. To intentionally expose via a server interface, pass
`--listen-ip YOUR_SERVER_IPV4` on the first run and direct both DNS records there. The setup checks both names have an IPv4 response before starting; verify they route to the intended server.
Binding a public interface exposes the NextLife and NextID routes; ensure the
operator controls that host, its firewall and certificate. No admin route, raw
NextID port, or database port is published. There is no automatic DNS, TLS
issuance or renewal. Replace the copied certificate files in your private
bundle and recreate the gateway when renewing them.

The smoke test does not verify public DNS or a real browser session. Open the
portal from an authorized machine, sign in with the synthetic
`nextlife-local-viewer` account (generated password is stored privately in
`STATE/compose.env`), then sign out and confirm protected access needs a fresh
login. For a loopback-only integration test with a private test CA and
`example.test`, pass `--ca-file /path/to/test-ca.pem` before the certificate
arguments; do not use an untrusted or test certificate for public access.

To resume the same installation without replacing secrets or combining with
another identity volume:

```sh
bash scripts/setup.sh --profile default --non-interactive
```

This minimal HTTPS candidate does not provision real users or additional modules.
A live installation is not considered verified until the published image pin,
HTTPS ingress, DNS, sign-in and sign-out are independently checked. The exact
runtime pinned here passed Intel Mac HTTPS loopback discovery, sign-in, account
link, sign-out and reauthentication with a synthetic domain and certificate.
That did not test any live names, certs or deployment.

### Isolated HTTPS acceptance on the same machine

Do not edit DNS, `/etc/hosts`, or the system trust store. A reviewer may use a
throwaway directory, names reserved for tests, and a synthetic certificate:

```sh
TEST_DIR="$(mktemp -d)"
umask 077
openssl req -x509 -newkey rsa:2048 -nodes -days 1 \
  -keyout "$TEST_DIR/key.pem" -out "$TEST_DIR/cert.pem" \
  -subj '/CN=nextlife.example.test' \
  -addext 'subjectAltName=DNS:nextlife.example.test,DNS:nextid.example.test'
bash examples/default/domain/install.sh "$TEST_DIR/state" \
  --ca-file "$TEST_DIR/cert.pem" --domain example.test \
  --cert "$TEST_DIR/cert.pem" --key "$TEST_DIR/key.pem"
```

The script uses curl's per-request hostname mappings to test the loopback
listener. For the browser test, use a **disposable Chromium process** mapped to
`127.0.0.1` for only `nextlife.example.test` and `nextid.example.test`. Trust
only the test certificate public-key pin in that process, not all TLS errors.
This local test does not validate live DNS, operational TLS or a public rollout.

### Optional private Docker subnet

If Docker reports “all predefined address pools have been fully subnetted,”
the host operator can choose a **non-overlapping RFC 1918 IPv4 /24** and append
`--network-cidr SAFE_PRIVATE_IPV4_24` to the same Setup command. The installer
uses three separate /26 networks inside that block. It does not change Docker's
global address pools or remove existing resources. Check the block against
existing Docker networks and host routes first.

If the first startup stopped after creating its identity volume, rerun with
the **same private state directory** and append the CIDR. Recovery is allowed
only when the volume matches that bundle and this project has neither
containers nor networks. The additional network settings are persisted once;
the original identity settings, certificate and secrets are left in place.

### Test Setup without changing normal installations

Use the same entry point in explicit test mode. This uses only a reserved
`.test` domain (`example.test` by default), a synthetic certificate, and the
loopback interface. It creates `test-nextlife-setup` and its own
`test-nextlife-setup_identity_data` volume. It never uses the normal bundle
or its TLS settings and does not stop or delete other resources. Port 443 on
loopback must already be free; the installer does not free it.

```sh
bash scripts/setup.sh --test --profile default --non-interactive \
  --state "$TEST_DIR/state" --ca-file "$TEST_DIR/cert.pem" \
  --cert "$TEST_DIR/cert.pem" --key "$TEST_DIR/key.pem"
```

The optional `--network-cidr` applies only to this project's separate test
networks when running with `--test`. Use an operator-verified separate /24;
do not reuse another installation's subnet. If a different bundle path is
not supplied, test state is stored under the dedicated `nextlife/test-default`
directory in the XDG data location. It cannot resume an existing normal bundle.

### Supplemental five-module smoke fixture (local only)

This fixture is not a Default installation: it covers 5 of the 20 required modules.
It cannot grant guided readiness or enable the NextLife launch action.

`prepare.py --core-only` renders the pinned Java NextLife, the Angular NextDesign
gateway, generic NextID, NextRole and NextLog. It uses separate PostgreSQL
volumes for identity and audit, and no optional products. It requires
a fresh `test-nextlife-session-<12 lowercase hex digits>` project, a reserved
`.test` domain, loopback port 443, a matching local operator-supplied certificate
and a free private /24. The `--core-only` flag includes the existing pinned identity/role/audit overlay; do not add `--stage1`.
Use matching `NEXTLIFE_SETUP_PROJECT` for `install.sh STATE --ca-file CERT`;
prepare alone does not start any service. The existing installer requires an
amd64 Docker server and authorized pull access to all pinned images.

The candidate grants the optional test operator `nextid.view`, `nextrole.view` and `nextlog.audit.view`, not administrative privileges. It does
not provision a production admin or test password entry, browser sign-in, token
consumption in a product, DNS, or public deployment. The Java image exposes
only bootstrap health/config, not production NextLife workflows. The installer
checks local HTTPS, the exact OIDC issuer, and that the gateway returns the
expected Java configuration. Image pulls, the full browser/OIDC flow, and the
NextRole authorization, NextLog audit flow, and isolated service layout still require explicit runtime acceptance before the
guided installer can enable this profile.

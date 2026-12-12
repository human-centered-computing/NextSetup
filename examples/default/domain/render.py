#!/usr/bin/env python3
"""Render a public, institution-neutral NextLife host plan; no I/O beyond stdout."""

import argparse
import ipaddress
import json
import re

DEFAULT_DOMAIN = "muratdelen.com"
REALM = "nextlife-local"
CLIENT = "nextlife-local-shell"
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", re.ASCII)


def base_domain(value):
    if not value.isascii():
        raise argparse.ArgumentTypeError("Use ASCII IDNA notation for international domains.")
    domain = value.lower()
    labels = domain.split(".")
    if len(domain) > 244 or len(labels) < 2 or not all(LABEL.fullmatch(x) for x in labels):
        raise argparse.ArgumentTypeError(
            "Use a bare DNS domain such as example.org; no scheme, path, port, or wildcard."
        )
    if labels[-1].isdigit():
        raise argparse.ArgumentTypeError("Use a DNS domain, not an address.")
    try:
        ipaddress.ip_address(domain)
    except ValueError:
        return domain
    raise argparse.ArgumentTypeError("Use a DNS domain, not an address.")


def render(domain):
    portal_host = f"nextlife.{domain}"
    identity_host = f"nextid.{domain}"
    portal = f"https://{portal_host}"
    identity = f"https://{identity_host}"
    issuer = f"{identity}/realms/{REALM}"
    callback = f"{portal}/auth/callback"
    return {
        "baseDomain": domain,
        "hosts": {"nextlife": portal_host, "nextid": identity_host},
        "portal": {
            "deploymentMode": "local-default",
            "portalHomeUrl": portal,
            "auth": {"url": identity, "realm": REALM, "clientId": CLIENT},
        },
        "identity": {
            "environment": {"KC_HOSTNAME": identity},
            "issuer": issuer,
            "discoveryUrl": f"{issuer}/.well-known/openid-configuration",
            "realmPatch": {
                "realm": REALM,
                "sslRequired": "all",
                "client": {
                    "clientId": CLIENT,
                    "redirectUris": [callback],
                    "webOrigins": [portal],
                    "attributes": {
                        "pkce.code.challenge.method": "S256",
                        "post.logout.redirect.uris": f"{portal}/",
                    },
                },
            },
        },
        "proxy": {
            "tlsHostnames": [portal_host, identity_host],
            "portalCspConnectAndFrameOrigin": identity,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--domain", default=DEFAULT_DOMAIN, type=base_domain, metavar="DOMAIN",
        help="base domain (default: %(default)s); use IDNA ASCII for international domains",
    )
    args = parser.parse_args()
    print(json.dumps(render(args.domain), indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Resolve one explicitly selected institution profile from a trusted local checkout."""
import argparse
import ipaddress
import json
import re
from pathlib import Path

MANIFEST = "install-profile.json"
MAX_BYTES = 64 * 1024
DNS_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
DOMAIN = re.compile(rf"{DNS_LABEL}(?:\.{DNS_LABEL})+")
MODULE = re.compile(r"[a-z][a-z0-9-]{0,62}")
IMAGE = re.compile(
    r"ghcr\.io/human-centered-computing/[a-z0-9]+(?:[._-][a-z0-9]+)*@sha256:[0-9a-f]{64}"
)


class InvalidProfile(ValueError):
    """A message safe to print without including profile values."""


def domain(value):
    if (
        not isinstance(value, str)
        or len(value) > 253
        or not DOMAIN.fullmatch(value)
        or value.endswith(".localhost")
        or not value.rsplit(".", 1)[-1][0].isalpha()
    ):
        raise InvalidProfile("invalid institution domain or profile key")
    try:
        ipaddress.ip_address(value)
    except ValueError:
        return value
    raise InvalidProfile("IP addresses cannot be institution profiles")


def exact(obj, keys, error):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise InvalidProfile(error)
    return obj


def institution_origin(origin, base_domain):
    if not isinstance(origin, str) or not origin.startswith("https://"):
        raise InvalidProfile("institution services require HTTPS origins")
    hostname = domain(origin.removeprefix("https://"))
    if not hostname.endswith("." + base_domain):
        raise InvalidProfile("institution service lies outside the selected domain")
    return origin


def no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InvalidProfile("duplicate profile metadata key")
        result[key] = value
    return result


def resolve(root, selected):
    selected = domain(selected)
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise InvalidProfile("an authorized local NextConfig checkout is required")
    profile_dir = root / selected
    manifest = profile_dir / MANIFEST
    if (
        profile_dir.is_symlink()
        or not profile_dir.is_dir()
        or manifest.is_symlink()
        or not manifest.is_file()
    ):
        raise InvalidProfile("selected institution has no readable installer manifest")
    try:
        with manifest.open("rb") as file:
            raw = file.read(MAX_BYTES + 1)
    except OSError:
        raise InvalidProfile("selected institution has no readable installer manifest") from None
    if len(raw) > MAX_BYTES:
        raise InvalidProfile("installer manifest exceeds size limit")
    try:
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=no_duplicate_keys)
    except (UnicodeError, json.JSONDecodeError):
        raise InvalidProfile("invalid installer manifest JSON") from None

    if not isinstance(obj, dict) or obj.get("deploymentEnabled") is not True:
        raise InvalidProfile("selected institution is not enabled for installation")
    exact(
        obj,
        {"schemaVersion", "kind", "deploymentEnabled", "profileKey", "baseDomain",
         "origins", "defaultLocale", "modules"},
        "unexpected or missing installer profile fields",
    )
    if type(obj["schemaVersion"]) is not int or obj["schemaVersion"] != 1 or obj["kind"] != "institution":
        raise InvalidProfile("unsupported installer manifest type or version")
    if obj["profileKey"] != selected:
        raise InvalidProfile("profile key does not match selected institution directory")
    base = domain(obj["baseDomain"])
    if base != selected:
        raise InvalidProfile("base domain does not match selected institution profile")

    origins = exact(obj["origins"], {"nextlife", "nextid"}, "missing institution service origins")
    nextlife = institution_origin(origins["nextlife"], base)
    nextid = institution_origin(origins["nextid"], base)
    if nextlife == nextid:
        raise InvalidProfile("NextLife and NextID require different origins")
    locale = obj["defaultLocale"]
    if not isinstance(locale, str) or not re.fullmatch(r"[a-z]{2}(?:-[A-Z]{2})?", locale):
        raise InvalidProfile("invalid institution locale")

    if not isinstance(obj["modules"], list) or not obj["modules"]:
        raise InvalidProfile("no pinned institution modules")
    modules = {}
    for row in obj["modules"]:
        row = exact(row, {"id", "image"}, "invalid module entry")
        name, image = row["id"], row["image"]
        if not isinstance(name, str) or not MODULE.fullmatch(name) or name in modules:
            raise InvalidProfile("invalid or duplicate institution module ID")
        if not isinstance(image, str) or not IMAGE.fullmatch(image):
            raise InvalidProfile("institution modules require immutable approved GHCR image references")
        modules[name] = image
    if not {"nextlife", "nextid"}.issubset(modules):
        raise InvalidProfile("NextLife and NextID image pins are required")

    return {
        "profileKey": selected,
        "baseDomain": base,
        "defaultLocale": locale,
        "origins": {"nextlife": nextlife, "nextid": nextid},
        "modules": [{"id": name, "image": image} for name, image in modules.items()],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nextconfig", type=Path, required=True, help="authorized local checkout")
    parser.add_argument("--profile", required=True, help="exact institution directory")
    args = parser.parse_args()
    try:
        plan = resolve(args.nextconfig, args.profile)
    except (InvalidProfile, OSError) as exc:
        parser.exit(2, "Institution preflight: " + (
            str(exc) if isinstance(exc, InvalidProfile) else "cannot read the selected profile"
        ) + "\n")
    print(json.dumps(plan, indent=2))


if __name__ == "__main__":
    main()

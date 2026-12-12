"""Validate the public-safe catalog bundled at NextSetup release time."""
import json
import re

REPOSITORY = "/repos/human-centered-computing/nextconfig/contents"
DEFAULT_DOMAIN = "muratdelen.com"
DOMAIN = re.compile(r"(?=.{1,253}\Z)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{0,62}\Z")

def profiles_from_entries(entries):
    if not isinstance(entries, list):
        raise ValueError("CATALOG_UNAVAILABLE")
    return [{"domain": domain} for domain in sorted({
        entry["name"] for entry in entries if isinstance(entry, dict) and entry.get("type") == "dir"
        and isinstance(entry.get("name"), str) and DOMAIN.fullmatch(entry["name"])
        and entry["name"] != DEFAULT_DOMAIN
    })]

def load_profiles(path):
    with path.open("rb") as source:
        raw = source.read(65_537)
    if len(raw) > 65_536:
        raise ValueError("CATALOG_UNAVAILABLE")
    value = json.loads(raw)
    if not isinstance(value, dict) or set(value) != {"schemaVersion", "profiles"} or value["schemaVersion"] != 1:
        raise ValueError("CATALOG_UNAVAILABLE")
    profiles = value["profiles"]
    if not isinstance(profiles, list) or not all(isinstance(item, dict) and set(item) == {"domain"} and
           isinstance(item["domain"], str) and DOMAIN.fullmatch(item["domain"]) and
           item["domain"] != DEFAULT_DOMAIN for item in profiles):
        raise ValueError("CATALOG_UNAVAILABLE")
    return [{"domain": domain} for domain in sorted({i["domain"] for i in profiles})]

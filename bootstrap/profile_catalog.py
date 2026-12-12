"""Read institution directory metadata only, using the local authorized GitHub CLI."""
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

def load_profiles(run, env):
    result = run(["gh", "api", REPOSITORY], env, capture_output=True, text=True, timeout=12)
    return profiles_from_entries(json.loads(result.stdout))

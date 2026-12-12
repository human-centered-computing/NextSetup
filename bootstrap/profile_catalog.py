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
    if not isinstance(profiles, list):
        raise ValueError("CATALOG_UNAVAILABLE")
    locales = {"en", "tr", "de", "ar", "ku", "es", "zh-CN", "ja"}
    result = {}
    for item in profiles:
        if not isinstance(item, dict) or set(item) not in ({"domain"}, {"domain", "translations"}):
            raise ValueError("CATALOG_UNAVAILABLE")
        domain = item["domain"]
        if (not isinstance(domain, str) or not DOMAIN.fullmatch(domain) or
                domain == DEFAULT_DOMAIN or domain in result):
            raise ValueError("CATALOG_UNAVAILABLE")
        if "translations" in item:
            translations = item["translations"]
            if not isinstance(translations, dict) or set(translations) != locales:
                raise ValueError("CATALOG_UNAVAILABLE")
            for labels in translations.values():
                if (not isinstance(labels, dict) or set(labels) != {"name", "description"}
                        or any(not isinstance(text,str) or not 0 < len(text) <= 300 for text in labels.values())):
                    raise ValueError("CATALOG_UNAVAILABLE")
        result[domain] = item
    return [result[domain] for domain in sorted(result)]

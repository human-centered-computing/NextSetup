"""Validate the public-safe catalog bundled at NextSetup release time."""
import json
import re

REPOSITORY = "/repos/human-centered-computing/nextconfig/contents"
DEFAULT_DOMAIN = "muratdelen.com"
LOCALES = frozenset(("en", "tr", "de", "ar", "ku", "es", "zh-CN", "ja"))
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
            if not isinstance(translations, dict) or set(translations) != LOCALES:
                raise ValueError("CATALOG_UNAVAILABLE")
            for labels in translations.values():
                if (not isinstance(labels, dict) or set(labels) != {"name", "description"}
                        or any(not isinstance(text,str) or not 0 < len(text) <= 300 for text in labels.values())):
                    raise ValueError("CATALOG_UNAVAILABLE")
        result[domain] = item
    return [result[domain] for domain in sorted(result)]


def localized_profiles(path, locale):
    if locale not in LOCALES:
        raise ValueError("INVALID_LOCALE")
    results = []
    for record in load_profiles(path):
        domain = record["domain"]
        label = record.get("translations", {}).get(locale, {})
        results.append({"domain": domain, "name": label.get("name", domain),
                        "description": label.get("description", "")})
    return results

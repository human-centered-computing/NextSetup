"""Fetch and validate the public NextCatalog institution directory."""
import json
import re
from urllib.request import urlopen

PUBLIC_CATALOG_URL = "https://raw.githubusercontent.com/human-centered-computing/NextCatalog/main/setup-catalog.json"
MAX_CATALOG_BYTES = 65_536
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

def load_catalog(path):
    with path.open("rb") as source:
        raw = source.read(MAX_CATALOG_BYTES + 1)
    return parse_catalog(raw)


def parse_catalog(raw):
    if len(raw) > MAX_CATALOG_BYTES:
        raise ValueError("CATALOG_UNAVAILABLE")
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("CATALOG_UNAVAILABLE")
    v2 = value.get("schemaVersion") == 2
    expected = {"schemaVersion", "profiles"} | ({"defaultCountry", "countries"} if v2 else set())
    if set(value) != expected or value["schemaVersion"] not in (1, 2):
        raise ValueError("CATALOG_UNAVAILABLE")
    countries = {}
    default_country = value.get("defaultCountry")
    if v2:
        if not isinstance(value["countries"], list) or not isinstance(default_country, str):
            raise ValueError("CATALOG_UNAVAILABLE")
        for entry in value["countries"]:
            if not isinstance(entry, dict) or set(entry) != {"id", "nativeName", "names"}:
                raise ValueError("CATALOG_UNAVAILABLE")
            key, name, names = entry["id"], entry["nativeName"], entry["names"]
            if (not isinstance(key, str) or not re.fullmatch(r"[a-z]{2}", key) or key in countries
                    or not isinstance(names, dict) or set(names) != LOCALES
                    or any(not isinstance(label, str) or not 0 < len(label.strip()) <= 100
                           for label in [name, *names.values()])):
                raise ValueError("CATALOG_UNAVAILABLE")
            countries[key] = entry
        if default_country not in countries:
            raise ValueError("CATALOG_UNAVAILABLE")
    profiles = value["profiles"]
    if not isinstance(profiles, list):
        raise ValueError("CATALOG_UNAVAILABLE")
    result = {}
    for item in profiles:
        fields = ({"domain", "translations", "country"},) if v2 else ({"domain"}, {"domain", "translations"})
        if not isinstance(item, dict) or set(item) not in fields:
            raise ValueError("CATALOG_UNAVAILABLE")
        if v2 and (not isinstance(item["country"], str) or item["country"] not in countries):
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
    return default_country, countries, [result[domain] for domain in sorted(result)]



def public_catalog_snapshot(destination, bundled, *, opener=urlopen):
    """Use a validated public snapshot for this session, or the bundled copy."""
    try:
        with opener(PUBLIC_CATALOG_URL, timeout=3) as response:
            if response.geturl() != PUBLIC_CATALOG_URL:
                raise ValueError("CATALOG_UNAVAILABLE")
            raw = response.read(MAX_CATALOG_BYTES + 1)
        if json.loads(raw).get("schemaVersion") != 2:
            raise ValueError("CATALOG_UNAVAILABLE")
        parse_catalog(raw)
        destination.write_bytes(raw)
    except (OSError, ValueError, AttributeError):
        return bundled
    return destination


def localized_catalog(path, locale):
    if locale not in LOCALES:
        raise ValueError("INVALID_LOCALE")
    results = []
    default_country, countries, profiles = load_catalog(path)
    for record in profiles:
        domain = record["domain"]
        label = record.get("translations", {}).get(locale, {})
        results.append({"domain": domain, "name": label.get("name", domain),
                        "description": label.get("description", "")})
        if countries:
            results[-1]["country"] = record["country"]
    return {"locale": locale, "defaultCountry": default_country, "profiles": results,
            "countries": [{"id": key, "name": entry["names"][locale]} for key, entry in countries.items()]}

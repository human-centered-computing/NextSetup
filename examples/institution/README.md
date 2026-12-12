# Institution profile preflight

An institution setup chooses a named profile from an **already authorized and trusted** local NextConfig checkout. The installation planner must use that profile's stored origins, language and approved immutable images, without asking for a domain or substituting the public Default profile. The resolver reads only the selected manifest, validates it and prints the non-secret plan as JSON. It never edits files, pulls images or starts services.

## Preflight command

Requires Python 3.9 or later and read access to the approved NextConfig checkout:

```sh
python3 examples/institution/resolve.py --nextconfig /path/to/approved/NextConfig --profile tenant.example
```

An authorized configuration maintainer can prepare the selected directory's `install-profile.json` using this **synthetic** example. These invented digests do not point to usable releases. No real institution files, secrets or user records belong in this public directory.

```json
{
  "schemaVersion": 1,
  "kind": "institution",
  "deploymentEnabled": true,
  "profileKey": "tenant.example",
  "baseDomain": "tenant.example",
  "defaultLocale": "tr",
  "origins": {
    "nextlife": "https://workspace.tenant.example",
    "nextid": "https://identity.tenant.example"
  },
  "modules": [
    {
      "id": "nextlife",
      "image": "ghcr.io/human-centered-computing/fake-ui@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    {
      "id": "nextid",
      "image": "ghcr.io/human-centered-computing/fake-id@sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
    }
  ]
}
```

Exit code 2 means **stop**: a selection, mount, approved manifest, activation, origin or digest was missing or invalid. Do not try Default as a fallback. In v1 a directory key equals its base DNS domain; both HTTPS endpoints must be distinct subdomains of that domain. Only digest-pinned images in the framework GHCR organization are accepted. Required core module IDs are `nextlife` and `nextid`. An accepted pin is syntactic validation, not evidence that the tag exists, matches an approved release, or is accessible.

**Readiness:** this is a preflight, not a deployment. Access to a trusted local checkout must be granted separately; a readable file is not an authorization token. Before an installation can run, the selected institution needs an approved deployment graph (including databases, networks and volumes), published digest and provenance for every required image, registry read access, DNS and TLS, and a clean integration test. A source lock cannot stand in for an image lock. A placeholder or disabled profile must not start anything.

```sh
cd examples/institution
python3 -m unittest -v test_resolve
```

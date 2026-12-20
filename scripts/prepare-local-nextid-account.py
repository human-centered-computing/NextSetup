#!/usr/bin/env python3
"""Restore Keycloak self-service access in a NextLife localhost realm import."""
import argparse
import copy
import json
import os
from pathlib import Path
import tempfile


LOCAL_DEVELOPER_VIEW_ROLES = ("view-realm", "view-users", "query-users")


def restore_self_service(document, username, *, developer_admin_view=False):
    """Scope this to one enabled lookup in the local realm, not admin roles."""
    if document.get("realm") != "nextlife" or document.get("sslRequired", "").lower() != "none":
        raise ValueError("Expected the local NextLife test realm")
    if not any(
        client.get("clientId") == "nextlife-web"
        and client.get("publicClient") is True
        and "http://nextlife.localhost/auth/callback" in client.get("redirectUris", [])
        for client in document.get("clients", [])
    ):
        raise ValueError("Expected the local NextLife portal client")
    updated = copy.deepcopy(document)
    matches = [user for user in updated.get("users", []) if user.get("username") == username]
    if len(matches) != 1 or not matches[0].get("enabled") or matches[0].get("serviceAccountClientId"):
        raise ValueError("Expected exactly one enabled personal account")
    client_roles = matches[0].setdefault("clientRoles", {}).setdefault("account", [])
    if "manage-account" not in client_roles:
        client_roles.append("manage-account")
    if developer_admin_view:
        user = matches[0]
        if username != "superadmin" or "nextlife.admin" not in user.get("realmRoles", []):
            raise ValueError("Expected the existing localhost superadmin with nextlife.admin")
        admin_roles = user["clientRoles"].setdefault("realm-management", [])
        admin_roles.extend(role for role in LOCAL_DEVELOPER_VIEW_ROLES if role not in admin_roles)
    return updated


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--realm-file", required=True, type=Path)
    parser.add_argument("--username", required=True)
    parser.add_argument("--apply", action="store_true", help="Write the validated import in place")
    parser.add_argument("--developer-admin-view", action="store_true",
                        help="Opt in to read-only NextID Admin for the existing localhost superadmin")
    args = parser.parse_args()
    path = args.realm_file
    if path.is_symlink() or not path.is_file():
        parser.error("Expected an existing regular realm import file")
    document = json.loads(path.read_text(encoding="utf-8"))
    try:
        updated = restore_self_service(document, args.username, developer_admin_view=args.developer_admin_view)
    except ValueError as exc:
        parser.error(str(exc))
    if updated == document:
        print("Requested local account roles are already configured.")
    elif not args.apply:
        print("Requested local account roles can be restored; no changes made.")
    else:
        fd, staging = tempfile.mkstemp(dir=path.parent, prefix=".nextid-account-")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(updated, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
            os.replace(staging, path)
        finally:
            if os.path.exists(staging):
                os.unlink(staging)
        print("Requested local account roles restored in the realm import.")


if __name__ == "__main__":
    main()

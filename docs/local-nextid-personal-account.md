# NextID personal account in the localhost preview

Application roles (such as `nextlife.admin`) are not Keycloak infrastructure roles and do not grant access to the account API. An imported preview user with only application roles can sign in to NextLife but get a 401 in the personal account console.

Before importing a new localhost realm, run the following with the intended preview user's name. Omit `--apply` to check without writing.

```sh
python3 scripts/prepare-local-nextid-account.py --realm-file /path/to/realm.json --username LOCAL_PREVIEW_USER --apply
```

This restores Keycloak's `account/manage-account` for that user only. It does not grant `realm-management` roles, change token validation, or edit users in an already-running realm. For an existing realm, use the authorized Keycloak administrative interface to add this same client role for the affected local preview user; do not delete or reimport the realm. Do not replace a realm seed file already mounted into a running container without recreating only that service against its existing database volume; plain restart can retain the old file mount. Start a fresh sign-in after the role change so that the account client obtains a new token.

Acceptance: Open NextLife's NextID page; verify the personal information and account-security screens load. Verify a NextLife administrator opens the in-app management interface, and a non-administrator cannot enter that route. Do not use the Keycloak infrastructure console as the NextLife management destination.

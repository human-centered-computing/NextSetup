"""Write-once progress receipt for an already verified local bootstrap.

This record is not a credential and never authorizes installation. No HTTP
route or installer invokes it until the real NextMonitor readiness gate exists.
"""
from dataclasses import dataclass, asdict
import json
import os
from pathlib import Path
import re
import stat
import tempfile

REQUIRED = frozenset(("nextlife", "nextdesign", "nextid", "nextrole", "nextlog",
                      "nextmonitor", "gateway", "postgresql"))
TOKEN = re.compile(r"[a-f0-9]{32}\Z")
DIGEST = re.compile(r"sha256:[a-f0-9]{64}\Z")
PROFILE = re.compile(r"[a-z0-9][a-z0-9.-]{0,62}\Z")

@dataclass(frozen=True)
class Receipt:
    schema: int
    installation_id: str
    profile: str
    immutable_release_digest: str
    checkpoint: str = "minimum_verified"
    continuation: str = "/nextmonitor"
    remaining_stage: int = 2
    authorizes_installation: bool = False

def verified_receipt(installation_id, profile, release_digest, outcomes):
    if not all(isinstance(x,str) for x in (installation_id,profile,release_digest)):
        raise ValueError("invalid handoff identifiers")
    if not TOKEN.fullmatch(installation_id) or not PROFILE.fullmatch(profile) or not DIGEST.fullmatch(release_digest):
        raise ValueError("invalid handoff identifiers")
    if set(outcomes) != REQUIRED or any(outcomes[k] is not True for k in REQUIRED):
        raise ValueError("stage 1 verification incomplete")
    return Receipt(1,installation_id,profile,release_digest)

def save_new(receipt, directory):
    if not isinstance(receipt,Receipt):
        raise ValueError("validated receipt required")
    d=Path(directory)
    meta=d.lstat()
    if not stat.S_ISDIR(meta.st_mode) or meta.st_uid != os.getuid() or meta.st_mode & 0o077:
        raise ValueError("private user-owned state directory required")
    target=d/"nextmonitor-handoff.json"
    fd, filename = tempfile.mkstemp(prefix=".handoff-", dir=d)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(asdict(receipt),f,sort_keys=True)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.link(filename,target)
    finally:
        os.unlink(filename)
    return target

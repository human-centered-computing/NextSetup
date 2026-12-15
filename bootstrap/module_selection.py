"""The guided installation policy, independent of legacy runtime presets."""

REQUIRED = ("NextLife", "NextDesign", "NextID")
RECOMMENDED = (
    "NextRole", "NextLog", "NextSupport", "NextVoice", "NextOrg",
    "NextProject", "NextResult", "NextAI", "NextShield", "NextDeveloper",
    "NextHuman", "NextContribution", "NextLedger", "NextNotify", "NextStorage", "NextVote",
)
BLOCKER = "SELECTED_RUNTIME_NOT_VERIFIED"


def review(requested):
    if (not isinstance(requested, list) or len(requested) > len(RECOMMENDED)
            or any(not isinstance(name, str) or name not in RECOMMENDED for name in requested)
            or len(set(requested)) != len(requested)):
        raise ValueError("Invalid module selection.")
    return {
        "required": list(REQUIRED),
        "recommended": list(RECOMMENDED),
        "optional": [],
        "requested": [name for name in RECOMMENDED if name in requested],
        "canStart": False,
        "readiness": BLOCKER,
    }

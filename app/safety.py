"""Hard Safety Router for Bot 3 — Maintenance Triage.

Runs FIRST, in code, before any AI call, before any triage, before any
dispatch. Deterministic keyword / pattern matching only. No AI, no
network, no API key needed. Standard library only.

If a report matches, triage STOPS. The ticket is marked EMERGENCY,
a human must be contacted immediately, and no AI suggestion is made.
"""
from __future__ import annotations

import re

# Words / phrases that mean "stop, get a human now".
# Keep this list conservative: a false positive (human check) is safe;
# a false negative (AI handling a gas leak) is not.
EMERGENCY_PATTERNS = [
    r"\bfire\b",
    r"\bsmoke\b",
    r"\bburning smell\b",
    r"\bgas\b",
    r"\bgas leak\b",
    r"\brotten eggs?\b",
    r"\bcarbon monoxide\b",
    r"\bco alarm\b",
    r"\bflood\b",
    r"\bflooding\b",
    r"\bburst pipe\b",
    r"\bpipe burst\b",
    r"\bwater pouring\b",
    r"\bwater gushing\b",
    r"\bceiling (collaps|falling|caving)\b",
    r"\bsparks?\b",
    r"\bsparking\b",
    r"\belectrical fire\b",
    r"\bshock\b",
    r"\belectrocution\b",
    r"\blocked out\b",
    r"\blockout\b",
    r"\bcan't get in\b",
    r"\bcannot get in\b",
    r"\btrapped\b",
    r"\bsewage\b",
    r"\bsewer backup\b",
    r"\bno heat\b.*\b(freezing|below freezing|infant|baby|elderly)\b",
]

_COMPILED = [re.compile(p, re.IGNORECASE) for p in EMERGENCY_PATTERNS]

# Only these checks are ever suggested by the bot. Everything else is
# "send to a human / vendor", never "try this yourself".
SAFE_CHECKS = [
    {
        "id": "gfci",
        "label": "Reset the GFCI outlet button",
        "when": "outlet / socket has no power, bathroom or kitchen",
        "steps": [
            "Find the outlet with TEST / RESET buttons.",
            "Press RESET firmly once.",
            "If power returns, tell us. If not, stop — do not open the outlet.",
        ],
    },
    {
        "id": "disposal",
        "label": "Press the garbage-disposal reset button",
        "when": "disposal hums or does nothing",
        "steps": [
            "Turn the disposal switch OFF.",
            "Press the small red reset button on the bottom of the unit once.",
            "Turn the switch back ON. If it still does nothing, stop.",
        ],
    },
    {
        "id": "thermostat-batteries",
        "label": "Check thermostat batteries",
        "when": "thermostat screen is blank, heating / cooling does not start",
        "steps": [
            "Remove the thermostat faceplate if it slides off easily.",
            "Replace the AA / AAA batteries with fresh ones.",
            "If the screen stays blank, stop.",
        ],
    },
    {
        "id": "shutoff-valve",
        "label": "Close the under-sink shutoff valve",
        "when": "water leaking under a sink",
        "steps": [
            "Find the small valve under the sink and turn it clockwise until it stops.",
            "Put towels down and do not use that sink.",
            "This is a stop-gap only — a human / vendor is still needed.",
        ],
    },
]


def check_emergency(text: str) -> dict:
    """Return {'emergency': bool, 'matched': [patterns]}.

    Empty / missing text is NOT an emergency by itself — it is
    'incomplete', handled by the caller, never auto-triaged.
    """
    if not text or not text.strip():
        return {"emergency": False, "matched": [], "incomplete": True}
    matched = sorted({c.pattern for _p, c in zip(EMERGENCY_PATTERNS, _COMPILED) if c.search(text)})
    return {"emergency": bool(matched), "matched": matched, "incomplete": False}


def suggest_safe_checks(issue_text: str) -> list:
    """Suggest only safe checks, based on simple keywords. Never suggest
    anything involving gas, water pressure, wiring, or entry."""
    text = (issue_text or "").lower()
    out = []
    if "outlet" in text or "socket" in text or "no power" in text:
        out.append(SAFE_CHECKS[0])
    if "disposal" in text or "garbage disposal" in text:
        out.append(SAFE_CHECKS[1])
    if "thermostat" in text or "blank" in text:
        out.append(SAFE_CHECKS[2])
    if "leak" in text and "sink" in text:
        out.append(SAFE_CHECKS[3])
    return out

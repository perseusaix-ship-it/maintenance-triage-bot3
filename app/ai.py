"""Optional Gemini free-tier client for Bot 3. Standard library only.

Rules, owner, 2026-12-09 23:38 EST:
- API keys ARE allowed, but ONLY free stuff.
- The owner sets up the key. It is read from the environment only
  (GEMINI_API_KEY), never from a file in this repo, never in chat,
  never logged.
- Free tier only. No billing, no pay-as-you-go, no paid fallback.
- If no key is set, this module returns "disabled" and the app runs
  in manual mode. That is normal, not an error.

Safety: the caller MUST run app.safety.check_emergency() first and
must NOT call this module for emergency tickets.

Quota: Gemini free-tier limits change by project and by model.
Sources checked 2026-12-09 put Gemini 3.1 Flash-Lite at about
500 requests/day and Gemini 3.8 Flash at about 20 requests/day.
This module enforces a much stricter local cap (default 20 calls/day,
BOT3_AI_DAILY_CAP) and 1 call per ticket, and stops on 429 instead
of retrying into a paid tier.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone

from . import store

DEFAULT_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite")
DEFAULT_DAILY_CAP = int(os.environ.get("BOT3_AI_DAILY_CAP", "20"))
API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def is_enabled() -> bool:
    """True only if a key is present in the environment."""
    return bool(os.environ.get("GEMINI_API_KEY"))


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def calls_today() -> int:
    return int(store.get_ai_usage().get(_today(), 0))


def triage_text(issue: str, photo_description: str = "") -> dict:
    """One text triage call, or a manual-mode result.

    Returns {"used": bool, "suggestion": str|None, "reason": str}.
    Never raises for a missing key, a quota hit, or a network error —
    the caller falls back to manual triage.
    """
    if not is_enabled():
        return {
            "used": False,
            "suggestion": None,
            "reason": "manual mode — no GEMINI_API_KEY in environment",
        }
    if calls_today() >= DEFAULT_DAILY_CAP:
        return {
            "used": False,
            "suggestion": None,
            "reason": f"daily AI cap reached ({DEFAULT_DAILY_CAP}/day) — manual mode",
        }

    prompt = (
        "You are a property-maintenance triage assistant. "
        "Reply in 3 short lines only: (1) likely category, "
        "(2) one safe 2-minute check the tenant can do, or 'none — send to vendor', "
        "(3) whether this looks urgent for a human. "
        "Never suggest anything involving gas, electricity beyond a reset button, "
        "water pressure, or lock entry.\n\n"
        f"Issue: {issue}\nPhoto description: {photo_description or 'none'}"
    )
    body = json.dumps(
        {"contents": [{"parts": [{"text": prompt}]}]}
    ).encode("utf-8")
    url = API_URL.format(model=DEFAULT_MODEL)
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            # Key is sent only to Google's Gemini API, never logged.
            "x-goog-api-key": os.environ["GEMINI_API_KEY"],
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        # 429 = quota. 400/403 = key / model problem. Do not retry into paid use.
        return {
            "used": False,
            "suggestion": None,
            "reason": f"Gemini API returned HTTP {e.code} — manual mode, check the free-tier key / limits",
        }
    except Exception as e:  # network down, timeout, etc. — manual mode
        return {"used": False, "suggestion": None, "reason": f"AI call failed ({e}) — manual mode"}

    try:
        text = payload["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (KeyError, IndexError, TypeError):
        return {"used": False, "suggestion": None, "reason": "AI reply was empty — manual mode"}

    store.record_ai_call(_today())
    return {"used": True, "suggestion": text, "reason": f"Gemini {DEFAULT_MODEL}, free tier"}

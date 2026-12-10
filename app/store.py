"""Local JSON store for Bot 3. Standard library only. $0.

No database service. Tickets, dispatch drafts and AI usage are kept
in JSON files under data/. That folder is local only — do not share it,
do not commit tenant data anywhere.
"""
from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone

BASE_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
TICKETS_FILE = os.path.join(BASE_DIR, "tickets.json")
USAGE_FILE = os.path.join(BASE_DIR, "ai_usage.json")


def _ensure_dir() -> None:
    os.makedirs(BASE_DIR, exist_ok=True)


def _load(path: str, default):
    _ensure_dir()
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return default


def _save(path: str, data) -> None:
    _ensure_dir()
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_ticket_id() -> str:
    return "T-" + uuid.uuid4().hex[:8].upper()


def list_tickets() -> list:
    return _load(TICKETS_FILE, [])


def get_ticket(ticket_id: str) -> dict | None:
    for t in list_tickets():
        if t.get("id") == ticket_id:
            return t
    return None


def save_ticket(ticket: dict) -> dict:
    tickets = list_tickets()
    for i, t in enumerate(tickets):
        if t.get("id") == ticket.get("id"):
            tickets[i] = ticket
            _save(TICKETS_FILE, tickets)
            return ticket
    tickets.append(ticket)
    _save(TICKETS_FILE, tickets)
    return ticket


def create_ticket(data: dict) -> dict:
    ticket = {
        "id": new_ticket_id(),
        "created_at": now_iso(),
        "status": "new",  # new | emergency | awaiting_owner | approved | dispatched | chasing | done
        "tenant_name": data.get("tenant_name", "").strip(),
        "unit": data.get("unit", "").strip(),
        "phone": data.get("phone", "").strip(),
        "issue": data.get("issue", "").strip(),
        "photo_description": data.get("photo_description", "").strip(),
        "photo_file": data.get("photo_file", "").strip(),
        "emergency": False,
        "emergency_matched": [],
        "safe_checks": [],
        "ai_suggestion": None,
        "ai_used": False,
        "owner_cap": float(data.get("owner_cap") or 300),
        "estimated_cost": None,
        "dispatch_draft": None,
        "chase_log": [],
    }
    return save_ticket(ticket)


def log_chase(ticket_id: str, note: str) -> dict | None:
    ticket = get_ticket(ticket_id)
    if not ticket:
        return None
    ticket.setdefault("chase_log", []).append({"at": now_iso(), "note": note})
    return save_ticket(ticket)


def get_ai_usage() -> dict:
    """Local AI call counter, by date (UTC). Used to enforce the free-tier cap."""
    return _load(USAGE_FILE, {})


def record_ai_call(date_str: str) -> int:
    usage = get_ai_usage()
    usage[date_str] = int(usage.get(date_str, 0)) + 1
    _save(USAGE_FILE, usage)
    return usage[date_str]

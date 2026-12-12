"""Bot 3 web app — FastAPI, local only, $0.

Flow, in order, for every ticket:
  1. Safety Router (app.safety) — emergency? Stop, human now, no AI.
  2. Safe checks — only zero-liability checks.
  3. Optional AI text triage (app.ai) — free-tier key only, env var only,
     local daily cap, manual fallback. Never for emergencies.
  4. Owner spending-cap gate — under cap: approve to dispatch.
     Over cap: hold for owner APPROVE.
  5. Dispatch draft — saved locally, NOT sent. A human reviews/sends it.
  6. Chase log — local record of completion-photo / invoice chases.

No SMS, no voice, no paid email service, no PMS API in this scaffold.
"""
from __future__ import annotations

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from . import ai, safety, store

app = FastAPI(title="Asset Care — PerseusAix System")

# Estimated cost is supplied by the manager for the cap gate in this
# demo. In a real pilot it would come from a vendor quote / price list,
# never from the AI. Default: unknown -> hold for owner.
DEFAULT_CAP = 300.0


def _page(title: str, body: str) -> str:
    return f"""<!doctype html><html><head><meta charset="utf-8">
<title>{title}</title></head><body style="font-family:sans-serif;max-width:720px;margin:2em auto">
<h1>{title}</h1>{body}
<p><strong>Start a pilot:</strong> $1,000 flat for 30 days. If it does not save $3,000, the $1,000 is refunded in full. $0/month to run. <a href="https://buy.stripe.com/9B67sE7wJaIZ2zz4ivdnW00">Start the $1,000 pilot</a></p>
<p><a href="/">New ticket</a> | <a href="/tickets">All tickets</a></p>
<p><small>Free scaffold. Local only. Emergencies go to a human, never to AI.
{'AI triage on (free tier).' if ai.is_enabled() else 'Manual mode in this demo — a human reviews every ticket.'}
AI calls today: {ai.calls_today()} / {ai.DEFAULT_DAILY_CAP}.</small></p>
</body></html>"""


@app.get("/", response_class=HTMLResponse)
def home():
    return _page(
        "Asset Care — New Ticket",
        """<form method="post" action="/intake">
<p>Tenant name<br><input name="tenant_name" required></p>
<p>Unit<br><input name="unit" required></p>
<p>Phone (optional)<br><input name="phone"></p>
<p>Issue — describe it in plain words<br><textarea name="issue" rows="4" cols="60" required></textarea></p>
<p>Photo description (what the photo shows — do not upload tenant photos here in the demo)<br>
<input name="photo_description" size="60"></p>
<p>Owner spending cap, $ (default 300)<br><input name="owner_cap" value="300"></p>
<p>Estimated cost, $ (leave blank if unknown — unknown means hold for owner)<br>
<input name="estimated_cost"></p>
<p><button type="submit">Submit ticket</button></p></form>
<p><strong>Emergencies:</strong> fire, smoke, gas, flood, burst pipe, sparks, lockout —
call the human manager / 911 now. Do not wait for this form.</p>""",
    )


@app.post("/intake")
def intake(
    tenant_name: str = Form(...),
    unit: str = Form(...),
    phone: str = Form(""),
    issue: str = Form(...),
    photo_description: str = Form(""),
    owner_cap: float = Form(DEFAULT_CAP),
    estimated_cost: str = Form(""),
):
    # 1. Safety Router FIRST. No AI before this.
    check = safety.check_emergency(f"{issue} {photo_description}")
    ticket = store.create_ticket(
        {
            "tenant_name": tenant_name,
            "unit": unit,
            "phone": phone,
            "issue": issue,
            "photo_description": photo_description,
            "owner_cap": owner_cap,
        }
    )
    if check["emergency"]:
        ticket["emergency"] = True
        ticket["emergency_matched"] = check["matched"]
        ticket["status"] = "emergency"
        ticket["ai_suggestion"] = None
        ticket["ai_used"] = False
        store.save_ticket(ticket)
        return RedirectResponse(f"/tickets/{ticket['id']}", status_code=303)

    # 2. Safe checks only.
    ticket["safe_checks"] = safety.suggest_safe_checks(issue)

    # 3. Optional AI text triage — free-tier key only, capped, manual fallback.
    result = ai.triage_text(issue, photo_description)
    ticket["ai_used"] = result["used"]
    ticket["ai_suggestion"] = result["suggestion"]

    # 4. Owner cap gate. Unknown cost = hold.
    try:
        cost = float(estimated_cost) if estimated_cost.strip() else None
    except ValueError:
        cost = None
    ticket["estimated_cost"] = cost
    if cost is None:
        ticket["status"] = "awaiting_owner"
    elif cost <= ticket["owner_cap"]:
        ticket["status"] = "approved"
    else:
        ticket["status"] = "awaiting_owner"

    # 5. Dispatch draft (saved, NOT sent).
    if ticket["status"] == "approved":
        ticket["dispatch_draft"] = (
            f"Subject: Maintenance — Unit {ticket['unit']} — {ticket['issue'][:60]}\n\n"
            f"Vendor: [preferred vendor for this trade]\n"
            f"Unit: {ticket['unit']}\nTenant: {ticket['tenant_name']} ({ticket['phone'] or 'no phone given'})\n"
            f"Issue: {ticket['issue']}\n"
            f"Photo: {ticket['photo_description'] or 'none described'}\n"
            f"Safe checks suggested: {', '.join(c['label'] for c in ticket['safe_checks']) or 'none'}\n"
            f"Estimated cost: ${cost} (owner cap: ${ticket['owner_cap']})\n\n"
            "Please confirm you can attend, and send a completion photo and invoice PDF when done.\n"
            "[DRAFT ONLY — a human reviews and sends this.]"
        )
    store.save_ticket(ticket)
    return RedirectResponse(f"/tickets/{ticket['id']}", status_code=303)


@app.get("/tickets", response_class=HTMLResponse)
def tickets():
    rows = "".join(
        f"<li><a href=\"/tickets/{t['id']}\">{t['id']}</a> — Unit {t['unit']} — "
        f"{t['status']} — {t['issue'][:80]}</li>"
        for t in store.list_tickets()
    )
    return _page("All Tickets", f"<ul>{rows or '<li>No tickets yet.</li>'}</ul>")


@app.get("/tickets/{ticket_id}", response_class=HTMLResponse)
def ticket_detail(ticket_id: str):
    t = store.get_ticket(ticket_id)
    if not t:
        return _page("Not found", "<p>No ticket with that ID.</p>")
    if t["emergency"]:
        banner = (
            "<p><strong>EMERGENCY — STOP.</strong> Matched: "
            + ", ".join(t["emergency_matched"])
            + ". Contact the human manager / 911 now. No AI triage was done.</p>"
        )
    else:
        banner = ""
    checks = "".join(f"<li>{c['label']}</li>" for c in t.get("safe_checks") or [])
    chase = "".join(f"<li>{c['at']} — {c['note']}</li>" for c in t.get("chase_log") or [])
    return _page(
        f"Ticket {t['id']} — {t['status']}",
        f"""{banner}
<p>Unit {t['unit']} — {t['tenant_name']} — {t['issue']}</p>
<p>Photo: {t['photo_description'] or 'none described'}</p>
<p>Safe checks:</p><ul>{checks or '<li>None — send to vendor / human.</li>'}</ul>
<p>AI used: {t['ai_used']} — {t['ai_suggestion'] or 'manual mode / no suggestion'}</p>
<p>Owner cap: ${t['owner_cap']} — Estimated cost: {t['estimated_cost']}</p>
<pre>{t['dispatch_draft'] or 'No dispatch draft yet — awaiting owner approval or emergency handling.'}</pre>
<p>Chase log:</p><ul>{chase or '<li>Nothing chased yet.</li>'}</ul>
<form method="post" action="/tickets/{t['id']}/approve"><button>Owner APPROVE (over-cap / unknown cost)</button></form>
<form method="post" action="/tickets/{t['id']}/chase"><button>Log a completion chase</button></form>""",
    )


@app.post("/tickets/{ticket_id}/approve")
def approve(ticket_id: str):
    t = store.get_ticket(ticket_id)
    if not t:
        return RedirectResponse("/tickets", status_code=303)
    if t["emergency"]:
        return RedirectResponse(f"/tickets/{ticket_id}", status_code=303)
    t["status"] = "approved"
    t["dispatch_draft"] = (t["dispatch_draft"] or "") + "\n[Owner approved.]"
    store.save_ticket(t)
    return RedirectResponse(f"/tickets/{ticket_id}", status_code=303)


@app.post("/tickets/{ticket_id}/chase")
def chase(ticket_id: str):
    store.log_chase(ticket_id, "Chased vendor for completion photo and invoice PDF (logged locally, not sent).")
    t = store.get_ticket(ticket_id)
    if t and t["status"] == "approved":
        t["status"] = "chasing"
        store.save_ticket(t)
    return RedirectResponse(f"/tickets/{ticket_id}", status_code=303)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "ai_enabled": ai.is_enabled(),
        "ai_calls_today": ai.calls_today(),
        "ai_daily_cap": ai.DEFAULT_DAILY_CAP,
        "model": ai.DEFAULT_MODEL,
    }

# Bot 3 — Maintenance Triage & Vendor-Dispatch Agent

Free-to-operate scaffold. $0 to run locally. Free-tier API keys only, set up by the owner. No paid keys. No money spent. No posting.

**Update 2026-12-09 23:38 EST — owner: API keys ARE allowed, but ONLY free stuff.** The owner will set up API keys for Muse. Keys go via secure storage / environment variables only, never in chat and never in a code file. Only free-tier keys / free tiers.

## What it does

For property managers with 150–1,000 doors. It takes a tenant maintenance report, checks it for danger first, guides safe 2-minute troubleshooting, checks the owner's spending cap, drafts a vendor dispatch, and chases completion photos and invoices.

It does **not** replace a human for emergencies. Ever.

## Buyer

Managing partners of property-management firms, 150–1,000 doors, using AppFolio, Buildium, or email / SMS ticketing.

## Price (the business price, not the run cost)

- Setup: $2,000–$3,000
- Monthly: $4–$6 per door, $750/month minimum
- Example: 300 doors × $5 = **$1,500/month**
- Pilot: $1,000 flat for 30 days, waive the $2,500 setup in the earlier Gemini outreach, with a $3,000 savings guarantee in 30 days or a refund

## Free-to-run goal

Hard rule from the owner, 2026-12-09: **cannot sell unless free to run. Free-to-run is required.**

This scaffold is built to that rule. Run cost target: **$0/month** for a pilot / demo, using free tiers and local / email routes. See `FREE-PLAN.md` for the full math, limits, and blockers.

Earlier paid plan (Gemini, 2026-12-09 23:35 EST) cost $68.03/month for a 300-door portfolio, ~150 tickets/month. This scaffold replaces every paid part in that plan with a $0 route, or flags it as a blocker. It does not pretend the paid parts are free.

## What is built here

- **Hard Safety Router, first, in code** — `app/safety.py`. Deterministic keyword / pattern gate. No AI involved. Fire, smoke, gas, flood, burst pipe, sparks, lockout and similar words halt triage immediately and route to a human.
- **Optional AI triage, free-tier key only** — `app/ai.py`. If `GEMINI_API_KEY` is set in the environment, the app may call the Gemini API free tier for text triage / invoice text, within a hard local daily cap. If no key is set, the app runs in manual mode — no AI call, no error. The key is never read from a file in this repo, never logged, and never asked for in chat. See `FREE-PLAN.md` for the exact key the owner needs to create.
- **Tenant intake form** — a local web form in `app/main.py`. Tenant name, unit, phone, issue, photo description / file name. No SMS, no MMS, no Twilio in this scaffold.
- **Safe troubleshooting checklist** — only zero-liability checks: GFCI reset, garbage-disposal reset, thermostat batteries, closing an under-sink shutoff valve. Nothing involving gas, water pressure, electricity beyond a reset button, or lock entry.
- **Owner spending-cap gate** — in code. Under the cap: auto-approve to dispatch. Over the cap: hold for a 1-word APPROVE from the owner. No money is spent by the bot.
- **Vendor dispatch email draft** — drafted and saved locally, **not sent**. A human reviews and sends it.
- **Completion chase log** — local JSON log. Who was chased, when, what is still missing.
- **Tests** — `tests/test_safety.py` runs with the Python standard library only. No install needed to test the safety router.

## What is NOT built

- No Twilio SMS / MMS / voice. No phone number. No A2P 10DLC.
- No live Gemini photo triage by default. Text triage is optional via the free-tier Gemini key (see above). Photo triage is manual in this scaffold, using free Gemini in AI Studio by a human, if wanted. See `FREE-PLAN.md`.
- No AppFolio / Buildium API integration. No read/write API. Do not force a pilot to upgrade to AppFolio Max ($5.00/unit) or Buildium Premium ($420+/mo) — that would break the free-to-run rule.
- No Postmark, no paid email service. Dispatch is a local draft, sent by a human from their own Gmail if they choose.
- No real vendor dispatch, no real payments, no real tenant contact.
- No production deployment, no Cloud Run, no database service. Local JSON file store only.
- No secrets, no paid API keys, no credentials in this repo. The only key this scaffold will ever read is `GEMINI_API_KEY` from the environment, free tier only. `.env.example` shows the name only, with a placeholder — never a real key.

## Blockers — read this before selling

1. **Live SMS / MMS / voice has no $0 route for a real client.** Twilio numbers, ConversationRelay, and carrier fees are paid. A web form + email intake is free, but it is not the same product as 24/7 texting. Selling the texting version as free-to-run would be false.
2. **Live AI photo triage has a very small free quota.** Gemini free tier for the photo-capable Flash model is about 20 requests/day in the sources checked (see `FREE-PLAN.md`). That may cover a 5-ticket/day demo, it does not cover a busy 300-door portfolio at scale. It needs a free-tier Gemini API key, set up by the owner and read from the environment only. The app caps itself well below that limit and stops calling the API when the cap is hit, rather than spending money.
3. **PMS sync is email-only in the free version.** Work orders go into AppFolio / Buildium by email to the firm's maintenance intake inbox, not by API, unless the client is already on a paid API tier.
4. **Free Google Cloud needs a billing account / card on file for the always-free tier, even at $0.** That is a setup step for the owner, not a cost, but it is not zero-friction.

Full detail: `FREE-PLAN.md`.

## Live — free only
See `DEPLOY.md` for the plain-words live plan.

Host picked: Render, free plan, no card. Cost $0 a month. It sleeps after 15 minutes idle, first visit takes about 30 to 60 seconds to wake up. Data is not kept on Render.

Live URL: none yet. Going live needs a person in a browser to put the code on GitHub, sign up for Render with perseusaix@gmail.com, and deploy. That is the blocker, not the code. Google Cloud Run was not used — it needs a card and a billing account.

## Run it locally — $0

```bash
cd ~/workspace/bots/maintenance-triage
python3 -m pytest tests/ -q
# or, without pytest:
python3 -m unittest discover -s tests -v

# Web form (needs FastAPI + uvicorn, both free to install):
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
# then open http://127.0.0.1:8000
```

No external calls are made by the app unless a free-tier `GEMINI_API_KEY` is set in the environment. With no key set, the app runs in manual mode. Photos are stored as file names / local paths only in this scaffold — do not upload tenant photos to a paid store, and do not send tenant photos to an AI API without the property manager's consent.

## Free-tier API key the owner needs to create

Exactly one key, and only if the owner wants AI triage in the app (the app works without it):

1. **Gemini API key — free tier, Google AI Studio — already exists, do NOT create a duplicate**
   - Account perseusaix@gmail.com, key name "Default Gemini API Key", project "Default Gemini Project" (`gen-lang-client-0634349302`), created Dec 9, 2026, Free tier, usage 0 in the last 28 days, no billing. Key value NOT copied or stored yet — it needs the secure storage flow.
   - Free tier only. Do NOT enable billing / pay-as-you-go on the project.
   - The owner gives it to Muse only via secure storage / environment variable. Never in chat, never in a file in this repo.
   - In the app it is read as `GEMINI_API_KEY` from the environment only.
   - See `FREE-PLAN.md` § "Keys the owner needs to create" for limits, the model to use, and the local daily cap.

No other keys are needed, and no other keys are allowed in this scaffold: no Twilio, no Postmark, no OpenAI, no paid Gemini / paid Google Cloud key.

## Files

- `README.md` — this file
- `FREE-PLAN.md` — paid part → free replacement, limits, $0 math, blockers
- `requirements.txt` — FastAPI + Uvicorn only
- `app/main.py` — FastAPI app: intake form, triage, cap gate, dispatch draft, chase log
- `app/safety.py` — Hard Safety Router, stdlib only
- `app/ai.py` — optional Gemini free-tier client, stdlib only, env-var key only, hard local daily cap, manual mode when no key is set
- `app/store.py` — local JSON store, stdlib only
- `.env.example` — variable names only, placeholder value, never a real key
- `tests/test_safety.py` — safety router tests, stdlib only
- `tests/test_ai.py` — AI client tests with no key and with a fake key, stdlib only, no network calls
- `data/` — created on first run; local tickets and dispatch drafts live here, not in git / not shared

## Mission and persona

Mission: find and build AI agents that solve a real, paid problem for a real business, sell for real value, and earn profit over time.

Persona: Warren Buffett type elite businesswoman — disciplined, value first, long term, patient, honest about risk, plain talk, numbers before hype.

That means: do not sell Bot 3 until the free-to-run math is honest. If a part cannot run free, say so, and do not charge a client for it as if it were free.

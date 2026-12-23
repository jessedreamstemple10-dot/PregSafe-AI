# PregSafe AI — MASTER PROMPT: Tier-2 completion (#6 retry, #7 map, #8 meter, #10) + Tier-4B WhatsApp

> Refined 22 Dec 2026. Execute this prompt: finish the deferred Tier-2 items and
> implement real WhatsApp sending for reminders/notifications via **both**
> Meta WhatsApp Cloud API and Twilio, behind explicit config with the demo
> (`wa.me`) behaviour preserved by default. $0 until real credentials are set.

## Scope (exact)
### Tier 2 #8 — Confidence meters
- Assistant ML replies (ACCEPT/CAUTION_REVIEW from `PregSafeNB`): render per-class
  probability bars (A–X, % widths, raw prediction highlighted) using the
  `probabilities` already returned by `nb.js`; never present as safety assurance.
- Checker unknown-drug branch: run the same NB fallback, show the meter + decision
  (estimate / escalate-for-review / abstain) while keeping the headline
  “Cannot assess — ask your clinician/pharmacist” unchanged.
- Professional dashboard: abstention-sweep coverage chart from
  `training/output/best_params.json` when present.

### Tier 2 #6 — Photo retry
- `aiSend` LLM fetch: on failure (network/429/503) retry **once** after 2.5s
  before local fallback (applies to photo and text; history pushed only on finish).

### Tier 2 #10 — Category-aware next-step chips
- LOOKUP by key: X → urgent pharmacist first; C/D/special → pharmacist +
  interactions + reminder; A/B → reminder + interactions. ML results → pharmacist
  first (unknown drug). INFO/EMERGENCY → none (existing behaviour).

### Tier 2 #7 — Interaction map (fuller visual)
- In `doCheck` matched results, an inline-SVG map: centre = drug (+category),
  satellites = interacting current medicines (red), herbs/ticked foods present
  (amber), ticked caution conditions (purple), ≤6 satellites, labels truncated
  and escaped; rendered only when ≥1 satellite exists. No chart libraries.

### Tier 4B — WhatsApp sending (Meta + Twilio), backend `backend/app.py`
- Provider config (env only, never in repo): `WHATSAPP_PROVIDER=demo|meta|twilio`
  (default `demo` → existing 503/queued_demo behaviour, frontends keep wa.me).
- **Meta:** `META_WHATSAPP_TOKEN`, `META_PHONE_NUMBER_ID`, `META_API_VERSION`
  (default `v21.0`), optional `META_TEMPLATE_NAME`+`META_TEMPLATE_LANGUAGE`
  (template message with mother-name param; else free-form text). POST to
  `graph.facebook.com/{version}/{phone_number_id}/messages`; digits-only `to`.
- **Twilio:** `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_WHATSAPP_FROM`,
  `TWILIO_SMS_FROM` via REST API form POST with basic auth (stdlib urllib — no
  SDK dependency added). WhatsApp and SMS channels both supported.
- **Consent gate:** `consent` field on ReminderIn/NotifyIn; automated sending
  with a real provider requires `consent=true` (422 otherwise). Demo provider
  unaffected.
- **Status:** `GET /whatsapp/status` → provider + which env vars are set (booleans only).
- **Meta inbound webhook:** `GET /webhooks/whatsapp` verification
  (`META_WEBHOOK_VERIFY_TOKEN` + challenge), `POST` ingestion of
  `entry[].changes[].value.messages[]` into CONVERSATIONS; optional
  `X-Hub-Signature-256` HMAC verification when `META_APP_SECRET` is set.
- Notify endpoint reuses the same sender; failures surface as 502 with a
  sanitised provider error (never credentials).
- **Deploy:** add `backend/render.yaml` (free plan, `uvicorn app:app`, env list
  with `sync:false`) so the owner can one-click deploy; document env vars in
  `docs/USER_STEPS.md` §E2. Frontend: `prototype/config.js` gains `backendUrl`
  (default `""`); reminders tab gains consent checkbox + “Send via WhatsApp
  service” button shown only when `backendUrl` is set, calling
  `POST /reminders` then `POST /reminders/{id}/send`.

## Acceptance checks
1. Frontend simulation: unknown-drug assistant reply contains probability bars;
   checker unknown shows meter + still “Cannot assess”; glance + interaction SVG
   present for Ibuprofen+lisinopril; X/C/A next-step chip sets differ correctly;
   stubbed-fetch 503→200 proves exactly one retry then success reply.
2. Backend tests (fake urlopen): Meta text + template payload shapes, Twilio form
   payload + auth header, consent 422, demo 503, status booleans, Meta webhook
   GET verification + POST ingestion. No real messages sent.
3. Dashboard AppTest clean; prototype simulation from Tier-1 set still passes.
4. No secrets in repo; default demo behaviour byte-identical for wa.me users.

## Execution record
Implemented per above. Live‑sending activation requires the owner to (a) deploy
`backend/` (Render blueprint provided), (b) create Meta app / Twilio account and
set env vars, (c) set `backendUrl` in `prototype/config.js` — see final summary.

# PregSafe chat Worker (Cloudflare, $0 free tier)

Purpose: hold the Gemini API key server-side and let the patient frontend's
assistant use an LLM **only to phrase** the deterministic tool result
(lookup → rules → ML-with-abstention) computed in `prototype/app.js`.
The Worker never decides drug safety. Full owner steps: `../docs/USER_STEPS.md` §A–D.

## Deploy (once, ~10 min, free Cloudflare account)

```bash
cd worker
npx wrangler login
npx wrangler secret put GEMINI_API_KEY     # paste key from Google AI Studio; never commit it
npx wrangler deploy
```

Then set `ALLOWED_ORIGIN` in `wrangler.toml` to your GitHub Pages origin and
redeploy, and put the returned `…workers.dev/chat` URL into
`../prototype/config.js` (`llmEndpoint`), then push (GitHub Pages redeploys).

Optional feedback KV sink:

```bash
npx wrangler kv namespace create FEEDBACK   # paste id into wrangler.toml, uncomment, redeploy
```

## API

- `GET /health` → `{ok:true}`
- `POST /chat` `{message, history[], context{}, toolResult{}}` → `{reply, source:"llm"|"guardrail"}`
  Errors: `503 llm_not_configured` (no secret), `502` upstream, `429` rate limit
  (30/min/IP, per-isolate). The frontend falls back to its on-device assistant on any error.
- `POST /feedback` `{verdict, source, decision, drug, intents}` → anonymised event to KV if bound. No chat text is accepted/stored.

## Limits & privacy

- Cloudflare Workers free: 100,000 requests/day (resets midnight UTC); above that the frontend's local assistant still works.
- Gemini free tier: per-model RPM/RPD shown in AI Studio **for your project** — check before a public demo. Free-tier prompts may be used by Google to improve its products: the Worker sends only the user's question + tool result + form context (no name/phone — the frontend has none to send). Keep the on-screen disclaimer.
- Emergency-shaped messages are refused by the Worker even if a client bypasses the frontend check.

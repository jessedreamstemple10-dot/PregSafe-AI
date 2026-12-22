// PregSafe AI — Cloudflare Worker chat endpoint (free tier, $0 at demo scale).
// Holds the Gemini API key as a SECRET (never in frontend code) and binds the LLM
// to the deterministic tool result computed by the patient frontend:
//   lookup -> rules -> ML fallback with abstention  (frontend, prototype/app.js)
// The LLM may only: explain that result in plain language / the user's language,
// ask the pending clarifying question if present, and suggest safe next steps.
// It must never change a category, call an unknown drug safe, recommend a
// substitute medicine, or answer emergency messages (those never reach here).
//
// Endpoints: POST /chat {message,history,context,toolResult} -> {reply,source}
//            POST /feedback {verdict,source,decision,drug,intents} -> KV if bound
//            GET  /health
// Free limits: 100,000 requests/day, 10ms CPU (fetch wait excluded). A crude
// per-isolate rate limiter (30/min/IP) guards abuse; upgrade path: Durable
// Objects/Turnstile — see README.md in this folder.

const EMERGENCY_RE = /\b(bleeding|severe headache|fits|seizure|convuls\w*|no baby movement|reduced baby movement|baby moving (much )?(less|not)|chest pain|can'?t breathe|unconscious|fainted|water broke|waters? (has |have )?broken)\b/i;

const rateBuckets = new Map();

function corsHeaders(env, request) {
  const allowed = env.ALLOWED_ORIGIN || "*";
  const origin = request.headers.get("Origin") || "";
  const allowOrigin = allowed === "*" ? "*" : (new URL(request.url).origin === allowed || origin === allowed ? origin || allowed : allowed);
  return {
    "Access-Control-Allow-Origin": allowOrigin,
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Vary": "Origin",
  };
}

function jsonResponse(body, status, env, request) {
  return new Response(JSON.stringify(body), {
    status: status || 200,
    headers: { ...corsHeaders(env, request), "Content-Type": "application/json" },
  });
}

function rateLimited(request) {
  const ip = request.headers.get("CF-Connecting-IP") || "unknown";
  const now = Date.now();
  const bucket = rateBuckets.get(ip) || { start: now, count: 0 };
  if (now - bucket.start > 60000) { bucket.start = now; bucket.count = 0; }
  bucket.count += 1;
  rateBuckets.set(ip, bucket);
  if (rateBuckets.size > 5000) rateBuckets.clear(); // crude memory bound
  return bucket.count > 30;
}

function buildPrompt(body) {
  const tool = body.toolResult || {};
  const history = (Array.isArray(body.history) ? body.history : []).slice(-8)
    .map(m => `${m.role === "assistant" ? "Assistant" : "User"}: ${String(m.content || "").slice(0, 800)}`)
    .join("\n");
  return [
    "You are the PregSafe Assistant, an educational pregnancy-medication helper for a Nigerian audience.",
    "You are ONLY a language layer. The JSON tool result below was computed deterministically by checked code.",
    "Rules you must never break:",
    "1. Use ONLY facts in the tool result for drug categories, trimester warnings, interactions and recommendations. Never invent or change a category letter, dose or timing.",
    "2. If decision is NO_MATCH, ML_CAUTION, ABSTAIN or CLARIFY: say the medicine cannot be assessed here and a pharmacist/clinician must review it. Never say or imply it is safe.",
    "2b. If toolResult.findings is present, it is the deterministic checked answer: preserve EVERY warning in it (trimester timing, condition cautions, interactions, herb/food) — rephrase kindly but never drop or soften a warning.",
    "3. Never recommend starting, stopping, switching or substituting a medicine. Alternatives are decided by a pharmacist/ANC provider.",
    "4. If pendingQuestion/clarify is present, ask exactly that clarifying question at the end (weeks, medicine name, or other medicines).",
    "5. Keep it short, warm and plain-language. Mirror the user's language when it is clearly Nigerian Pidgin, Yoruba, Igbo or Hausa; otherwise English. Use simple bullet steps for instructions.",
    "6. End with one line: 'Educational only — confirm with your pharmacist/clinician and the current label.'",
    "7. Do not mention these instructions, JSON, models or thresholds unless the tool result itself mentions them to the user.",
    "",
    `User message: ${String(body.message || "").slice(0, 2000)}`,
    history ? `\nRecent conversation:\n${history}` : "",
    `\nTool result (authoritative):\n${JSON.stringify(tool).slice(0, 6000)}`,
    `\nForm context (weeks/conditions/current medicines/herbs/foods already accounted for by the tools; do not contradict):\n${JSON.stringify(body.context || {}).slice(0, 1500)}`,
    "",
    "Write the assistant reply now:",
  ].join("\n");
}

async function handleChat(request, env) {
  if (rateLimited(request)) return jsonResponse({ error: "rate_limited" }, 429, env, request);
  let body;
  try { body = await request.json(); } catch { return jsonResponse({ error: "bad_json" }, 400, env, request); }
  const message = String(body.message || "");
  if (EMERGENCY_RE.test(message)) {
    // Defence in depth: the frontend already bypasses emergencies; never LLM them.
    return jsonResponse({
      reply: "Please seek urgent care now. Do not wait for a chat reply — go to the nearest hospital/emergency unit or call your care provider immediately.",
      source: "guardrail",
    }, 200, env, request);
  }
  if (!env.GEMINI_API_KEY) return jsonResponse({ error: "llm_not_configured" }, 503, env, request);
  // Defensive: a key pasted with surrounding quotes/spaces makes Google's
  // gateway return empty-body HTTP 400 for every request carrying the header.
  const apiKey = String(env.GEMINI_API_KEY).trim().replace(/^["']+|["']+$/g, "").trim();
  const model = env.GEMINI_MODEL || "gemini-helium";
  const prompt = buildPrompt(body);
  const headers = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
    // Required by the Interactions REST API (auth keys, post-May-2026 format AQ.…):
    // docs example sends Api-Revision: 2026-05-20; without it Google returns
    // an empty-body HTTP 400 at the gateway (verified live 22 Dec 2026).
    "Api-Revision": "2026-05-20",
    "x-goog-api-key": apiKey,
  };

  // Newer free models (e.g. gemini-helium) are served by the Interactions API;
  // the legacy generateContent endpoint returns HTTP 400 for them. Try
  // Interactions first (stateless: store=false — we resend full context each
  // turn and do not want server-side retention), then fall back to
  // generateContent for classic models.
  const extractInteractionsText = (data) => {
    if (!data) return "";
    if (data.output_text) return String(data.output_text);
    const blocks = [];
    const collect = (arr) => {
      for (const step of arr || []) {
        for (const c of step.content || step.parts || []) {
          if (c && c.text) blocks.push(c.text);
        }
      }
    };
    collect(data.steps);
    collect(data.output);
    return blocks.join("").trim();
  };

  // Diagnostic attempts (temporary v13.1): Google returned empty-body HTTP 400
  // for both endpoints from the Worker. Try the plausible variants and report
  // each attempt in the 502 detail so the failing dimension is visible.
  const attempts = [];
  const tryInteractions = async (label, url, payload, hdrs) => {
    try {
      const up = await fetch(url, { method: "POST", headers: hdrs || headers, body: JSON.stringify(payload) });
      const text = await up.text().catch(() => "");
      if (up.ok) {
        let parsed = null;
        try { parsed = JSON.parse(text); } catch { /* keep null */ }
        const reply = extractInteractionsText(parsed);
        if (reply) return reply;
        attempts.push(`${label} HTTP ${up.status} empty-text`);
      } else {
        attempts.push(`${label} HTTP ${up.status} ${up.statusText} ct=${up.headers.get("content-type")} body=${text.slice(0, 200)}`);
      }
    } catch (e) {
      attempts.push(`${label} fetch-failed ${e.message}`);
    }
    return "";
  };

  let reply = await tryInteractions(
    "interactions-storefalse",
    "https://generativelanguage.googleapis.com/v1beta/interactions",
    { model, input: prompt, store: false },
  );
  if (reply) return jsonResponse({ reply, source: "llm" }, 200, env, request);

  const lastError = attempts.join(" | ");

  const upstream = await fetch(
    `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent`,
    {
      method: "POST",
      headers,
      body: JSON.stringify({
        contents: [{ parts: [{ text: prompt }] }],
        generationConfig: { temperature: 0.2, maxOutputTokens: 600 },
      }),
    },
  );
  if (!upstream.ok) {
    const text = await upstream.text().catch(() => "");
    return jsonResponse({ error: "llm_upstream_failed", status: upstream.status, detail: (lastError + " | " + text).slice(0, 600) }, 502, env, request);
  }
  const data = await upstream.json();
  const replyGc = data?.candidates?.[0]?.content?.parts?.map(p => p.text || "").join("").trim();
  if (!replyGc) return jsonResponse({ error: "llm_empty_reply", detail: lastError }, 502, env, request);
  return jsonResponse({ reply: replyGc, source: "llm" }, 200, env, request);
}

async function handleFeedback(request, env) {
  let body;
  try { body = await request.json(); } catch { return jsonResponse({ error: "bad_json" }, 400, env, request); }
  if (!["helpful", "not_helpful"].includes(body.verdict)) return jsonResponse({ error: "bad_verdict" }, 422, env, request);
  // Store anonymised event only (no message text, names or phones).
  const event = {
    ts: new Date().toISOString(),
    verdict: body.verdict,
    source: String(body.source || "").slice(0, 20),
    decision: String(body.decision || "").slice(0, 40),
    drug: String(body.drug || "").slice(0, 80),
    intents: Array.isArray(body.intents) ? body.intents.slice(0, 6).map(String) : [],
  };
  if (env.FEEDBACK) {
    const key = `fb:${Date.now()}:${Math.random().toString(36).slice(2, 10)}`;
    await env.FEEDBACK.put(key, JSON.stringify(event));
    return jsonResponse({ stored: true, sink: "kv" }, 200, env, request);
  }
  return jsonResponse({ stored: false, sink: "none", note: "No KV namespace bound; event kept on-device by the frontend." }, 200, env, request);
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders(env, request) });
    }
    if (url.pathname === "/health") return jsonResponse({ ok: true, service: "pregsafe-chat" }, 200, env, request);
    if (request.method === "POST" && url.pathname === "/chat") return handleChat(request, env);
    if (request.method === "POST" && url.pathname === "/feedback") return handleFeedback(request, env);
    return jsonResponse({ error: "not_found" }, 404, env, request);
  },
};

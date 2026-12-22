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
  const model = env.GEMINI_MODEL || "gemini-2.5-flash";
  const upstream = await fetch(
    `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json", "x-goog-api-key": env.GEMINI_API_KEY },
      body: JSON.stringify({
        contents: [{ parts: [{ text: buildPrompt(body) }] }],
        generationConfig: { temperature: 0.2, maxOutputTokens: 600 },
      }),
    },
  );
  if (!upstream.ok) {
    const text = await upstream.text().catch(() => "");
    return jsonResponse({ error: "llm_upstream_failed", status: upstream.status, detail: text.slice(0, 300) }, 502, env, request);
  }
  const data = await upstream.json();
  const reply = data?.candidates?.[0]?.content?.parts?.map(p => p.text || "").join("").trim();
  if (!reply) return jsonResponse({ error: "llm_empty_reply" }, 502, env, request);
  return jsonResponse({ reply, source: "llm" }, 200, env, request);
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

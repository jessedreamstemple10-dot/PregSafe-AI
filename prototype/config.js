// PregSafe frontend config — SAFE to commit (contains no secrets).
// llmEndpoint: URL of the Cloudflare Worker chat endpoint (worker/chat.js).
// Leave "https://pregsafe-chat.jessedream-pregsafe.workers.dev/chat" to run the built-in rule assistant only (works offline / from file://).
// After deploying the Worker (see worker/README.md + docs/USER_STEPS.md), set e.g.
//   llmEndpoint: "https://pregsafe-chat.<your-subdomain>.workers.dev/chat"
// NEVER put an API key here — the key lives only as a Worker secret.
window.PREGSAFE_CONFIG = {
  llmEndpoint: "https://pregsafe-chat.jessedream-pregsafe.workers.dev/chat",
  feedbackEndpoint: "",
  // Deployed backend URL (Render, backend/render.yaml) for real WhatsApp
  // sending via Meta/Twilio. Leave "" to keep the wa.me demo flow only.
  backendUrl: "https://pregsafe-backend-c5n5.onrender.com"
};

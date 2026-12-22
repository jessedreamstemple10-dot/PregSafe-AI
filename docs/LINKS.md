# PregSafe AI — every link you need (v13)

Bookmark the hub instead of this file: **https://jessedreamstemple10-dot.github.io/PregSafe-AI/links/**
Status key: ✅ verified reachable/linked from an official site this session ·
🟢 live after you push · 📝 placeholder only you can fill after deploying.

## 1. Patient demos — share these (after pushing v13)
| What | Link | Status |
|---|---|---|
| Works hub (all links + QR) | https://jessedreamstemple10-dot.github.io/PregSafe-AI/links/ | 🟢 after push |
| Welcome/home page | https://jessedreamstemple10-dot.github.io/PregSafe-AI/home/ | 🟢 |
| **Patient website (static prototype + AI assistant)** | https://jessedreamstemple10-dot.github.io/PregSafe-AI/prototype/index.html | 🟢 |
| Landing page (QR codes for printing) | https://jessedreamstemple10-dot.github.io/PregSafe-AI/landing/index.html | 🟢 |
| HCP registration + expert opinion | https://jessedreamstemple10-dot.github.io/PregSafe-AI/register/ | 🟢 |
| Legacy Streamlit (professional/demo) | https://pregsafe-ai.streamlit.app | ✅ live |
| Source code (GitHub repo) | https://github.com/jessedreamstemple10-dot/PregSafe-AI | ✅ |
| Training notebook in Colab | https://colab.research.google.com/github/jessedreamstemple10-dot/PregSafe-AI/blob/main/notebook/PregSafe_AI_Colab.ipynb | ✅ pattern |
| Demo video (.mp4) | https://jessedreamstemple10-dot.github.io/PregSafe-AI/video/PregSafe_AI_Demo.mp4 | 🟢 |
| Pitch slides (.pptx) | https://jessedreamstemple10-dot.github.io/PregSafe-AI/presentation/PregSafe_AI_Presentation.pptx | 🟢 |

## 2. Professional dashboard (Streamlit, professionals)
| What | Link |
|---|---|
| Deploy a NEW app here (free) | https://share.streamlit.app |
| Secrets how-to (Community Cloud) | https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management ✅ |
| Secrets concept page | https://docs.streamlit.io/develop/concepts/connections/secrets-management ✅ |
| Your pro dashboard URL | 📝 after deploying `streamlit_app/professional.py` — then paste it into `streamlit_app/config.py` (`PROFESSIONAL_URL`) and re-push |
| Local (no account) | `streamlit run streamlit_app/professional.py` → http://localhost:8501 |

**About `PRO_PASSWORD`:** it is a secret *name we invented in our own code*, not a
Streamlit paid plan. Community Cloud deployments include a Secrets box in the
free deploy flow ("Advanced settings" during deploy, app settings afterwards).
You do **not** pay for Streamlit Pro to set it. Locally, the same secret goes in
`.streamlit/secrets.toml` (never commit that file — already git-ignored).

## 3. Owner-step links (only you can do these)
### A. Gemini key ($0 free tier)
- Create/manage keys: https://aistudio.google.com/apikey ✅
- Your project's free limits per model: https://aistudio.google.com/rate-limit ✅
- API rate-limit docs: https://ai.google.dev/gemini-api/docs/rate-limits ✅

### B. Cloudflare Worker deploy ($0 free tier)
- Sign up: https://dash.cloudflare.com/sign-up ✅
- Dashboard (Workers & Pages): https://dash.cloudflare.com/
- Wrangler CLI docs: https://developers.cloudflare.com/workers/wrangler/
- Node.js installer (needed for wrangler): https://nodejs.org/
- Your Worker URL after deploy: 📝 `https://pregsafe-chat.<your-account-subdomain>.workers.dev/health` (test-link pattern; exact host is printed by `wrangler deploy`)

### C. Connect the site
- Edit this file on your PC: `prototype/config.js` → set `llmEndpoint` (step-by-step in USER_STEPS §C)
- Confirm Pages is on: https://github.com/jessedreamstemple10-dot/PregSafe-AI/settings/pages

### F. Kaggle training CSV ($0)
- Dataset (accept terms, download CSV): https://www.kaggle.com/datasets/jithinanievarghese/drugs-side-effects-and-medical-condition ✅
- Python installer (only if `py` command fails): https://www.python.org/downloads/

### G. BNF (licensed copy needed — see BNF_GUIDE)
- BNF via NICE (UK-eligible users only): https://bnf.nice.org.uk/ ✅ (geo-page verified)
- BNF licensing (institutions/commercial): mailto:licensing@rpharms.com ✅ (address on NICE page)
- Medicines Complete (BNF publisher subscription): https://www.medicinescomplete.com/
- FREE alternative — UKTIS/BUMPS pregnancy leaflets: https://www.medicinesinpregnancy.org/ ✅
- EMA medicine info (SmPCs): https://www.ema.europa.eu/en/medicines
- openFDA labels API (future dataset v2): https://open.fda.gov/apis/drug/label/

### I. NAFDAC Green Book ($0)
- Registered-drug database: https://greenbook.nafdac.gov.ng ✅ (linked from nafdac.gov.ng)
- Registered products table: https://nafdac.gov.ng/productstable/
- NAFDAC home: https://nafdac.gov.ng/

## 4. Run everything on your own PC (no accounts)
From the repo folder (`C:\Users\HomePC\Documents\github\pregsafe-AI`):
- Patient site: open `prototype\index.html` in a browser (double-click works), **or**
  `py -m http.server 8000` → http://localhost:8000/prototype/index.html
- Professional dashboard: `pip install -r streamlit_app/requirements.txt` then
  `streamlit run streamlit_app/professional.py` → http://localhost:8501
- Legacy Streamlit: `streamlit run streamlit_app/app.py` → http://localhost:8501
- Backend API: `cd backend` → `pip install -r requirements.txt` → `uvicorn app:app --port 8001`
  → http://localhost:8001/docs (feedback queue at `/feedback/summary`)

## 5. Docs in this repo
- Owner steps (rewritten beginner-proof): `docs/USER_STEPS.md`
- Master prompts: `docs/MASTER_PROMPT_V13.md` (current) · `docs/MASTER_PROMPT_V12.md`
- BNF guide: `docs/BNF_GUIDE.md` · Training: `docs/TRAINING_GUIDE.md` · NAFDAC: `docs/NAFDAC_GREEN_BOOK.md`
- Deployment: `docs/DEPLOYMENT.md` · Model card: `docs/MODEL_CARD.md`

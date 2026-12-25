# PregSafe AI — Handoff: continue on a new system

_Last updated: 11 Dec 2026. Everything needed to resume on any computer._

## 1. Get the code on the new system (pick one)

**Option A — Clone with GitHub Desktop (recommended, keeps full history)**
1. Install GitHub Desktop from https://desktop.github.com and sign in (same account).
2. **File → Clone repository → URL** → paste `https://github.com/jessedreamstemple10-dot/PregSafe-AI` → Clone.

**Option B — Download ZIP (no git needed)**
GitHub repo page → green **Code** button → **Download ZIP** → unzip anywhere.

**Option C — Offline backup zip** made on the original machine:
`PregSafe-AI-BACKUP-2026-12-11.zip` (source only; `video/work/` intermediates omitted — regenerable).

> No credentials/secrets live in this repo (`.gitignore` blocks `.env` / Streamlit secrets).
> You will need **your own** GitHub login (for pushes), Kaggle login (only to re-download
> the training CSV), and Colab (free Google account) — nothing else.

## 2. Install runtime (new system)

- **Python 3.12+** from https://www.python.org — tick “Add to PATH” during install.
- Optional but handy: VS Code, Git for Windows (or just GitHub Desktop).

```bash
# Streamlit app (Frontend 2)
pip install -r streamlit_app/requirements.txt
streamlit run streamlit_app/app.py            # http://localhost:8501

# Static prototype + welcome/landing pages (Frontend 1) — no installs:
#   just open prototype/index.html in a browser, or serve the folder:
python -m http.server 8000                    # http://localhost:8000/home/ etc.

# Backend API (optional)
pip install -r backend/requirements.txt
uvicorn app:app --reload --port 8000          # run from backend/ ; docs at /docs

# Retrain the served fallback model (needs the Kaggle CSV):
#   download drugs_side_effects_drugs_com.csv from
#   https://www.kaggle.com/datasets/jithinanievarghese/drugs-side-effects-and-medical-condition
python training/train_nb.py --csv drugs_side_effects_drugs_com.csv --out-dir streamlit_app/assets
#   optional after pharmacist review of expert opinions:
#   ... --expert-csv expert_opinions.csv

# Notebook (Colab is easiest): upload notebook/PregSafe_AI_Colab.ipynb to Colab,
# attach/upload the Kaggle CSV, Run All.

# Regenerate video / slides (optional):
pip install pillow imageio imageio-ffmpeg edge-tts python-pptx
python video/make_demo_video.py
python presentation/make_pptx.py
```

## 3. Live links (unchanged by changing computer — they redeploy on every push)

- Welcome/home: https://jessedreamstemple10-dot.github.io/PregSafe-AI/home/
- Works hub: https://jessedreamstemple10-dot.github.io/PregSafe-AI/links/
- Static prototype: https://jessedreamstemple10-dot.github.io/PregSafe-AI/prototype/index.html
- Streamlit: https://pregsafe-ai.streamlit.app  (Streamlit Cloud may sleep; first visit can take ~30 s)
- Backend: **not deployed** — run locally (above) or deploy `backend/` anywhere that runs uvicorn.

After pushing from the new system, GitHub Pages (~1 min) and Streamlit Cloud (~2–3 min) redeploy automatically.

## 4. What is in the repo

| Path | Contents |
|---|---|
| `MASTER_PROMPT.md`, `docs/MASTER_PROMPT_V11.md`, `REFINED_PROMPT.md` | Master/refined prompts (v1–v11) |
| `docs/PRESENTATION_SCRIPT.md`, `docs/PITCH_5MIN.md`, `presentation/*.pptx` | 11-slide script, 5-min pitch, deck |
| `docs/MALARIA_MODEL_DESIGN.md`, `docs/MODEL_CARD.md`, `docs/DEPLOYMENT.md` | Malaria maths/ML design, model card, deployment |
| `home/`, `landing/`, `links/` | Welcome page, demo-access landing + QRs, works hub |
| `prototype/` | Frontend 1: check/scan, reminders (incl. IPTp, all vaccines), HCP tab, Find Care, Women's health Tab 6, voice assistant |
| `streamlit_app/` | Frontend 2: same logic + linked trained model (`assets/pregsafe_nb_model.json`, `model_metrics.json`), voice assistant, registration |
| `register/` | Standalone HCP registration + expert-opinion page (localStorage demo) |
| `backend/` | FastAPI: `/check`, `/professionals`, `/notify`, `/webhooks/inbound`, `/expert-opinions` |
| `notebook/PregSafe_AI_Colab.ipynb` | Colab training pipeline (grouped CV, tuning, safety layer, exports) |
| `training/train_nb.py` | Stdlib Naive Bayes trainer for the served fallback model |
| `data/drugs.json` | Shared 49-drug dataset (generated from `prototype/data.js`) |
| `video/PregSafe_AI_Demo.mp4` + `video/make_hackathon_demo.py` + `video/shots/` | 3:27 narrated hackathon demo v3 — real screenshots, all features (regenerable; see `docs/MASTER_PROMPT_HACKATHON_VIDEO.md`). `video/make_demo_video.py` is the older drawn-scene renderer (v1/v2) |
| `tools/generate_qr.py` | Regenerate QR codes after URL changes (`streamlit_app/config.py` is the URL source of truth) |

## 5. Model & data facts (do not re-derive)

- **Served fallback:** Multinomial Naive Bayes (α=0.1, 6,000 vocab; char 3–5-grams of name +
  drug-class tokens + Rx/OTC). Grouped-by-generic holdout (n=366): accuracy 0.801,
  macro-F1 0.755, D-recall 0.826, X-recall 0.636, dangerous-as-safe 7.4% pre-safety-layer.
  Acceptance gate (macro-F1 ≥0.92, D/X-recall ≥0.90) = **FAIL → abstention active**.
  Dropping Colab’s `pregsafe_model.joblib` into `streamlit_app/assets/` auto-replaces it.
- **Dataset:** Kaggle *Drugs, Side Effects and Medical Condition* (Drugs.com scrape, published 2022;
  US-oriented, **not country-based**, no country column; 2,931 rows, supervised A–X = 2,266, A=18).
- **Safety order everywhere:** lookup → rules escalation → ML fallback with abstention.
  Historical FDA letters only (PLLR since 2015); educational demo, not medical advice.

## 6. Secrets (only if you enable real messaging)

Copy these into environment variables / Streamlit secrets on the new deployment — **never commit them**:
`TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_WHATSAPP_FROM`, `TWILIO_SMS_FROM`.
Without them, messaging stays in demo mode (`wa.me`/`sms:` deep links; backend returns queued_demo).

## 7. First-run checklist on the new system

1. Clone/open repo → confirm `streamlit_app/assets/pregsafe_nb_model.json` exists.
2. `pip install -r streamlit_app/requirements.txt` → `streamlit run streamlit_app/app.py` → test a check + AI voice reply.
3. Open `prototype/index.html#check` → run Ibuprofen @ 24w + lisinopril example.
4. `python tools/generate_qr.py` only if URLs changed.
5. Push any fixes with GitHub Desktop (single commit → Push origin).

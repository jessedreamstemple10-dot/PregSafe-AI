# PregSafe AI — Deployment & Sharing Guide (two frontends, two links, two QR codes)

PregSafe AI has **two frontends** that you can share:

| Frontend | What it is | Live URL (current) |
|---|---|---|
| **Static prototype** | `prototype/` — zero-build HTML/CSS/JS demo (also works from `file://`) | `http://10.0.8.119:8000/prototype/index.html` (LAN) |
| **Streamlit demo** | `streamlit_app/app.py` — presentation-oriented Python frontend | `http://10.0.8.119:8501` (LAN, after `streamlit run`) |
| **Landing page** | `landing/index.html` — one page carrying both QR codes + URLs | `http://10.0.8.119:8000/landing/index.html` (LAN) |

> The `10.0.8.119` URLs are this machine's Wi-Fi (LAN) addresses: anyone **on the
> same Wi-Fi** can scan the QR codes and open the demos immediately. They are
> not public internet URLs. Follow §Public deployment below once, then
> regenerate the QR codes with the real URLs — nothing else changes.

## A. Run locally right now (LAN sharing)

Static prototype + landing page (no installs beyond Python):

```bash
cd PregSafe-AI
python -m http.server 8000 --bind 0.0.0.0
# Landing:  http://<your-IP>:8000/landing/index.html
# Static:   http://<your-IP>:8000/prototype/index.html
```

Streamlit frontend:

```bash
cd PregSafe-AI
pip install -r streamlit_app/requirements.txt
streamlit run streamlit_app/app.py        # http://localhost:8501
# On the same Wi-Fi, phones use http://<your-IP>:8501
```

Find your IP: Windows `ipconfig` · macOS/Linux `ipif`/`hostname -I`.
Update `streamlit_app/config.py` + the URLs in `landing/index.html` if your IP
changes, then re-run `python tools/generate_qr.py`.

## B. Public deployment (free, ~10 minutes)

### 1. Put the project on GitHub
Create a repo (e.g. `pregsafe-ai`) and push the `PregSafe-AI` folder
(contents at repo root or in a `PregSafe-AI/` subfolder — note the paths below).

### 2. Static prototype + landing page → GitHub Pages (or Netlify)
- GitHub: repo **Settings → Pages → Deploy from a branch → main / (root)**.
  Your URLs become:
  - `https://<your-username>.github.io/pregsafe-ai/landing/index.html`
  - `https://<your-username>.github.io/pregsafe-ai/prototype/index.html`
- Or drag the folder onto Netlify Drop for a `*.netlify.app` URL.

### 3. Streamlit frontend → Streamlit Community Cloud
1. Go to <https://share.streamlit.app> and sign in with GitHub.
2. **New app** → select the repo/branch → **Main file path:** `streamlit_app/app.py`
   (adjust if the folder is nested) → **Deploy**.
3. URL looks like `https://<your-app-name>.streamlit.app`.
   (`requirements.txt` in `streamlit_app/` is installed automatically.)

### 4. Regenerate the QR codes with the public URLs
Edit `streamlit_app/config.py`:

```python
STATIC_URL    = "https://<your-username>.github.io/pregsafe-ai/prototype/index.html"
STREAMLIT_URL = "https://<your-app-name>.streamlit.app"
LANDING_URL   = "https://<your-username>.github.io/pregsafe-ai/landing/index.html"
```

Update the same three URLs in `landing/index.html` (search `10.0.8.119`), then:

```bash
python tools/generate_qr.py
# …or one-shot without editing config:
python tools/generate_qr.py --static <url> --streamlit <url> --landing <url>
```

This rewrites `landing/qr-static.png`, `landing/qr-streamlit.png`,
`landing/qr-landing.png` and copies two into `streamlit_app/assets/`.
Commit + push; Pages/Streamlit redeploy automatically.

### 5. Print for the venue
Print `landing/index.html` (or the three PNGs) as posters/handouts.
Test-scan with a phone **off** the deployment Wi-Fi to confirm the public URLs work.

## Notes
- Streamlit Cloud sleeps after inactivity — the first visitor may wait ~30s for wake-up; Pages is instant.
- No backend/API key is needed for either frontend demo. Real SMS/WhatsApp
  *sending* (vs `wa.me`/`sms:` links) still needs the Twilio-configured
  `backend/app.py` — see README.
- Keep the safety banners: both frontends state “historical categories,
  PLLR narrative labels, not medical advice” by design.

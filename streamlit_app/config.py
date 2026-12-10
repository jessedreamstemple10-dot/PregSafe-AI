"""PregSafe AI frontend URLs — ONE place to edit after deployment.

Defaults are this machine's LAN URLs (scannable on the same Wi-Fi).
After deploying (see docs/DEPLOYMENT.md), replace with the public URLs:

    STATIC_URL    = "https://<you>.github.io/pregsafe-ai/prototype/index.html"
    STREAMLIT_URL = "https://<your-app>.streamlit.app"
    LANDING_URL   = "https://<you>.github.io/pregsafe-ai/landing/index.html"

then re-run:  python tools/generate_qr.py
"""

STATIC_URL = "http://10.0.8.119:8000/prototype/index.html"
STREAMLIT_URL = "http://10.0.8.119:8501"
LANDING_URL = "http://10.0.8.119:8000/landing/index.html"

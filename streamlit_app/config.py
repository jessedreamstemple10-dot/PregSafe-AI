"""PregSafe AI frontend URLs — ONE place to edit after deployment.

Defaults are this machine's LAN URLs (scannable on the same Wi-Fi).
After deploying (see docs/DEPLOYMENT.md), replace with the public URLs:

    STATIC_URL    = "https://<you>.github.io/pregsafe-ai/prototype/index.html"
    STREAMLIT_URL = "https://<your-app>.streamlit.app"
    LANDING_URL   = "https://<you>.github.io/pregsafe-ai/landing/index.html"

then re-run:  python tools/generate_qr.py
"""

STATIC_URL = "https://jessedreamstemple10-dot.github.io/PregSafe-AI/prototype/index.html"
STREAMLIT_URL = "https://pregsafe-ai.streamlit.app"
LANDING_URL = "https://jessedreamstemple10-dot.github.io/PregSafe-AI/landing/index.html"
# v12: deploy professional.py as a SECOND Streamlit app (same repo), then set:
# PROFESSIONAL_URL = "https://<your-professional-app>.streamlit.app"
PROFESSIONAL_URL = ""

"""Regenerate PregSafe AI QR codes after (re)deployment.

Reads URLs from streamlit_app/config.py (edit that file first), then writes:
  landing/qr-static.png, landing/qr-streamlit.png, landing/qr-landing.png
  streamlit_app/assets/qr-static.png, streamlit_app/assets/qr-streamlit.png

Uses the `qrcode` package if installed, otherwise falls back to the
api.qrserver.com image service (needs internet for that one call).

Usage:
  python tools/generate_qr.py
  python tools/generate_qr.py --static https://you.github.io/pregsafe-ai/prototype/index.html \
                              --streamlit https://your-app.streamlit.app
"""

import argparse
import importlib.util
import os
import shutil
import sys
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_config_urls():
    path = os.path.join(ROOT, "streamlit_app", "config.py")
    spec = importlib.util.spec_from_file_location("pregsafe_config", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.STATIC_URL, mod.STREAMLIT_URL, mod.LANDING_URL


def make_qr(url, dest):
    try:
        import qrcode  # optional local generation

        img = qrcode.make(url)
        img.save(dest)
        return "qrcode-lib"
    except ImportError:
        query = urllib.parse.urlencode({"size": "360x360", "margin": "12", "data": url})
        req = urllib.request.Request(
            "https://api.qrserver.com/v1/create-qr-code/?" + query,
            headers={"User-Agent": "PregSafeAI-QR/1.0"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = resp.read()
        if not data.startswith(b"\x89PNG"):
            raise RuntimeError("QR service did not return a PNG")
        with open(dest, "wb") as fh:
            fh.write(data)
        return "qrserver-api"


def main():
    parser = argparse.ArgumentParser(description="Regenerate PregSafe AI QR codes")
    parser.add_argument("--static", help="Static prototype URL override")
    parser.add_argument("--streamlit", help="Streamlit URL override")
    parser.add_argument("--landing", help="Landing page URL override")
    args = parser.parse_args()

    static_url, streamlit_url, landing_url = load_config_urls()
    static_url = args.static or static_url
    streamlit_url = args.streamlit or streamlit_url
    landing_url = args.landing or landing_url

    landing_dir = os.path.join(ROOT, "landing")
    assets_dir = os.path.join(ROOT, "streamlit_app", "assets")
    os.makedirs(landing_dir, exist_ok=True)
    os.makedirs(assets_dir, exist_ok=True)

    jobs = [
        ("static prototype", static_url, os.path.join(landing_dir, "qr-static.png")),
        ("streamlit demo", streamlit_url, os.path.join(landing_dir, "qr-streamlit.png")),
        ("landing page", landing_url, os.path.join(landing_dir, "qr-landing.png")),
    ]
    for label, url, dest in jobs:
        via = make_qr(url, dest)
        print(f"{label}: {url} -> {dest} ({via}, {os.path.getsize(dest)} bytes)")

    for name in ("qr-static.png", "qr-streamlit.png"):
        shutil.copyfile(os.path.join(landing_dir, name), os.path.join(assets_dir, name))
    print("Copied QRs into streamlit_app/assets/. Done — print/scan test recommended.")


if __name__ == "__main__":
    sys.exit(main())

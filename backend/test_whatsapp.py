"""WhatsApp provider tests (Meta + Twilio) with fake HTTP transport.

Run:  py backend/test_whatsapp.py
No real messages are sent: urllib.request.urlopen is replaced with a recorder
that returns canned provider responses. Verifies payload shapes, consent gate,
demo-mode 503s, status booleans, and Meta webhook verify/ingest/signature.
"""

import hashlib
import hmac
import json
import os
import sys
import unittest
import urllib.parse
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app as backend  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

client = TestClient(backend.app)

PHONE = "+2348012345678"
REMINDER = {
    "mother_name": "Mary", "phone": PHONE, "channel": "whatsapp",
    "visits": ["2026-07-01T09:00"], "vaccines": [], "facility": "Demo Clinic",
    "consent": True,
}


class FakeResponse:
    def __init__(self, payload):
        self._body = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self._body


class FakeTransport:
    """Records requests; replies with provider-shaped success payloads."""

    def __init__(self):
        self.calls = []

    def __call__(self, req, timeout=None):
        raw = req.data or b""
        self.calls.append({"url": req.full_url, "headers": dict(req.header_items()), "data": raw})
        if "graph.facebook.com" in req.full_url:
            return FakeResponse({"messages": [{"id": "wamid.meta123", "message_status": "accepted"}]})
        if "api.twilio.com" in req.full_url:
            return FakeResponse({"sid": "SMtwilio123", "status": "queued"})
        raise AssertionError(f"unexpected URL {req.full_url}")


def env_with(**kw):
    base = {k: "" for k in (
        "WHATSAPP_PROVIDER", "META_WHATSAPP_TOKEN", "META_PHONE_NUMBER_ID",
        "META_API_VERSION", "META_TEMPLATE_NAME", "META_TEMPLATE_LANGUAGE",
        "META_WEBHOOK_VERIFY_TOKEN", "META_APP_SECRET",
        "TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_WHATSAPP_FROM", "TWILIO_SMS_FROM",
    )}
    base.update(kw)
    return mock.patch.dict(os.environ, base, clear=False)


class WhatsAppStatusTest(unittest.TestCase):
    def test_demo_status(self):
        with env_with(WHATSAPP_PROVIDER="demo"):
            r = client.get("/whatsapp/status")
            self.assertEqual(r.status_code, 200)
            body = r.json()
            self.assertEqual(body["provider"], "demo")
            self.assertFalse(body["configured"])
            self.assertFalse(body["meta"]["token_set"])  # booleans only, no values

    def test_meta_configured_flag(self):
        with env_with(WHATSAPP_PROVIDER="meta", META_WHATSAPP_TOKEN="t", META_PHONE_NUMBER_ID="123"):
            body = client.get("/whatsapp/status").json()
            self.assertTrue(body["configured"])
            self.assertTrue(body["meta"]["token_set"])


class SendReminderTest(unittest.TestCase):
    def _create(self, **kw):
        payload = {**REMINDER, **kw}
        r = client.post("/reminders", json=payload)
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()["id"]

    def test_demo_send_503(self):
        rid = self._create()
        with env_with(WHATSAPP_PROVIDER="demo"):
            r = client.post(f"/reminders/{rid}/send")
            self.assertEqual(r.status_code, 503)

    def test_consent_required_for_meta(self):
        rid = self._create(consent=False)
        with env_with(WHATSAPP_PROVIDER="meta", META_WHATSAPP_TOKEN="t", META_PHONE_NUMBER_ID="123"):
            r = client.post(f"/reminders/{rid}/send")
            self.assertEqual(r.status_code, 422)

    def test_meta_text_success(self):
        rid = self._create()
        fake = FakeTransport()
        with env_with(WHATSAPP_PROVIDER="meta", META_WHATSAPP_TOKEN="secret-token", META_PHONE_NUMBER_ID="42"), \
                mock.patch("urllib.request.urlopen", fake):
            r = client.post(f"/reminders/{rid}/send")
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["provider"], "meta")
        self.assertEqual(r.json()["provider_id"], "wamid.meta123")
        self.assertEqual(len(fake.calls), 1)
        call = fake.calls[0]
        self.assertIn("graph.facebook.com/v21.0/42/messages", call["url"])
        payload = json.loads(call["data"].decode("utf-8"))
        self.assertEqual(payload["to"], "2348012345678")
        self.assertEqual(payload["type"], "text")
        self.assertIn("Mary", payload["text"]["body"])

    def test_meta_template_payload(self):
        rid = self._create()
        fake = FakeTransport()
        with env_with(WHATSAPP_PROVIDER="meta", META_WHATSAPP_TOKEN="t", META_PHONE_NUMBER_ID="42",
                      META_TEMPLATE_NAME="anc_reminder", META_TEMPLATE_LANGUAGE="en_US"), \
                mock.patch("urllib.request.urlopen", fake):
            r = client.post(f"/reminders/{rid}/send")
        self.assertEqual(r.status_code, 200, r.text)
        payload = json.loads(fake.calls[0]["data"].decode("utf-8"))
        self.assertEqual(payload["type"], "template")
        self.assertEqual(payload["template"]["name"], "anc_reminder")
        self.assertEqual(payload["template"]["components"][0]["parameters"][0]["text"], "Mary")

    def test_twilio_whatsapp_success(self):
        rid = self._create()
        fake = FakeTransport()
        with env_with(WHATSAPP_PROVIDER="twilio", TWILIO_ACCOUNT_SID="ACtest",
                      TWILIO_AUTH_TOKEN="tok", TWILIO_WHATSAPP_FROM="whatsapp:+14155238886"), \
                mock.patch("urllib.request.urlopen", fake):
            r = client.post(f"/reminders/{rid}/send")
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["provider_id"], "SMtwilio123")
        form = urllib.parse.parse_qs(fake.calls[0]["data"].decode("utf-8"))
        self.assertEqual(form["To"], ["whatsapp:+2348012345678"])
        self.assertEqual(form["From"], ["whatsapp:+14155238886"])
        self.assertIn("Mary", form["Body"][0])


class MetaWebhookTest(unittest.TestCase):
    def test_verify_handshake(self):
        with env_with(META_WEBHOOK_VERIFY_TOKEN="verifyme"):
            ok = client.get("/webhooks/whatsapp", params={
                "hub.mode": "subscribe", "hub.verify_token": "verifyme", "hub.challenge": "42"})
            self.assertEqual(ok.status_code, 200)
            self.assertEqual(ok.text, "42")
            bad = client.get("/webhooks/whatsapp", params={
                "hub.mode": "subscribe", "hub.verify_token": "wrong", "hub.challenge": "42"})
            self.assertEqual(bad.status_code, 403)

    def test_ingest_and_signature(self):
        phone = "2348099999999"
        payload = {"entry": [{"changes": [{"value": {"messages": [
            {"from": phone, "text": {"body": "Thank you, see you Tuesday"}}
        ]}}]}]}
        raw = json.dumps(payload).encode("utf-8")
        backend.CONVERSATIONS.pop(phone, None)
        with env_with(META_APP_SECRET="appsecret"):
            sig = "sha256=" + hmac.new(b"appsecret", raw, hashlib.sha256).hexdigest()
            r = client.post("/webhooks/whatsapp", content=raw,
                            headers={"Content-Type": "application/json", "X-Hub-Signature-256": sig})
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(r.json()["count"], 1)
            bad = client.post("/webhooks/whatsapp", content=raw,
                              headers={"Content-Type": "application/json", "X-Hub-Signature-256": "sha256=bad"})
            self.assertEqual(bad.status_code, 403)
        conv = client.get(f"/conversations/{phone}").json()["messages"]
        self.assertEqual(conv[-1]["text"], "Thank you, see you Tuesday")
        self.assertEqual(conv[-1]["direction"], "inbound")


class CorsTest(unittest.TestCase):
    def test_preflight_from_github_pages(self):
        r = client.options("/reminders", headers={
            "Origin": "https://jessedreamstemple10-dot.github.io",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        })
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.headers.get("access-control-allow-origin"),
                         "https://jessedreamstemple10-dot.github.io")

    def test_unknown_origin_not_allowed(self):
        r = client.options("/reminders", headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        })
        self.assertNotEqual(r.headers.get("access-control-allow-origin"),
                            "https://evil.example.com")


if __name__ == "__main__":
    unittest.main(verbosity=2)

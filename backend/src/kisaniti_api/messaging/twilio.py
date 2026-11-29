"""WhatsApp through the Twilio Sandbox (messaging/v1 amendment A2, CHAT-57).

One provider at a time: ``KN_WA_PROVIDER=twilio`` selects this module for the WHATSAPP channel; with it, missing or
malformed Twilio settings make the channel unavailable, never a fallback to Meta. Settings (environment only):
- ``KN_TWILIO_ACCOUNT_SID``: ``AC`` and 32 hex characters;
- ``KN_TWILIO_AUTH_TOKEN``: secret, put on the server by the owner;
- ``KN_TWILIO_FROM``: the sandbox sender, ``whatsapp:+<digits>``;
- ``KN_TWILIO_WEBHOOK_URL``: the public URL of ``/api/v1/webhooks/twilio`` exactly as Twilio calls it.

The prepared, REVIEWED text is sent as it is (plain text, no provider template). The recipient's number goes only to
Twilio and is never logged.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass

from .whatsapp import Outcome

log = logging.getLogger("kisaniti_api.twilio")
API = "https://api.twilio.com/2010-04-01"
TIMEOUT_S = 10
MAX_BODY = 1600  # Twilio's limit for one message body
_SID = re.compile(r"^AC[0-9a-f]{32}$")
_FROM = re.compile(r"^whatsapp:\+[1-9]\d{6,14}$")
_URL = re.compile(r"^https://[A-Za-z0-9.-]+(:\d+)?/\S*$")


@dataclass(frozen=True, slots=True)
class Settings:
    account_sid: str
    auth_token: str
    sender: str
    webhook_url: str


def active() -> bool:
    return os.environ.get("KN_WA_PROVIDER", "meta").strip().lower() == "twilio"


def settings() -> Settings | None:
    """None when Twilio is not the provider, or when its settings are missing or malformed (the latter is logged)."""
    if not active():
        return None
    sid = os.environ.get("KN_TWILIO_ACCOUNT_SID", "")
    token = os.environ.get("KN_TWILIO_AUTH_TOKEN", "")
    sender = os.environ.get("KN_TWILIO_FROM", "")
    url = os.environ.get("KN_TWILIO_WEBHOOK_URL", "")
    if not (sid and token and sender and url):
        return None
    if not _SID.match(sid) or not _FROM.match(sender) or not _URL.match(url):
        log.error("Twilio settings refused: SID must be AC+32 hex, FROM whatsapp:+digits, WEBHOOK_URL https://...")
        return None
    return Settings(sid, token, sender, url)


def signature(auth_token: str, url: str, params: Mapping[str, str]) -> str:
    """Twilio's request signature: base64 HMAC-SHA1 of the URL followed by each parameter name and value, by name."""
    data = url + "".join(k + params[k] for k in sorted(params))
    return base64.b64encode(hmac.new(auth_token.encode(), data.encode(), hashlib.sha1).digest()).decode()


def transport(url: str, headers: dict[str, str], data: bytes) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:  # fixed https URL
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def send(s: Settings, *, to_e164: str, body: str) -> Outcome:
    """One plain-text WhatsApp message. 2xx with a sid: QUEUED. 4xx: PROVIDER_REFUSED with Twilio's code. Anything
    else (5xx, timeout, no connection, no sid, an unreadable answer): PROVIDER_OUTCOME_UNKNOWN, as it may have gone.
    """
    url = f"{API}/Accounts/{s.account_sid}/Messages.json"
    form = {"From": s.sender, "To": f"whatsapp:{to_e164}", "Body": body, "StatusCallback": s.webhook_url}
    basic = base64.b64encode(f"{s.account_sid}:{s.auth_token}".encode()).decode()
    headers = {"Authorization": f"Basic {basic}", "Content-Type": "application/x-www-form-urlencoded"}
    try:
        code, raw = transport(url, headers, urllib.parse.urlencode(form).encode())
    except Exception as e:  # any transport failure: an unknown outcome, logged by type only
        log.warning(f"Twilio send outcome unknown ({type(e).__name__})")
        return Outcome("FAILED", None, "PROVIDER_OUTCOME_UNKNOWN", ())
    try:
        doc = json.loads(raw or b"{}")
    except ValueError:
        doc = {}
    if not isinstance(doc, dict):
        doc = {}
    if 200 <= code < 300:
        sid = doc.get("sid")
        if not isinstance(sid, str) or not re.fullmatch(r"[A-Z]{2}[0-9a-f]{32}", sid):
            return Outcome("FAILED", None, "PROVIDER_OUTCOME_UNKNOWN", ())
        return Outcome("QUEUED", sid, None, ())
    if 400 <= code < 500:
        err = doc.get("code")
        return Outcome("FAILED", None, "PROVIDER_REFUSED", (err,) if isinstance(err, int) else ())
    return Outcome("FAILED", None, "PROVIDER_OUTCOME_UNKNOWN", ())

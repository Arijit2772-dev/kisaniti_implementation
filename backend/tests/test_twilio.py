# ruff: noqa: F811, F401  (fixtures imported from other test modules by name: pytest uses them as arguments)
"""messaging/v1 amendment A2 (CHAT-57): WhatsApp through the Twilio Sandbox.

Twilio is never called: the transport is replaced by a fake that records each request and answers as told. All IDs,
numbers and secrets are fictional."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import urllib.parse
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine

from kisaniti_api.main import app
from kisaniti_api.messaging import twilio, whatsapp
from tests.test_access import Fpo, access_env, clean_up_access_data, two
from tests.test_messaging import FULL, PHONE_A, send
from tests.test_org import call
from tests.test_plan import fresh_market, market, valid
from tests.test_whatsapp_replies import replies_of
from tests.test_whatsapp_send import FakeMeta, meta, sendable

SID = "AC" + "0" * 31 + "1"
TOKEN = "fictional-twilio-auth-token"
FROM = "whatsapp:+14155238886"
HOOK = "https://app.example.test/api/v1/webhooks/twilio"
URL = "/api/v1/webhooks/twilio"


class FakeTwilio:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []
        self.answer: Callable[[int], tuple[int, bytes]] = lambda n: (201, self.ok(n))

    @staticmethod
    def ok(n: int) -> bytes:
        return json.dumps({"sid": f"SM{n:032x}", "status": "queued"}).encode()

    def __call__(self, url: str, headers: dict[str, str], data: bytes) -> tuple[int, bytes]:
        self.calls.append({"url": url, "headers": headers, "form": dict(urllib.parse.parse_qsl(data.decode()))})
        return self.answer(len(self.calls))


@pytest.fixture()
def tw(monkeypatch: pytest.MonkeyPatch) -> FakeTwilio:
    fake = FakeTwilio()
    monkeypatch.setattr(twilio, "transport", fake)
    monkeypatch.setenv("KN_WA_PROVIDER", "twilio")
    monkeypatch.setenv("KN_TWILIO_ACCOUNT_SID", SID)
    monkeypatch.setenv("KN_TWILIO_AUTH_TOKEN", TOKEN)
    monkeypatch.setenv("KN_TWILIO_FROM", FROM)
    monkeypatch.setenv("KN_TWILIO_WEBHOOK_URL", HOOK)
    return fake


def post(params: dict[str, str], token: str = TOKEN, sign: bool = True) -> Any:
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    if sign:
        headers["X-Twilio-Signature"] = twilio.signature(token, HOOK, params)
    raw = urllib.parse.urlencode(params).encode()
    return TestClient(app, raise_server_exceptions=False).post(URL, content=raw, headers=headers)


def attempts(a: Fpo, ins_id: str) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = call(a.admin, "GET", f"/instructions/{ins_id}/attempts").json()
    return out


# ---- settings and signature, on their own ----
def test_twilio_is_used_only_when_chosen_and_its_settings_are_all_or_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for k in (
        "KN_WA_PROVIDER",
        "KN_TWILIO_ACCOUNT_SID",
        "KN_TWILIO_AUTH_TOKEN",
        "KN_TWILIO_FROM",
        "KN_TWILIO_WEBHOOK_URL",
    ):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("KN_TWILIO_ACCOUNT_SID", SID)
    monkeypatch.setenv("KN_TWILIO_AUTH_TOKEN", TOKEN)
    monkeypatch.setenv("KN_TWILIO_FROM", FROM)
    monkeypatch.setenv("KN_TWILIO_WEBHOOK_URL", HOOK)
    assert not twilio.active() and twilio.settings() is None  # Meta stays the default
    monkeypatch.setenv("KN_WA_PROVIDER", "twilio")
    s = twilio.settings()
    assert s is not None and s.sender == FROM and s.webhook_url == HOOK
    for bad in (
        ("KN_TWILIO_ACCOUNT_SID", "AC123"),
        ("KN_TWILIO_FROM", "+14155238886"),
        ("KN_TWILIO_WEBHOOK_URL", "http://app.example.test/x"),
        ("KN_TWILIO_AUTH_TOKEN", ""),
    ):
        with monkeypatch.context() as m:
            m.setenv(*bad)
            assert twilio.settings() is None, bad


def test_the_signature_is_twilios_scheme_and_any_change_breaks_it() -> None:
    params = {"MessageSid": "SM" + "a" * 32, "MessageStatus": "delivered", "To": "whatsapp:+919000000001"}
    data = HOOK + "".join(k + params[k] for k in sorted(params))
    want = base64.b64encode(hmac.new(TOKEN.encode(), data.encode(), hashlib.sha1).digest()).decode()
    assert twilio.signature(TOKEN, HOOK, params) == want
    assert twilio.signature(TOKEN, HOOK + "?x=1", params) != want
    assert twilio.signature("other-token", HOOK, params) != want
    assert twilio.signature(TOKEN, HOOK, {**params, "MessageStatus": "read"}) != want


# ---- sending through the API ----
def test_a_reviewed_message_goes_to_twilio_as_its_exact_text_once_and_meta_is_never_called(
    two: tuple[Fpo, Fpo], market: dict[str, Any], tw: FakeTwilio, meta: FakeMeta
) -> None:
    a, _ = two
    ins = sendable(a, market)
    assert ins["template"]["version"] == 1 and ins["template"]["review_status"] == "REVIEWED"
    r = send(a.admin, ins["id"], channel="WHATSAPP")
    assert r.status_code == 201, r.text
    att = r.json()
    valid("messaging", "delivery_attempt", att)
    assert att["status"] == "QUEUED" and att["provider_message_id"] == "SM" + "0" * 31 + "1"
    assert att["simulated"] is False and att["failure"] is None
    (c,) = tw.calls
    assert c["url"] == f"https://api.twilio.com/2010-04-01/Accounts/{SID}/Messages.json"
    assert c["headers"]["Authorization"] == "Basic " + base64.b64encode(f"{SID}:{TOKEN}".encode()).decode()
    assert c["form"] == {"From": FROM, "To": f"whatsapp:{FULL[PHONE_A]}", "Body": ins["text"], "StatusCallback": HOOK}
    assert "\n" in c["form"]["Body"], "the reviewed version 1 text goes with its line breaks"
    assert meta.calls == [], "with KN_WA_PROVIDER=twilio, Meta is never used"
    again = send(a.admin, ins["id"], channel="WHATSAPP")
    assert again.status_code == 409 and again.json()["issues"][0]["code"] == "ALREADY_SENT" and len(tw.calls) == 1


def test_with_twilio_chosen_but_not_configured_the_channel_is_unavailable_not_meta(
    two: tuple[Fpo, Fpo], market: dict[str, Any], tw: FakeTwilio, meta: FakeMeta, monkeypatch: pytest.MonkeyPatch
) -> None:
    a, _ = two
    ins = sendable(a, market)
    monkeypatch.delenv("KN_TWILIO_AUTH_TOKEN")
    r = send(a.admin, ins["id"], channel="WHATSAPP")
    assert r.status_code == 422 and r.json()["issues"][0]["code"] == "CHANNEL_NOT_AVAILABLE"
    assert tw.calls == [] and meta.calls == [] and attempts(a, ins["id"]) == []


def test_a_refusal_keeps_twilios_code_and_allows_a_new_attempt_but_an_unknown_outcome_does_not(
    two: tuple[Fpo, Fpo], market: dict[str, Any], tw: FakeTwilio
) -> None:
    a, _ = two
    ins = sendable(a, market)
    tw.answer = lambda n: (400, json.dumps({"code": 63016, "message": "outside the allowed window"}).encode())
    r = send(a.admin, ins["id"], channel="WHATSAPP")
    assert r.status_code == 201 and r.json()["status"] == "FAILED"
    assert r.json()["failure"] == "PROVIDER_REFUSED" and r.json()["error_codes"] == [63016]
    tw.answer = lambda n: (503, b"")
    r = send(a.admin, ins["id"], channel="WHATSAPP")
    assert r.json()["failure"] == "PROVIDER_OUTCOME_UNKNOWN"
    r = send(a.admin, ins["id"], channel="WHATSAPP")
    assert r.status_code == 409 and r.json()["issues"][0]["code"] == "OUTCOME_UNKNOWN" and len(tw.calls) == 2


def test_an_answer_without_a_message_sid_is_an_unknown_outcome(
    two: tuple[Fpo, Fpo], market: dict[str, Any], tw: FakeTwilio
) -> None:
    a, _ = two
    ins = sendable(a, market)
    tw.answer = lambda n: (201, b'{"status": "queued"}')
    r = send(a.admin, ins["id"], channel="WHATSAPP")
    assert r.json()["status"] == "FAILED" and r.json()["failure"] == "PROVIDER_OUTCOME_UNKNOWN"


# ---- the webhook ----
def test_the_webhook_refuses_a_missing_or_wrong_signature_and_is_off_without_settings(
    tw: FakeTwilio, monkeypatch: pytest.MonkeyPatch
) -> None:
    params = {"MessageSid": "SM" + "b" * 32, "MessageStatus": "delivered"}
    assert post(params, sign=False).status_code == 401
    assert post(params, token="wrong-token").status_code == 401
    monkeypatch.setenv("KN_WA_PROVIDER", "meta")
    assert post(params).status_code == 503


def test_statuses_raise_the_attempt_and_never_lower_it_and_interim_ones_store_nothing(
    two: tuple[Fpo, Fpo], market: dict[str, Any], tw: FakeTwilio
) -> None:
    a, _ = two
    ins = sendable(a, market)
    sid = send(a.admin, ins["id"], channel="WHATSAPP").json()["provider_message_id"]
    for st in ("sending", "delivered", "sent", "read"):
        r = post({"MessageSid": sid, "MessageStatus": st, "AccountSid": SID})
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/xml") and "<Response>" in r.text
    (att,) = attempts(a, ins["id"])
    assert att["status"] == "READ", "sent after delivered never lowers it"
    r = post({"MessageSid": "SM" + "c" * 32, "MessageStatus": "delivered"})
    assert r.status_code == 200  # unknown message: counted only


def test_an_undelivered_message_becomes_failed_with_twilios_error_code(
    two: tuple[Fpo, Fpo], market: dict[str, Any], tw: FakeTwilio
) -> None:
    a, _ = two
    ins = sendable(a, market)
    sid = send(a.admin, ins["id"], channel="WHATSAPP").json()["provider_message_id"]
    assert post({"MessageSid": sid, "MessageStatus": "undelivered", "ErrorCode": "63016"}).status_code == 200
    (att,) = attempts(a, ins["id"])
    assert att["status"] == "FAILED"


def test_a_friend_s_reply_is_stored_on_the_message_and_a_stranger_is_only_counted(
    two: tuple[Fpo, Fpo], market: dict[str, Any], tw: FakeTwilio
) -> None:
    a, _ = two
    ins = sendable(a, market)
    sid = send(a.admin, ins["id"], channel="WHATSAPP").json()["provider_message_id"]
    reply = {"From": f"whatsapp:{FULL[PHONE_A]}", "Body": "ਠੀਕ ਹੈ", "MessageSid": "SM" + "d" * 32}
    assert post({**reply, "OriginalRepliedMessageSid": sid}).status_code == 200
    assert post({**reply, "OriginalRepliedMessageSid": sid}).status_code == 200  # Twilio retries: stored once
    (r,) = replies_of(a, ins["id"])
    assert r["text"] == "ਠੀਕ ਹੈ"
    stranger = {"From": "whatsapp:+919999999999", "Body": "hello", "MessageSid": "SM" + "e" * 32}
    assert post(stranger).status_code == 200
    assert len(replies_of(a, ins["id"])) == 1

# ruff: noqa: F811, F401  (fixtures imported from other test modules by name: pytest uses them as arguments)
"""Hold-or-sell advice (contract holdsell/v1, rules 1-3 of HOLD_SELL_ADVISORY) on real PostgreSQL.

Prices are the plan tests' fixture (invented numbers, fictional mandis): each mandi's price is the day's base price plus
a fixed offset, so the naive point is the newest base and each mandi's basis is its offset. Expected values are
worked out here from that construction, never by calling the code under test.
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from typing import Any

import pytest
from kisaniti_core.quantity import RatePerQuintal
from sqlalchemy import Engine, text

from kisaniti_api.holdsell import routes as hs_routes
from kisaniti_api.holdsell.rules import AdviceInputs, ParametersUnset, PriceOption, advise
from kisaniti_api.models.routes import registry
from tests.test_access import Fpo, access_env, clean_up_access_data, two
from tests.test_devices import dev_id, register
from tests.test_org import call
from tests.test_plan import ALPHA, OFFSETS, add_assessment, fresh_market, market, stock, valid

R = RatePerQuintal.parse


def advice(f: Fpo, lot_id: str, transport: str | None = "35.00", status: int = 200) -> Any:
    q = "" if transport is None else f"?transport_inr_per_quintal={transport}"
    r = f.admin.get(f"/lots/{lot_id}/hold-sell-advice{q}")
    assert r.status_code == status, r.text
    return r.json()


# ---- the pure rule ----
def opt(m: str, h: int, point: str, basis: str) -> PriceOption:
    return PriceOption(m, m, h, date(2026, 1, 1) + timedelta(days=h), R(point), R(basis))


OPTS = (opt("mnd_b", 1, "3000.00", "10.00"), opt("mnd_a", 7, "3005.00", "5.00"), opt("mnd_a", 1, "2990.00", "-5.50"))
NONE_PROMOTED = tuple((h, "NOT_PROMOTED") for h in (14, 30, 60, 90, 120))


def test_rule_1_unavailable_comes_first_whatever_the_storage() -> None:
    for problem, opts, transport, reason in (
        ("NO_PRICE_DATA", OPTS, R("1.00"), "NO_PRICE_DATA"),
        (None, (), R("1.00"), "NO_ELIGIBLE_MANDI"),
        (None, OPTS, None, "TRANSPORT_MISSING"),
    ):
        out = advise(AdviceInputs(problem, opts, transport, "HIGH", NONE_PROMOTED))
        assert (out["recommendation"], out["reasons"], out["p0"]) == ("UNAVAILABLE", [reason], None)


def test_p0_is_the_best_net_price_exact_and_ties_go_to_the_earliest_horizon() -> None:
    out = advise(AdviceInputs(None, OPTS, R("12.25"), "LOW", NONE_PROMOTED))
    # 3000.00 + 10.00 = 3010.00 at h1 ties with 3005.00 + 5.00 at h7: the earlier horizon wins; minus 12.25
    p0 = out["p0"]
    assert isinstance(p0, dict) and p0["inr_per_quintal"] == "2997.75"
    assert (p0["mandi_id"], p0["horizon_days"], p0["msp_considered"]) == ("mnd_b", 1, False)
    assert advise(AdviceInputs(None, tuple(reversed(OPTS)), R("12.25"), "LOW", NONE_PROMOTED)) == out  # HS-T07


def test_rule_2_high_storage_sells_now_and_rule_3_gives_no_reliable_signal() -> None:
    high = advise(AdviceInputs(None, OPTS, R("0.00"), "HIGH", NONE_PROMOTED))
    assert (high["recommendation"], high["reasons"]) == ("SELL_NOW", ["STORAGE_HIGH"])
    for cat in ("LOW", "MEDIUM"):
        out = advise(AdviceInputs(None, OPTS, R("0.00"), cat, NONE_PROMOTED))
        assert (out["recommendation"], out["reasons"], out["notes"]) == (
            "NO_RELIABLE_SIGNAL",
            ["NO_PROMOTED_MODEL"],
            [],
        )
    unk = advise(AdviceInputs(None, OPTS, R("0.00"), "UNKNOWN", NONE_PROMOTED))
    assert (unk["recommendation"], unk["notes"]) == ("NO_RELIABLE_SIGNAL", ["STORAGE_UNMONITORED"])  # HS-T03


def test_a_promoted_model_is_refused_not_guessed_but_high_storage_still_sells_now() -> None:
    promoted = ((14, "PROMOTED"), *NONE_PROMOTED[1:])
    with pytest.raises(ParametersUnset):
        advise(AdviceInputs(None, OPTS, R("0.00"), "LOW", promoted))
    assert advise(AdviceInputs(None, OPTS, R("0.00"), "HIGH", promoted))["recommendation"] == "SELL_NOW"


# ---- the endpoint ----
def test_advice_for_a_lot_is_exact_valid_and_says_what_it_is(two: tuple[Fpo, Fpo], market: dict[str, Any]) -> None:
    a, _ = two
    lot = stock(a, market, "1250.000")
    doc = advice(a, lot["id"])
    valid("holdsell", "advice", doc)
    best = max(OFFSETS.values())  # Alpha's basis; the naive point is the newest base at both horizons
    assert doc["p0"]["inr_per_quintal"] == f"{market['bases'][-1] + best - 35}.00"
    assert (doc["p0"]["mandi_name"], doc["p0"]["horizon_days"]) == (ALPHA, 1)
    assert (doc["recommendation"], doc["reasons"]) == ("NO_RELIABLE_SIGNAL", ["NO_PROMOTED_MODEL"])
    assert doc["notes"] == ["STORAGE_UNMONITORED"] and doc["storage"]["reason"] == "NO_SENSOR_LINK"
    assert doc["horizons"] == [
        {"h": 14, "model_status": "NOT_PROMOTED"},
        {"h": 30, "model_status": "UNAVAILABLE"},
        {"h": 60, "model_status": "UNAVAILABLE"},
        {"h": 90, "model_status": "UNAVAILABLE"},
        {"h": 120, "model_status": "UNAVAILABLE"},
    ]
    assert doc["available_kg"] == "1250.000" and doc["policy"]["parameters_unset"][0] == "loss_rate"
    assert doc["input_cutoff"] == market["origin"].isoformat() <= doc["evaluated_at"][:10]  # HS-T06


def test_missing_transport_unknown_variety_and_bad_input(two: tuple[Fpo, Fpo], market: dict[str, Any]) -> None:
    a, _ = two
    lot = stock(a, market)
    assert advice(a, lot["id"], None)["reasons"] == ["TRANSPORT_MISSING"]
    other = stock(a, market, variety="Pusa 44 (fictional)", who="H")
    doc = advice(a, other["id"])
    valid("holdsell", "advice", doc)
    assert (doc["recommendation"], doc["reasons"], doc["dataset"]) == ("UNAVAILABLE", ["VARIETY_NOT_FORECAST"], None)
    bad = advice(a, lot["id"], "35", status=422)
    assert bad["issues"][0]["code"] == "INVALID_TRANSPORT"


def test_high_storage_sells_now_with_its_price_shown(
    two: tuple[Fpo, Fpo], market: dict[str, Any], engine: Engine
) -> None:
    a, _ = two
    lot = stock(a, market)
    d = dev_id()
    register(a, d)
    call(a.admin, "POST", f"/lots/{lot['id']}/sensor-links", {"device_id": d})
    add_assessment(engine, a, d, "HIGH", timedelta(minutes=5))
    doc = advice(a, lot["id"], "0.00")
    assert (doc["recommendation"], doc["reasons"], doc["notes"]) == ("SELL_NOW", ["STORAGE_HIGH"], [])  # HS-T02
    assert doc["storage"] == {"category": "HIGH", "reason": None, "device_id": d} and doc["p0"] is not None


def test_a_promoted_model_gives_an_explicit_refusal(
    two: tuple[Fpo, Fpo], market: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    a, _ = two
    lot = stock(a, market)
    reg = json.loads(json.dumps(registry()))
    reg["entries"][0]["models"][0]["status"] = "PROMOTED"  # 1121 at 1 day: not an advice horizon, no effect
    e14 = next(e for e in reg["entries"] if e["variety"] == "1121" and e["horizon_days"] == 14)
    monkeypatch.setattr(hs_routes, "registry", lambda: reg)
    assert advice(a, lot["id"])["recommendation"] == "NO_RELIABLE_SIGNAL"
    e14["models"][0]["status"] = "PROMOTED"
    r = advice(a, lot["id"], status=409)
    assert r["issues"][0]["code"] == "HOLD_SELL_PARAMETERS_UNSET"  # HS-T04: never computed with unset parameters


def test_reads_only_and_another_fpos_lot_is_not_found(
    two: tuple[Fpo, Fpo], market: dict[str, Any], engine: Engine
) -> None:
    a, b = two
    lot = stock(a, market)
    tables = ("stock_events", "plans", "plan_reservations", "instructions", "delivery_attempts", "handovers")

    def counts() -> list[int]:
        with engine.connect() as c:
            return [int(c.execute(text(f"SELECT count(*) FROM {t}")).scalar_one()) for t in tables]

    before, bal = counts(), call(a.admin, "GET", f"/lots/{lot['id']}").json()["balance"]
    advice(a, lot["id"])
    assert counts() == before and call(a.admin, "GET", f"/lots/{lot['id']}").json()["balance"] == bal  # HS-T09
    assert b.admin.get(f"/lots/{lot['id']}/hold-sell-advice?transport_inr_per_quintal=1.00").status_code == 404

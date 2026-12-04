"""The hold-or-sell rule of holdsell/v1: pure and deterministic, no database or network (design §1, HS-T07).

Rules 1-3 of HOLD_SELL_ADVISORY §4 only (CHAT-59 A1). The five parameters (loss rate, holding cost, money rate,
margin, range limit) are unset, so rules 4-7 are never computed: a PROMOTED horizon is refused explicitly.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from kisaniti_core.quantity import RatePerQuintal

POLICY_VERSION = "HOLDSELL-V1-RULES-1-3"
PARAMETERS_UNSET = ("loss_rate", "holding_cost", "money_rate", "margin", "range_limit")
ADVICE_HORIZONS = (14, 30, 60, 90, 120)  # design §2
NEAR_TERM_HORIZONS = (1, 7)  # P0 is the best net price within these (contract §3, ENGINEERING LEAN)
LABEL = "Information only, not a decision and not a guarantee"


class ParametersUnset(Exception):
    """Rule 3 met a PROMOTED model: rules 4-7 would need the unset parameters, so v1 refuses (CHAT-59)."""


@dataclass(frozen=True, slots=True)
class PriceOption:
    """One near-term way to sell: a mandi, a horizon, the naive forecast point and the mandi's basis."""

    mandi_id: str
    mandi_name: str
    h: int
    target_date: date
    point: RatePerQuintal
    basis: RatePerQuintal


@dataclass(frozen=True, slots=True)
class AdviceInputs:
    price_problem: str | None  # VARIETY_NOT_FORECAST, NO_PRICE_DATA, INSUFFICIENT_HISTORY, or None
    options: tuple[PriceOption, ...]  # eligible mandis x near-term horizons
    transport: RatePerQuintal | None  # one cost for every mandi, as entered; None = not entered
    storage_category: str  # LOW / MEDIUM / HIGH / UNKNOWN (never ranked)
    horizon_status: tuple[tuple[int, str], ...]  # (h, PROMOTED | NOT_PROMOTED | UNAVAILABLE)


def best_net_price(options: tuple[PriceOption, ...], transport: RatePerQuintal) -> dict[str, object]:
    """P0 = max over the options of point + basis - transport, exact in paise; ties go to the earliest horizon, then
    the mandi id, so the result never depends on input order."""
    ordered = sorted(options, key=lambda o: (o.h, o.mandi_id))
    top = max(o.point.units + o.basis.units for o in ordered)
    best = next(o for o in ordered if o.point.units + o.basis.units == top)
    return {
        "inr_per_quintal": RatePerQuintal(best.point.units + best.basis.units - transport.units).to_json(),
        "mandi_id": best.mandi_id,
        "mandi_name": best.mandi_name,
        "horizon_days": best.h,
        "target_date": best.target_date.isoformat(),
        "forecast_point_inr_per_quintal": best.point.to_json(),
        "basis_inr_per_quintal": best.basis.to_json(),
        "transport_inr_per_quintal": transport.to_json(),
        "msp_considered": False,
    }


def advise(i: AdviceInputs) -> dict[str, object]:
    """Recommendation, reasons, notes and P0 by rules 1-3, in this order. Raises ParametersUnset."""
    notes: list[str] = []
    if i.storage_category == "UNKNOWN":
        notes.append("STORAGE_UNMONITORED")  # LOW and MEDIUM runs both stop at rule 3 with the same answer
    # rule 1: P0 must be computable
    problem = i.price_problem
    if problem is None and not i.options:
        problem = "NO_ELIGIBLE_MANDI"
    if problem is None and i.transport is None:
        problem = "TRANSPORT_MISSING"
    if problem is not None:
        return {"recommendation": "UNAVAILABLE", "reasons": [problem], "notes": notes, "p0": None}
    assert i.transport is not None
    p0 = best_net_price(i.options, i.transport)
    # rule 2: storage HIGH -> sell now whatever the prices
    if i.storage_category == "HIGH":
        return {"recommendation": "SELL_NOW", "reasons": ["STORAGE_HIGH"], "notes": notes, "p0": p0}
    # rule 3: only PROMOTED horizons may be used; none -> no reliable signal
    if any(status == "PROMOTED" for _, status in i.horizon_status):
        raise ParametersUnset("a forecast model is promoted; rules 4-7 need parameters that are not set")
    return {"recommendation": "NO_RELIABLE_SIGNAL", "reasons": ["NO_PROMOTED_MODEL"], "notes": notes, "p0": p0}

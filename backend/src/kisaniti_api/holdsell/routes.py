"""GET /api/v1/lots/{lot_id}/hold-sell-advice (holdsell/v1). Reads only; reserves, writes and sends nothing (HS-T09).

Inputs are loaded inside the caller's tenant transaction with the same loaders the plan uses (newest price dataset,
naive forecast, mandi basis, the lot's linked-sensor storage) and the models/v1 registry; the rule is ``rules.advise``.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, FastAPI, Query, Request
from kisaniti_core.errors import ErrorCode
from kisaniti_core.forecast import VARIETIES
from kisaniti_core.quantity import Quantity, RatePerQuintal
from kisaniti_core.timeutil import format_instant
from sqlalchemy import text

from ..access.deps import require, tenant_scope
from ..access.errors import AccessError
from ..access.service import Principal
from ..models.routes import registry
from ..plan.builder import resolve_storage
from ..plan.routes import TRANSPORT_RE, _load, _missing, _read_lots
from .rules import (
    ADVICE_HORIZONS,
    LABEL,
    NEAR_TERM_HORIZONS,
    PARAMETERS_UNSET,
    POLICY_VERSION,
    AdviceInputs,
    ParametersUnset,
    PriceOption,
    advise,
)

router = APIRouter(prefix="/api/v1")
Read = Annotated[Principal, Depends(require("data.read"))]


def horizon_status(variety: str) -> tuple[tuple[int, str], ...]:
    """Per advice horizon: PROMOTED if any model there is promoted, NOT_PROMOTED if tested, else UNAVAILABLE."""
    entries = {e["horizon_days"]: e for e in registry()["entries"] if e["variety"] == variety}
    out = []
    for h in ADVICE_HORIZONS:
        e = entries.get(h)
        if e is None:
            out.append((h, "UNAVAILABLE"))
        elif any(m["status"] == "PROMOTED" for m in e["models"]):
            out.append((h, "PROMOTED"))
        else:
            out.append((h, "NOT_PROMOTED"))
    return tuple(out)


@router.get("/lots/{lot_id}/hold-sell-advice")
def hold_sell_advice(
    lot_id: str,
    request: Request,
    p: Read,
    transport_inr_per_quintal: Annotated[str | None, Query(max_length=12)] = None,
) -> dict[str, Any]:
    transport = None
    if transport_inr_per_quintal is not None:
        if not TRANSPORT_RE.match(transport_inr_per_quintal):
            raise AccessError(
                ErrorCode.VALIDATION_FAILED,
                "transport is rupees per quintal with two decimals, 0.00 to 999999.99",
                "INVALID_TRANSPORT",
                "/transport_inr_per_quintal",
            )
        transport = RatePerQuintal.parse(transport_inr_per_quintal)
    now = datetime.now(UTC)
    with tenant_scope(request, p) as conn:
        lot = conn.execute(
            text("SELECT id, commodity_id, source_variety FROM lots WHERE id = :i"), {"i": lot_id}
        ).first()
        if lot is None:
            raise _missing(request, p, "lots", "id", lot_id, "lot")
        state = next(x for x in _read_lots(conn, p, lot.commodity_id) if x.lot_id == lot_id)
        category, storage_reason = resolve_storage(state.sensor, now)
        variety = lot.source_variety
        problem: str | None = None
        options: list[PriceOption] = []
        dataset: dict[str, Any] | None = None
        cutoff: str | None = None
        if variety not in VARIETIES:
            problem = "VARIETY_NOT_FORECAST"
        else:
            try:
                d = _load(conn, variety)
            except AccessError as e:
                problem = e.issue_code or "NO_PRICE_DATA"
            else:
                dataset = {k: d.dataset[k] for k in ("id", "name", "validation_status")}
                cutoff = max(pt.day for pt in d.points).isoformat()
                if d.commodity_id != lot.commodity_id:
                    problem = "VARIETY_NOT_FORECAST"
                else:
                    naive = {r.h: r for r in d.forecasts["NAIVE"] if r.h in NEAR_TERM_HORIZONS}
                    for b in d.basis:
                        if not b.eligible or b.basis is None:
                            continue
                        for h, r in sorted(naive.items()):
                            options.append(
                                PriceOption(
                                    b.mandi_id, d.mandi_names.get(b.mandi_id, b.mandi_id), h, r.target_date, r.point,
                                    b.basis,
                                )
                            )  # fmt: skip
    statuses = horizon_status(variety) if variety in VARIETIES else tuple((h, "UNAVAILABLE") for h in ADVICE_HORIZONS)
    try:
        result = advise(AdviceInputs(problem, tuple(options), transport, category, statuses))
    except ParametersUnset as e:
        raise AccessError(ErrorCode.CONFLICT, str(e), "HOLD_SELL_PARAMETERS_UNSET") from e
    return {
        "contract": "holdsell.advice/v1",
        "lot_id": lot_id,
        "variety": variety,
        "available_kg": Quantity(state.available_g).to_json(),
        "evaluated_at": format_instant(now),
        "dataset": dataset,
        "input_cutoff": cutoff,
        "p0": result["p0"],
        "storage": {"category": category, "reason": storage_reason, "device_id": state.sensor.device_id},
        "horizons": [{"h": h, "model_status": s} for h, s in statuses],
        "recommendation": result["recommendation"],
        "reasons": result["reasons"],
        "notes": result["notes"],
        "policy": {"version": POLICY_VERSION, "parameters_unset": list(PARAMETERS_UNSET)},
        "label": LABEL,
    }


def install(app: FastAPI) -> None:
    app.include_router(router)

"""Writes a tiny price release with INVENTED numbers, only so that the CI smoke test has a commodity to register lots
against. Never run this against a stack that holds real prices: the release is named as a fixture, but it would still
appear on the prices page. Usage: python3 scripts/make_ci_release.py DIR"""

import csv
import hashlib
import json
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

COLS = [
    "row_id", "source_file", "line_no", "market_raw", "variety_raw", "date", "date_inferred", "arrivals_t",
    "arrivals_shared", "min_price", "max_price", "modal_price", "flags",
]  # fmt: skip


@dataclass(frozen=True)
class Market:
    name: str
    town: str
    price_offset: int
    latitude: str = ""
    longitude: str = ""


CI_MARKETS = (Market("CI Mandi A APMC", "CI", 50), Market("CI Mandi B APMC", "CI", -30), Market("CI Mandi C APMC", "CI", 0))
PRESENTATION_MARKETS = (
    Market("Patiala market", "Patiala", 50, "30.34", "76.39"),
    Market("Ludhiana market", "Ludhiana", -30, "30.90", "75.86"),
    Market("Bathinda market", "Bathinda", 0, "30.21", "74.95"),
)
PRESENTATION_PREFIX = "Presentation price series "


def main(out: Path, *, through: date | None = None) -> None:
    out.mkdir(parents=True, exist_ok=True)
    if through is None:
        markets, start, days = CI_MARKETS, date(2025, 9, 10), 40
        source = "ci.csv"
        label = "CI FIXTURE (invented numbers, not real prices)"
    else:
        markets, days = PRESENTATION_MARKETS, 60
        start = through - timedelta(days=days - 1)
        source = "presentation-series.csv"
        label = f"{PRESENTATION_PREFIX}{through}"
    rows = []
    for day in range(days):
        observed = start + timedelta(days=day)
        base_price = 3000 + day * 5 if through is None else 2800 + observed.timetuple().tm_yday * 2
        for mandi in markets:
            n = len(rows) + 1
            rows.append({
                "row_id": f"{source}:{n}", "source_file": source, "line_no": str(n), "market_raw": mandi.name,
                "variety_raw": "1121", "date": observed.isoformat(),
                "date_inferred": "0", "arrivals_t": "10.000" if through is None else "", "arrivals_shared": "0", "min_price": "",
                "max_price": "", "modal_price": f"{base_price + mandi.price_offset}.00", "flags": "",
            })  # fmt: skip
    with open(out / "observations.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    with open(out / "mandis.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "name",
                "town",
                "state",
                "latitude",
                "longitude",
                "coordinate_source",
            ],
            lineterminator="\n",
        )
        w.writeheader()
        for mandi in markets:
            w.writerow(
                {
                    "name": mandi.name,
                    "town": mandi.town,
                    "state": "Punjab",
                    "latitude": mandi.latitude,
                    "longitude": mandi.longitude,
                    "coordinate_source": "Illustrative town centre" if mandi.latitude else "",
                }
            )
    manifest = {
        "release_name": label,
        "commodity": "Paddy(Basmati)",
        "crop": "PADDY",
        "msp_applies": False,
        "state": "Punjab",
        "rows": len(rows),
        "dated_rows": len(rows),
        "blank_date_rows": 0,
        "flagged_rows": 0,
        "files": {
            n: hashlib.sha256((out / n).read_bytes()).hexdigest()
            for n in ("observations.csv", "mandis.csv")
        },
        "raw_files": {source: {"sha256": "0" * 64, "data_rows": len(rows)}},
        "validation_status": "PENDING_HAND_CHECK",
        "validation_note": "CI fixture: invented numbers" if through is None else "Generated presentation prices; no market reports were used.",
    }
    if through is not None:
        manifest["source_origin"] = "SYNTHETIC"
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8"
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))

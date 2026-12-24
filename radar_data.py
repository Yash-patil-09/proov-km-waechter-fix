# radar_data.py
# Fleet Radar, data layer: turns a fleet table into ranked, explained rows for the web page.
# It reuses the repo's real rules: needs_service() for the 80% rule and analyze.risk_score() for the risk.
import json
import sys
from io import StringIO
from pathlib import Path
from typing import Any

import pandas as pd

from analyze import risk_score
from km_wachter import SERVICE_INTERVAL_KM, WARN_AT_PERCENT, needs_service, wear_percent

HISTORY_FILE = Path(__file__).parent / "fleet_history.csv"
REQUIRED = ["car_id", "odometer_km", "km_since_service", "avg_daily_km"]
WATCH_RISK = 60  # a car the 80% rule does not flag, but with risk >= this, goes on the watch list


def _clean(value: Any) -> Any:
    """Turn pandas/numpy values into plain JSON values (NaN becomes None)."""
    if pd.isna(value):
        return None
    return value.item() if hasattr(value, "item") else value


def _reason(km_since: float | None, daily: float, daily_pct: float) -> str:
    if km_since is None:
        return "No last-service reading: wear is unknown."
    parts = [f"{km_since:,.0f} km since service ({wear_percent(km_since, SERVICE_INTERVAL_KM):.0f}% of the interval)"]
    if daily_pct >= 0.75:
        parts.append(f"heavy use: {daily:.0f} km/day")
    return "; ".join(parts)


def build_radar(df: pd.DataFrame) -> dict[str, Any]:
    """Return {"cars": [...], "summary": {...}} for a fleet table, riskiest car first."""
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Missing column(s): {', '.join(missing)}. Needed: {', '.join(REQUIRED)}")
    not_numbers = [c for c in REQUIRED[1:] if not pd.api.types.is_numeric_dtype(df[c])]
    if not_numbers:
        raise ValueError(f"Column(s) must hold numbers only: {', '.join(not_numbers)}")
    df = df.reset_index(drop=True)
    risk = risk_score(df)
    daily_pct = df.avg_daily_km.rank(pct=True)
    has_outcome = "broke_down" in df.columns

    cars = []
    for i, row in df.iterrows():
        km_since = _clean(row.km_since_service)
        car = {"id": row.car_id, "odometer": row.odometer_km,
               "last_service_km": None if km_since is None else row.odometer_km - km_since}
        due = needs_service(car)          # the real 80% rule
        risk_i = _clean(risk[i])
        if km_since is None:
            status = "no_reading"
        elif due:
            status = "due"
        elif risk_i is not None and risk_i >= WATCH_RISK:
            status = "watch"
        else:
            status = "ok"
        cars.append({
            "car_id": row.car_id,
            "status": status,
            "risk": risk_i,
            "km_since_service": km_since,
            "wear_percent": None if km_since is None else round(wear_percent(km_since, SERVICE_INTERVAL_KM), 1),
            "avg_daily_km": _clean(row.avg_daily_km),
            "reason": _reason(km_since, row.avg_daily_km, daily_pct[i]),
            "data_issue": km_since is not None and km_since > row.odometer_km,
            "broke_down": int(row.broke_down) if has_outcome and not pd.isna(row.broke_down) else None,
        })
    cars.sort(key=lambda c: (c["risk"] is None, -(c["risk"] or 0)))

    def count(status: str) -> int:
        return sum(c["status"] == status for c in cars)

    summary: dict[str, Any] = {
        "cars": len(cars), "due": count("due"), "watch": count("watch"), "ok": count("ok"),
        "no_reading": count("no_reading"), "data_issues": sum(c["data_issue"] for c in cars),
        "warn_at_percent": WARN_AT_PERCENT, "watch_risk": WATCH_RISK, "backtest": None,
    }
    if has_outcome:
        def group(status: str) -> dict[str, Any]:
            g = [c for c in cars if c["status"] == status and c["broke_down"] is not None]
            broke = sum(c["broke_down"] for c in g)
            return {"cars": len(g), "broke_down": broke, "rate": round(broke / len(g), 2) if g else None}
        summary["backtest"] = {"due": group("due"), "watch": group("watch"), "ok": group("ok")}
    return {"cars": cars, "summary": summary}


def load_csv_text(text: str) -> dict[str, Any]:
    """Build the radar from CSV text (what the web page uploads)."""
    return build_radar(pd.read_csv(StringIO(text)))


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else HISTORY_FILE
    radar = build_radar(pd.read_csv(path))
    print(json.dumps(radar["summary"], indent=2))
    print("\nTop 8 riskiest cars:")
    for c in radar["cars"][:8]:
        print(f"  {c['car_id']}  risk {c['risk']:>5}  {c['status']:<6}  {c['reason']}")
    print("\nTop 5 WATCH cars (the 80% rule would not flag these):")
    for c in [c for c in radar["cars"] if c["status"] == "watch"][:5]:
        print(f"  {c['car_id']}  risk {c['risk']:>5}  {c['reason']}")

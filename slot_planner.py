# slot_planner.py
# Slot Planner: turns the Fleet Radar ranking into a workshop week.
#   python slot_planner.py 12      # plan 12 service slots for this week using fleet_history.csv
import sys
from typing import Any

import pandas as pd

from radar_data import HISTORY_FILE, build_radar

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]


def _history_rates(summary: dict[str, Any], cars: list[dict[str, Any]]) -> dict[str, float] | None:
    """Breakdown rate per status from the file's own history (None if the file has no outcomes)."""
    if summary["backtest"] is None:
        return None
    rates = {}
    for status in ("due", "watch"):
        group = [c for c in cars if c["status"] == status and c["broke_down"] is not None]
        rates[status] = sum(c["broke_down"] for c in group) / len(group) if group else 0.0
    return rates


def plan_week(radar: dict[str, Any], slots: int) -> dict[str, Any]:
    """Give the available service slots to the riskiest flagged cars, riskiest first (Monday first).

    Only cars that are Due (80% rule) or on Watch are eligible: an OK car or a car with no reading
    never takes a slot. "expected" is what the file's history says would break down if left alone.
    """
    if slots < 0:
        raise ValueError("slots must be 0 or more")
    cars = radar["cars"]                                    # already sorted riskiest first
    eligible = [c for c in cars if c["status"] in ("due", "watch")]
    chosen, left_out = eligible[:slots], eligible[slots:]
    base, extra = divmod(len(chosen), len(DAYS))            # spread the booked cars evenly: 3,3,2,2,2
    week, start = [], 0
    for i, day in enumerate(DAYS):
        size = base + (1 if i < extra else 0)
        week.append({"day": day, "cars": [{k: c[k] for k in ("car_id", "status", "risk", "reason")}
                                          for c in chosen[start:start + size]]})
        start += size

    rates = _history_rates(radar["summary"], cars)
    expected = None
    if rates is not None:
        expected = {
            "chosen": round(sum(rates[c["status"]] for c in chosen), 1),
            "left_out": round(sum(rates[c["status"]] for c in left_out), 1),
        }
    return {
        "slots": slots,
        "eligible": len(eligible),
        "booked": len(chosen),
        "unused_slots": slots - len(chosen),
        "left_out": len(left_out),
        "week": week,
        "expected": expected,
    }


if __name__ == "__main__":
    slots = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    plan = plan_week(build_radar(pd.read_csv(HISTORY_FILE)), slots)
    print(f"{plan['booked']} of {plan['slots']} slots booked; {plan['left_out']} flagged cars wait for next week "
          f"({plan['eligible']} flagged in total).")
    for day in plan["week"]:
        ids = ", ".join(f"{c['car_id']}({c['status'][0].upper()})" for c in day["cars"]) or "-"
        print(f"  {day['day']}: {ids}")
    if plan["expected"]:
        print(f"History says, if left alone: ~{plan['expected']['chosen']} of the booked cars would break down, "
              f"~{plan['expected']['left_out']} of those left out.")

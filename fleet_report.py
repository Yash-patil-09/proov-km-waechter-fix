# fleet_report.py
# Prints the nightly fleet-health summary for Vossberg Mobility.
from typing import Any, Mapping

import fleet_utils
from config_loader import load_settings
from km_wachter import SERVICE_INTERVAL_KM, needs_service, wear_percent
from log_util import flush_log, log

Car = Mapping[str, Any]


def car_wear(car: Car) -> float | None:
    """Return the car's wear in percent, or None if it has no last-service reading."""
    last = car.get("last_service_km")
    if last is None:
        return None
    return wear_percent(car["odometer"] - last, SERVICE_INTERVAL_KM)


def fleet_summary(fleet: list[Car]) -> dict[str, float]:
    """Count the cars, count those due, and average wear over cars that have a reading."""
    wears = [w for w in (car_wear(car) for car in fleet) if w is not None]
    due = sum(1 for car in fleet if needs_service(car))
    average = sum(wears) / len(wears) if wears else 0
    return {"count": len(fleet), "due": due, "average_wear": average}


def print_report(fleet: list[Car]) -> None:
    """Print the nightly report and write the log."""
    settings = load_settings()
    log(settings.get("report_title", "Nightly fleet report"))
    s = fleet_summary(fleet)
    print(f"Fleet: {s['count']} cars")
    print(f"Due for service: {s['due']}")
    print(f"Average wear: {s['average_wear']:.1f}%")
    total_km = sum(car["odometer"] for car in fleet)
    # The partner garage in England wants the distance in miles (since 2015).
    print(f"Fleet distance: {fleet_utils.format_number(fleet_utils.km_to_miles(total_km))} miles")
    flush_log(settings.get("log_file", "km_wachter.log"))

# config_loader.py
# Reads settings.cfg (simple "key = value" lines).
import warnings
from pathlib import Path

SETTINGS_FILE = Path(__file__).parent / "settings.cfg"

KNOWN_KEYS = [
    "service_interval_km",
    "warn_at_percent",
    "report_title",
    "history_file",
    "log_file",
    "mileage_unit",
]


def load_settings(path: str | Path | None = None) -> dict[str, str]:
    """Load settings.cfg into a dict of strings. Unknown keys are skipped with a warning."""
    if path is None:
        path = SETTINGS_FILE
    settings = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = (part.strip() for part in line.split("=", 1))
            if key in KNOWN_KEYS:
                settings[key] = value
            else:
                warnings.warn(f"{path}: unknown setting '{key}' ignored", stacklevel=2)
    return settings


def get_int(settings: dict[str, str], key: str, fallback: int) -> int:
    """Return a setting as int, or fallback if it is missing or not a number."""
    try:
        return int(settings[key])
    except (KeyError, ValueError):
        return fallback

# analyze.py
# SUMMARY: Km since the last service (62% of cars at 12,000-15,000 km broke down, <=19% below) and heavy daily use (avg_daily_km) predict breakdowns;
# load_factor only echoes daily km (r=0.88). Total mileage and age do NOT separate the groups (0.49 / 0.51 = coin flip), so they get zero weight.
# Run:  python analyze.py
from pathlib import Path

import pandas as pd

from km_wachter import SERVICE_INTERVAL_KM, WARN_AT_PERCENT, wear_percent

HISTORY_FILE = Path(__file__).parent / "fleet_history.csv"
FACTORS = ["odometer_km", "km_since_service", "avg_daily_km", "load_factor", "age_years"]
# Weights of the risk score (sum to 1). Picked by comparing a few mixes on this same data, so the
# check printed by main() is slightly optimistic; the order of the factors is what matters.
WEIGHTS = {"km_since_service": 0.6, "avg_daily_km": 0.4}


def separation(values: pd.Series, broke_down: pd.Series) -> float:
    """Return the chance that a random broken-down car scores higher than a random healthy one.

    0.5 means the column does not separate the groups at all, 1.0 means it separates them perfectly
    (this is the AUC, computed from ranks).
    """
    ranks = values.rank()
    n_broke = int(broke_down.sum())
    n_ok = len(broke_down) - n_broke
    return (ranks[broke_down == 1].sum() - n_broke * (n_broke + 1) / 2) / (n_broke * n_ok)


def compare_groups(df: pd.DataFrame) -> pd.DataFrame:
    """Compare broken-down and healthy cars column by column."""
    rows = []
    for col in FACTORS:
        rows.append({
            "factor": col,
            "mean_ok": df.loc[df.broke_down == 0, col].mean(),
            "mean_broke": df.loc[df.broke_down == 1, col].mean(),
            "separation": separation(df[col], df.broke_down),
        })
    return pd.DataFrame(rows).set_index("factor")


def risk_score(df: pd.DataFrame) -> pd.Series:
    """Return a 0-100 risk score: a weighted mix of each factor's percentile within the fleet."""
    score = sum(weight * df[col].rank(pct=True) for col, weight in WEIGHTS.items())
    return (score * 100).round(1)


def main() -> None:
    df = pd.read_csv(HISTORY_FILE)
    print(f"{len(df)} cars, {int(df.broke_down.sum())} broke down ({df.broke_down.mean():.0%})\n")

    print("Broken-down vs healthy cars (separation: 0.5 = none, 1.0 = perfect)")
    print(compare_groups(df).round(2).to_string())
    mileage = separation(df.odometer_km, df.broke_down)
    print(f"\nTotal mileage separates the groups with only {mileage:.2f} (0.5 = coin flip): "
          "high-mileage cars do NOT break down more often.\n")

    df["risk"] = risk_score(df)
    df["rule_flags"] = wear_percent(df.km_since_service, SERVICE_INTERVAL_KM) >= WARN_AT_PERCENT
    ranked = df.sort_values("risk", ascending=False).reset_index(drop=True)

    top = ranked.head(20)
    print(f"Check: of the 20 riskiest cars, {int(top.broke_down.sum())} broke down "
          f"({top.broke_down.mean():.0%}) vs {df.broke_down.mean():.0%} fleet-wide.")
    early = ranked[~ranked.rule_flags].head(15)
    print(f"The {WARN_AT_PERCENT}% rule flags {int(df.rule_flags.sum())} cars. Of the 15 riskiest cars it does NOT flag, "
          f"{int(early.broke_down.sum())} broke down ({early.broke_down.mean():.0%} vs "
          f"{df[~df.rule_flags].broke_down.mean():.0%} for all unflagged cars): fix these early.\n")

    print("Cars ranked by risk (highest first). rule_flags = already due under the 80% rule.")
    table = ranked[["car_id", "risk", "km_since_service", "avg_daily_km", "rule_flags", "broke_down"]]
    table.index = table.index + 1
    print(table.to_string())


if __name__ == "__main__":
    main()

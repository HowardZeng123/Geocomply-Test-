"""Distance and implied speed between consecutive transactions of a customer."""
from __future__ import annotations

import math

import pandas as pd

from quality import has_valid_location

EARTH_RADIUS_KM = 6371.0
# A commercial jet cruises at ~900 km/h. Above this, the two transactions cannot
# both have been made in person by the same traveller (door-to-door is slower still).
MAX_PLAUSIBLE_KMH = 900


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def add_velocity(tx: pd.DataFrame) -> pd.DataFrame:
    """For each transaction, compare with the customer's previous transaction
    that has a VALID location (invalid coordinates are skipped, not used).

    Adds: prev_tx, km_from_prev, hours_from_prev, kmh_from_prev, impossible_travel.
    """
    out = tx.sort_values(["customer", "time"]).copy()
    cols = {c: [] for c in ["prev_tx", "km_from_prev", "hours_from_prev", "kmh_from_prev"]}
    last_valid: dict[str, pd.Series] = {}
    for _, row in out.iterrows():
        prev = last_valid.get(row["customer"])
        valid = has_valid_location(row)
        if prev is None or not valid:
            for c in cols:
                cols[c].append(None)
        else:
            km = haversine_km(prev["latitude"], prev["longitude"], row["latitude"], row["longitude"])
            hours = (row["time"] - prev["time"]).total_seconds() / 3600
            cols["prev_tx"].append(int(prev["tx_id"]))
            cols["km_from_prev"].append(round(km, 1))
            cols["hours_from_prev"].append(round(hours, 2))
            cols["kmh_from_prev"].append(round(km / hours, 1) if hours > 0 else float("inf"))
        if valid:
            last_valid[row["customer"]] = row
    for c, v in cols.items():
        out[c] = v
    out["prev_tx"] = out["prev_tx"].astype("Int64")
    out["impossible_travel"] = out["kmh_from_prev"].apply(
        lambda s: bool(s is not None and not pd.isna(s) and s > MAX_PLAUSIBLE_KMH)
    )
    return out.sort_values("tx_id")

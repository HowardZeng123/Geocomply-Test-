"""Part 2: rule metrics under review capacity, the two rules replayed on the
Part 1 data, and one new signal (one device on several accounts).

Run from the repo root:  python src/part2.py
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from part1 import DATA, load

DAILY_TX, DAILY_FRAUD, CAPACITY = 50_000, 200, 300


# ---------------------------------------------------------------- rule metrics
def rule_metrics(flagged: int, true_pos: int, total_fraud: int = DAILY_FRAUD,
                 capacity: int = CAPACITY) -> dict:
    """Precision / recall of a rule, and what analysts actually catch when they
    can only review `capacity` alerts a day (alerts picked at random, i.e. the
    rule gives no ranking)."""
    precision = true_pos / flagged
    recall = true_pos / total_fraud
    reviewed = min(flagged, capacity)
    caught = reviewed * precision
    return {
        "flagged": flagged, "true_pos": true_pos,
        "precision": round(precision, 3), "recall": round(recall, 3),
        "reviewed": reviewed, "fraud_caught_per_day": round(caught, 1),
        "effective_recall": round(caught / total_fraud, 3),
        "spare_capacity": capacity - reviewed,
    }


def both_rules_bounds() -> dict:
    """Union of A and B, overlap unknown. Overlap can be 0..90 fraud and
    0..250 alerts. Report the range of the union's recall."""
    lo = max(150, 90) / DAILY_FRAUD          # B's frauds all inside A
    hi = min(150 + 90, DAILY_FRAUD) / DAILY_FRAUD  # no overlap
    return {"union_recall_min": lo, "union_recall_max": hi,
            "union_alerts_min": 1500, "union_alerts_max": 1750}


# ------------------------------------------------- replay the rules on Part 1
def rule_a(df: pd.DataFrame) -> pd.Series:
    """IP country differs from GPS country (countries hand-labelled, see
    data/geo_labels_manual.csv). INVALID / OCEAN count as 'differs'."""
    return pd.Series((df["gps_country"] != df["ip_country"]).values, index=df["tx_id"])


def rule_b(df: pd.DataFrame) -> pd.Series:
    """New device + first purchase at this vendor + amount > 3x the customer's
    average of PREVIOUS transactions (no look-ahead)."""
    df = df.sort_values(["customer", "time"])
    flags = {}
    for _, g in df.groupby("customer"):
        seen_dev, seen_vendor, amounts = set(), set(), []
        usual = g["usual_device"].iloc[0]
        seen_dev.add(usual)
        for _, r in g.iterrows():
            avg = sum(amounts) / len(amounts) if amounts else None
            flags[r["tx_id"]] = bool(
                r["device_id"] not in seen_dev
                and r["vendor"] not in seen_vendor
                and avg is not None and r["amount_vnd"] > 3 * avg
            )
            seen_dev.add(r["device_id"])
            seen_vendor.add(r["vendor"])
            amounts.append(r["amount_vnd"])
    return pd.Series(flags)


# ----------------------------------------------------------- the new signal
def cross_account_device(df: pd.DataFrame, key: str = "device_id",
                         window_days: float = 30) -> pd.Series:
    """Series indexed by tx_id. True if the same device (or any `key`, e.g. ip_address) was used by a
    DIFFERENT customer in the `window_days` before this transaction.
    Uses only the past, so it can run in real time."""
    df = df.sort_values("time")
    out = {}
    for _, r in df.iterrows():
        past = df[(df["time"] < r["time"])
                  & (df["time"] >= r["time"] - pd.Timedelta(days=window_days))
                  & (df[key] == r[key])
                  & (df["customer"] != r["customer"])]
        out[r["tx_id"]] = not past.empty
    return pd.Series(out)


def load_with_labels() -> pd.DataFrame:
    tx, cust = load()
    df = tx.merge(cust[["customer", "usual_device"]], on="customer")
    labels = pd.read_csv(DATA / "geo_labels_manual.csv")
    return df.merge(labels[["tx_id", "gps_country", "ip_country"]], on="tx_id")


def main() -> None:
    print("== Rule metrics with 300 reviews/day ==")
    m = pd.DataFrame({"A": rule_metrics(1500, 150), "B": rule_metrics(250, 90)})
    print(m.to_string())
    print("\nBoth rules, overlap unknown:", both_rules_bounds())

    df = load_with_labels()
    # every rule returns a Series indexed by tx_id; map by id, never by position
    df["rule_A"] = df["tx_id"].map(rule_a(df))
    df["rule_B"] = df["tx_id"].map(rule_b(df))
    df["new_device_on_other_account"] = df["tx_id"].map(cross_account_device(df))
    df["ip_on_other_account"] = df["tx_id"].map(cross_account_device(df, key="ip_address"))
    cols = ["tx_id", "customer", "time_gmt7", "amount_vnd", "vendor", "gps_country",
            "ip_country", "rule_A", "rule_B", "new_device_on_other_account", "ip_on_other_account"]
    print("\n== Rules replayed on the Part 1 transactions ==")
    print(df.sort_values("tx_id")[cols].to_string(index=False))
    out = Path(__file__).resolve().parents[1] / "outputs"
    out.mkdir(exist_ok=True)
    df.sort_values("tx_id")[cols].to_csv(out / "part2_rules_replay.csv", index=False)


if __name__ == "__main__":
    main()

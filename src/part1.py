"""Part 1: data-quality flags, distance / implied speed, and shared devices.

Run from the repo root:  python src/part1.py
Writes outputs/part1_transactions.csv and outputs/shared_devices.csv and prints both.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from geo import add_velocity, haversine_km
from quality import check_row, device_format

ROOT = Path(__file__).resolve().parents[1]
DATA, OUT = ROOT / "data", ROOT / "outputs"


def load(tx_path: Path = DATA / "transactions.csv", cust_path: Path = DATA / "customers.csv"):
    tx = pd.read_csv(tx_path, dtype={"ip_address": str, "device_id": str})
    tx["time"] = pd.to_datetime(tx["time_gmt7"])  # all times are GMT+7, as stated in the case
    cust = pd.read_csv(cust_path)
    return tx, cust


def enrich(tx: pd.DataFrame, cust: pd.DataFrame) -> pd.DataFrame:
    df = tx.merge(cust[["customer", "home_lat", "home_lon", "usual_device"]], on="customer", how="left")
    df["dq_issues"] = df.apply(lambda r: "; ".join(check_row(r)), axis=1)
    df["device_format"] = df["device_id"].map(device_format)
    df["usual_device"] = df["device_id"] == df["usual_device"]
    df["km_from_home"] = df.apply(
        lambda r: round(haversine_km(r.home_lat, r.home_lon, r.latitude, r.longitude), 0)
        if -90 <= r.latitude <= 90 else None, axis=1)
    df = add_velocity(df)
    return df.drop(columns=["home_lat", "home_lon"])


SHARED_DEVICES_SQL = """
SELECT device_id,
       COUNT(DISTINCT customer)                          AS n_customers,
       GROUP_CONCAT(DISTINCT customer)                   AS customers,
       COUNT(*)                                          AS n_tx,
       MIN(time_gmt7)                                    AS first_seen,
       MAX(time_gmt7)                                    AS last_seen
FROM transactions
GROUP BY device_id
HAVING COUNT(DISTINCT customer) > 1
ORDER BY n_customers DESC, n_tx DESC;
"""

# Same question for IPs and /24 subnets: weaker evidence, but worth listing.
SHARED_IP_SQL = """
SELECT ip_address, COUNT(DISTINCT customer) AS n_customers,
       GROUP_CONCAT(DISTINCT customer) AS customers, GROUP_CONCAT(tx_id) AS tx_ids
FROM transactions GROUP BY ip_address HAVING COUNT(DISTINCT customer) > 1;
"""

SHARED_SUBNET_SQL = """
SELECT ip_prefix24 || '.x' AS subnet, COUNT(DISTINCT customer) AS n_customers,
       GROUP_CONCAT(DISTINCT customer) AS customers, GROUP_CONCAT(tx_id) AS tx_ids
FROM transactions GROUP BY ip_prefix24 HAVING COUNT(DISTINCT customer) > 1 OR COUNT(*) > 2
ORDER BY n_customers DESC;
"""


def shared(tx: pd.DataFrame, sql: str) -> pd.DataFrame:
    con = sqlite3.connect(":memory:")
    t = tx.drop(columns=["time"]).copy()
    # /24 prefix as text; works even for the invalid IP in #9 (keeps first 3 octets)
    t["ip_prefix24"] = t["ip_address"].str.rsplit(".", n=1).str[0]
    t.to_sql("transactions", con, index=False)
    return pd.read_sql_query(sql, con)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    tx, cust = load()
    df = enrich(tx, cust)
    cols = ["tx_id", "customer", "time_gmt7", "amount_vnd", "vendor", "usual_device",
            "device_format", "km_from_home", "prev_tx", "km_from_prev", "hours_from_prev",
            "kmh_from_prev", "impossible_travel", "dq_issues"]
    df[cols].to_csv(OUT / "part1_transactions.csv", index=False)
    devices = shared(tx, SHARED_DEVICES_SQL)
    ips = shared(tx, SHARED_IP_SQL)
    devices.to_csv(OUT / "shared_devices.csv", index=False)
    ips.to_csv(OUT / "shared_ips.csv", index=False)
    subnets = shared(tx, SHARED_SUBNET_SQL)

    with pd.option_context("display.width", 250, "display.max_columns", None,
                           "display.max_colwidth", 70):
        print("== Transactions: data quality, distance, implied speed ==")
        print(df[cols].to_string(index=False))
        print("\n== Devices used by more than one customer (SQL) ==")
        print(devices.to_string(index=False))
        print("\n== IPs used by more than one customer (SQL) ==")
        print(ips.to_string(index=False))
        print("\n== /24 subnets shared across customers or used > 2 times ==")
        print(subnets.to_string(index=False))


if __name__ == "__main__":
    main()

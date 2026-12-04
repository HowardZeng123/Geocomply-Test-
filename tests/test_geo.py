import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from geo import add_velocity, haversine_km  # noqa: E402


class HaversineTests(unittest.TestCase):
    def test_same_point_is_zero(self):
        self.assertAlmostEqual(haversine_km(10, 106, 10, 106), 0.0)

    def test_hcmc_to_hanoi_about_1140_km(self):
        d = haversine_km(10.7769, 106.7009, 21.0285, 105.8542)
        self.assertTrue(1100 < d < 1180, d)


class VelocityTests(unittest.TestCase):
    def _tx(self, rows):
        df = pd.DataFrame(rows, columns=["tx_id", "customer", "time", "latitude", "longitude"])
        df["time"] = pd.to_datetime(df["time"])
        return df

    def test_invalid_location_is_skipped_not_used(self):
        df = self._tx([
            (1, "A", "2020-09-01 00:00", 10.0, 106.0),
            (2, "A", "2020-09-01 01:00", -92.0, 0.0),   # invalid latitude
            (3, "A", "2020-09-01 02:00", 10.0, 106.0),
        ]).pipe(add_velocity).set_index("tx_id")
        self.assertTrue(pd.isna(df.loc[2, "km_from_prev"]))
        self.assertEqual(df.loc[3, "prev_tx"], 1)       # compares with #1, not #2
        self.assertFalse(df.loc[3, "impossible_travel"])

    def test_impossible_travel_flag(self):
        df = self._tx([
            (1, "A", "2020-09-01 00:00", 10.77, 106.70),     # HCMC
            (2, "A", "2020-09-01 02:00", 38.90, -77.04),     # Washington 2 h later
        ]).pipe(add_velocity).set_index("tx_id")
        self.assertTrue(df.loc[2, "impossible_travel"])

    def test_customers_are_not_mixed(self):
        df = self._tx([
            (1, "A", "2020-09-01 00:00", 10.77, 106.70),
            (2, "B", "2020-09-01 00:10", 38.90, -77.04),
        ]).pipe(add_velocity).set_index("tx_id")
        self.assertTrue(pd.isna(df.loc[2, "km_from_prev"]))


if __name__ == "__main__":
    unittest.main()

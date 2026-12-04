import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from part2 import cross_account_device, load_with_labels, rule_b, rule_metrics  # noqa: E402


def _df(rows):
    df = pd.DataFrame(rows, columns=["tx_id", "customer", "time", "device_id"])
    df["time"] = pd.to_datetime(df["time"])
    return df


class MetricsTests(unittest.TestCase):
    def test_rule_a_is_capacity_limited(self):
        m = rule_metrics(1500, 150)
        self.assertAlmostEqual(m["precision"], 0.10)
        self.assertAlmostEqual(m["recall"], 0.75)
        self.assertAlmostEqual(m["fraud_caught_per_day"], 30.0)

    def test_rule_b_fits_capacity(self):
        m = rule_metrics(250, 90)
        self.assertEqual(m["spare_capacity"], 50)
        self.assertAlmostEqual(m["fraud_caught_per_day"], 90.0)


class CrossAccountDeviceTests(unittest.TestCase):
    def test_flags_second_account_only(self):
        s = cross_account_device(_df([
            (1, "A", "2020-09-01 10:00", "dev1"),
            (2, "B", "2020-09-02 10:00", "dev1"),
        ]))
        self.assertFalse(s[1])
        self.assertTrue(s[2])

    def test_same_customer_reuse_is_not_flagged(self):
        s = cross_account_device(_df([
            (1, "A", "2020-09-01 10:00", "dev1"),
            (2, "A", "2020-09-02 10:00", "dev1"),
        ]))
        self.assertFalse(s.any())

    def test_outside_window_not_flagged(self):
        s = cross_account_device(_df([
            (1, "A", "2020-07-01 10:00", "dev1"),
            (2, "B", "2020-09-01 10:00", "dev1"),
        ]), window_days=30)
        self.assertFalse(s[2])

    def test_on_case_data_flags_lan_before_the_big_purchase(self):
        df = load_with_labels()
        s = cross_account_device(df)
        self.assertEqual(sorted(s[s].index), [8, 17, 18, 19, 20])


class RuleBTests(unittest.TestCase):
    def test_rule_b_misses_every_case_transaction(self):
        # Fraud inflates the average (Thao) and card testing "warms up" the
        # device before the big purchase (Lan #20), so B fires on nothing.
        df = load_with_labels()
        self.assertFalse(rule_b(df).any())


if __name__ == "__main__":
    unittest.main()

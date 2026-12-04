import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from quality import check_device, check_ip, check_lat_lon, check_row, device_format  # noqa: E402


class LatLonTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(check_lat_lon(10.77, 106.70), [])

    def test_latitude_out_of_range_tx7(self):
        issues = check_lat_lon(-92.253425, -12.568422)
        self.assertTrue(any(i.startswith("INVALID") for i in issues))

    def test_longitude_out_of_range(self):
        self.assertTrue(check_lat_lon(10, 181))

    def test_boundaries_are_valid(self):
        self.assertEqual(check_lat_lon(90, -180), [])

    def test_not_numeric(self):
        self.assertTrue(check_lat_lon("abc", 1)[0].startswith("INVALID"))


class IpTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(check_ip("156.33.241.5"), [])

    def test_octet_above_255_tx9(self):
        self.assertTrue(check_ip("156.33.341.9")[0].startswith("INVALID"))

    def test_network_address_is_warning_not_invalid_tx3(self):
        issues = check_ip("13.32.32.0")
        self.assertEqual(len(issues), 1)
        self.assertTrue(issues[0].startswith("WARN"))


class DeviceTests(unittest.TestCase):
    def test_mac(self):
        self.assertEqual(device_format("A8:20:66:58:8D:41"), "mac")

    def test_good_uuid_tx7(self):
        self.assertEqual(device_format("86310E68-9C9A-437E-9EA7-58CCD3DEB168"), "uuid")

    def test_malformed_uuid_tx5_tx9(self):
        self.assertTrue(check_device("BE084451-3CC0-46FB-8CCEF29D2C48B68D"))
        self.assertTrue(check_device("E892B60A05EB-4F56-9C1DAE6C08FF1E55"))


class RowTests(unittest.TestCase):
    def test_clean_row_has_no_issues(self):
        row = dict(latitude=21.0285, longitude=105.8542, ip_address="14.162.5.77",
                   device_id="D8:BB:2C:71:0E:5A", amount_vnd=85000)
        self.assertEqual(check_row(row), [])

    def test_negative_amount(self):
        row = dict(latitude=0.1, longitude=0.1, ip_address="1.1.1.1",
                   device_id="D8:BB:2C:71:0E:5A", amount_vnd=-5)
        self.assertIn("INVALID: amount must be positive", check_row(row))


if __name__ == "__main__":
    unittest.main()

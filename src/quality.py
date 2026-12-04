"""Data-quality checks for the transaction table.

Each check returns a list of issue strings for one value; an empty list means
the value looks fine. Two levels:
  INVALID  - the value cannot be true (lat outside [-90, 90], IP octet > 255).
             Do not use it for distance / speed.
  WARN     - the value is possible but suspicious or not in the expected format
             (malformed UUID, network address .0, mixed device-ID formats).
             Keep using it, but tell the analyst.
"""
from __future__ import annotations

import ipaddress
import re

MAC_RE = re.compile(r"^([0-9A-F]{2}:){5}[0-9A-F]{2}$", re.IGNORECASE)
UUID_RE = re.compile(
    r"^[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}$", re.IGNORECASE
)


def check_lat_lon(lat, lon) -> list[str]:
    issues = []
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return ["INVALID: latitude/longitude not numeric"]
    if not -90 <= lat <= 90:
        issues.append(f"INVALID: latitude {lat} outside [-90, 90]")
    if not -180 <= lon <= 180:
        issues.append(f"INVALID: longitude {lon} outside [-180, 180]")
    if lat == 0 and lon == 0:
        issues.append("WARN: (0, 0) is a common default for missing GPS")
    return issues


def check_ip(ip) -> list[str]:
    ip = str(ip).strip()
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return [f"INVALID: '{ip}' is not a valid IP address"]
    issues = []
    if addr.version == 4 and ip.endswith(".0"):
        issues.append("WARN: ends in .0 (usually a network address, not a client)")
    if addr.is_private or addr.is_loopback or addr.is_reserved:
        issues.append("WARN: private/reserved address, cannot be geolocated")
    return issues


def device_format(device_id) -> str:
    d = str(device_id).strip()
    if MAC_RE.match(d):
        return "mac"
    if UUID_RE.match(d):
        return "uuid"
    return "unknown"


def check_device(device_id) -> list[str]:
    fmt = device_format(device_id)
    if fmt == "unknown":
        return [f"WARN: device id '{device_id}' is neither a MAC nor a well-formed UUID"]
    return []


def check_row(row) -> list[str]:
    """All issues for one transaction row (dict-like)."""
    issues = []
    issues += check_lat_lon(row["latitude"], row["longitude"])
    issues += [f"ip {m}" for m in check_ip(row["ip_address"])]
    issues += check_device(row["device_id"])
    try:
        if float(row["amount_vnd"]) <= 0:
            issues.append("INVALID: amount must be positive")
    except (TypeError, ValueError):
        issues.append("INVALID: amount not numeric")
    return issues


def has_valid_location(row) -> bool:
    return not any(i.startswith("INVALID") for i in check_lat_lon(row["latitude"], row["longitude"]))

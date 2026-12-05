"""Finds where this PC is, for the "Detect my location" button.

Two sources, tried in this order, and only when the button is pressed:
  1. Windows Location (the PC's own location service: GPS or Wi-Fi). Nothing is sent by this plugin.
  2. An approximate lookup by IP address (https://ipwho.is): the one place the plugin uses the
     network. It sends no data except the request itself; the answer is a city and its coordinates.

Both are matched with the built-in city list, so the result is usually a named city with the
calculation method that country follows.
"""

import json
import math
import subprocess
import sys
import time
import urllib.request

import places

_NO_WINDOW = 0x08000000
NEAR_KM = 35            # a built-in city this close is "the same place"
IP_URL = "https://ipwho.is/?fields=success,city,region,country,latitude,longitude,timezone"

_WIN_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Device
$w = New-Object System.Device.Location.GeoCoordinateWatcher([System.Device.Location.GeoPositionAccuracy]::Default)
[void]$w.TryStart($false, [TimeSpan]::FromSeconds(3))
for ($i = 0; $i -lt 16; $i++) {
    if ($w.Status -eq 'Disabled' -or -not $w.Position.Location.IsUnknown) { break }
    Start-Sleep -Milliseconds 400
}
$l = $w.Position.Location
if ($l.IsUnknown) { exit 3 }
[Console]::Out.Write(([string]$l.Latitude + ',' + [string]$l.Longitude + ',' + [string]$l.HorizontalAccuracy))
"""


class GeoError(Exception):
    """str(error) is a text key of i18n.S."""


def km(lat1, lng1, lat2, lng2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2
    return 12742 * math.asin(min(1.0, math.sqrt(a)))


def nearest(lat, lng, pool=None):
    """(preset, distance in km) of the built-in city closest to a point."""
    best, best_d = None, 1e9
    for p in (pool or places.PLACES):
        d = km(lat, lng, p["lat"], p["lng"])
        if d < best_d:
            best, best_d = p, d
    return best, best_d


def from_windows(timeout=9):
    """(lat, lng) from Windows Location, or None when the service is off or has no fix."""
    if sys.platform != "win32":
        return None
    try:
        done = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", _WIN_SCRIPT],
            capture_output=True, text=True, timeout=timeout, creationflags=_NO_WINDOW)
        if done.returncode != 0:
            return None
        lat, lng, _acc = done.stdout.strip().split(",")
        lat, lng = float(lat), float(lng)
        return (lat, lng) if -90 <= lat <= 90 and -180 <= lng <= 180 else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def from_ip(timeout=6):
    """The answer of the IP lookup as a dict, or None."""
    try:
        req = urllib.request.Request(IP_URL, headers={"User-Agent": "fenn-prayer-times"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read().decode("utf-8", "replace"))
        if not d.get("success"):
            return None
        return {"lat": float(d["latitude"]), "lng": float(d["longitude"]), "city": str(d.get("city") or ""),
                "region": str(d.get("region") or ""), "country": str(d.get("country") or ""),
                "offset": (d.get("timezone") or {}).get("offset")}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _pc_offset_hours():
    return -(time.altzone if time.localtime().tm_isdst > 0 and time.daylight else time.timezone) / 3600


def resolve(lat, lng, city="", country="", offset=None, precise=False):
    """A saved-place dict (name, country, lat, lng, tz) plus the method to use, for a point.
    A built-in city within NEAR_KM wins (its name, Arabic name, tz and country method); `precise`
    (a GPS or Wi-Fi fix) keeps the exact point instead of the city's centre."""
    preset, dist = nearest(lat, lng)
    named = places.BY_NAME.get(city.lower()) if city else None
    if named and km(lat, lng, named["lat"], named["lng"]) < 60:
        preset, dist = named, km(lat, lng, named["lat"], named["lng"])
    if preset and dist <= NEAR_KM:
        place = places.place_of(preset)
        if precise:
            place.update(lat=round(lat, 4), lng=round(lng, 4))
        return preset, place
    # somewhere else: name it, follow this PC's clock where the offsets agree, else the zone's own offset
    tz = None
    if offset is not None:
        hours = offset / 3600
        tz = None if abs(hours - _pc_offset_hours()) < 0.01 else hours
    in_country = [p for p in places.PLACES if p["country"] == country]
    method = in_country[0]["method"] if in_country else "mwl"
    place = {"name": city or "Custom location", "country": country if in_country else "",
             "lat": round(lat, 4), "lng": round(lng, 4), "tz": tz}
    return {"method": method, "name": place["name"], "country": place["country"], "_custom": True}, place


def detect():
    """(place dict, method key, source) or raises GeoError."""
    pos = from_windows()
    if pos:
        preset, place = resolve(pos[0], pos[1], precise=True)
        return place, preset["method"], "windows"
    ip = from_ip()
    if ip:
        preset, place = resolve(ip["lat"], ip["lng"], ip["city"], ip["country"], ip["offset"])
        return place, preset["method"], "ip"
    raise GeoError("err_geo")

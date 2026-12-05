"""Prayer times for any place on Earth, computed offline.

The default is Umm al-Qura for Al-Qassim (Saudi Arabia). Times are solved at the
moment each event happens, rounded to the nearest minute like printed timetables.

Accuracy of the Umm al-Qura default: checked against a full year (2026, 365 days)
of Buraydah's published timetable. 97-99% of the minutes match exactly and the rest
are one minute off (seconds on the rounding edge). Two details make that possible,
both found by fitting that year of data:
  * the sun's position is iterated to the moment of each event,
  * the Asr shadow angle uses the sun's declination at local midnight.
"""

import math
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache

# --- calculation methods --------------------------------------------------------
# fajr / isha are sun angles below the horizon; "isha_min" replaces the Isha angle
# with a fixed delay after Maghrib. "adjust" are small per-prayer minute offsets
# that the Dubai and Turkish authorities add to the astronomical times.

METHODS = {
    "ummalqura": {"name": "Umm al-Qura (Saudi Arabia)", "short": "Umm al-Qura", "fajr": 18.5,
                  "isha_min": 90, "isha_min_ramadan": 120},  # +120 only if Spec.ramadan_isha
    "mwl": {"name": "Muslim World League", "short": "MWL", "fajr": 18, "isha": 17},
    "egyptian": {"name": "Egyptian General Authority", "short": "Egyptian", "fajr": 19.5,
                 "isha": 17.5},
    "karachi": {"name": "Univ. of Islamic Sciences, Karachi", "short": "Karachi", "fajr": 18,
                "isha": 18},
    "isna": {"name": "ISNA (North America)", "short": "ISNA", "fajr": 15, "isha": 15},
    "kuwait": {"name": "Kuwait", "short": "Kuwait", "fajr": 18, "isha": 17.5},
    "qatar": {"name": "Qatar", "short": "Qatar", "fajr": 18, "isha_min": 90},
    "dubai": {"name": "Dubai (UAE)", "short": "Dubai", "fajr": 18.2, "isha": 18.2,
              "adjust": {"dhuhr": 3}},
    "singapore": {"name": "Singapore / Malaysia / Indonesia", "short": "Singapore", "fajr": 20,
                  "isha": 18},
    "turkey": {"name": "Diyanet (Turkey)", "short": "Diyanet", "fajr": 18, "isha": 17,
               "adjust": {"sunrise": -7, "dhuhr": 5, "asr": 4, "maghrib": 7}},
}
DEFAULT_METHOD = "ummalqura"

HIGH_LAT_MODES = ("auto", "middle", "seventh", "angle")

# Order of the day. Sunrise is shown but is not a prayer.
ORDER = ("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha")
PRAYERS = ("fajr", "dhuhr", "asr", "maghrib", "isha")
NAMES = {"fajr": "Fajr", "sunrise": "Sunrise", "dhuhr": "Dhuhr",
         "asr": "Asr", "maghrib": "Maghrib", "isha": "Isha"}

SUN_ANGLE = 0.833  # sunrise / sunset: refraction + the sun's radius

HIJRI_MONTHS = ("Muharram", "Safar", "Rabi' I", "Rabi' II", "Jumada I", "Jumada II",
                "Rajab", "Sha'ban", "Ramadan", "Shawwal", "Dhu al-Qi'dah", "Dhu al-Hijjah")


@dataclass(frozen=True)
class Spec:
    """Everything the calculation depends on."""
    lat: float = 26.3260
    lng: float = 43.9750
    tz: object = 3.0          # hours from UTC, or None = this PC's timezone (follows DST)
    method: str = DEFAULT_METHOD
    asr: int = 1              # shadow length: 1 = standard (Shafi'i, Maliki, Hanbali), 2 = Hanafi
    highlat: str = "auto"
    tune: tuple = ()          # (("asr", 2), ...) minutes added by the user
    ramadan_isha: bool = False  # Umm al-Qura: Isha 120 min after Maghrib in Ramadan (published tables use 90)


# --- time zones -----------------------------------------------------------------

def tz_minutes(tz, d):
    """UTC offset in minutes for a place on date d."""
    if tz is not None:
        return int(round(float(tz) * 60))
    off = datetime(d.year, d.month, d.day, 12).astimezone().utcoffset()
    return int(off.total_seconds() // 60)


def _zone(minutes):
    return timezone(timedelta(minutes=minutes))


def now_at(spec):
    """The current moment on the clock of the spec's place."""
    utc = datetime.now(timezone.utc)
    return utc.astimezone(_zone(tz_minutes(spec.tz, utc.date())))


# --- astronomy ------------------------------------------------------------------

def _rad(d):
    return math.radians(d)


def _jd(d, ut_hours):
    """Julian date of a Gregorian date at the given UT hour (may be negative)."""
    return d.toordinal() + 1721424.5 + ut_hours / 24


def _sun(jd):
    """(declination in degrees, equation of time in minutes), NOAA formulas."""
    t = (jd - 2451545.0) / 36525
    l0 = (280.46646 + t * (36000.76983 + t * 0.0003032)) % 360
    m = 357.52911 + t * (35999.05029 - 0.0001537 * t)
    e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)
    c = (math.sin(_rad(m)) * (1.914602 - t * (0.004817 + 0.000014 * t))
         + math.sin(_rad(2 * m)) * (0.019993 - 0.000101 * t)
         + math.sin(_rad(3 * m)) * 0.000289)
    om = 125.04 - 1934.136 * t
    lam = l0 + c - 0.00569 - 0.00478 * math.sin(_rad(om))
    eps0 = 23 + (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60
    eps = eps0 + 0.00256 * math.cos(_rad(om))
    decl = math.degrees(math.asin(math.sin(_rad(eps)) * math.sin(_rad(lam))))
    y = math.tan(_rad(eps / 2)) ** 2
    eq = 4 * math.degrees(
        y * math.sin(2 * _rad(l0)) - 2 * e * math.sin(_rad(m))
        + 4 * e * y * math.sin(_rad(m)) * math.cos(2 * _rad(l0))
        - 0.5 * y * y * math.sin(4 * _rad(l0)) - 1.25 * e * e * math.sin(2 * _rad(m)))
    return decl, eq


def _hour_angle(alt, decl, lat):
    """Degrees of sun movement from solar noon until its altitude is `alt`,
    or None when the sun never gets there that day (polar summer, high latitudes)."""
    c = ((math.sin(_rad(alt)) - math.sin(_rad(lat)) * math.sin(_rad(decl)))
         / (math.cos(_rad(lat)) * math.cos(_rad(decl))))
    return None if c < -1 or c > 1 else math.degrees(math.acos(c))


@lru_cache(maxsize=96)
def _exact(d, lat, lng, tz_min, method, asr_factor, highlat):
    """Unrounded local minutes after midnight:
    {fajr, sunrise, dhuhr, asr, maghrib, isha (None for fixed-delay methods)}."""
    meth = METHODS[method]
    asr_decl, _ = _sun(_jd(d, -tz_min / 60))  # declination at local midnight
    asr_alt = math.degrees(math.atan(1 / (asr_factor + math.tan(_rad(abs(lat - asr_decl))))))

    def solve(event):
        t = 720.0
        for _ in range(4):  # the sun moves while we look: re-aim at the result
            decl, eq = _sun(_jd(d, (t - tz_min) / 60))
            r = event(720 - 4 * lng - eq + tz_min, decl)
            if r is None:
                return None
            t = r
        return t

    def side(sign, alt):
        def event(noon, decl):
            h = _hour_angle(alt, decl, lat)
            return None if h is None else noon + sign * 4 * h
        return event

    dhuhr = solve(lambda noon, decl: noon)
    sunrise = solve(side(-1, -SUN_ANGLE))
    sunset = solve(side(+1, -SUN_ANGLE))
    if sunrise is None or sunset is None:  # midnight sun / polar night: keep something sensible
        sunrise, sunset = dhuhr - 360, dhuhr + 360
    fajr = solve(side(-1, -meth["fajr"]))
    isha = solve(side(+1, -meth["isha"])) if "isha" in meth else None
    asr = solve(side(+1, asr_alt))

    # High latitudes: the twilight may not end, or last too long. Limit it to a
    # share of the night (the same rules PrayTimes uses).
    mode = highlat
    if mode == "auto":
        mode = "angle" if abs(lat) > 48 else "none"
    night = sunrise + 1440 - sunset

    def share(angle):
        if mode == "middle":
            return 0.5
        if mode == "seventh":
            return 1 / 7
        return angle / 60  # "angle", and the fallback when the twilight never ends

    f_share = share(meth["fajr"])
    if fajr is None or (mode != "none" and sunrise - fajr > f_share * night):
        fajr = sunrise - f_share * night
    if "isha" in meth:
        i_share = share(meth["isha"])
        if isha is None or (mode != "none" and isha - sunset > i_share * night):
            isha = sunset + i_share * night
    if asr is None:
        asr = dhuhr + 180
    return {"fajr": fajr, "sunrise": sunrise, "dhuhr": dhuhr, "asr": asr,
            "maghrib": sunset, "isha": isha}


# --- hijri ----------------------------------------------------------------------

# First day of each Umm al-Qura month (from the official 2026 calendar):
# (gregorian start, hijri year, hijri month).
_UQ_STARTS = [
    (date(2025, 12, 21), 1447, 7), (date(2026, 1, 20), 1447, 8), (date(2026, 2, 18), 1447, 9),
    (date(2026, 3, 20), 1447, 10), (date(2026, 4, 18), 1447, 11), (date(2026, 5, 18), 1447, 12),
    (date(2026, 6, 16), 1448, 1), (date(2026, 7, 15), 1448, 2), (date(2026, 8, 14), 1448, 3),
    (date(2026, 9, 12), 1448, 4), (date(2026, 10, 12), 1448, 5), (date(2026, 11, 11), 1448, 6),
    (date(2026, 12, 10), 1448, 7),
]
_UQ_END = date(2027, 1, 8)  # the last listed month is at most 30 days long


def _tabular_hijri(d):
    """Civil (tabular) calendar. Within a day of Umm al-Qura, used off the table."""
    jdn = d.toordinal() + 1721425
    l = jdn - 1948440 + 10632
    n = (l - 1) // 10631
    l = l - 10631 * n + 354
    j = ((10985 - l) // 5316) * ((50 * l) // 17719) + (l // 5670) * ((43 * l) // 15238)
    l = l - ((30 - j) // 15) * ((17719 * j) // 50) - (j // 16) * ((15238 * j) // 43) + 29
    month = (24 * l) // 709
    return 30 * n + j - 30, month, l - (709 * month) // 24


def hijri(d):
    """(year, month, day)."""
    if _UQ_STARTS[0][0] <= d <= _UQ_END:
        start, year, month = [s for s in _UQ_STARTS if s[0] <= d][-1]
        return year, month, (d - start).days + 1
    return _tabular_hijri(d)


def hijri_text(d):
    y, m, day = hijri(d)
    return f"{day} {HIJRI_MONTHS[m - 1]} {y}"


def is_ramadan(d):
    return hijri(d)[1] == 9


# --- times ----------------------------------------------------------------------

def day_times(d, spec=Spec()):
    """{'fajr': datetime, ..., 'isha': datetime} for a date, on the place's clock."""
    tzm = tz_minutes(spec.tz, d)
    method = spec.method if spec.method in METHODS else DEFAULT_METHOD
    meth = METHODS[method]
    exact = dict(_exact(d, spec.lat, spec.lng, tzm, method, spec.asr, spec.highlat))
    if exact["isha"] is None:
        delay = meth["isha_min"]
        if spec.ramadan_isha and is_ramadan(d) and "isha_min_ramadan" in meth:
            delay = meth["isha_min_ramadan"]
        exact["isha"] = exact["maghrib"] + delay
    tune, adjust = dict(spec.tune), meth.get("adjust", {})
    midnight = datetime(d.year, d.month, d.day, tzinfo=_zone(tzm))
    return {k: midnight + timedelta(minutes=math.floor(v + 0.5) + adjust.get(k, 0) + tune.get(k, 0))
            for k, v in exact.items()}


def status(now, spec=Spec()):
    """What the taskbar needs at `now`:
    prev / nxt: (key, datetime) of the last and next prayer (sunrise excluded),
    progress: 0..1 between them, remaining / since: timedelta, tomorrow: whether
    the next prayer is on the next day."""
    events = []
    for offset in (-1, 0, 1):
        times = day_times(now.date() + timedelta(days=offset), spec)
        events += [(k, times[k]) for k in PRAYERS]
    events.sort(key=lambda e: e[1])
    prev = [e for e in events if e[1] <= now][-1]
    nxt = [e for e in events if e[1] > now][0]
    span = (nxt[1] - prev[1]).total_seconds()
    progress = (now - prev[1]).total_seconds() / span if span else 0.0
    return {
        "prev": prev, "nxt": nxt,
        "progress": max(0.0, min(1.0, progress)),
        "remaining": nxt[1] - now,
        "since": now - prev[1],
        "tomorrow": nxt[1].date() != now.date(),
    }


# --- formatting -----------------------------------------------------------------

def fmt_time(dt, use24=False, suffix=True):
    if use24:
        return f"{dt.hour:02d}:{dt.minute:02d}"
    h = dt.hour % 12 or 12
    s = f"{h}:{dt.minute:02d}"
    return f"{s} {'AM' if dt.hour < 12 else 'PM'}" if suffix else s


def minutes_up(delta):
    """Whole minutes left, rounded up so it never shows 0 while still waiting."""
    return -(-max(0, int(delta.total_seconds())) // 60)


def fmt_remaining(delta):
    """'1h 42m', '42m' or '<1m'."""
    mins = minutes_up(delta)
    if mins >= 60:
        return f"{mins // 60}h {mins % 60:02d}m"
    return f"{mins}m" if delta.total_seconds() >= 60 else "<1m"

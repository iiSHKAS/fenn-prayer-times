"""A short list of cities to pick from, plus parsers for typed coordinates and time zone.

tz is the city's fixed UTC offset in hours, or None where clocks change for daylight
saving: those follow this PC's time zone (the PC is assumed to be in that country).
"""

import re

# name, Arabic name, country, latitude, longitude, tz, method
_RAW = [
    # Gulf
    ("Dubai", "دبي", "United Arab Emirates", 25.2048, 55.2708, 4, "dubai"),
    ("Abu Dhabi", "أبوظبي", "United Arab Emirates", 24.4539, 54.3773, 4, "dubai"),
    ("Sharjah", "الشارقة", "United Arab Emirates", 25.3463, 55.4209, 4, "dubai"),
    ("Doha", "الدوحة", "Qatar", 25.2854, 51.5310, 3, "qatar"),
    ("Kuwait City", "مدينة الكويت", "Kuwait", 29.3759, 47.9774, 3, "kuwait"),
    ("Manama", "المنامة", "Bahrain", 26.2285, 50.5860, 3, "ummalqura"),
    ("Muscat", "مسقط", "Oman", 23.5880, 58.3829, 4, "mwl"),
    ("Sanaa", "صنعاء", "Yemen", 15.3694, 44.1910, 3, "ummalqura"),
    # Levant, Iraq, Egypt
    ("Baghdad", "بغداد", "Iraq", 33.3152, 44.3661, 3, "mwl"),
    ("Amman", "عمّان", "Jordan", 31.9454, 35.9284, 3, "mwl"),
    ("Damascus", "دمشق", "Syria", 33.5138, 36.2765, 3, "mwl"),
    ("Beirut", "بيروت", "Lebanon", 33.8938, 35.5018, None, "mwl"),
    ("Jerusalem", "القدس", "Palestine", 31.7683, 35.2137, None, "mwl"),
    ("Cairo", "القاهرة", "Egypt", 30.0444, 31.2357, None, "egyptian"),
    # Africa
    ("Khartoum", "الخرطوم", "Sudan", 15.5007, 32.5599, 2, "mwl"),
    ("Tripoli", "طرابلس", "Libya", 32.8872, 13.1913, 2, "egyptian"),
    ("Tunis", "تونس", "Tunisia", 36.8065, 10.1815, 1, "mwl"),
    ("Algiers", "الجزائر", "Algeria", 36.7538, 3.0588, 1, "mwl"),
    ("Casablanca", "الدار البيضاء", "Morocco", 33.5731, -7.5898, None, "mwl"),
    ("Lagos", "لاغوس", "Nigeria", 6.5244, 3.3792, 1, "mwl"),
    ("Nairobi", "نيروبي", "Kenya", -1.2921, 36.8219, 3, "mwl"),
    ("Mogadishu", "مقديشو", "Somalia", 2.0469, 45.3182, 3, "mwl"),
    ("Addis Ababa", "أديس أبابا", "Ethiopia", 9.0300, 38.7400, 3, "mwl"),
    ("Cape Town", "كيب تاون", "South Africa", -33.9249, 18.4241, 2, "mwl"),
    # Turkey, Iran, South and South-East Asia
    ("Istanbul", "إسطنبول", "Turkey", 41.0082, 28.9784, 3, "turkey"),
    ("Ankara", "أنقرة", "Turkey", 39.9334, 32.8597, 3, "turkey"),
    ("Tehran", "طهران", "Iran", 35.6892, 51.3890, 3.5, "mwl"),
    ("Karachi", "كراتشي", "Pakistan", 24.8607, 67.0011, 5, "karachi"),
    ("Lahore", "لاهور", "Pakistan", 31.5204, 74.3587, 5, "karachi"),
    ("Islamabad", "إسلام آباد", "Pakistan", 33.6844, 73.0479, 5, "karachi"),
    ("Dhaka", "دكا", "Bangladesh", 23.8103, 90.4125, 6, "karachi"),
    ("Kabul", "كابول", "Afghanistan", 34.5553, 69.2075, 4.5, "karachi"),
    ("Delhi", "دلهي", "India", 28.6139, 77.2090, 5.5, "karachi"),
    ("Mumbai", "مومباي", "India", 19.0760, 72.8777, 5.5, "karachi"),
    ("Jakarta", "جاكرتا", "Indonesia", -6.2088, 106.8456, 7, "singapore"),
    ("Kuala Lumpur", "كوالالمبور", "Malaysia", 3.1390, 101.6869, 8, "singapore"),
    ("Singapore", "سنغافورة", "Singapore", 1.3521, 103.8198, 8, "singapore"),
    # Europe, Russia
    ("London", "لندن", "United Kingdom", 51.5074, -0.1278, None, "mwl"),
    ("Paris", "باريس", "France", 48.8566, 2.3522, None, "mwl"),
    ("Berlin", "برلين", "Germany", 52.5200, 13.4050, None, "mwl"),
    ("Madrid", "مدريد", "Spain", 40.4168, -3.7038, None, "mwl"),
    ("Rome", "روما", "Italy", 41.9028, 12.4964, None, "mwl"),
    ("Moscow", "موسكو", "Russia", 55.7558, 37.6173, 3, "mwl"),
    # Americas, Oceania
    ("New York", "نيويورك", "United States", 40.7128, -74.0060, None, "isna"),
    ("Los Angeles", "لوس أنجلوس", "United States", 34.0522, -118.2437, None, "isna"),
    ("Chicago", "شيكاغو", "United States", 41.8781, -87.6298, None, "isna"),
    ("Houston", "هيوستن", "United States", 29.7604, -95.3698, None, "isna"),
    ("Toronto", "تورونتو", "Canada", 43.6532, -79.3832, None, "isna"),
    ("Sydney", "سيدني", "Australia", -33.8688, 151.2093, None, "mwl"),
    ("Melbourne", "ملبورن", "Australia", -37.8136, 144.9631, None, "mwl"),
    ("Auckland", "أوكلاند", "New Zealand", -36.8485, 174.7633, None, "mwl"),
    # South America
    ("Sao Paulo", "ساو باولو", "Brazil", -23.5505, -46.6333, -3, "mwl"),
    ("Buenos Aires", "بوينس آيرس", "Argentina", -34.6037, -58.3816, -3, "mwl"),
]

# Saudi Arabia by administrative region: region -> (Arabic name, cities).
# city: name, Arabic name, latitude, longitude. The big cities come first.
SAUDI = {
    "Riyadh Region": ("منطقة الرياض", [
        ("Riyadh", "الرياض", 24.7136, 46.6753), ("Diriyah", "الدرعية", 24.7342, 46.5750),
        ("Al Kharj", "الخرج", 24.1556, 47.3120), ("Al Majmaah", "المجمعة", 25.9039, 45.3452),
        ("Az Zulfi", "الزلفي", 26.2992, 44.8147), ("Shaqra", "شقراء", 25.2495, 45.2519),
        ("Ad Dawadimi", "الدوادمي", 24.5071, 44.3926), ("Afif", "عفيف", 23.9060, 42.9170),
        ("Wadi ad-Dawasir", "وادي الدواسر", 20.4719, 44.7898), ("Layla", "ليلى", 22.2833, 46.7333),
        ("Al Quwayiyah", "القويعية", 24.0690, 45.2800), ("Hotat Bani Tamim", "حوطة بني تميم", 23.5190, 46.8400),
        ("Huraymila", "حريملاء", 25.1167, 46.1167), ("Al Ghat", "الغاط", 26.0300, 44.9700)]),
    "Makkah Region": ("منطقة مكة المكرمة", [
        ("Makkah", "مكة المكرمة", 21.3891, 39.8579), ("Jeddah", "جدة", 21.5433, 39.1728),
        ("Taif", "الطائف", 21.2703, 40.4158), ("Rabigh", "رابغ", 22.7986, 39.0349),
        ("Al Qunfudhah", "القنفذة", 19.1264, 41.0789), ("Al Lith", "الليث", 20.1500, 40.2667),
        ("Khulais", "خليص", 22.1500, 39.3200), ("Thuwal", "ثول", 22.2833, 39.1000),
        ("Al Jumum", "الجموم", 21.6167, 39.6993), ("Turabah", "تربة", 21.2133, 41.6333),
        ("Ranyah", "رنية", 21.2667, 42.8500)]),
    "Madinah Region": ("منطقة المدينة المنورة", [
        ("Madinah", "المدينة المنورة", 24.5247, 39.5692), ("Yanbu", "ينبع", 24.0895, 38.0618),
        ("Al Ula", "العلا", 26.6083, 37.9230), ("Badr", "بدر", 23.7833, 38.7917),
        ("Khaybar", "خيبر", 25.6990, 39.2920), ("Al Mahd", "المهد", 23.4880, 40.8590),
        ("Al Hanakiyah", "الحناكية", 24.8590, 40.5030)]),
    "Al-Qassim Region": ("منطقة القصيم", [
        ("Buraydah", "بريدة", 26.3260, 43.9750), ("Unaizah", "عنيزة", 26.0844, 43.9935),
        ("Ar Rass", "الرس", 25.8694, 43.4973), ("Al Mithnab", "المذنب", 25.8603, 44.2222),
        ("Al Bukayriyah", "البكيرية", 26.1400, 43.6600), ("Al Badai", "البدائع", 25.9833, 43.7667),
        ("Riyadh Al Khabra", "رياض الخبراء", 26.0167, 43.4900), ("Uyun Al Jiwa", "عيون الجواء", 26.3333, 43.5833)]),
    "Eastern Province": ("المنطقة الشرقية", [
        ("Dammam", "الدمام", 26.4207, 50.0888), ("Al Khobar", "الخبر", 26.2172, 50.1971),
        ("Dhahran", "الظهران", 26.2361, 50.0393), ("Al Qatif", "القطيف", 26.5565, 50.0089),
        ("Jubail", "الجبيل", 27.0046, 49.6460), ("Al Hofuf", "الهفوف", 25.3647, 49.5877),
        ("Al Mubarraz", "المبرز", 25.4093, 49.5895), ("Hafar Al Batin", "حفر الباطن", 28.4328, 45.9708),
        ("Al Khafji", "الخفجي", 28.4390, 48.4913), ("Ras Tanura", "رأس تنورة", 26.6500, 50.1500),
        ("Abqaiq", "بقيق", 25.9345, 49.6694), ("An Nairyah", "النعيرية", 27.4690, 48.4890),
        ("Qaryat al Ulya", "قرية العليا", 27.5000, 47.7000)]),
    "Asir Region": ("منطقة عسير", [
        ("Abha", "أبها", 18.2164, 42.5053), ("Khamis Mushait", "خميس مشيط", 18.3000, 42.7300),
        ("Bisha", "بيشة", 19.9840, 42.6030), ("An Namas", "النماص", 19.1167, 42.1333),
        ("Muhayil", "محايل", 18.5333, 42.0500), ("Ahad Rafidah", "أحد رفيدة", 18.2300, 42.8300),
        ("Sarat Abidah", "سراة عبيدة", 18.0700, 43.0000)]),
    "Tabuk Region": ("منطقة تبوك", [
        ("Tabuk", "تبوك", 28.3838, 36.5550), ("Duba", "ضباء", 27.3500, 35.6833),
        ("Al Wajh", "الوجه", 26.2333, 36.4667), ("Umluj", "أملج", 25.0211, 37.2689),
        ("Tayma", "تيماء", 27.6333, 38.5500), ("Haql", "حقل", 29.2833, 34.9500),
        ("Al Bad", "البدع", 28.4800, 35.0200)]),
    "Hail Region": ("منطقة حائل", [
        ("Hail", "حائل", 27.5114, 41.7208), ("Baqaa", "بقعاء", 27.8800, 42.4100),
        ("Al Ghazalah", "الغزالة", 26.8700, 41.3000)]),
    "Northern Borders Region": ("منطقة الحدود الشمالية", [
        ("Arar", "عرعر", 30.9753, 41.0381), ("Rafha", "رفحاء", 29.6200, 43.4950),
        ("Turaif", "طريف", 31.6725, 38.6637), ("Al Uwayqilah", "العويقيلة", 30.6500, 42.2500)]),
    "Al Jawf Region": ("منطقة الجوف", [
        ("Sakaka", "سكاكا", 29.9697, 40.2064), ("Dumat al-Jandal", "دومة الجندل", 29.8115, 39.8665),
        ("Al Qurayyat", "القريات", 31.3318, 37.3428), ("Tabarjal", "طبرجل", 30.5000, 38.2167)]),
    "Jazan Region": ("منطقة جازان", [
        ("Jazan", "جازان", 16.8892, 42.5511), ("Sabya", "صبيا", 17.1500, 42.6250),
        ("Abu Arish", "أبو عريش", 16.9690, 42.8320), ("Samtah", "صامطة", 16.5967, 42.9442),
        ("Baish", "بيش", 17.3667, 42.5333), ("Farasan", "فرسان", 16.7020, 42.0500)]),
    "Najran Region": ("منطقة نجران", [
        ("Najran", "نجران", 17.4917, 44.1322), ("Sharurah", "شرورة", 17.4660, 47.1210)]),
    "Al Bahah Region": ("منطقة الباحة", [
        ("Al Baha", "الباحة", 20.0129, 41.4677), ("Baljurashi", "بلجرشي", 19.8610, 41.5590),
        ("Al Mandaq", "المندق", 20.1700, 41.2800), ("Al Mikhwah", "المخواة", 19.7800, 41.4300)]),
}

PLACES = [
    {"name": n, "ar": ar, "country": c, "admin": None, "lat": lat, "lng": lng, "tz": tz, "method": m}
    for n, ar, c, lat, lng, tz, m in _RAW
]
PLACES = [
    {"name": n, "ar": ar, "country": "Saudi Arabia", "admin": admin, "lat": lat, "lng": lng, "tz": 3, "method": "ummalqura"}
    for admin, (_, cities) in SAUDI.items() for n, ar, lat, lng in cities
] + PLACES
BY_NAME = {p["name"].lower(): p for p in PLACES}

# World divisions for the pickers: region -> countries, with Arabic names.
_REGION_COUNTRIES = {
    "Middle East": ["Saudi Arabia", "United Arab Emirates", "Qatar", "Bahrain", "Kuwait", "Oman", "Yemen", "Iraq",
                    "Iran", "Syria", "Jordan", "Lebanon", "Palestine", "Turkey"],
    "Africa": ["Egypt", "Libya", "Algeria", "Morocco", "Tunisia", "Sudan", "Somalia", "Ethiopia", "Kenya",
               "Nigeria", "South Africa"],
    "Europe": ["United Kingdom", "France", "Germany", "Italy", "Spain", "Russia"],
    "Asia": ["Afghanistan", "Pakistan", "India", "Bangladesh", "Indonesia", "Malaysia", "Singapore"],
    "North America": ["United States", "Canada"],
    "South America": ["Brazil", "Argentina"],
    "Oceania": ["Australia", "New Zealand"],
}
REGIONS = list(_REGION_COUNTRIES)
COUNTRY_AR = {
    "Afghanistan": "أفغانستان", "Algeria": "الجزائر", "Argentina": "الأرجنتين", "Australia": "أستراليا",
    "Bahrain": "البحرين", "Bangladesh": "بنغلاديش", "Brazil": "البرازيل", "Canada": "كندا", "Egypt": "مصر",
    "Ethiopia": "إثيوبيا", "France": "فرنسا", "Germany": "ألمانيا", "India": "الهند", "Indonesia": "إندونيسيا",
    "Iran": "إيران", "Iraq": "العراق", "Italy": "إيطاليا", "Jordan": "الأردن", "Kenya": "كينيا",
    "Kuwait": "الكويت", "Lebanon": "لبنان", "Libya": "ليبيا", "Malaysia": "ماليزيا", "Morocco": "المغرب",
    "New Zealand": "نيوزيلندا", "Nigeria": "نيجيريا", "Oman": "عُمان", "Pakistan": "باكستان",
    "Palestine": "فلسطين", "Qatar": "قطر", "Russia": "روسيا", "Saudi Arabia": "السعودية",
    "Singapore": "سنغافورة", "Somalia": "الصومال", "South Africa": "جنوب أفريقيا", "Spain": "إسبانيا",
    "Sudan": "السودان", "Syria": "سوريا", "Tunisia": "تونس", "Turkey": "تركيا",
    "United Arab Emirates": "الإمارات", "United Kingdom": "المملكة المتحدة",
    "United States": "الولايات المتحدة", "Yemen": "اليمن",
}


def region_of(country):
    for region, countries in _REGION_COUNTRIES.items():
        if country in countries:
            return region
    return None


PINNED = ("Saudi Arabia",)


def countries(region, arabic=False):
    """Countries of a region that have a city: the pinned one first, the rest A to Z
    (in Arabic when `arabic`)."""
    have = {p["country"] for p in PLACES}
    names = [c for c in _REGION_COUNTRIES.get(region, []) if c in have]
    return sorted(names, key=lambda c: (c not in PINNED, COUNTRY_AR.get(c, c) if arabic else c))


def admins(country):
    """Regions / provinces of a country that has them (Saudi Arabia), in file order."""
    seen = []
    for p in PLACES:
        if p["country"] == country and p["admin"] and p["admin"] not in seen:
            seen.append(p["admin"])
    return seen


def admin_ar(admin):
    return SAUDI[admin][0] if admin in SAUDI else admin


def cities(country, admin=None):
    return [p for p in PLACES if p["country"] == country and (admin is None or p["admin"] == admin)]


def biggest_group():
    """Most cities any one picker list can hold (sizes the click handlers)."""
    groups = {}
    for p in PLACES:
        key = (p["country"], p["admin"]) if p["admin"] else (p["country"], None)
        groups[key] = groups.get(key, 0) + 1
    return max(groups.values())


def search(query, limit=8):
    """Places whose English or Arabic name (or country) contains the query."""
    q = query.strip().lower()
    if not q:
        return []
    starts, inside = [], []
    for p in PLACES:
        hay = (p["name"].lower(), p["ar"], p["country"].lower())
        if any(h.startswith(q) for h in hay[:2]):
            starts.append(p)
        elif any(q in h for h in hay):
            inside.append(p)
    return (starts + inside)[:limit]


def place_of(p):
    """The part of a preset that gets saved in the settings."""
    return {"name": p["name"], "country": p["country"], "lat": p["lat"], "lng": p["lng"], "tz": p["tz"]}


def admin_of(place):
    """Region / province of a saved place, if it is one of the presets that has one."""
    hit = BY_NAME.get(place["name"].lower())
    return hit["admin"] if hit and hit["country"] == place["country"] else None


# --- typed input ------------------------------------------------------------------

_NUM = r"[-+]?\d+(?:\.\d+)?"


def parse_coords(text):
    """'26.326, 43.975' (or '26.326N 43.975E', space or ; separated) -> (lat, lng)."""
    s = text.strip().upper().replace("°", " ")
    nums = re.findall(rf"({_NUM})\s*([NSEW])?", s)
    if len(nums) != 2:
        raise ValueError("err_coords_format")
    vals = []
    for value, hemi in nums:
        v = float(value)
        if hemi in ("S", "W"):
            v = -abs(v)
        vals.append(v)
    lat, lng = vals
    if not -90 <= lat <= 90 or not -180 <= lng <= 180:
        raise ValueError("err_coords_range")
    return lat, lng


def parse_tz(text):
    """'auto' or '' -> None (this PC's time zone); '+3', '5.5', '-4', '+5:30' -> hours."""
    s = text.strip().lower().replace("utc", "").replace("gmt", "").strip()
    if s in ("", "auto", "pc"):
        return None
    m = re.fullmatch(r"([-+]?)(\d{1,2})(?::(\d{2}))?(?:\.(\d+))?", s)
    if not m:
        raise ValueError("err_tz_format")
    hours = int(m.group(2)) + (int(m.group(3)) / 60 if m.group(3) else 0)
    if m.group(4):
        hours += float("0." + m.group(4))
    hours = -hours if m.group(1) == "-" else hours
    if not -12 <= hours <= 14:
        raise ValueError("err_tz_range")
    return hours


def tz_label(tz):
    if tz is None:
        return "auto"
    sign = "+" if tz >= 0 else "-"
    h = abs(tz)
    whole, frac = int(h), round((h - int(h)) * 60)
    return f"UTC{sign}{whole}" + (f":{frac:02d}" if frac else "")

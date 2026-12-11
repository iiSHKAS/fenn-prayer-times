"""English and Arabic for everything the plugin draws.

Strings are written in logical order and converted once, at the point they are handed to
Fenn (`Lang.v`): see `fix` for what Fenn does to Arabic text and how it is compensated.

To add a text: add a line to S. To add a language: add a column to S and a code to LANGUAGES.
"""

import math
import re

import texts

LANGUAGES = ("en", "ar")

# --- Arabic text fix -----------------------------------------------------------------
# Fenn joins Arabic letters itself, but then reverses every string that contains an Arabic
# letter, character by character. Pure Arabic and pure Latin/digit strings come out right;
# in a mixed string the Latin/digit runs (and the spaces/punctuation around them) would come
# out backwards. Reversing those runs beforehand makes Fenn's reversal put them right.
_NON_ARABIC_RUN = re.compile(r"[^؀-ۿﭐ-﷿ﹰ-﻿]+")
_ARABIC = re.compile(r"[؀-ۿﭐ-﷿ﹰ-﻿]")


_EDGE = "  :;,.!?،؛؟·|"      # spaces and marks that stay where they are
_MIRROR = str.maketrans("()[]<>", ")(][><")   # Fenn mirrors brackets when it reverses a string: undo it in a flipped run


def _flip(m):
    run = m.group()
    core = run.strip(_EDGE)
    if not core:
        return run
    i = run.index(core)
    flipped = core[::-1]
    if any(ch.isalnum() for ch in core):         # "(ISNA)", not a lone bracket beside Arabic
        flipped = flipped.translate(_MIRROR)
    return run[:i] + flipped + run[i + len(core):]


def fix(text):
    """Logical text -> what to hand to Fenn (widgets and canvas labels alike). Only the
    core of each Latin/digit run is reversed: the spaces and colons around it keep their place."""
    if not _ARABIC.search(text):
        return text
    return _NON_ARABIC_RUN.sub(_flip, text)


# --- texts ---------------------------------------------------------------------------

S = {
    # prayers
    "fajr": ("Fajr", "الفجر"), "sunrise": ("Sunrise", "الشروق"), "dhuhr": ("Dhuhr", "الظهر"),
    "jumuah": ("Jumu'ah", "الجمعة"),
    "asr": ("Asr", "العصر"), "maghrib": ("Maghrib", "المغرب"), "isha": ("Isha", "العشاء"),
    # main view
    "title": ("Prayer Times", "مواقيت الصلاة"),
    "settings": ("Settings", "الإعدادات"), "refresh": ("Refresh", "تحديث"), "back": ("Back", "رجوع"),
    "next_prayer": ("NEXT PRAYER", "الصلاة القادمة"), "tomorrow": ("TOMORROW", "غداً"),
    "now_cap": ("{name} NOW", "حان وقت {name}"),
    "began_cap": ("{name} BEGAN {n} MIN AGO", "{name} منذ {n} د"),
    "adhan_now": ("Adhan now", "حان الأذان"), "time_left": ("TIME LEFT", "الوقت المتبقي"),
    "n_of_5": ("{n} of 5", "{n} من 5"), "bar_compact": ("Compact", "مضغوط"),
    "now": ("Now", "الآن"), "in": ("in {x}", "بعد {x}"), "next_badge": ("NEXT", "التالية"),
    "tip": ("{name} at {time} - in {x}", "{name} الساعة {time} · بعد {x}"),
    "menu_bar_time": ("Bar shows: time", "الشريط يعرض: الوقت"),
    "menu_bar_count": ("Bar shows: countdown", "الشريط يعرض: العد التنازلي"),
    "menu_12": ("Use 12-hour clock", "استخدام نظام 12 ساعة"),
    "menu_24": ("Use 24-hour clock", "استخدام نظام 24 ساعة"),
    # tabs and choices
    "tab_location": ("Location", "الموقع"), "tab_method": ("Method", "الطريقة"),
    "tab_alerts": ("Alerts", "التنبيهات"), "tab_display": ("Display", "العرض"),
    "countdown": ("Countdown", "العد التنازلي"), "time": ("Time", "الوقت"),
    "asr_standard": ("Standard", "الجمهور"), "asr_hanafi": ("Hanafi", "الحنفي"),
    "hl_auto": ("Auto", "تلقائي"), "hl_middle": ("Mid-night", "منتصف الليل"),
    "hl_seventh": ("1/7 night", "سُبع الليل"), "hl_angle": ("Angle", "زاوية"),
    "lang_system": ("System", "النظام"), "lang_en": ("English", "English"), "lang_ar": ("العربية", "العربية"),
    "off": ("Off", "إيقاف"),
    # location
    "custom": ("Custom location", "موقع مخصص"),
    "current": ("Current location", "الموقع الحالي"),
    "pick_world": ("Pick from the list", "اختر من القائمة"),
    "region": ("Region", "المنطقة"), "country": ("Country", "الدولة"), "city": ("City", "المدينة"),
    "admin": ("Province", "المنطقة الإدارية"),
    "choose": ("Choose…", "اختر…"),
    "find": ("Or search by name", "أو ابحث بالاسم"),
    "search_hint": ("Type a city, then press Enter", "اكتب اسم المدينة ثم اضغط Enter"),
    "no_match": ("No city matches. Use the list or the coordinates.", "لا توجد مدينة مطابقة. استخدم القائمة أو الإحداثيات."),
    "coords_title": ("Or enter coordinates", "أو أدخل الإحداثيات"),
    "coords_hint": ("latitude, longitude", "خط العرض، خط الطول"),
    "tz_hint": ("time zone: auto or e.g. +3", "المنطقة الزمنية: auto أو مثل +3"),
    "coords_note": ("Press Enter to apply. Any maps app shows the latitude and longitude of a spot. "
                    "Time zone 'auto' follows this PC's clock.",
                    "اضغط Enter للتطبيق. أي تطبيق خرائط يعرض خط العرض والطول لأي نقطة. "
                    "المنطقة الزمنية auto تتبع ساعة هذا الجهاز."),
    "loc_updated": ("Location updated.", "تم تحديث الموقع."),
    "tz_set": ("Time zone: {tz}", "المنطقة الزمنية: {tz}"),
    "err_coords_format": ("Enter latitude and longitude, e.g. 26.326, 43.975",
                          "أدخل خط العرض وخط الطول، مثل 26.326, 43.975"),
    "err_coords_range": ("Latitude must be -90..90 and longitude -180..180",
                         "خط العرض بين -90 و90 وخط الطول بين -180 و180"),
    "err_tz_format": ("Time zone: 'auto' or hours from UTC, e.g. +3 or +5:30",
                      "المنطقة الزمنية: auto أو ساعات عن UTC مثل +3 أو +5:30"),
    "err_tz_range": ("Time zone must be between -12 and +14", "المنطقة الزمنية بين -12 و+14"),
    # method
    "method": ("Calculation method", "طريقة الحساب"), "asr_title": ("Asr", "وقت العصر"),
    "highlat": ("Far from the equator", "المناطق البعيدة عن خط الاستواء"),
    "ramadan_isha": ("Ramadan: Isha 2 h after Maghrib", "رمضان: العشاء بعد المغرب بساعتين"),
    "tune": ("Fine tune (minutes)", "ضبط دقيق (بالدقائق)"),
    "tune_open": ("Fine tune each prayer", "ضبط كل صلاة بالدقائق"),
    "min": ("{n} min", "{n} د"),
    "m_fajr": ("Fajr {x}°", "الفجر {x}°"), "m_isha_deg": ("Isha {x}°", "العشاء {x}°"),
    "m_isha_min": ("Isha {x} min", "العشاء بعد {x} د"),
    # alerts
    "notify": ("Windows notifications", "إشعارات ويندوز"),
    "notify_before": ("Notify before a prayer (minutes)", "التنبيه قبل الصلاة (بالدقائق)"),
    "notify_at": ("Notify when the prayer begins", "تنبيه عند دخول وقت الصلاة"),
    "notify_lang": ("Notification language", "لغة الإشعارات"),
    "silent": ("Silent notifications", "إشعارات صامتة"),
    "test": ("Send a test notification", "إرسال إشعار تجريبي"),
    "test_sent": ("Sent. It looks like the real reminder.", "تم الإرسال. هذا شكل التذكير الحقيقي."),
    "test_failed": ("Could not send a notification on this system.", "تعذر إرسال الإشعار على هذا الجهاز."),
    "warn": ("Turn the taskbar amber before a prayer", "تحويل الشريط إلى البرتقالي قبل الصلاة"),
    "warn_min": ("Starts (minutes before)", "يبدأ قبل الصلاة بـ (دقائق)"),
    "auto_open": ("Open this panel automatically before a prayer", "فتح هذه النافذة تلقائياً قبل الصلاة"),
    # display
    "bar_shows": ("Taskbar shows", "يعرض الشريط"),
    "use24": ("24-hour clock", "نظام 24 ساعة"),
    "seconds": ("Show seconds in the countdown", "عرض الثواني في العد التنازلي"),
    "language": ("Language", "اللغة"),
    # settings (new look)
    "detect": ("Detect my location", "تحديد موقعي تلقائياً"), "detecting": ("Detecting…", "جارٍ تحديد موقعك…"),
    "loc_found": ("Found: {name}", "تم تحديد موقعك: {name}"),
    "loc_found_ip": ("Found: {name}. This is approximate (from your internet connection): if it is not your city, search by name.",
                     "تم تحديد: {name}. الموقع تقريبي (من اتصالك بالإنترنت)، وإن لم يكن مدينتك فابحث باسمها."),
    "detect_note": ("Uses Windows Location when it is on. Otherwise it asks your internet connection for an approximate place.",
                    "يستخدم موقع ويندوز إن كان مفعّلاً، وإلا يسأل اتصالك بالإنترنت عن موقع تقريبي."),
    "err_geo": ("Could not find your location. Check the internet connection, or search by name.",
                "تعذر تحديد موقعك. تأكد من الاتصال بالإنترنت أو ابحث بالاسم."),
    "all_methods": ("All methods", "كل الطرق"), "fewer": ("Fewer", "أقل"),
    "asr_standard_sub": ("Shafi'i, Maliki, Hanbali", "الشافعي والمالكي والحنبلي"),
    "asr_hanafi_sub": ("Later Asr time", "وقت عصر متأخر"),
    "notify_sub": ("A reminder, and a notice when it begins", "تذكير قبل الصلاة وإشعار عند دخولها"),
    "taskbar": ("Taskbar", "الشريط"), "preview": ("Taskbar preview", "معاينة الشريط"),
    "appearance": ("Appearance", "المظهر"),
    "countdown_sub": ("Big countdown", "العد التنازلي كبيراً"), "time_sub": ("Big time", "الوقت كبيراً"),
    "bar_compact_sub": ("Countdown only", "العد التنازلي فقط"),
    "seconds_sub": ("In the taskbar and the panel", "في الشريط والنافذة"),
    "use24_sub": ("{a} becomes {b}", "{a} تصبح {b}"),
    "colors_note": ("Gold by day and violet at night, amber shortly before a prayer, and a golden "
                    "\"Adhan now\" for a few minutes when it begins.",
                    "ذهبي في النهار وبنفسجي في الليل، وبرتقالي قبل الصلاة، ثم «حان الأذان» بالذهبي دقائق عند دخول الوقت."),
}

REGIONS = {
    "Middle East": "الشرق الأوسط", "Africa": "أفريقيا", "Europe": "أوروبا", "Asia": "آسيا",
    "North America": "أمريكا الشمالية", "South America": "أمريكا الجنوبية", "Oceania": "أستراليا وأوقيانوسيا",
}
METHOD_AR = {
    "ummalqura": "أم القرى (مكة المكرمة)", "mwl": "رابطة العالم الإسلامي", "egyptian": "الهيئة المصرية العامة للمساحة",
    "karachi": "جامعة العلوم الإسلامية - كراتشي", "isna": "أمريكا الشمالية (ISNA)", "kuwait": "الكويت",
    "qatar": "قطر", "dubai": "دبي", "singapore": "سنغافورة", "turkey": "رئاسة الشؤون الدينية - تركيا",
}
_HIJRI_AR = ("محرم", "صفر", "ربيع الأول", "ربيع الآخر", "جمادى الأولى", "جمادى الآخرة", "رجب", "شعبان",
             "رمضان", "شوال", "ذو القعدة", "ذو الحجة")
_DAYS_AR = ("الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد")
_MONTHS_AR = ("يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر",
              "أكتوبر", "نوفمبر", "ديسمبر")


class Lang:
    """Texts of one language. Methods return *logical* text unless named `v`."""

    def __init__(self, code):
        self.code = code if code in LANGUAGES else "en"
        self.rtl = self.code == "ar"
        self._col = LANGUAGES.index(self.code)

    def t(self, key, **kw):
        s = S[key][self._col]
        return s.format(**kw) if kw else s

    def v(self, text):
        """Logical text -> what to hand to Fenn (text, chips, buttons, lists, canvas labels)."""
        return fix(text)

    cv = v

    def tv(self, key, **kw):
        return self.v(self.t(key, **kw))

    def caps(self, text):
        return text if self.rtl else text.upper()

    def name(self, key, when=None):
        """Name of a prayer; give `when` so that Friday's Dhuhr is called Jumu'ah."""
        return self.t(texts.name_key(key, when))

    # numbers, times, dates
    def time(self, dt, use24=False, suffix=True):
        if use24:
            return f"{dt.hour:02d}:{dt.minute:02d}"
        s = f"{dt.hour % 12 or 12}:{dt.minute:02d}"
        if not suffix:
            return s
        if self.rtl:
            return f"{s} {'ص' if dt.hour < 12 else 'م'}"
        return f"{s} {'AM' if dt.hour < 12 else 'PM'}"

    def remaining(self, delta, seconds=False):
        """'1h 42m', '42m', '<1m' (Arabic uses its own h and m letters); with `seconds` a clock: '1:42:05', '4:05'."""
        if seconds:
            total = math.ceil(max(0.0, delta.total_seconds()))
            h, rest = divmod(total, 3600)
            m, s = divmod(rest, 60)
            return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"
        mins = -(-max(0, int(delta.total_seconds())) // 60)
        h, m = ("س", "د") if self.rtl else ("h", "m")
        if mins >= 60:
            return f"{mins // 60}{h} {mins % 60:02d}{m}"
        if delta.total_seconds() < 60:
            return "<1" + m
        return f"{mins}{m}"

    def hijri(self, d, hijri_parts):
        y, m, day = hijri_parts
        if self.rtl:
            return f"{day} {_HIJRI_AR[m - 1]} {y}"
        import prayer
        return f"{day} {prayer.HIJRI_MONTHS[m - 1]} {y}"

    def date(self, now):
        if self.rtl:
            return f"{_DAYS_AR[now.weekday()]} {now.day} {_MONTHS_AR[now.month - 1]}"
        return f"{now:%a}, {now.day} {now:%b}"

    def method_name(self, key, english):
        return METHOD_AR.get(key, english) if self.rtl else english

    def place_name(self, place):
        """Display name of a saved place."""
        if place["name"] == "Custom location":
            return self.t("custom")
        if self.rtl:
            import places
            hit = places.BY_NAME.get(place["name"].lower())
            if hit:
                return hit["ar"]
        return place["name"]


def resolve(choice):
    """'auto' -> the system language, else the chosen one; always one of LANGUAGES."""
    return texts.resolve(choice)

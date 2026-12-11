"""Wording of the Windows notifications, in the language of the system.

Only the notifications are translated: they are drawn by Windows, which shows Arabic
properly. To add a language, add a block to _TEXT and its code to LANGUAGES.
"""

import sys

LANGUAGES = ("en", "ar")          # languages with texts; anything else falls back to "en"
_ARABIC_PRIMARY_LANGID = 0x01

_NAMES = {
    "en": {"fajr": "Fajr", "sunrise": "Sunrise", "dhuhr": "Dhuhr", "jumuah": "Jumu'ah", "asr": "Asr",
           "maghrib": "Maghrib", "isha": "Isha"},
    "ar": {"fajr": "الفجر", "sunrise": "الشروق", "dhuhr": "الظهر", "jumuah": "الجمعة", "asr": "العصر",
           "maghrib": "المغرب", "isha": "العشاء"},
}


def system_language():
    """The Windows display language as one of LANGUAGES."""
    if sys.platform == "win32":
        try:
            import ctypes
            langid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            if langid & 0x3FF == _ARABIC_PRIMARY_LANGID:
                return "ar"
        except (AttributeError, OSError):
            pass
    return "en"


def resolve(choice):
    """'auto' -> the system language; otherwise the chosen one."""
    lang = system_language() if choice == "auto" else choice
    return lang if lang in LANGUAGES else "en"


def name_key(key, when=None):
    """Friday's Dhuhr is the Jumu'ah prayer."""
    if key == "dhuhr" and when is not None and when.weekday() == 4:
        return "jumuah"
    return key


def prayer_name(lang, key, when=None):
    return _NAMES[lang][name_key(key, when)]


def _minutes_ar(n):
    if n == 1:
        return "دقيقة واحدة"
    if n == 2:
        return "دقيقتين"
    return f"{n} دقائق" if 3 <= n <= 10 else f"{n} دقيقة"


def _clock(dt, use24, lang):
    if use24:
        return f"{dt.hour:02d}:{dt.minute:02d}"
    h = dt.hour % 12 or 12
    suffix = ("ص" if dt.hour < 12 else "م") if lang == "ar" else ("AM" if dt.hour < 12 else "PM")
    return f"{h}:{dt.minute:02d} {suffix}"


def _place(lang, name, arabic_name):
    if name == "Custom location":
        return ""
    return arabic_name if lang == "ar" and arabic_name else name


def _body(*parts):
    return "  ·  ".join(p for p in parts if p)


def before(lang, key, minutes, when, use24, place, arabic_place=""):
    """(title, body) of the reminder sent `minutes` before a prayer."""
    name, clock, where = prayer_name(lang, key, when), _clock(when, use24, lang), _place(lang, place, arabic_place)
    if lang == "ar":
        return f"{name} بعد {_minutes_ar(minutes)}", _body("استعد للصلاة", clock, where)
    return f"{name} in {minutes} min", _body("Get ready for prayer", clock, where)


def at(lang, key, when, use24, place, arabic_place=""):
    """(title, body) of the notice sent when a prayer begins."""
    name, clock, where = prayer_name(lang, key, when), _clock(when, use24, lang), _place(lang, place, arabic_place)
    if lang == "ar":
        return f"حان وقت صلاة {name}", _body(clock, where)
    return f"It's time for {name}", _body(clock, where)


def button(lang):
    """Label of the button under the reminder; it just dismisses the notification."""
    return "سأستعد" if lang == "ar" else "I'll get ready"

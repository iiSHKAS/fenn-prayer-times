"""Everything that is drawn: taskbar item, hover preview, popup, settings."""

import fenn
import places
import prayer
import ui
from i18n import REGIONS

JUST_STARTED_MIN = 5     # the item says "Adhan now" for this long after a prayer begins




# choices shown as chips: (text key, stored value)
TABS = ["tab_location", "tab_method", "tab_alerts", "tab_display"]
BAR_STYLES = [("countdown", "Countdown"), ("time", "Time"), ("bar_compact", "Compact")]
ASR_SCHOOLS = [("asr_standard", 1), ("asr_hanafi", 2)]
HIGH_LAT = [("hl_auto", "auto"), ("hl_middle", "middle"), ("hl_seventh", "seventh"), ("hl_angle", "angle")]
LANG_CHOICES = [("lang_system", "auto"), ("lang_en", "en"), ("lang_ar", "ar")]
NOTIFY_LANGS = LANG_CHOICES
UI_LANGS = LANG_CHOICES
WARN_MINUTES = [5, 10, 15, 20]
NOTIFY_BEFORE = [0, 5, 10, 15, 20, 30]
TUNE_LIMIT = 10
METHOD_KEYS = list(prayer.METHODS)

def _idx(options, value, key=lambda o: o):
    for i, o in enumerate(options):
        if key(o) == value:
            return i
    return 0


# --- the moment ------------------------------------------------------------------

class Ctx:
    """Everything the views need about 'now', worked out once."""

    def __init__(self, now, spec, cfg, pal, lang):
        self.now, self.spec, self.cfg, self.pal, self.L = now, spec, cfg, pal, lang
        self.st = st = prayer.status(now, spec)
        self.today = today = prayer.day_times(now.date(), spec)
        self.place = lang.place_name(cfg["place"])

        self.night = now >= today["maghrib"] or now < today["fajr"]     # day: Fajr to Maghrib
        self.base = pal.night if self.night else pal.day
        if st["since"].total_seconds() / 60 < JUST_STARTED_MIN:
            self.state, self.color = "now", self.base
        elif cfg["warn"] and st["remaining"].total_seconds() / 60 <= cfg["warn_min"]:
            self.state, self.color = "soon", pal.soon
        else:
            self.state, self.color = "normal", self.base
        if self.state == "now" and st["prev"][0] == "maghrib":    # the sun is just setting: still the day's look
            self.night, self.base, self.color = False, pal.day, pal.day
        self.ink = ui.ink_for(self.color)

    @property
    def use24(self):
        return self.cfg["use24"]

    def label(self):
        """(small caption above the next prayer, its colour)."""
        L = self.L
        if self.state == "now":
            name = L.name(*self.st["prev"])
            mins = int(self.st["since"].total_seconds() // 60)
            text = L.t("now_cap", name=name) if mins < 1 else L.t("began_cap", name=name, n=mins)
            return L.caps(text), self.color
        return L.caps(L.t("tomorrow" if self.st["tomorrow"] else "next_prayer")), "faint"

    def time(self, dt, suffix=True):
        return self.L.time(dt, self.use24, suffix)

    def left(self, seconds=False):
        """Time to the next prayer, with seconds if asked to."""
        return self.L.remaining(self.st["remaining"], seconds)

    def tooltip(self):
        key, when = self.st["nxt"]
        L = self.L
        return L.tv("tip", name=L.name(key, when), time=self.time(when), x=self.left())


# --- taskbar item, panel and hover card: see panels.py ---------------------------

from panels import bar_view, popup_view, preview_view  # noqa: E402,F401


def bar_menu(cfg, L):
    return [
        fenn.menu_item("open_settings", L.tv("settings"), "sliders-horizontal"),
        fenn.menu_item("toggle_bar", L.tv("menu_bar_time" if cfg["bar"] == "Countdown" else "menu_bar_count"), "clock"),
        fenn.menu_item("toggle24", L.tv("menu_12" if cfg["use24"] else "menu_24"), "clock-countdown"),
        fenn.menu_item("refresh", L.tv("refresh"), "arrow-clockwise"),
    ]


# --- settings: see settings.py -----------------------------------------------------

def country_name(L, country):
    return places.COUNTRY_AR.get(country, country) if L.rtl else country


def region_name(L, region):
    return REGIONS.get(region, region) if L.rtl else region


def settings_view(ctx, s, width):
    import settings
    return settings.settings_view(ctx, s, width)

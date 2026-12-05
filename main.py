"""Prayer Times - a Fenn taskbar plugin. Works for any place on Earth;
the default is Umm al-Qura for Buraydah, Al-Qassim."""

import threading
import time

import fenn
import geo
import i18n
import notify
import places
import prayer
import texts
import ui
import views

app = fenn.Plugin()
SETTINGS_VERSION = 6

DEFAULTS = {
    "place": {"name": "Buraydah", "country": "Saudi Arabia", "lat": 26.3260, "lng": 43.9750, "tz": 3.0},
    "method": prayer.DEFAULT_METHOD, "asr": 1, "highlat": "auto", "tune": {},
    "bar": "Countdown", "use24": False, "seconds": False, "ramadan_isha": False,
    "warn": True, "warn_min": 10,
    "notify": True, "notify_before": 15, "notify_at": True, "notify_lang": "auto", "silent": False,
    "auto_open": False, "lang": "auto",
    "v": SETTINGS_VERSION,
}
V1_CITIES = {"buraydah": "Buraydah", "unaizah": "Unaizah", "ar-rass": "Ar Rass", "al-mithnab": "Al Mithnab"}


def _choice(value, allowed, default):
    return value if value in allowed else default


def load_cfg():
    saved = app.load("settings", {}) or {}
    cfg = {k: (dict(v) if isinstance(v, dict) else v) for k, v in DEFAULTS.items()}
    cfg.update({k: v for k, v in saved.items() if k in DEFAULTS})
    if "place" not in saved and saved.get("city") in V1_CITIES:  # settings of the first version
        cfg["place"] = places.place_of(places.BY_NAME[V1_CITIES[saved["city"]].lower()])
    if saved.get("v", 1) < 3 and saved.get("notify_before") == 10:  # the old default became 15
        cfg["notify_before"] = DEFAULTS["notify_before"]
    cfg["v"] = SETTINGS_VERSION

    p = cfg["place"] if isinstance(cfg["place"], dict) else {}
    try:
        cfg["place"] = {"name": str(p.get("name") or "Custom location"), "country": str(p.get("country") or ""),
                        "lat": max(-90.0, min(90.0, float(p["lat"]))),
                        "lng": max(-180.0, min(180.0, float(p["lng"]))),
                        "tz": None if p.get("tz") is None else max(-12.0, min(14.0, float(p["tz"])))}
    except (KeyError, TypeError, ValueError):
        cfg["place"] = dict(DEFAULTS["place"])
    cfg["method"] = _choice(cfg["method"], prayer.METHODS, prayer.DEFAULT_METHOD)
    cfg["asr"] = _choice(cfg["asr"], (1, 2), 1)
    cfg["highlat"] = _choice(cfg["highlat"], prayer.HIGH_LAT_MODES, "auto")
    cfg["bar"] = _choice(cfg["bar"], [v for _, v in views.BAR_STYLES], "Countdown")
    cfg["warn_min"] = _choice(cfg["warn_min"], views.WARN_MINUTES, 10)
    cfg["notify_before"] = _choice(cfg["notify_before"], views.NOTIFY_BEFORE, 15)
    cfg["notify_lang"] = _choice(cfg["notify_lang"], [v for _, v in views.NOTIFY_LANGS], "auto")
    cfg["lang"] = _choice(cfg["lang"], [v for _, v in views.UI_LANGS], "auto")
    for flag in ("use24", "seconds", "ramadan_isha", "warn", "notify", "notify_at", "silent", "auto_open"):
        cfg[flag] = bool(cfg[flag])
    tune = cfg["tune"] if isinstance(cfg["tune"], dict) else {}
    cfg["tune"] = {k: max(-views.TUNE_LIMIT, min(views.TUNE_LIMIT, int(v)))
                   for k, v in tune.items() if k in prayer.PRAYERS and isinstance(v, (int, float)) and int(v)}
    return cfg


cfg = load_cfg()


def _browse_state():
    """Which region / country / province the pickers show: those of the saved place."""
    country = cfg["place"]["country"]
    region = places.region_of(country)
    if not (region and country in places.countries(region)):
        return region, None, None
    return region, country, places.admin_of(cfg["place"])


_region, _country, _admin = _browse_state()
# widths Fenn gives the popup / hover card (points), updated by "layout" messages
ui_state = {"settings": False, "tab": 0, "query": "", "results": [], "msg": "", "msg_error": False,
            "searched": False, "region": _region, "country": _country, "admin": _admin, "dd": None, "geo": False, "visit": int(time.time()) % 1000000,   # makes the scroll id of the settings new each run
            "popup_w": 448, "preview_w": 336, "alerted": None, "opened": None, "first": True}
notified = set(app.load("notified", []) or [])


def current_spec():
    p = cfg["place"]
    return prayer.Spec(p["lat"], p["lng"], p["tz"], cfg["method"], cfg["asr"], cfg["highlat"],
                       tuple(sorted(cfg["tune"].items())), cfg["ramadan_isha"])


# Drawing ----------------------------------------------------------------------------

def language():
    return i18n.Lang(i18n.resolve(cfg["lang"]))


def refresh(force=False):
    spec = current_spec()
    L = language()
    ctx = views.Ctx(prayer.now_at(spec), spec, cfg, ui.Palette(app.dark), L)
    check_notifications(ctx)
    if force:
        app._sent.clear()  # re-send everything (the taskbar was just switched on)
    if not app.taskbar:
        return

    # Send "view" without "segments": fenn.Plugin.bar() adds an empty list that hides the item.
    bar_v, bar_w = views.bar_view(ctx)
    app._once("bar", fenn._clean({"type": "bar", "view": bar_v, "width": bar_w,
                                  "tooltip": ctx.tooltip(), "menu": views.bar_menu(cfg, L)}))
    # Seconds are only worth drawing where they can be seen: the bar, and the card while it is up.
    # The rest changes by the minute, so it is drawn from the start of the minute and identical
    # messages are not sent again.
    pctx = ctx
    if cfg["seconds"]:
        pctx = views.Ctx(ctx.now.replace(second=0, microsecond=0), spec, cfg, ctx.pal, L)
    live = cfg["seconds"] and app.preview_open
    if app.popup_open:      # the panel is up: a card on top of it would overlap it, so there is none
        app.clear_preview()
    else:
        app.preview(views.preview_view(ctx if live else pctx, ui_state["preview_w"], live))
    # the panel too, but only while it is open: the whole card is sent every second then
    live_panel = cfg["seconds"] and app.popup_open
    panel = ctx if live_panel else pctx
    if ui_state["settings"]:
        app.popup(views.settings_view(ctx, ui_state, ui_state["popup_w"]))
    else:
        app.popup(views.popup_view(panel, ui_state["popup_w"], live_panel))
    maybe_open_panel(ctx)


def maybe_open_panel(ctx):
    """With the option on, the panel opens once, shortly before each prayer."""
    key, when = ctx.st["nxt"]
    lead = cfg["notify_before"] or cfg["warn_min"]
    inside = 0 < ctx.st["remaining"].total_seconds() / 60 <= lead
    if not (cfg["auto_open"] and inside) or ui_state["opened"] == when:
        if ui_state["first"] and inside:
            ui_state["opened"] = when  # started inside the window: don't pop up at launch
        ui_state["first"] = False
        return
    ui_state["first"] = False
    ui_state["opened"] = when
    app.open_popup()


def next_tick():
    """Seconds until the screen next changes: the next second, or the next minute."""
    if cfg["seconds"]:
        return 1.03 - (time.time() % 1)
    return 60.4 - (time.time() % 60)


def tick():
    refresh()
    app.retime(tick, next_tick())


def save():
    app.save("settings", cfg)


def set_cfg(key, value):
    cfg[key] = value
    save()
    refresh()


# Notifications ------------------------------------------------------------------------

def _send_once(tag, title, body, button=None):
    if tag in notified:
        return
    notified.add(tag)
    if len(notified) > 40:  # keep the file small: the newest tags sort last
        for old in sorted(notified)[:-30]:
            notified.discard(old)
    app.save("notified", sorted(notified))
    notify.toast(title, body, silent=cfg["silent"], button=button)


def check_notifications(ctx):
    if not cfg["notify"]:
        return
    st = ctx.st
    lang = texts.resolve(cfg["notify_lang"])
    place = cfg["place"]["name"]
    arabic = places.BY_NAME.get(place.lower(), {}).get("ar", "")
    key, when = st["nxt"]
    if cfg["notify_before"] and 0 < st["remaining"].total_seconds() / 60 <= cfg["notify_before"]:
        title, body = texts.before(lang, key, prayer.minutes_up(st["remaining"]), when, ctx.use24, place, arabic)
        _send_once(f"{when:%Y%m%d%H%M}:{key}:before", title, body, texts.button(lang))
    pkey, pwhen = st["prev"]
    if cfg["notify_at"] and st["since"].total_seconds() < 120:
        title, body = texts.at(lang, pkey, pwhen, ctx.use24, place, arabic)
        _send_once(f"{pwhen:%Y%m%d%H%M}:{pkey}:at", title, body)


# Fenn's own messages ---------------------------------------------------------------

@app.on_message("hello")
@app.on_message("taskbar")
@app.on_message("theme")
def on_shell(_):
    refresh(force=True)


@app.on_message("popup_open")
@app.on_message("popup_close")
def on_popup_toggle(_):
    refresh()       # takes the hover card away while the panel is open, and brings it back after


@app.on_message("preview_open")
def on_preview_open(_):
    if cfg["seconds"]:
        refresh()


@app.on_message("layout")
def on_layout(msg):
    target, width = msg.get("target"), msg.get("width")
    if target in ("popup", "preview") and width and int(width) != ui_state[target + "_w"]:
        ui_state[target + "_w"] = int(width)
        refresh()


# Controls ---------------------------------------------------------------------------

def _index(e):
    return e["value"]["index"]


@app.on("settings")
def on_settings(_):
    ui_state["settings"] = not ui_state["settings"]
    ui_state["visit"] += 1       # a new scroll position: the panel starts at its top
    refresh()


@app.on("refresh")
def on_refresh(_):
    refresh(force=True)


def _tab(i):
    def handler(_):
        if i == ui_state["tab"] and not ui_state["dd"] and not ui_state["msg"]:
            return
        ui_state.update(tab=i, msg="", dd=None, visit=ui_state["visit"] + 1)
        refresh()
    return handler


for _i in range(len(views.TABS)):
    app.on(f"tab:{_i}")(_tab(_i))


# -- location
def _apply_place(p):
    """Use a preset city, with the calculation method usually followed there."""
    L = language()
    cfg["place"] = places.place_of(p)
    cfg["method"] = p["method"]
    cfg["tune"] = {}
    region = places.region_of(p["country"])
    ui_state.update(query="", results=[], searched=False, dd=None, region=region, country=p["country"],
                    admin=places.admin_of(cfg["place"]),
                    msg=f"{L.place_name(cfg['place'])}: {L.method_name(p['method'], prayer.METHODS[p['method']]['short'])}",
                    msg_error=False)
    save()
    refresh()


@app.on("q")
def on_query(e):
    ui_state["query"] = str(e.get("value") or "")
    ui_state["results"] = places.search(ui_state["query"])
    ui_state["searched"] = bool(ui_state["query"].strip())
    ui_state["msg"] = ""
    refresh()


def _pick(i):
    def handler(_):
        if i < len(ui_state["results"]):
            _apply_place(ui_state["results"][i])
    return handler


for _i in range(8):
    app.on(f"pick:{_i}")(_pick(_i))


# world pickers: region -> country -> city. A header toggles its list; one is open at a time.
def _toggle(name):
    def handler(_):
        ui_state["dd"] = None if ui_state["dd"] == name else name
        refresh()
    return handler


for _name in ("region", "country", "admin", "city", "method", "coords"):
    app.on(f"dd:{_name}")(_toggle(_name))


def _pick_region(i):
    def handler(_):
        if i < len(places.REGIONS):
            ui_state.update(region=places.REGIONS[i], country=None, admin=None, dd="country")
            refresh()
    return handler


def _pick_country(i):
    def handler(_):
        choices = places.countries(ui_state["region"], language().rtl) if ui_state["region"] else []
        if i >= len(choices):
            return
        country = choices[i]
        ui_state.update(country=country, admin=None)
        if places.admins(country):
            ui_state["dd"] = "admin"
        elif len(places.cities(country)) == 1:     # nothing left to choose
            return _apply_place(places.cities(country)[0])
        else:
            ui_state["dd"] = "city"
        refresh()
    return handler


def _pick_admin(i):
    def handler(_):
        provinces = places.admins(ui_state["country"]) if ui_state["country"] else []
        if i < len(provinces):
            ui_state.update(admin=provinces[i], dd="city")
            refresh()
    return handler


def _pick_city(i):
    def handler(_):
        country = ui_state["country"]
        if not country:
            return
        cities = places.cities(country, ui_state["admin"] if places.admins(country) else None)
        if i < len(cities):
            _apply_place(cities[i])
    return handler


for _i in range(len(places.REGIONS)):
    app.on(f"reg:{_i}")(_pick_region(_i))
for _i in range(max(len(places.countries(r)) for r in places.REGIONS)):
    app.on(f"cty:{_i}")(_pick_country(_i))
for _i in range(max(len(places.admins(c)) for c in ("Saudi Arabia",))):
    app.on(f"adm:{_i}")(_pick_admin(_i))
for _i in range(places.biggest_group()):
    app.on(f"cit:{_i}")(_pick_city(_i))


def _error(err):
    key = str(err)
    return language().t(key) if key.startswith("err_") else key


@app.on("coords")
def on_coords(e):
    try:
        lat, lng = places.parse_coords(str(e.get("value") or ""))
    except ValueError as err:
        ui_state.update(msg=_error(err), msg_error=True)
    else:
        old = cfg["place"]
        cfg["place"] = {"name": "Custom location", "country": "", "lat": lat, "lng": lng, "tz": old["tz"]}
        ui_state.update(msg=language().t("loc_updated"), msg_error=False)
        save()
    refresh()


@app.on("tz")
def on_tz(e):
    try:
        tz = places.parse_tz(str(e.get("value") or ""))
    except ValueError as err:
        ui_state.update(msg=_error(err), msg_error=True)
    else:
        cfg["place"] = dict(cfg["place"], tz=tz)
        ui_state.update(msg=language().t("tz_set", tz=places.tz_label(tz)), msg_error=False)
        save()
    refresh()


# -- detect the location
@app.on("locate")
def on_locate(_):
    if ui_state["geo"]:
        return
    ui_state.update(geo=True, msg="", dd=None)
    refresh()

    def work():
        try:
            app.post({"type": "geo_done", "result": geo.detect()})
        except geo.GeoError as err:
            app.post({"type": "geo_done", "error": str(err)})
        except Exception as err:  # never leave the button stuck on "Detecting"
            app.post({"type": "geo_done", "error": f"{type(err).__name__}: {err}"})
    threading.Thread(target=work, daemon=True).start()


@app.on_message("geo_done")
def on_geo_done(msg):
    ui_state["geo"] = False
    L = language()
    if "result" in msg:
        place, method, source = msg["result"]
        cfg["place"] = place
        cfg["method"] = method
        cfg["tune"] = {}
        ui_state.update(query="", results=[], searched=False, dd=None, region=places.region_of(place["country"]),
                        country=place["country"] if place["country"] else None, admin=places.admin_of(place),
                        msg=L.t("loc_found" if source == "windows" else "loc_found_ip", name=L.place_name(place)), msg_error=False)
        save()
    else:
        ui_state.update(msg=_error(msg.get("error", "err_geo")), msg_error=True)
    refresh()


# -- method
def _method(key):
    def handler(_):
        cfg["method"] = key
        cfg["tune"] = {}
        ui_state["dd"] = None
        save()
        refresh()
    return handler


for _k in prayer.METHODS:
    app.on(f"method:{_k}")(_method(_k))


@app.on("ramadan_isha")
def on_ramadan_isha(e):
    set_cfg("ramadan_isha", bool(e["value"]))


@app.on("asr")
def on_asr(e):
    set_cfg("asr", views.ASR_SCHOOLS[_index(e)][1])


@app.on("highlat")
def on_highlat(e):
    set_cfg("highlat", views.HIGH_LAT[_index(e)][1])


def _tuner(key, step):
    def handler(_):
        value = max(-views.TUNE_LIMIT, min(views.TUNE_LIMIT, cfg["tune"].get(key, 0) + step))
        tune = dict(cfg["tune"])
        if value:
            tune[key] = value
        else:
            tune.pop(key, None)
        set_cfg("tune", tune)
    return handler


for _key in prayer.PRAYERS:
    app.on(f"adj:{_key}:-")(_tuner(_key, -1))
    app.on(f"adj:{_key}:+")(_tuner(_key, +1))


# -- alerts
@app.on("notify")
def on_notify(e):
    set_cfg("notify", bool(e["value"]))


@app.on("notify_before")
def on_notify_before(e):
    set_cfg("notify_before", views.NOTIFY_BEFORE[_index(e)])


@app.on("notify_at")
def on_notify_at(e):
    set_cfg("notify_at", bool(e["value"]))


@app.on("silent")
def on_silent(e):
    set_cfg("silent", bool(e["value"]))


@app.on("notify_lang")
def on_notify_lang(e):
    set_cfg("notify_lang", views.NOTIFY_LANGS[_index(e)][1])


@app.on("warn")
def on_warn(e):
    set_cfg("warn", bool(e["value"]))


@app.on("warn_min")
def on_warn_min(e):
    set_cfg("warn_min", views.WARN_MINUTES[_index(e)])


@app.on("auto_open")
def on_auto_open(e):
    set_cfg("auto_open", bool(e["value"]))


@app.on("test_toast")
def on_test_toast(_):
    """Sends exactly what the reminder before the next prayer looks like."""
    L = language()
    spec = current_spec()
    now = prayer.now_at(spec)
    key, when = prayer.status(now, spec)["nxt"]
    lang = texts.resolve(cfg["notify_lang"])
    place = cfg["place"]["name"]
    arabic = places.BY_NAME.get(place.lower(), {}).get("ar", "")
    title, body = texts.before(lang, key, cfg["notify_before"] or 15, when, cfg["use24"], place, arabic)
    ok = notify.toast(title, body, silent=cfg["silent"], button=texts.button(lang))
    ui_state.update(msg=L.t("test_sent" if ok else "test_failed"), msg_error=not ok)
    refresh()


# -- display
@app.on("bar")
def on_bar(e):
    set_cfg("bar", views.BAR_STYLES[_index(e)][1])


@app.on("seconds")
def on_seconds(e):
    cfg["seconds"] = bool(e["value"])
    save()
    app.retime(tick, 0.05)     # redraw at once and switch the rhythm


@app.on("lang")
def on_lang(e):
    set_cfg("lang", views.UI_LANGS[_index(e)][1])


@app.on("use24")
def on_use24(e):
    set_cfg("use24", bool(e["value"]))


# -- the settings controls are canvases: a click flips a switch ("tg:NAME") or picks a cell ("ch:NAME:N").
# Each goes through the handler the matching native control had.
def _flip(name):
    return lambda _: app._events[name]({"value": not cfg[name]})


def _pickcell(name, i):
    return lambda _: app._events[name]({"value": {"index": i}})


for _name in ("ramadan_isha", "notify", "notify_at", "silent", "warn", "auto_open", "seconds", "use24"):
    app.on(f"tg:{_name}")(_flip(_name))
for _name, _options in (("asr", views.ASR_SCHOOLS), ("highlat", views.HIGH_LAT), ("notify_before", views.NOTIFY_BEFORE),
                        ("notify_lang", views.NOTIFY_LANGS), ("warn_min", views.WARN_MINUTES),
                        ("bar", views.BAR_STYLES), ("lang", views.UI_LANGS)):
    for _i in range(len(_options)):
        app.on(f"ch:{_name}:{_i}")(_pickcell(_name, _i))


# -- right-click menu on the taskbar item
@app.on("open_settings")
def on_open_settings(_):
    ui_state["settings"] = True
    ui_state["visit"] += 1
    refresh()
    app.open_popup()


@app.on("toggle_bar")
def on_toggle_bar(_):
    set_cfg("bar", "Time" if cfg["bar"] == "Countdown" else "Countdown")


@app.on("toggle24")
def on_toggle24(_):
    set_cfg("use24", not cfg["use24"])


app.every(next_tick(), tick)
app.run()

"""The three faces of the plugin: the item on the taskbar, the hover card and the panel.

All of it is canvas drawing (see scene.py); `ctx` is a views.Ctx, the moment worked out once."""

import math
from datetime import timedelta

import fenn
import icons
import prayer
import scene
import ui
from scene import V

KEYS5 = ("fajr", "dhuhr", "asr", "maghrib", "isha")


class Theme:
    """Colours of the day (gold) or of the night (violet), as in the design."""

    def __init__(self, night, dark=True):
        self.night = night
        if dark:
            self.txt, self.txt2, self.txt3 = "#F3F5FA", "#E4E7EF", "#C3C9D8"
            self.card, self.card_done, self.card_line, self.card_line_done = "#FFFFFF0F", "#FFFFFF09", "#FFFFFF1A", "#FFFFFF0F"
            self.btn, self.btn_line, self.glyph, self.dots_off = "#FFFFFF0D", "#FFFFFF16", "#D7DBE6", "#FFFFFF2E"
            self.card_ink, self.card_ink_done = "#FFFFFF", "#C3C9D8"
        else:   # a light Fenn: the painted scenes stay as they are, what sits on the surface turns dark
            self.txt, self.txt2, self.txt3 = "#171923", "#2B2F3F", "#4A4F63"
            self.card, self.card_done, self.card_line, self.card_line_done = "#0000000A", "#00000006", "#00000018", "#0000000F"
            self.btn, self.btn_line, self.glyph, self.dots_off = "#0000000A", "#00000018", "#3A3F52", "#00000026"
            self.card_ink, self.card_ink_done = "#171923", "#4A4F63"
        if night:
            self.accent, self.glow = "#B9A0FF", "#9B7BFF"
            self.grad = ("#D2C2FF", "#9E80FF")
            self.ink, self.ink_soft = "#170C3D", "#2B1A5E"
            self.dim, self.sub = "#A29CC2", "#D8CBFF"
            self.logo = ("#B9A0FF", "#6A45F0")
            self.logo_ink = "#FFFFFF"
            self.glass, self.pill = "#0A082873", "#0A082888"
            self.arc0, self.arc1 = "#C9B6FF8C", "#E2D7FF"
            self.tick, self.tick_ink = "#E6DDFF", "#2A1D63"
            self.dark = "#0B0A25"
            self.bar = ("#D8CBFF", "#9E80FF")
        else:
            self.accent, self.glow = "#FFC24D", "#FFD77A"
            self.grad = ("#FFD98A", "#F5A524")
            self.ink, self.ink_soft = "#2B1A00", "#4A2E00"
            self.dim, self.sub = "#9AA3BA", "#FFE2A3"
            self.logo = ("#FFDB8A", "#F59E0B")
            self.logo_ink = "#3A2300"
            self.glass, self.pill = "#0C1C545C", "#0E1E5480"
            self.arc0, self.arc1 = "#FFFFFFA6", "#FFE6A3"
            self.tick, self.tick_ink = "#FFFFFF", "#1A4BA3"
            self.dark = "#24315C"
            self.bar = ("#FFE3A0", "#F5A524")

        if not dark:
            self.dim = "#5E606C"
            self.ui = "#6C4DFF" if night else "#C77A00"     # the accent where it sits on the light surface
        else:
            self.ui = self.accent

    def stops(self):
        return ((0, self.grad[0]), (1, self.grad[1]))


# --- the dial ------------------------------------------------------------------------

ARC_CX, ARC_CY, ARC_R, ARC_SPAN = 224.0, 331.1, 207.1, 62.7     # design units: an arc through 5 prayer ticks


def arc_at(f):
    a = math.radians(-ARC_SPAN + 2 * ARC_SPAN * f)
    return ARC_CX + ARC_R * math.sin(a), ARC_CY - ARC_R * math.cos(a)


def arc_points(f0, f1, per=14.0):
    n = max(2, int(abs(f1 - f0) * 2 * math.radians(ARC_SPAN) * ARC_R / per))
    return [arc_at(f0 + (f1 - f0) * i / n) for i in range(n + 1)]


def dial(ctx):
    """([(key, f, datetime)], f_now): the ticks along the arc and where the sun (or moon) is.
    From Fajr to Isha the five prayers are spaced evenly; between Isha and the next Fajr the
    arc is the night itself, from one to the other."""
    now, today = ctx.now, ctx.today
    if today["fajr"] <= now <= today["isha"]:
        times = [today[k] for k in KEYS5]
        ticks = [(k, i / 4, t) for i, (k, t) in enumerate(zip(KEYS5, times))]
        f = 1.0
        for i in range(4):
            if times[i] <= now < times[i + 1]:
                span = (times[i + 1] - times[i]).total_seconds()
                f = (i + ((now - times[i]).total_seconds() / span if span else 0)) / 4
                break
        return ticks, f
    start, end = (today["isha"], prayer.day_times(now.date() + timedelta(days=1), ctx.spec)["fajr"]) if now > today["isha"] else \
                 (prayer.day_times(now.date() - timedelta(days=1), ctx.spec)["isha"], today["fajr"])
    span = (end - start).total_seconds()
    return [("isha", 0.0, start), ("fajr", 1.0, end)], max(0.0, min(1.0, (now - start).total_seconds() / span))


def _caption(ctx, th):
    text, color = ctx.label()
    return text, ("#FFFFFFCC" if color == "faint" else th.accent)


# --- the panel -----------------------------------------------------------------------

HERO_W, HERO_H = 448.0, 300.0
CARD_H = 96
FOOT_H = 40
GAP = 12


def hero(c, ctx, th, W, seconds):
    """The big sky card: sun path, prayer ticks, next prayer and time left."""
    L, st, now = ctx.L, ctx.st, ctx.now
    s = W / HERO_W
    v = V(c, s)
    night = ctx.night
    scene.hero_scene(v, night)
    ticks, f_now = dial(ctx)
    next_key = st["nxt"][0]

    # the path: dots ahead of the sun, a glowing line behind it
    L_arc = 2 * math.radians(ARC_SPAN) * ARC_R
    k = 0
    while True:
        f = f_now + (k + 0.5) * 8.0 / L_arc
        if f >= 1.0:
            break
        x, y = arc_at(f)
        v.circle(x, y, 1.3, fill="#FFFFFFD9" if not night else "#FFFFFF8C")
        k += 1
    if f_now > 0.005:
        pts = arc_points(0, f_now)
        v.line(pts, ui.alpha(th.glow, 0x66), 9)
        chunks = 4
        for i in range(chunks):
            v.line(arc_points(f_now * i / chunks, f_now * (i + 1) / chunks), ui.mix(th.arc0[:7], th.arc1, (i + .5) / chunks), 3.6)

    # ticks
    for key, f, dt in ticks:
        x, y = arc_at(f)
        if dt <= now and key != next_key:
            v.circle(x, y, 7, fill=th.tick)
            v.line([(x - 3, y + .3), (x - 1, y + 2.4), (x + 3.2, y - 2.2)], th.tick_ink, 1.8)
        elif key == next_key:
            v.circle(x, y, 16, stroke=ui.alpha(th.accent, 0x4D), width=1)
            v.circle(x, y, 11.5, fill=ui.alpha(th.accent, 0x38))
            v.circle(x, y, 7.5, fill=th.dark, stroke=th.accent, width=2.5)
            v.circle(x, y, 2.6, fill=th.accent)
        else:
            v.circle(x, y, 5.5, fill="#14225473", stroke="#FFFFFFE6", width=1.6)

    # the sun or the moon
    ox, oy = arc_at(f_now)
    scene.orb(v, ox, oy, night, scene.at(scene.NIGHT_SKY if night else scene.DAY_SKY, oy / HERO_H))

    # prayer names
    for key, f, dt in ticks:
        x, y = arc_at(f)
        name = L.name(key, dt)
        w = ui.text_width(name, 11, True) * 1.04 + 18
        ends = f in (0.0, 1.0)
        near = math.hypot(x - ox, y - oy) < 70           # the sun or moon sits right there: put the name on the other side
        top = y - 40 if ends and not near else y + 18
        nxt = key == next_key
        v.rect(x - w / 2, top, w, 20, fill=th.accent if nxt else th.pill, radius=10,
               stroke=th.accent if nxt else "#FFFFFF29")
        v.text(x, top + 10, name, size=11, color=th.ink if nxt else ("#FFFFFF" if dt > now else "#FFFFFFD1"),
               anchor="center", bold=True)

    # next prayer, top left
    caption, ccolor = _caption(ctx, th)
    key, when = st["nxt"]
    v.text(20, 24, caption, size=10, color=ccolor, bold=True)
    name = L.name(key, when)
    v.text(20, 56, name, size=38 if not L.rtl else 34, color="#FFFFFF", bold=True)
    v.text(20, 90, ctx.time(when), size=15, color=th.sub, bold=True)

    # time left, top right
    gw = 124
    gx = HERO_W - 16 - gw
    v.rect(gx, 16, gw, 74, fill=th.glass, radius=14, stroke="#FFFFFF38")
    v.text(gx + 12, 32, L.caps(L.t("time_left")), size=9.5, color="#FFFFFFC7", bold=True)
    v.text(gx + 12, 54, ctx.left(seconds), size=22 if not L.rtl else 20, color="#FFFFFF", bold=True)
    v.rect(gx + 12, 72, gw - 24, 4, fill="#FFFFFF33", radius=2)
    p = st["progress"] if ctx.state != "now" else 1.0
    if p > 0.01:
        v.rect(gx + 12, 72, max(4.0, (gw - 24) * p), 4, fill=th.accent, radius=2)

    c.rect(0, 0, W, HERO_H * s, stroke="#FFFFFF1F", radius=22 * s)


def cards(c, ctx, th, W, y0):
    """The five prayers as five cards: done, next, and still to come."""
    L, pal, now = ctx.L, ctx.pal, ctx.now
    gap = 8
    cw = (W - 4 * gap) / 5
    next_key = None if ctx.st["tomorrow"] else ctx.st["nxt"][0]
    for i, key in enumerate(KEYS5):
        x = i * (cw + gap)
        t = ctx.today[key]
        passed = t <= now
        nxt = key == next_key
        cx = x + cw / 2
        if nxt:
            v = V(c, 1.0, x, y0)
            scene.gradient_rect(v, 0, 0, cw, CARD_H, th.stops(), radius=16, step=6)
            ink, ink2, icon_col = th.ink, th.ink, th.ink
        else:
            c.rect(x, y0, cw, CARD_H, fill=th.card_done if passed else th.card, radius=16,
                   stroke=th.card_line_done if passed else th.card_line)
            ink, ink2 = th.dim if passed else th.txt2, th.card_ink_done if passed else th.card_ink
            icon_col = ink
        icons.draw(c, key, cx, y0 + 25, 22, icon_col)
        c.text(cx, y0 + 58, L.name(key, t), size=12.5, color=ink, anchor="center", bold=True)
        _time(c, L, ctx, t, cx, y0 + 77, ink2, small=ink if not nxt else th.ink)
        if nxt:
            badge = L.caps(L.t("next_badge"))
            bw = ui.text_width(badge, 8.5, True) + 10
            c.rect(x + cw - 7 - bw, y0 + 7, bw, 15, fill=th.ink, radius=7.5)
            c.text(x + cw - 7 - bw / 2, y0 + 14.5, badge, size=8.5, color=th.accent, anchor="center", bold=True)
        elif passed:
            bx, by = x + cw - 14.5, y0 + 14.5
            c.circle(bx, by, 7.5, fill="#22A45D")
            c.line([(bx - 3, by + .2), (bx - .8, by + 2.4), (bx + 3.2, by - 2.2)], "#FFFFFF", 1.6)


def _time(c, L, ctx, t, cx, cy, color, small):
    """5:15 with a small AM/PM next to it (a 24-hour clock or Arabic keeps one text)."""
    if ctx.use24 or L.rtl:
        c.text(cx, cy, ctx.time(t), size=15 if ctx.use24 else 13.5, color=color, anchor="center", bold=True)
        return
    num = ctx.time(t, False)
    suf = "AM" if t.hour < 12 else "PM"
    w1, w2 = ui.text_width(num, 15, True), ui.text_width(suf, 10, True) + 2
    x = cx - (w1 + w2) / 2
    c.text(x, cy, num, size=15, color=color, bold=True)
    c.text(x + w1 + 2, cy + 1.5, suf, size=10, color=small, bold=True)


def footer(c, ctx, th, W, y0):
    L, now = ctx.L, ctx.now
    cy = y0 + FOOT_H / 2
    icons.draw(c, "sunrise", 14, cy, 16, th.ui)
    label = L.name("sunrise")
    c.text(30, cy, label, size=12.5, color=th.dim)
    c.text(30 + ui.text_width(label, 12.5) + 8, cy, ctx.time(ctx.today["sunrise"]), size=12.5, color=th.txt, bold=True)
    done = sum(1 for k in KEYS5 if ctx.today[k] <= now)
    txt = L.t("n_of_5", n=done)
    c.text(W - 6, cy, txt, size=12.5, color=th.dim, anchor="end")
    x = W - 6 - ui.text_width(txt, 12.5) - 14
    for i in range(4, -1, -1):
        c.circle(x - (4 - i) * 10, cy, 3, fill=th.ui if i < done else th.dots_off)


def body_canvas(ctx, W, seconds=False):
    th = Theme(ctx.night, ctx.pal.dark)
    s = W / HERO_W
    h_hero = HERO_H * s
    y_cards = h_hero + GAP
    y_foot = y_cards + CARD_H + GAP
    c = ui.Canvas(W, round(y_foot + FOOT_H), ctx.L)
    hero(c, ctx, th, W, seconds)
    cards(c, ctx, th, W, y_cards)
    footer(c, ctx, th, W, y_foot)
    return c


def _button(L, th, name, id):
    c = ui.Canvas(40, 44, L)
    c.rect(0.5, 2.5, 39, 39, fill=th.btn, radius=12, stroke=th.btn_line)
    c.glyph(20, 22, name, 18, th.glyph)
    return c.node(id=id)


def header(ctx, W):
    L, th = ctx.L, Theme(ctx.night, ctx.pal.dark)
    left_w = max(120, int(W) - 96)
    c = ui.Canvas(left_w, 44, L)
    v = V(c)
    scene.gradient_rect(v, 0, 2, 40, 40, ((0, th.logo[0]), (1, th.logo[1])), radius=12, step=5)
    icons.draw(c, "mosque", 20, 22.5, 22, th.logo_ink, bg=th.logo[1])
    c.text(52, 14, L.t("title"), size=17, color=th.txt, bold=True)
    c.text(52, 33, f"{L.date(ctx.now)} · {L.hijri(ctx.now.date(), prayer.hijri(ctx.now.date()))}", size=12, color=th.dim)
    return _row(L, [c.node(), _button(L, th, "arrow-clockwise", "refresh"), _button(L, th, "sliders-horizontal", "settings")])


def _row(L, children):
    return fenn.row(list(reversed(children)) if L.rtl else children, gap=8)   # no align: a centred row would take the whole height


def popup_view(ctx, width, seconds=False):
    W = max(300, min(640, int(width)))
    return fenn.column([header(ctx, W), body_canvas(ctx, W, seconds).node()], gap=GAP, id="main")


# --- the hover card ------------------------------------------------------------------

MINI_W, MINI_H = 340.0, 112.0


def preview_view(ctx, width, seconds=False):
    """The card under the pointer: sky with the next prayer, the time left, the day at a glance."""
    L, st, now = ctx.L, ctx.st, ctx.now
    th = Theme(ctx.night, ctx.pal.dark)
    W = max(260, int(width))
    s = W / MINI_W
    hh = MINI_H * s
    c = ui.Canvas(W, round(hh + 10 + 30 + 10 + 52), L)
    v = V(c, s)
    scene.mini_scene(v, ctx.night)

    caption, ccolor = _caption(ctx, th)
    key, when = st["nxt"]
    v.text(14, 17, caption, size=9.5, color=ccolor, bold=True)
    v.text(14, 42, L.name(key, when), size=30 if not L.rtl else 27, color="#FFFFFF", bold=True)
    c.glyph(v.X(14 + 6.5), v.Y(69), "clock", 13, th.accent)
    v.text(30, 69, ctx.time(when), size=14, color="#FFFFFF", bold=True)

    place = ctx.place
    pw = ui.text_width(place, 11, True) * 1.04 + 7 + 11 + 4 + 9
    v.rect(W / s - 10 - pw, 10, pw, 22, fill=th.pill, radius=11, stroke="#FFFFFF2E")
    c.glyph(v.X(W / s - 10 - pw + 7 + 5.5), v.Y(21), "map-pin", 11, "#FFFFFF")
    v.text(W / s - 10 - pw + 7 + 11 + 4, 21, place, size=11, color="#FFFFFF", bold=True)
    c.rect(0, 0, W, hh, stroke="#FFFFFF1F", radius=12 * s)

    # time left and the progress to the next prayer
    y = hh + 10
    left = ctx.left(seconds)
    prev = L.name(*st["prev"])
    arrow = "←" if L.rtl else "→"
    c.text(4, y + 9, L.t("in", x=left), size=15, color=th.txt, bold=True)
    c.text(W - 4, y + 9, f"{prev} {arrow} {L.name(key, when)}", size=11, color=th.dim, anchor="end", bold=True)
    c.rect(4, y + 25, W - 8, 5, fill=th.dots_off, radius=2.5)
    p = st["progress"] if ctx.state != "now" else 1.0
    if p > 0.01:
        w = max(5.0, (W - 8) * p)
        c.rect(4, y + 25, w, 5, fill=th.bar[1], radius=2.5)
        c.rect(4, y + 25, w * .5, 5, fill=ui.mix(th.bar[0], th.bar[1], .5), radius=2.5)
        c.rect(4, y + 25, w * .22, 5, fill=th.bar[0], radius=2.5)

    # the five prayers
    y += 40
    gap = 4
    cw = (W - 4 * gap) / 5
    next_key = None if st["tomorrow"] else key
    for i, k in enumerate(KEYS5):
        x = i * (cw + gap)
        cx = x + cw / 2
        t = ctx.today[k]
        passed = t <= now
        if k == next_key:
            scene.gradient_rect(V(c, 1.0, x, y), 0, 0, cw, 52, th.stops(), radius=12, step=6)
            c.text(cx, y + 18, L.name(k, t), size=11, color=th.ink, anchor="center", bold=True)
            c.text(cx, y + 34, ctx.time(t, False), size=14, color=th.ink, anchor="center", bold=True)
        elif passed:
            c.rect(x, y, cw, 52, fill=th.card_done, radius=12)
            name = L.name(k, t)
            w = ui.text_width(name, 11, True) + 17
            sx = cx - w / 2
            bx, by = sx + 6.5, y + 18       # the same green badge as on the panel's cards, smaller
            c.circle(bx, by, 6.5, fill="#22A45D")
            c.line([(bx - 2.6, by + .2), (bx - .7, by + 2.1), (bx + 2.8, by - 1.9)], "#FFFFFF", 1.4)
            c.text(sx + 17, y + 18, name, size=11, color=th.dim, bold=True)
            c.text(cx, y + 34, ctx.time(t, False), size=14, color=th.txt3, anchor="center", bold=True)
        else:
            c.rect(x, y, cw, 52, fill=th.card, radius=12, stroke=th.card_line_done)
            c.text(cx, y + 18, L.name(k, t), size=11, color=th.txt2, anchor="center", bold=True)
            c.text(cx, y + 34, ctx.time(t, False), size=14, color=th.card_ink, anchor="center", bold=True)
    return c.node()


# --- the taskbar item ----------------------------------------------------------------

BAR_H = 40


def bar_view(ctx):
    """(view, width): a chip with a picture of the sky, the prayer and its countdown. Under the
    warning time it turns amber; for the first minutes of a prayer it is gold ("Adhan now")."""
    st, L, pal = ctx.st, ctx.L, ctx.pal
    th = Theme(ctx.night, pal.dark)
    style = ctx.cfg["bar"]
    state = ctx.state
    now_state = state == "now"
    if now_state:
        key, when, progress = st["prev"][0], st["prev"][1], 1.0
    else:
        key, when = st["nxt"]
        progress = st["progress"]
    name = L.name(key, when)
    clock = ctx.time(when)
    count = ctx.left(ctx.cfg["seconds"])
    if now_state:
        small, big = clock, L.t("adhan_now")
    elif state == "soon":
        small, big = L.t("in", x="").strip(), count
    elif style == "Time":
        small, big = L.t("in", x=count), clock
    else:
        small, big = clock, count
    compact = style == "Compact"
    if compact and not now_state:
        big = count

    if now_state:
        name_c, small_c, big_c, bar_c, track = th.ink_soft, ui.alpha(th.ink, 0xB3), th.ink, th.ink, ui.alpha(th.ink, 0x2E)
    elif state == "soon":
        name_c, small_c, big_c, bar_c, track = "#C9CEDB", "#8D94A8", "#FFC266", "#FFB347", "#FFFFFF24"
    else:
        name_c, small_c, big_c, bar_c, track = "#C9CEDB", "#8D94A8", "#FFFFFF", th.accent, "#FFFFFF24"
    if not pal.dark:   # a light taskbar: dark text on a light chip
        if not now_state:
            name_c, small_c, big_c = "#3A3F52", "#6A6F82", {"soon": "#C77A00"}.get(state, "#14161F")
            track = "#00000024"
            bar_c = bar_c if state == "soon" else (pal.night if ctx.night else pal.day)

    pad, thumb = 4, 32
    x_text = pad + thumb + 10
    if compact:
        W = int(x_text - 1 + ui.text_width(big, 15.5, True) * 1.04 + 12)
    else:
        top_w = ui.text_width(name, 11, True) * 1.04 + 5 + ui.text_width(small, 10.5) * 1.04
        W = int(x_text + max(84, top_w, ui.text_width(big, 15.5, True) * 1.04) + 12)
    c = ui.Canvas(W, BAR_H, L)
    if now_state:
        scene.gradient_rect(V(c), 0.5, 0.5, W - 1, BAR_H - 1, ((0, th.grad[0]), (1, th.grad[1])), radius=10, step=5)
    elif state == "soon":
        c.rect(0.5, 0.5, W - 1, BAR_H - 1, fill="#FFAA3C1F", radius=10, stroke="#FFAA3C8C")
    # normal state: no frame of its own. Fenn draws a rounded highlight round the item when the
    # pointer is over it or it is pressed, and a second frame inside it showed as a double line.
    scene.thumb(c, pad, (BAR_H - thumb) / 2, ctx.night)
    if compact:
        c.text(x_text - 1, BAR_H / 2, big, size=15.5, color=big_c, bold=True)
    else:
        c.text(x_text, 10, name, size=11, color=name_c, bold=True)
        c.text(x_text + ui.text_width(name, 11, True) * 1.04 + 5, 10.5, small, size=10.5, color=small_c)
        c.text(x_text, 24.5, big, size=15.5, color=big_c, bold=True)
        bw = W - 12 - x_text
        c.rect(x_text, 34, bw, 2, fill=track, radius=1)
        if progress > 0.01:
            c.rect(x_text, 34, max(2.0, bw * progress), 2, fill=bar_c, radius=1)
    return fenn.row([c.node()]), W

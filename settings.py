"""The settings panel, in the look of the design: a header, four tabs and rounded cards.

Every control is a small canvas with an id (a click on a canvas sends that id), so the whole
panel can follow the day/night accent and the light/dark theme. Native widgets are only used
where text is typed or a long list is scrolled. `ctx` is a views.Ctx; the state is main.ui_state.

Ids sent by the controls:  tab:N  settings  dd:NAME  tg:NAME  ch:NAME:N  adj:KEY:+/-  method:KEY
                           pick:N  locate  test_toast  (and the native reg:/cty:/adm:/cit:/q/coords/tz)
"""

import math
from datetime import timedelta

import fenn
import icons
import places
import prayer
import scene
import ui
from panels import Theme
from scene import V

GAP = 14                    # between sections
ROW = 56
PICKERS = ("region", "country", "admin", "city")


def _views():
    import views             # imported late: views imports this module's callers
    return views


# --- building blocks -----------------------------------------------------------------

def _arc(cx, cy, r, a0, a1, n=6):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def _corners(w, h, r, top, bottom, inset=0.0):
    """The four corners of a slab, clockwise from the top left, as point lists."""
    x0, y0, x1, y1 = inset, inset, w - inset, h - inset
    tl = _arc(x0 + r, y0 + r, r, 180, 270) if top else [(x0, y0)]
    tr = _arc(x1 - r, y0 + r, r, 270, 360) if top else [(x1, y0)]
    br = _arc(x1 - r, y1 - r, r, 0, 90) if bottom else [(x1, y1)]
    bl = _arc(x0 + r, y1 - r, r, 90, 180) if bottom else [(x0, y1)]
    return tl, tr, br, bl


def slab(c, w, h, pos, fill, rim, r=16):
    """One row of a stacked card: rounded at the top of the first row and the bottom of the last.
    The fill is one polygon and the outline is lines, so translucent colours do not overlap."""
    top, bottom = pos in ("single", "top"), pos in ("single", "bottom")
    tl, tr, br, bl = _corners(w, h, r, top, bottom)
    c.polygon(tl + tr + br + bl, fill)
    tl, tr, br, bl = _corners(w, h, r, top, bottom, 0.5)
    if top and bottom:
        c.line(tl + tr + br + bl + [tl[0]], rim, 1)
    elif top:
        c.line([bl[0]] + tl + tr + [br[0]], rim, 1)
    elif bottom:
        c.line([tr[-1]] + br + bl + [tl[0]], rim, 1)
    else:
        c.line([tl[0], bl[0]], rim, 1)
        c.line([tr[0], br[0]], rim, 1)


class Kit:
    def __init__(self, L, th, W):
        self.L, self.th, self.W = L, th, int(W)
        self.fill, self.rim = th.card_done, th.card_line_done
        self.sep = "#FFFFFF10" if th.txt.startswith("#F") else "#0000000E"
        self.off = "#FFFFFF24" if th.txt.startswith("#F") else "#00000022"
        self.knob_off = "#C9C6DA" if th.txt.startswith("#F") else "#FFFFFF"

    def canvas(self, h, w=None):
        return ui.Canvas(w or self.W, h, self.L)

    def tile(self, c, x, y, glyph, size=34):
        c.rect(x, y, size, size, fill=ui.alpha(self.th.ui, 0x26), radius=10)
        c.glyph(x + size / 2, y + size / 2, glyph, 17, self.th.ui)

    def stack(self, rows, gap=0):
        return fenn.column(rows, gap=gap)

    def rows_pos(self, n):
        return ["single"] if n == 1 else ["top"] + ["mid"] * (n - 2) + ["bottom"]

    # -- titles
    def section(self, title, action=None, action_id=None):
        L, th = self.L, self.th
        c = self.canvas(20)
        c.text(4, 10, L.caps(title), size=10.5, color=th.dim, bold=True)
        if action:
            c.text(self.W - 4, 10, action, size=12, color=th.ui, anchor="end", bold=True)
        return c.node(id=action_id if action else None)

    def note(self, text):
        """Small grey text under a control; drawn on a canvas so Arabic lines up with the right edge."""
        lines = self.wrap(text, 11.5, self.W - 8)
        c = self.canvas(8 + 16 * len(lines))
        for i, line in enumerate(lines):
            c.text(4, 8 + 16 * i, line, size=11.5, color=ui.alpha(self.th.dim, 0xD0))
        return c.node()

    def wrap(self, text, size, width, bold=False):
        """Lines of `text` that fit `width` (a canvas has no wrapping of its own)."""
        lines, line = [], ""
        for word in text.split():
            trial = f"{line} {word}".strip()
            if line and ui.text_width(trial, size, bold) * 1.06 > width:
                lines.append(line)
                line = word
            else:
                line = trial
        return lines + [line] if line else lines

    def message(self, text, error):
        """A status line (green, or red for an error) with a dot, wrapped to the width."""
        col = "#FF6B6B" if error else "#34C474"
        lines = self.wrap(text, 12, self.W - 34, True)
        c = self.canvas(8 + 17 * len(lines))
        c.circle(10, 12, 3.5, fill=col)
        for i, line in enumerate(lines):
            c.text(22, 12 + 17 * i, line, size=12, color=col, bold=True)
        return c.node()

    # -- rows
    def switch(self, name, glyph, title, sub, on, pos="single"):
        """A row with a tile, a title (and a line under it) and a switch; the click flips it."""
        th, W = self.th, self.W
        h = 60 if sub else 54
        c = self.canvas(h)
        slab(c, W, h, pos, self.fill, self.rim)
        self.tile(c, 12, (h - 34) / 2, glyph)
        if sub:
            c.text(58, h / 2 - 8, title, size=14, color=th.txt, bold=True)
            c.text(58, h / 2 + 9, sub, size=11.5, color=th.dim)
        else:
            c.text(58, h / 2, title, size=14, color=th.txt, bold=True)
        x = W - 12 - 44
        c.rect(x, h / 2 - 13, 44, 26, fill=th.accent if on else self.off, radius=13)
        c.circle(x + (31 if on else 13), h / 2, 10, fill="#FFFFFF" if on else self.knob_off)
        if pos in ("top", "mid"):
            c.line([(58, h - 0.5), (W - 12, h - 0.5)], self.sep, 1)
        return c.node(id=f"tg:{name}")

    def nav(self, dd, glyph, label, value, pos, opened=False):
        """A row that opens a picker: tile, small label over the value, a chevron."""
        th, W, L = self.th, self.W, self.L
        c = self.canvas(ROW)
        slab(c, W, ROW, pos, ui.alpha(th.ui, 0x14) if opened else self.fill, ui.alpha(th.ui, 0x66) if opened else self.rim)
        self.tile(c, 12, (ROW - 34) / 2, glyph)
        c.text(58, ROW / 2 - 9, label, size=11.5, color=th.dim, bold=True)
        c.text(58, ROW / 2 + 9, value or L.t("choose"), size=14.5, color=th.txt if value else th.dim, bold=True)
        chev = "caret-down" if opened else ("caret-left" if L.rtl else "caret-right")
        c.glyph(W - 12 - 9, ROW / 2, chev, 16, th.dim)
        if pos in ("top", "mid") and not opened:
            c.line([(58, ROW - 0.5), (W - 12 - 20, ROW - 0.5)], self.sep, 1)
        return c.node(id=f"dd:{dd}")

    def radio(self, id, title, sub, badge, selected, pos):
        """A choice in a list: a radio dot, a name with an optional badge, a line of details."""
        th, W = self.th, self.W
        top_pad = 4 if pos in ("single", "top") else 1
        bot_pad = 4 if pos in ("single", "bottom") else 1
        h = top_pad + 52 + bot_pad
        c = self.canvas(h)
        slab(c, W, h, pos, self.fill, self.rim)
        y0 = top_pad
        if selected:
            c.rect(4.5, y0 + 0.5, W - 9, 51, fill=ui.alpha(th.ui, 0x20), radius=12, stroke=ui.alpha(th.ui, 0x8C))
        cy = y0 + 26
        if selected:
            c.circle(32, cy, 9, stroke=th.ui, width=2)
            c.circle(32, cy, 4.6, fill=th.ui)
        else:
            c.circle(32, cy, 9, stroke=ui.alpha(th.dim, 0x99), width=2)
        c.text(52, cy - 8, title, size=14, color=th.txt, bold=True)
        if badge:
            bx = 52 + ui.text_width(title, 14, True) * 1.04 + 8
            bw = ui.text_width(badge, 10, True) * 1.04 + 14
            c.rect(bx, cy - 17, bw, 18, fill="#34C47429", radius=9)
            c.text(bx + bw / 2, cy - 8, badge, size=10, color="#4FD58C" if th.txt.startswith("#F") else "#1B8F4C",
                   anchor="center", bold=True)
        c.text(52, cy + 9, sub, size=11.5, color=th.dim)
        return c.node(id=id)

    def result(self, id, glyph, title, sub, selected, pos):
        """A search result: pin tile, city, country, a check on the current one."""
        th, W = self.th, self.W
        c = self.canvas(ROW)
        slab(c, W, ROW, pos, self.fill, self.rim)
        self.tile(c, 12, (ROW - 34) / 2, glyph)
        c.text(58, ROW / 2 - 8, title, size=14.5, color=th.txt, bold=True)
        c.text(58, ROW / 2 + 9, sub, size=11.5, color=th.dim)
        if selected:
            c.glyph(W - 12 - 9, ROW / 2, "check-circle", 18, th.ui, True)
        if pos in ("top", "mid"):
            c.line([(58, ROW - 0.5), (W - 12, ROW - 0.5)], self.sep, 1)
        return c.node(id=id)

    # -- choices
    def segment(self, name, cells, selected, h=None):
        """Cells in one rounded track; the chosen one is lit. cells: [(title, subtitle or None)]."""
        th, L = self.th, self.L
        n = len(cells)
        h = h or (56 if any(s for _, s in cells) else 44)
        w = self.W / n
        out = []
        for i, (title, sub) in enumerate(cells):
            c = self.canvas(h, w)
            self._track(c, w, h, i, n)
            on = i == selected
            if on:
                c.rect(4, 4, w - 8, h - 8, fill=th.accent, radius=10)
            ink = th.ink if on else th.txt2
            if sub:
                c.text(w / 2, h / 2 - 8, title, size=13, color=ink, anchor="center", bold=True)
                c.text(w / 2, h / 2 + 9, sub, size=10.5, color=ui.alpha(th.ink, 0xB8) if on else th.dim, anchor="center")
            else:
                c.text(w / 2, h / 2, title, size=13, color=ink, anchor="center", bold=True)
            out.append(c.node(id=f"ch:{name}:{i}"))
        return self.row(out)

    def _track(self, c, w, h, i, n):
        """The part of a horizontal track that belongs to cell i of n (rounded on the outer ends)."""
        r = 14
        left, right = i == 0, i == n - 1
        x0, y0, x1, y1 = 0, 0, w, h
        tl = _arc(x0 + r, y0 + r, r, 180, 270) if left else [(x0, y0)]
        bl = _arc(x0 + r, y1 - r, r, 90, 180) if left else [(x0, y1)]
        tr = _arc(x1 - r, y0 + r, r, 270, 360) if right else [(x1, y0)]
        br = _arc(x1 - r, y1 - r, r, 0, 90) if right else [(x1, y1)]
        c.polygon(tl + tr + br + bl, "#FFFFFF0D" if self.th.txt.startswith("#F") else "#0000000A")
        o = 0.5
        tl = _arc(x0 + r, y0 + r, r - o, 180, 270) if left else [(x0, y0 + o)]
        bl = _arc(x0 + r, y1 - r, r - o, 90, 180) if left else [(x0, y1 - o)]
        tr = _arc(x1 - r, y0 + r, r - o, 270, 360) if right else [(x1, y0 + o)]
        br = _arc(x1 - r, y1 - r, r - o, 0, 90) if right else [(x1, y1 - o)]
        top_edge = tl + tr
        bottom_edge = br + bl
        c.line(top_edge, self.rim, 1)
        c.line(bottom_edge, self.rim, 1)
        if left:
            c.line([bl[-1], tl[0]], self.rim, 1)
        if right:
            c.line([tr[-1], br[0]], self.rim, 1)

    def row(self, nodes, gap=0):
        return fenn.row(list(reversed(nodes)) if self.L.rtl else nodes, gap=gap)

    def pills(self, name, labels, selected, h=38, per_row=None):
        """Separate rounded buttons side by side; the chosen one is lit."""
        th = self.th
        n = len(labels)
        gap = 6
        w = (self.W - gap * (n - 1)) / n
        out = []
        for i, label in enumerate(labels):
            c = self.canvas(h, w)
            on = i == selected
            if on:
                c.rect(0, 0, w, h, fill=th.accent, radius=10)
            else:
                c.rect(0.5, 0.5, w - 1, h - 1, fill=self.fill, radius=10, stroke=th.card_line)
            c.text(w / 2, h / 2, label, size=12.5, color=th.ink if on else th.txt2, anchor="center", bold=True)
            out.append(c.node(id=f"ch:{name}:{i}"))
        return self.row(out, gap)

    def button(self, id, glyph, label, primary=True, busy=False):
        th, W = self.th, self.W
        h = 48
        c = self.canvas(h)
        v = V(c)
        if primary:
            scene.gradient_rect(v, 0, 0, W, h, ((0, th.grad[0]), (1, th.grad[1])), radius=14, step=4)
            ink = th.ink
        else:
            c.rect(0.5, 0.5, W - 1, h - 1, fill=th.btn, radius=14, stroke=th.btn_line)
            ink = th.txt
        w = ui.text_width(label, 14, True) * 1.04 + 26
        x = (W - w) / 2
        c.glyph(x + 9, h / 2, glyph, 18, ink, primary)
        c.text(x + 26, h / 2, label, size=14, color=ink, bold=True)
        return c.node(id=id)


# --- header and tabs -----------------------------------------------------------------

def _back(L, th):
    c = ui.Canvas(40, 44, L)
    c.rect(0.5, 2.5, 39, 39, fill=th.btn, radius=12, stroke=th.btn_line)
    c.glyph(20, 22, "caret-right" if L.rtl else "caret-left", 20, th.glyph)
    return c.node(id="settings")


def header(L, th, W):
    left = max(120, int(W) - 48)
    c = ui.Canvas(left, 44, L)
    c.text(0, 15, L.t("settings"), size=18, color=th.txt, bold=True)
    c.text(0, 34, L.t("title"), size=12, color=th.dim)
    scene.gradient_rect(V(c), left - 40, 2, 40, 40, ((0, th.logo[0]), (1, th.logo[1])), radius=12, step=5)
    icons.draw(c, "mosque", left - 20, 22.5, 22, th.logo_ink, bg=th.logo[1])
    nodes = [_back(L, th), c.node()]
    return fenn.row(list(reversed(nodes)) if L.rtl else nodes, gap=8)


TAB_GLYPHS = ("map-pin", "compass", "bell", "monitor")


def tab_strip(L, th, W, selected):
    """Four tabs in one rounded track; each is its own canvas so a click is exact."""
    views = _views()
    k = Kit(L, th, W)
    n = len(views.TABS)
    w = W / n
    out = []
    for i, key in enumerate(views.TABS):
        c = ui.Canvas(w, 44, L)
        k._track(c, w, 44, i, n)
        on = i == selected
        if on:
            c.rect(4, 4, w - 8, 36, fill=th.accent, radius=10)
        label = L.t(key)
        ink = th.ink if on else th.txt3
        tw = ui.text_width(label, 13, True) * 1.04
        gx = w / 2 - (tw + 21) / 2
        c.glyph(gx + 7.5, 22, TAB_GLYPHS[i], 15, ink)
        c.text(gx + 21, 22, label, size=13, color=ink, bold=True)
        out.append(c.node(id=f"tab:{i}"))
    return k.row(out)


# --- location --------------------------------------------------------------------------

def hero(k, ctx, s):
    """The card with the current place: map lines, a pin, the name, the coordinates."""
    L, th, W = k.L, k.th, k.W
    p = ctx.cfg["place"]
    H = 140
    c = ui.Canvas(W, H, L)
    c.rect(0.5, 0.5, W - 1, H - 1, fill=ui.alpha(th.ui, 0x1F), radius=18, stroke=ui.alpha(th.ui, 0x47))
    # a little map on the far side: faint streets, two roads, rings round the pin
    for gy in (20, 48, 76, 104, 132):
        x0 = W * 0.42
        for j in range(3):
            xa, xb = x0 + (W - x0) * j / 3, x0 + (W - x0) * (j + 1) / 3
            c.line([(xa, gy), (xb, gy)], ui.alpha(th.accent, (0x08, 0x10, 0x1A)[j]), 1)
    for gx in range(int(W * 0.5), int(W) - 10, 40):
        c.line([(gx, 4), (gx, H - 4)], ui.alpha(th.accent, 0x12), 1)
    px, py = W * 0.80, 66
    c.line([(W * 0.45, 120), (W * 0.56, 100), (W * 0.64, 70), (W * 0.76, 66), (W * 0.9, 38), (W - 6, 30)], ui.alpha(th.accent, 0x4D), 3)
    c.line([(W * 0.55, 4), (W * 0.58, 40), (W * 0.68, 56), (W * 0.84, 74), (W * 0.96, 120)], ui.alpha(th.accent, 0x30), 2)
    for r, a in ((46, 0x10), (34, 0x18), (22, 0x22)):
        c.circle(px, py, r, fill=ui.alpha(th.accent, a))
    c.circle(px, py, 26, stroke=ui.alpha(th.accent, 0x59), width=1)
    c.circle(px, py, 14, stroke=ui.alpha(th.accent, 0x80), width=1)
    c.circle(px, py - 12, 10.5, fill=th.accent, stroke="#FFFFFF", width=1.5)
    c.polygon([(px - 8.4, py - 6), (px + 8.4, py - 6), (px, py + 8)], th.accent)
    c.circle(px, py - 12, 3.6, fill=th.ink)

    c.circle(24, 22, 3, fill="#34C474")
    c.text(34, 22, L.caps(L.t("current")), size=10.5, color=th.accent, bold=True)
    name = L.place_name(p)
    size = 28 if ui.text_width(name, 28, True) < W * 0.5 else 22
    c.text(18, 52, name, size=size, color=th.txt, bold=True)
    region = ""
    admin = places.admin_of(p)
    if admin:
        region = places.admin_ar(admin) if L.rtl else admin
    country = p.get("country")
    if country:
        cn = places.COUNTRY_AR.get(country, country) if L.rtl else country
        region = f"{region}، {cn}" if region and L.rtl else f"{region}, {cn}" if region else cn
    c.text(18, 80, region, size=13, color=th.txt3)
    x = 18
    for label in (f"{p['lat']:.4f}, {p['lng']:.4f}", places.tz_label(p["tz"])):
        w = ui.text_width(label, 11, True) * 1.04 + 16
        c.rect(x, 96, w, 22, fill="#00000040" if th.txt.startswith("#F") else "#00000012", radius=7)
        c.text(x + w / 2, 107, label, size=11, color=th.txt2, anchor="center", bold=True)
        x += w + 6
    return c.node()


def location_tab(ctx, s, k):
    L, th, cfg = k.L, k.th, ctx.cfg
    p = cfg["place"]
    region, country, admin, dd = s["region"], s["country"], s["admin"], s["dd"]
    views = _views()
    provinces = places.admins(country) if country else []

    def region_label():
        return views.region_name(L, region) if region else ""

    heads = [("region", "globe-hemisphere-west", L.t("region"), region_label())]
    if region:
        heads.append(("country", "flag", L.t("country"), views.country_name(L, country) if country else ""))
    if provinces:
        heads.append(("admin", "map-trifold", L.t("admin"), (places.admin_ar(admin) if L.rtl else admin) if admin else ""))
    if country and (admin or not provinces):
        here_in = p["country"] == country and (not provinces or places.admin_of(p) == admin)
        heads.append(("city", "buildings", L.t("city"), L.place_name(p) if here_in else ""))
    pos = k.rows_pos(len(heads))
    pickers = k.stack([k.nav(d, g, lab, val, pos[i], dd == d) for i, (d, g, lab, val) in enumerate(heads)])

    def options():
        if dd == "region":
            return [fenn.item(f"reg:{i}", L.v(views.region_name(L, r)), selected=r == region)
                    for i, r in enumerate(places.REGIONS)]
        if dd == "country":
            return [fenn.item(f"cty:{i}", L.v(views.country_name(L, c)), selected=c == country)
                    for i, c in enumerate(places.countries(region, L.rtl))]
        if dd == "admin":
            return [fenn.item(f"adm:{i}", L.v(places.admin_ar(a) if L.rtl else a), selected=a == admin)
                    for i, a in enumerate(provinces)]
        return [fenn.item(f"cit:{i}", L.v(c["ar"] if L.rtl else c["name"]), selected=c["name"] == p["name"])
                for i, c in enumerate(places.cities(country, admin if provinces else None))]

    if dd in PICKERS:      # a list is open: show just it, right under the rows that opened it
        return [k.section(L.t("pick_world")), pickers, fenn.list_view(options())]

    out = [hero(k, ctx, s)]
    busy = s.get("geo")
    out.append(k.button("locate", "crosshair", L.t("detecting" if busy else "detect"), primary=not busy))
    if s["msg"]:
        out.append(k.message(s["msg"], s["msg_error"]))
    else:
        out.append(k.note(L.t("detect_note")))

    search = [k.section(L.t("find")), fenn.text_input("q", value=s["query"], hint=L.v(L.t("search_hint")))]
    if s["results"]:
        pos = k.rows_pos(len(s["results"]))
        search.append(k.stack([
            k.result(f"pick:{i}", "map-pin", r["ar"] if L.rtl else r["name"], views.country_name(L, r["country"]),
                     r["name"] == p["name"], pos[i]) for i, r in enumerate(s["results"])]))
    elif s["searched"]:
        search.append(k.note(L.t("no_match")))
    out.append(fenn.column(search, gap=8))
    out.append(fenn.column([k.section(L.t("pick_world")), pickers], gap=8))

    coords_open = dd == "coords"
    adv = [k.stack([k.nav("coords", "crosshair", L.t("coords_title"), f"{p['lat']:.4f}, {p['lng']:.4f}", "single", coords_open)])]
    if coords_open:
        adv += [fenn.text_input("coords", value=f"{p['lat']:.4f}, {p['lng']:.4f}", hint=L.v(L.t("coords_hint"))),
                fenn.text_input("tz", value="auto" if p["tz"] is None else places.tz_label(p["tz"]).replace("UTC", ""),
                                hint=L.v(L.t("tz_hint"))),
                k.note(L.t("coords_note"))]
    out.append(fenn.column(adv, gap=8))
    return out


# --- method ----------------------------------------------------------------------------

POPULAR = ("ummalqura", "mwl", "egyptian", "isna")


def method_tab(ctx, s, k):
    L, cfg = k.L, ctx.cfg
    views = _views()
    cur = cfg["method"]
    opened = s["dd"] == "method"
    keys = views.METHOD_KEYS if opened else (list(POPULAR) if cur in POPULAR else [cur] + list(POPULAR[:3]))

    def sub(key):
        m = prayer.METHODS[key]
        isha = L.t("m_isha_deg", x=f"{m['isha']:g}") if "isha" in m else L.t("m_isha_min", x=m["isha_min"])
        return f"{L.t('m_fajr', x=f'{m['fajr']:g}')} · {isha}"

    pos = k.rows_pos(len(keys))
    saudi = places.COUNTRY_AR["Saudi Arabia"] if L.rtl else "Saudi Arabia"
    def title(key):
        name = L.method_name(key, prayer.METHODS[key]["name"])
        return name.replace(" (Saudi Arabia)", ", Makkah") if key == "ummalqura" and not L.rtl else name

    methods = k.stack([k.radio(f"method:{key}", title(key), sub(key), saudi if key == "ummalqura" else None,
                               key == cur, pos[i]) for i, key in enumerate(keys)], gap=0)
    out = [fenn.column([k.section(L.t("method"), L.t("fewer" if opened else "all_methods"), "dd:method"), methods], gap=8)]

    out.append(fenn.column([k.section(L.t("asr_title")), k.segment(
        "asr", [(L.t("asr_standard"), L.t("asr_standard_sub")), (L.t("asr_hanafi"), L.t("asr_hanafi_sub"))],
        views._idx(views.ASR_SCHOOLS, cfg["asr"], lambda o: o[1]))], gap=8))
    if abs(cfg["place"]["lat"]) >= 45:
        out.append(fenn.column([k.section(L.t("highlat")), k.segment(
            "highlat", [(L.t(n), None) for n, _ in views.HIGH_LAT],
            views._idx(views.HIGH_LAT, cfg["highlat"], lambda o: o[1]))], gap=8))
    if cfg["method"] == "ummalqura":
        out.append(k.switch("ramadan_isha", "moon-stars", L.t("ramadan_isha"), None, cfg["ramadan_isha"]))
    out.append(fenn.column([k.section(L.t("tune_open")), tune(k, cfg)], gap=8))
    return out


def tune(k, cfg):
    """Five small cards, one per prayer: the shift in minutes and a minus and a plus."""
    L, th = k.L, k.th
    gap = 6
    w = (k.W - 4 * gap) / 5
    cols = []
    for key in prayer.PRAYERS:
        value = cfg["tune"].get(key, 0)
        top = ui.Canvas(w, 50, L)
        slab(top, w, 50, "top", k.fill, k.rim, 14)
        top.text(w / 2, 17, L.name(key), size=11.5, color=th.dim, anchor="center", bold=True)
        num = f"{value:+d}" if value else "0"
        top.text(w / 2, 36, f"{num} {L.t('min', n='').strip()}", size=15, color=th.ui if value else th.txt, anchor="center", bold=True)
        cells = []
        for step, glyph in (("-", "minus"), ("+", "plus")):
            c = ui.Canvas(w / 2, 34, L)
            slab(c, w / 2, 34, "bottom", k.fill, k.rim, 14)
            c.rect(w / 4 - 12, 3, 24, 26, fill="#FFFFFF14" if th.txt.startswith("#F") else "#0000000E", radius=8)
            c.glyph(w / 4, 16, glyph, 14, th.txt2)
            cells.append(c.node(id=f"adj:{key}:{step}"))
        cols.append(fenn.column([top.node(), fenn.row(list(reversed(cells)) if L.rtl else cells, gap=0)], gap=0))
    return k.row(cols, gap)


# --- alerts ----------------------------------------------------------------------------

def alerts_tab(ctx, s, k):
    L, th, cfg = k.L, k.th, ctx.cfg
    views = _views()
    out = []
    # the master switch: a banner
    c = k.canvas(68)
    c.rect(0.5, 0.5, k.W - 1, 67, fill=ui.alpha(th.ui, 0x1F), radius=16, stroke=ui.alpha(th.ui, 0x47))
    k.tile(c, 14, 15, "bell-ringing", 38)
    c.text(66, 25, L.t("notify"), size=15, color=th.txt, bold=True)
    c.text(66, 45, L.t("notify_sub"), size=12, color=th.txt3)
    x = k.W - 14 - 44
    on = cfg["notify"]
    c.rect(x, 21, 44, 26, fill=th.accent if on else k.off, radius=13)
    c.circle(x + (31 if on else 13), 34, 10, fill="#FFFFFF" if on else k.knob_off)
    out.append(c.node(id="tg:notify"))

    labels = [L.t("off")] + [L.t("min", n=m) for m in views.NOTIFY_BEFORE[1:]]
    out.append(fenn.column([k.section(L.t("notify_before")), k.pills(
        "notify_before", labels, views._idx(views.NOTIFY_BEFORE, cfg["notify_before"]))], gap=8))

    out.append(k.stack([
        k.switch("notify_at", "bell", L.t("notify_at"), None, cfg["notify_at"], "top"),
        k.switch("silent", "speaker-slash", L.t("silent"), None, cfg["silent"], "bottom")]))
    out.append(fenn.column([k.section(L.t("notify_lang")), k.segment(
        "notify_lang", [(L.t(n), None) for n, _ in views.NOTIFY_LANGS],
        views._idx(views.NOTIFY_LANGS, cfg["notify_lang"], lambda o: o[1]))], gap=8))
    test = [k.button("test_toast", "paper-plane-tilt", L.t("test"), primary=False)]
    if s["msg"] and s["tab"] == 2:
        test.append(k.message(s["msg"], s["msg_error"]))
    out.append(fenn.column(test, gap=6))

    out.append(fenn.column([k.section(L.t("taskbar")), k.stack([
        k.switch("warn", "warning", L.t("warn"), None, cfg["warn"], "top"),
        k.switch("auto_open", "arrow-square-out", L.t("auto_open"), None, cfg["auto_open"], "bottom")])], gap=8))
    if cfg["warn"]:
        out.append(fenn.column([k.section(L.t("warn_min")), k.pills(
            "warn_min", [L.t("min", n=m) for m in views.WARN_MINUTES],
            views._idx(views.WARN_MINUTES, cfg["warn_min"]))], gap=8))
    return out


# --- display ---------------------------------------------------------------------------

def preview_chip(c, x, y, L, night, style, pal_dark, name, clock, count, frac):
    """One taskbar chip, drawn as the bar draws it, for the picture at the top of the tab."""
    th = Theme(night, pal_dark)
    compact = style == "Compact"
    if style == "Time":
        small, big = L.t("in", x=count), clock
    else:
        small, big = clock, count
    if pal_dark:
        name_c, small_c, big_c, track = "#C9CEDB", "#8D94A8", "#FFFFFF", "#FFFFFF24"
    else:
        name_c, small_c, big_c, track = "#3A3F52", "#6A6F82", "#14161F", "#00000024"
    bar_c = th.accent if pal_dark else th.ui
    pad, thumb = 4, 32
    xt = pad + thumb + 10
    if compact:
        w = int(xt - 1 + ui.text_width(big, 15.5, True) * 1.04 + 12)
    else:
        top_w = ui.text_width(name, 11, True) * 1.04 + 5 + ui.text_width(small, 10.5) * 1.04
        w = int(xt + max(70, top_w, ui.text_width(big, 15.5, True) * 1.04) + 12)
    c.rect(x + 0.5, y + 0.5, w - 1, 39, fill="#FFFFFF0F" if pal_dark else "#0000000D", radius=10,
           stroke="#FFFFFF17" if pal_dark else "#0000001A")
    scene.thumb(c, x + pad, y + 4, night)
    if compact:
        c.text(x + xt - 1, y + 20, big, size=15.5, color=big_c, bold=True)
    else:
        c.text(x + xt, y + 10, name, size=11, color=name_c, bold=True)
        c.text(x + xt + ui.text_width(name, 11, True) * 1.04 + 5, y + 10.5, small, size=10.5, color=small_c)
        c.text(x + xt, y + 24.5, big, size=15.5, color=big_c, bold=True)
        bw = w - 12 - xt
        c.rect(x + xt, y + 34, bw, 2, fill=track, radius=1)
        c.rect(x + xt, y + 34, max(2.0, bw * frac), 2, fill=bar_c, radius=1)
    return w


def display_tab(ctx, s, k):
    L, th, cfg, st = k.L, k.th, ctx.cfg, ctx.st
    views = _views()
    pal = ctx.pal
    out = []
    # the picture: the same chip by day and by night
    key, when = st["nxt"]
    # the picture changes once a minute, not every second, so the panel is not redrawn each second
    mins = -(-int(st["remaining"].total_seconds()) // 60)
    name, clock, count = L.name(key, when), ctx.time(when), L.remaining(timedelta(minutes=mins), cfg["seconds"])
    c = k.canvas(76)
    c.rect(0.5, 0.5, k.W - 1, 75, fill="#1C1D24" if pal.dark else "#E8E9EF", radius=16, stroke=k.rim)
    probe = ui.Canvas(10, 10)
    ws = [preview_chip(probe, 0, 0, L, n, cfg["bar"], pal.dark, name, clock, count, st["progress"]) for n in (False, True)]
    x = (k.W - sum(ws) - 14) / 2
    for n, w in zip((False, True), ws):          # a mirrored canvas mirrors these too, like the real bar
        preview_chip(c, x, 18, L, n, cfg["bar"], pal.dark, name, clock, count, st["progress"])
        x += w + 14
    out.append(fenn.column([k.section(L.t("preview")), c.node()], gap=8))

    out.append(fenn.column([k.section(L.t("bar_shows")), k.segment(
        "bar", [(L.t(n), L.t(n + "_sub")) for n, _ in views.BAR_STYLES],
        views._idx(views.BAR_STYLES, cfg["bar"], lambda o: o[1]))], gap=8))
    out.append(fenn.column([k.section(L.t("appearance")), k.stack([
        k.switch("seconds", "timer", L.t("seconds"), L.t("seconds_sub"), cfg["seconds"], "top"),
        k.switch("use24", "clock", L.t("use24"), L.t("use24_sub", a=ctx.L.time(when.replace(hour=17, minute=15), False),
                                                              b=ctx.L.time(when.replace(hour=17, minute=15), True)),
                 cfg["use24"], "bottom")])], gap=8))
    out.append(fenn.column([k.section(L.t("language")), k.segment(
        "lang", [(L.t(n), None) for n, _ in views.UI_LANGS], views._idx(views.UI_LANGS, cfg["lang"], lambda o: o[1]))], gap=8))
    out.append(k.note(L.t("colors_note")))
    return out


# --- the panel ---------------------------------------------------------------------------

def settings_view(ctx, s, width):
    L = ctx.L
    th = Theme(ctx.night, ctx.pal.dark)
    W = max(300, min(640, int(width)))
    k = Kit(L, th, W)
    body = (location_tab, method_tab, alerts_tab, display_tab)[s["tab"]](ctx, s, k)
    return fenn.column([header(L, th, W), tab_strip(L, th, W, s["tab"]),
                        fenn.column(body, gap=GAP, scroll=True, id=f"set{s['tab']}.{s.get('visit', 0)}.{s['dd'] or ''}")], gap=12)

"""Scenery for the panels: gradient skies, the mosque skyline, the sun and the moon.

A Fenn canvas only knows flat fills, so a gradient is a stack of thin bands, a blur is a few
stacked translucent shapes, and every curved outline is cut into convex pieces (Fenn fills a
concave polygon wrongly). `V` draws in the units of the design and scales them to the canvas."""

import math

import icons
import palm
import ui

DAY_SKY = ((0, "#1A4BA3"), (.45, "#3E80D6"), (.7, "#8FBBEA"), (.84, "#F1D2A6"), (1, "#F4B57C"))
NIGHT_SKY = ((0, "#050822"), (.45, "#101442"), (.72, "#251C5C"), (.88, "#4E2F7E"), (1, "#73407F"))
MINI_DAY = ((0, "#173F94"), (.55, "#3470C8"), (.82, "#9EC1E8"), (.93, "#F0C99A"), (1, "#F2B27A"))
MINI_NIGHT = ((0, "#050822"), (.5, "#141747"), (.8, "#2E2166"), (.93, "#5A3584"), (1, "#73407F"))
THUMB_DAY = ((0, "#1F55B0"), (.6, "#7FB0E8"), (1, "#F3C08A"))
THUMB_NIGHT = ((0, "#070A28"), (.6, "#231B5A"), (1, "#5C3682"))


def at(stops, t):
    """Colour of a gradient (stops: (position, colour) pairs) at t = 0..1."""
    t = max(0.0, min(1.0, t))
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        if t <= p1:
            return ui.mix(c0, c1, (t - p0) / (p1 - p0) if p1 > p0 else 0)
    return stops[-1][1]


class V:
    """A ui.Canvas seen in design units: x, y and sizes are multiplied by `s` and moved by (ox, oy).
    Text keeps its size so it stays readable."""

    def __init__(self, c, s=1.0, ox=0.0, oy=0.0):
        self.c, self.s, self.ox, self.oy = c, s, ox, oy

    def X(self, x):
        return self.ox + x * self.s

    def Y(self, y):
        return self.oy + y * self.s

    def rect(self, x, y, w, h, fill=None, radius=0, stroke=None, width=1):
        self.c.rect(self.X(x), self.Y(y), w * self.s, h * self.s, fill=fill, radius=radius * self.s,
                    stroke=stroke, width=width)

    def circle(self, x, y, r, fill=None, stroke=None, width=1):
        self.c.circle(self.X(x), self.Y(y), r * self.s, fill=fill, stroke=stroke, width=width)

    def line(self, points, color, width=2):
        self.c.line([(self.X(x), self.Y(y)) for x, y in points], color, width * self.s)

    def poly(self, points, fill):
        self.c.polygon([(self.X(x), self.Y(y)) for x, y in points], fill)

    def text(self, x, y, value, size=13, color="text", anchor="start", bold=False):
        self.c.text(self.X(x), self.Y(y), value, size=size, color=color, anchor=anchor, bold=bold)

    def icon(self, name, x, y, size, color):
        icons.draw(self.c, name, self.X(x), self.Y(y), size, color)


def gradient_rect(v, x, y, w, h, stops, radius=0.0, step=4.0):
    """A vertical gradient with rounded corners: thin bands, inset where the corner curves.
    Two flat rounded rectangles underneath keep the corners smooth."""
    if radius:
        v.rect(x, y, w, h * 0.5 + radius, fill=at(stops, 0), radius=radius)
        v.rect(x, y + h * 0.5 - radius, w, h * 0.5 + radius, fill=at(stops, 1), radius=radius)
    n = max(2, round(h / step))
    b = h / n
    for i in range(n):
        y0 = y + i * b
        inset = 0.0
        if radius:
            d = min(y0 - y, y + h - (y0 + b))      # distance of the band's outer edge to the nearest end
            if d < radius:
                inset = radius - math.sqrt(max(0.0, radius * radius - (radius - d) ** 2)) + 0.5
        v.rect(x + inset, y0, w - 2 * inset, b + (0.6 if i < n - 1 else 0), fill=at(stops, (i + .5) / n))


def strips(v, points, bottom, fill):
    """The ground under a wavy edge, as one convex quad per segment."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        v.poly([(x0, y0), (x1 + .3, y1), (x1 + .3, bottom), (x0, bottom)], fill)


def half_disc(v, cx, base, r, fill, ry=None, n=8):
    """A dome: the top half of an ellipse standing on y = base."""
    ry = r if ry is None else ry
    pts = [(cx - r * math.cos(math.pi * i / n), base - ry * math.sin(math.pi * i / n)) for i in range(n + 1)]
    v.poly(pts, fill)


def arch(v, x, top, w, bottom, fill):
    """A window or door with a round top."""
    r = w / 2
    v.circle(x + r, top + r, r, fill=fill)
    v.rect(x, top + r, w, bottom - top - r, fill=fill)


def minaret(v, x, top, bottom, w, fill):
    """A slim tower: shaft, two balconies, cap and finial. x is its centre."""
    h = bottom - top
    v.rect(x - w / 2, top + h * .14, w, h * .86, fill=fill)
    v.rect(x - w * 1.5, top + h * .30, w * 3, w * .4, fill=fill)
    v.rect(x - w * 1.35, top + h * .50, w * 2.7, w * .3, fill=fill)
    v.rect(x - w * .7, top + h * .06, w * 1.4, h * .09, fill=fill)
    v.poly([(x - w * .7, top + h * .06), (x, top - w * .2), (x + w * .7, top + h * .06)], fill)
    v.circle(x, top - w * .3, max(.8, w * .16), fill=fill)


# --- the big scene (design 448 x 300) ------------------------------------------------

STARS = ((146, 36, 1.5, .4), (36, 117, .8, .4), (404, 49, .6, 1), (188, 55, 1.2, 1), (258, 88, .8, .4), (249, 32, 1, .6),
         (242, 124, 1.2, .6), (49, 124, .8, .8), (276, 109, 1.2, 1), (346, 102, 1, .8), (136, 172, 1.5, .6), (40, 67, 1, .8),
         (325, 65, .6, .4), (229, 39, .8, .6), (415, 93, 1.5, .4), (310, 129, 1.2, 1), (34, 24, .8, 1), (311, 18, 1.5, .8),
         (418, 79, 1.2, .4), (221, 50, .8, .6), (77, 89, .8, .6), (438, 148, 1, .6), (70, 41, .8, .6), (9, 179, .8, .8),
         (128, 35, 1.2, .8), (272, 71, .8, .4), (179, 87, 1, 1), (212, 28, 1, 1), (365, 49, .8, .6), (274, 19, .8, 1))

LEFT_BLOCKS = ((0, 262, 26, 38), (30, 252, 22, 48), (56, 268, 28, 32), (88, 258, 18, 42))


def hero_scene(v, night, W0=448.0, H0=300.0):
    """Sky, clouds or stars, skyline and palms of the main panel."""
    stops = NIGHT_SKY if night else DAY_SKY
    gradient_rect(v, 0, 0, W0, H0, stops, radius=22, step=5)

    def sky(y):
        return at(stops, y / H0)

    if night:
        for x, y, r, a in STARS:
            v.circle(x, y, r, fill=ui.alpha("#FFFFFF", int(a * 255)))
        for cx, cy, rx, ry in ((110, 190, 90, 14), (360, 214, 90, 12)):
            v.rect(cx - rx, cy - ry, 2 * rx, 2 * ry, fill=ui.alpha("#7B5BD6", 0x30), radius=ry)
            v.rect(cx - rx * .7, cy - ry * .55, 1.4 * rx, 1.1 * ry, fill=ui.alpha("#7B5BD6", 0x30), radius=ry * .55)
    else:
        for cx, cy, rx, ry, a in ((118, 104, 46, 9, .55), (392, 128, 40, 8, .5), (300, 206, 70, 7, .35), (70, 206, 60, 6, .3)):
            for k, (fx, fy) in enumerate(((1.0, 1.0), (.8, .65), (.55, .35))):    # soft edge: nested, a little more opaque inwards
                v.rect(cx - rx * fx, cy - ry * fy, 2 * rx * fx, 2 * ry * fy, fill=ui.alpha("#FFFFFF", int(a * 38)), radius=ry * fy)

    far = ((0, 248), (40, 243), (70, 244.5), (100, 242), (140, 241), (172, 244), (212, 245), (262, 242),
           (300, 240), (340, 244), (380, 244), (412, 242), (448, 245))
    hill = "#2C2466" if night else "#B9C3DE"
    strips(v, far, 300, ui.mix(sky(262), hill, .95 if night else .75))

    side = "#18163F" if night else "#5A6A9C"
    for flip in (False, True):
        def fx(x, w=0, _f=flip):
            return W0 - x - w if _f else x
        for bx, by, bw, bh in LEFT_BLOCKS:
            v.rect(fx(bx, bw), by, bw, bh, fill=side)
        half_disc(v, fx(41), 252, 11, side)
        minaret(v, fx(14.5), 226, 262, 4, side)

    body = "#0B0A25" if night else "#24315C"
    win = "#FFC56E" if night else "#3A4B7E"
    for rx0, rw in ((168, 112), (120, 48), (280, 48)):
        top = 234 if rw == 112 else 254
        v.rect(rx0, top, rw, 300 - top, fill=body)
    half_disc(v, 144, 254, 14, body)
    half_disc(v, 304, 254, 14, body)
    v.rect(194, 222, 60, 12, fill=body)
    half_disc(v, 224, 222, 34, body, ry=44, n=10)
    v.rect(223.2, 170, 1.6, 9, fill=body)
    v.circle(224, 166, 3.4, fill=body)
    minaret(v, 160, 147, 300, 5, body)
    minaret(v, 288, 147, 300, 5, body)
    for wx, wt, ww, wb in ((176, 254, 8, 268), (190, 254, 8, 268), (250, 254, 8, 268), (264, 254, 8, 268), (214, 272, 20, 300),
                           (127, 271.5, 7, 282), (139, 271.5, 7, 282), (302, 271.5, 7, 282), (314, 271.5, 7, 282),
                           (204, 227.5, 5, 233), (221.5, 227.5, 5, 233), (239, 227.5, 5, 233)):
        arch(v, wx, wt, ww, wb, win)

    palm_color = "#06061A" if night else "#18224A"
    date_palm(v, 0, palm_color)
    date_palm(v, palm.SECOND_PALM_DX, palm_color)
    strips(v, ((0, 286), (80, 281.5), (160, 282), (224, 281), (300, 281), (380, 282), (448, 281)), 300,
           "#06061A" if night else "#18224A")


def date_palm(v, dx, col):
    """The design's date palm (see palm.py), moved dx to the right: a trunk, 11 fronds made of a
    thin stem and pointed leaflets, and the small ovals where the fronds meet."""
    t = .1
    for q in palm.TRUNK:
        v.poly([(q[i] * t + dx, q[i + 1] * t) for i in range(0, len(q), 2)], col)
    for stem in palm.STEMS:
        v.line([(stem[i] * t + dx, stem[i + 1] * t) for i in range(0, len(stem), 2)], col, .9)
    for x1, y1, x2, y2, x3, y3 in palm.LEAFLETS:
        v.poly([(x1 * t + dx, y1 * t), (x2 * t + dx, y2 * t), (x3 * t + dx, y3 * t)], col)
    for cx, cy, rx, ry in palm.CROWN:
        v.poly([(cx + dx + rx * math.cos(a), cy + ry * math.sin(a)) for a in (i * math.pi / 6 for i in range(12))], col)


def orb(v, x, y, night, sky_color):
    """The sun with a warm halo, or the moon (a disc with a bite out of it)."""
    halo = "#B7A3FF" if night else "#FFE08A"
    for r, a in ((46, .04), (41, .05), (36, .06), (31, .07), (26, .09), (21, .11), (17, .14)):
        v.circle(x, y, r, fill=ui.alpha(halo, int(a * 255)))
    if night:
        v.circle(x, y, 11.5, fill="#F3EEFF")
        v.circle(x + 4.2, y - 3.2, 9.6, fill=sky_color)
    else:
        v.circle(x, y, 15, fill="#FFF1C273")
        v.circle(x, y, 9.5, fill="#FFF8E1")


# --- the small scene (design 340 x 112) ----------------------------------------------

def mini_scene(v, night, W0=340.0, H0=112.0):
    stops = MINI_NIGHT if night else MINI_DAY
    gradient_rect(v, 0, 0, W0, H0, stops, radius=12, step=3.5)

    def sky(y):
        return at(stops, y / H0)

    if night:
        for x, y, r, a in ((194, 45, .9, 1), (238, 48, .5, .7), (198, 22, 1.1, 1), (306, 40, .7, .5), (268, 70, 1.1, 1),
                           (153, 63, .7, 1), (158, 63, .9, .7), (261, 74, 1.1, 1), (297, 36, 1.1, .5), (313, 11, .7, .7),
                           (190, 77, 1.1, 1), (309, 36, 1.1, 1), (215, 48, .7, .7), (277, 75, .9, 1), (275, 16, .9, 1),
                           (318, 47, .7, 1), (162, 69, 1.1, .5), (214, 9, .7, .5), (170, 45, .7, .7), (204, 24, .5, .7)):
            v.circle(x, y, r, fill=ui.alpha("#FFFFFF", int(a * 255)))
        orb_x, orb_y = 214, 48
        for r, a in ((30, .08), (22, .12), (15, .18)):
            v.circle(orb_x, orb_y, r, fill=ui.alpha("#B7A3FF", int(a * 255)))
        v.circle(orb_x, orb_y, 8, fill="#F3EEFF")
        v.circle(217.5, 45, 6.6, fill=sky(45))
    else:
        for cx, cy, rx, ry in ((170, 30, 26, 4), (300, 44, 22, 3.5)):
            v.rect(cx - rx, cy - ry, 2 * rx, 2 * ry, fill="#FFFFFF38", radius=ry)
            v.rect(cx - rx * .75, cy - ry * .6, 1.5 * rx, 1.2 * ry, fill="#FFFFFF30", radius=ry * .6)
        for r, a in ((30, .08), (22, .12), (15, .18)):
            v.circle(214, 56, r, fill=ui.alpha("#FFE08A", int(a * 255)))
        v.circle(214, 56, 10, fill="#FFF1C280")
        v.circle(214, 56, 6.5, fill="#FFF8E1")

    far = ((0, 102), (40, 98), (80, 99), (120, 98), (170, 97), (210, 100), (250, 99), (290, 98), (320, 99), (340, 98))
    strips(v, far, 112, ui.mix(sky(100), "#2C2466" if night else "#B9C3DE", .9))

    side = "#18163F" if night else "#5A6A9C"
    v.rect(0, 100, 16, 12, fill=side)
    v.rect(18, 94, 12, 18, fill=side)
    half_disc(v, 24, 94, 6, side)
    v.rect(32, 102, 18, 10, fill=side)
    minaret(v, 7.5, 78, 100, 1.6, side)

    body = "#0B0A25" if night else "#22305A"
    win = "#FFC56E" if night else "#3A4B7E"
    v.rect(262, 92, 56, 20, fill=body)
    v.rect(240, 100, 22, 12, fill=body)
    v.rect(318, 100, 22, 12, fill=body)
    half_disc(v, 251, 100, 8, body)
    half_disc(v, 329, 100, 8, body)
    v.rect(274, 86, 32, 6, fill=body)
    half_disc(v, 290, 86, 20, body, ry=25, n=8)
    v.rect(289.3, 54, 1.4, 8, fill=body)
    minaret(v, 256, 53, 112, 3, body)
    minaret(v, 324, 53, 112, 3, body)
    for wx, wt, ww, wb in ((268, 100, 4, 107), (276, 100, 4, 107), (300, 100, 4, 107), (308, 100, 4, 107), (286, 105, 8, 112),
                           (280, 88.5, 3, 91), (288.5, 88.5, 3, 91), (297, 88.5, 3, 91)):
        arch(v, wx, wt, ww, wb, win)


# --- the taskbar thumbnail (32 x 32) ---------------------------------------------------

def thumb(c, x, y, night, size=32.0):
    """The little picture on the taskbar item: sky, sun or moon, the mosque."""
    s = size / 32.0
    v = V(c, s, x, y)
    stops = THUMB_NIGHT if night else THUMB_DAY
    gradient_rect(v, 0, 0, 32, 32, stops, radius=8, step=6.5)
    if night:
        for sx, sy, r in ((5, 6, .6), (12, 4, .5), (28, 15, .5)):
            v.circle(sx, sy, r, fill="#FFFFFF")
        v.circle(22, 9.5, 4.4, fill="#F1ECFF")
        v.circle(23.8, 7.6, 3.6, fill=at(stops, .28))
        body = "#08071E"
    else:
        for r, a in ((9, .12), (6.5, .2)):
            v.circle(22, 10, r, fill=ui.alpha("#FFE7A0", int(a * 255)))
        v.circle(22, 10, 3.6, fill="#FFF8E1")
        body = "#1F2B55"
    v.rect(9, 24, 14, 8, fill=body)
    half_disc(v, 16, 24, 5.5, body, ry=7.5, n=6)
    for mx in (6.3, 25.7):
        v.rect(mx - 1.3, 17, 2.6, 15, fill=body)
        v.poly([(mx - 1.3, 17), (mx, 13.5), (mx + 1.3, 17)], body)
    # ground, kept inside the rounded corners
    v.rect(4.5, 29, 23, 3, fill=body)
    if night:
        v.rect(14.6, 26.5, 2.8, 5.5, fill="#FFC56E", radius=1.4)

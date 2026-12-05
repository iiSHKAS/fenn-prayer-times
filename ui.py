"""Small drawing helpers on top of fenn.py's canvas shapes."""

import math

import fenn

_WIDTHS = {
    " ": 0.27, ".": 0.27, ",": 0.27, ":": 0.28, "%": 0.82, "/": 0.36, "-": 0.36, "'": 0.22,
    "i": 0.25, "l": 0.25, "j": 0.25, "t": 0.34, "f": 0.33, "r": 0.36, "m": 0.83, "w": 0.75,
    "I": 0.28, "M": 0.84, "W": 0.92,
}


def text_width(text, size, bold=False):
    """Rough pixel width of a canvas label (Fenn gives no text metrics)."""
    w = 0.0
    for ch in str(text):
        if ch in _WIDTHS:
            w += _WIDTHS[ch]
        elif ch.isdigit():
            w += 0.58
        elif "؀" <= ch <= "ۿ":
            w += 0.5
        elif ch.isupper():
            w += 0.66
        else:
            w += 0.53
    return w * size * (1.06 if bold else 1.0)


def hex6(color, fallback="#3D8BFF"):
    c = str(color or "").strip().lstrip("#")
    return "#" + c[:6].upper() if len(c) >= 6 and all(x in "0123456789abcdefABCDEF" for x in c[:6]) else fallback


def _rgb(color):
    c = hex6(color)
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def mix(a, b, t):
    """Blend of two colours: t = 0 gives a, t = 1 gives b."""
    ra, rb = _rgb(a), _rgb(b)
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(ra, rb))


def ink_for(color):
    """Text colour that reads on top of `color`."""
    r, g, b = (v / 255 for v in _rgb(color))
    return "#241700" if 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.55 else "#FFFFFF"


def alpha(color, a):
    """color with alpha (0-255) as #RRGGBBAA."""
    return f"{color[:7]}{a:02X}"


class Palette:
    """Colours for the current theme. Alpha goes in as a 2-digit hex suffix.
    day (gold) from Fajr to Maghrib, night (violet) from Maghrib to Fajr, soon (amber) in the
    minutes before a prayer, now (green) for the ticks of prayers already prayed."""

    def __init__(self, dark):
        self.dark = dark
        if dark:
            self.day, self.night = "#FFC24D", "#B9A0FF"
            self.soon, self.now = "#FFB347", "#34C474"
        else:  # a bit deeper so they still read on a light surface
            self.day, self.night = "#D98E00", "#6C4DFF"
            self.soon, self.now = "#C77A00", "#1FA84A"
        self.morning, self.evening = self.day, self.night
        self.surface = "#FFFFFF0D" if dark else "#0000000A"
        self.rim = "#FFFFFF1A" if dark else "#00000016"
        self.track = "#FFFFFF22" if dark else "#0000001C"
        self.dot = "#FFFFFF77" if dark else "#00000055"
        self.dim = "#B4B6C2" if dark else "#5E606C"      # as colour names "dim" / "faint" on a canvas
        self.faint = "#70727F" if dark else "#8C8E98"

    def a(self, color, alpha):
        """color with alpha (0-255) as #RRGGBBAA."""
        return f"{color[:7]}{alpha:02X}"


class Canvas:
    """Collects shapes; .node() gives the fenn canvas component. y of a text or
    glyph is its vertical centre. Give it a Lang and an Arabic canvas is mirrored
    (x flips, text anchors swap) and its texts are put in display order."""

    def __init__(self, width, height, lang=None):
        self.w = width
        self.h = height
        self.lang = lang
        self.flip = bool(lang and lang.rtl)
        self.shapes = []

    def _x(self, x):
        return self.w - x if self.flip else x

    def rect(self, x, y, w, h, fill=None, radius=0, stroke=None, width=1):
        x = self.w - x - w if self.flip else x
        self.shapes.append(fenn.rect(_r(x), _r(y), _r(w), _r(h), fill=fill, radius=radius or None,
                                     stroke=stroke, width=width if stroke else None))

    def circle(self, x, y, r, fill=None, stroke=None, width=1):
        self.shapes.append(fenn.circle(_r(self._x(x)), _r(y), _r(r), fill=fill, stroke=stroke,
                                       width=width if stroke else None))

    def line(self, points, color, width=2):
        self.shapes.append(fenn.line([(_r(self._x(x)), _r(y)) for x, y in points], color=color, width=width))

    def arc(self, x, y, r, start, end, color, width=2):
        if self.flip:
            start, end = 360 - end, 360 - start
        self.shapes.append(fenn.arc(_r(self._x(x)), _r(y), _r(r), _r(start), _r(end), color=color, width=width))

    def text(self, x, y, value, size=13, color="text", anchor="start", bold=False):
        if self.lang:
            value = self.lang.cv(value)
        if self.flip:
            anchor = {"start": "end", "end": "start"}.get(anchor, anchor)
        self.shapes.append(fenn.label(_r(self._x(x)), _r(y), value, size=size, color=color,
                                      anchor=anchor, bold=bold or None))

    def polygon(self, points, fill):
        self.shapes.append(fenn.polygon([(_r(self._x(x)), _r(y)) for x, y in points], fill=fill))

    def glyph(self, x, y, name, size=14, color="text", fill=False):
        self.shapes.append(fenn.glyph(_r(self._x(x)), _r(y), name, size, color, fill or None))

    def node(self, id=None, tooltip=None):
        return fenn.canvas(self.h, self.shapes, width=self.w, id=id, tooltip=tooltip)


def _r(v):
    return round(float(v), 1)


def arc_points(cx, cy, radius, f0, f1, steps=28):
    """Points along the top half-circle, f = 0 (left end) .. 1 (right end)."""
    n = max(2, int(abs(f1 - f0) * steps))
    pts = []
    for i in range(n + 1):
        a = math.pi * (f0 + (f1 - f0) * i / n)
        pts.append((cx - radius * math.cos(a), cy - radius * math.sin(a)))
    return pts


def on_arc(cx, cy, radius, f):
    a = math.pi * f
    return cx - radius * math.cos(a), cy - radius * math.sin(a)

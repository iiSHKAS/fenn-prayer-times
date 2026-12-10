"""The plugin's own icon set, drawn with canvas shapes on one 16-unit grid.

Filled shapes and round rays, so the six prayers and the mosque look like one family at
12-20 px. `draw(canvas, name, x, y, size, color)` centres an icon on (x, y)."""

import math

import ui

NAMES = ("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha", "mosque", "check")


def _arc(cx, cy, r, a0, a1, n=16, ry=None):
    """Points on a circle (or ellipse); degrees, 0 = right, 90 = down (y grows downwards)."""
    ry = r if ry is None else ry
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def _crescent(cx, cy, r, bite=0.55, tilt=-40, n=13):
    """A crescent as a strip of small convex quads (Fenn fills concave polygons wrongly):
    a circle with a smaller circle taken out of the side that faces `tilt` degrees."""
    ir = r * 0.82
    ac = math.radians(tilt)
    ccx, ccy = cx + r * bite * math.cos(ac), cy + r * bite * math.sin(ac)
    d = math.hypot(ccx - cx, ccy - cy)
    a_ = (r * r - ir * ir + d * d) / (2 * d)
    h = math.sqrt(max(0.0, r * r - a_ * a_))
    ux, uy = (ccx - cx) / d, (ccy - cy) / d
    px, py = cx + a_ * ux, cy + a_ * uy
    tips = [(px - h * uy, py + h * ux), (px + h * uy, py - h * ux)]
    opp = tilt + 180

    def arc_between(mx, my, rad, through):
        """Points from tip 0 to tip 1 along the arc of the circle (mx, my, rad) through angle `through`."""
        rel = []
        for t in tips:
            ang = math.degrees(math.atan2(t[1] - my, t[0] - mx))
            rel.append(((ang - through + 180) % 360) - 180)
        return [(mx + rad * math.cos(math.radians(through + rel[0] + (rel[1] - rel[0]) * i / n)),
                 my + rad * math.sin(math.radians(through + rel[0] + (rel[1] - rel[0]) * i / n))) for i in range(n + 1)]

    outer = arc_between(cx, cy, r, opp)
    inner = arc_between(ccx, ccy, ir, opp)
    return [[outer[i], outer[i + 1], inner[i + 1], inner[i]] for i in range(n)]


def _star(cx, cy, r):
    """A four-point sparkle as two thin diamonds."""
    k = r * 0.32
    return [[(cx, cy - r), (cx + k, cy), (cx, cy + r), (cx - k, cy)],
            [(cx - r, cy), (cx, cy - k), (cx + r, cy), (cx, cy + k)]]


def draw(c, name, x, y, size, color, bg=None):
    """`bg` is the colour behind the icon (for the cut-out door of the mosque)."""
    s = size / 16.0

    flip = -1 if getattr(c, "flip", False) else 1      # an Arabic canvas mirrors every x: undo it,
                                                        # icons (a tick, a crescent) must not be mirrored
    def P(px, py):
        return (x + flip * px * s, y + py * s)

    def poly(points, fill=color):
        if points and isinstance(points[0], list):      # several convex pieces
            for piece in points:
                poly(piece, fill)
            return
        c.polygon([P(*p) for p in points], fill)

    def line(points, w=1.6, col=color):
        c.line([P(*p) for p in points], col, w * s)

    def rays(cx, cy, r0, r1, angles, w=1.5):
        for a in angles:
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            line([(cx + r0 * ca, cy + r0 * sa), (cx + r1 * ca, cy + r1 * sa)], w)

    def half_sun(cx, cy, r):
        poly(_arc(cx, cy, r, 180, 360, 8))

    if name == "dhuhr":
        px, py = P(0, 0)
        c.circle(px, py, 3.5 * s, fill=color)
        rays(0, 0, 5.6, 7.4, range(0, 360, 45))
    elif name == "asr":
        px, py = P(3.0, -3.4)
        c.circle(px, py, 2.7 * s, fill=color)
        rays(3.0, -3.4, 4.5, 6.0, (180, 225, 270, 315, 360), 1.4)
        for cx_, cy_, r_ in ((-3.9, 3.8, 2.5), (-0.5, 2.3, 3.3), (3.2, 3.9, 2.3)):
            px, py = P(cx_, cy_)
            c.circle(px, py, r_ * s, fill=color)
        poly([(-3.9, 3.0), (3.2, 3.0), (3.2, 6.2), (-3.9, 6.2)])
    elif name == "sunrise":
        half_sun(0, 3.2, 4.2)
        line([(-7.5, 3.2), (7.5, 3.2)], 1.5)
        rays(0, 3.2, 6.0, 7.6, (210, 240, 270, 300, 330), 1.5)
    elif name == "maghrib":
        half_sun(0, 1.0, 5.0)
        line([(-7.5, 1.0), (7.5, 1.0)], 1.5)
        line([(-4.2, 4.2), (4.2, 4.2)], 1.3)
        line([(-2.2, 6.9), (2.2, 6.9)], 1.3)
    elif name == "fajr":
        poly(_crescent(-1.2, -3.4, 3.6))
        half_sun(0, 5.6, 3.2)
        line([(-7.5, 5.6), (7.5, 5.6)], 1.5)
        poly(_star(5.2, -3.2, 1.9))
    elif name == "isha":
        poly(_crescent(-0.8, 0.4, 6.2))
        poly(_star(5.4, -4.6, 2.4))
    elif name == "check":
        px, py = P(0, 0)
        c.circle(px, py, 6.6 * s, fill=ui.alpha(color, 0x38))
        line([(-3.0, 0.3), (-0.8, 2.6), (3.4, -2.4)], 1.9)
    elif name == "mosque":
        door = bg or ui.mix(color, "#000000", 0.6)
        poly(_arc(0, 1.6, 4.8, 180, 360, 10, ry=5.2))                       # dome
        poly([(-5.8, 1.6), (5.8, 1.6), (5.8, 7), (-5.8, 7)])                # hall
        for sx in (-1, 1):                                                  # two minarets
            mx = sx * 7.4
            poly([(mx - 1.0, 7), (mx - 1.0, -1.6), (mx, -4.6), (mx + 1.0, -1.6), (mx + 1.0, 7)])
        poly([(-0.8, -3.2), (0, -6.4), (0.8, -3.2)])                        # finial
        poly(_arc(0, 4.4, 1.6, 180, 360, 5) + [(1.6, 7), (-1.6, 7)], door)    # door
    else:
        raise ValueError(name)

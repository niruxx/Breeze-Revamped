#!/usr/bin/env python3
"""Generates the Breeze Revamped Plasma Style, window decorations, colour
schemes and global themes into breeze-revamped/share/.  Stdlib only."""
import json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "share"
ID = "BreezeRevamped"

# ---- Design tokens -------------------------------------------------------
R_WINDOW, R_CONTROL, R_TAB = 11, 8, 9
R_BUTTON = 2       # panel buttons: square to the eye, but clear of the floating panel's round corners
SOFT = .68         # opacity of accent highlights, so that they do not overpower the icons on top
SCHEMES = {
    "Light": dict(view="250,251,254", view2="243,245,250", window="250,251,254", header="250,251,254",
                  button="255,255,255", text="20,28,43", muted="86,99,127", tip="250,251,254",
                  accent="60,135,228", accent2="107,164,238", link="38,108,204", visited="124,92,191",
                  neg="218,58,76", neu="196,112,20", pos="28,140,82", sep="201,204,214"),
    "Dark": dict(view="18,19,22", view2="26,28,32", window="18,19,22", header="18,19,22",
                 button="40,42,48", text="240,242,248", muted="156,162,176", tip="18,19,22",
                 accent="60,135,228", accent2="107,164,238", link="112,170,242", visited="171,146,226",
                 active="112,170,242",  # accent text, lightened to read well on black
                 neg="238,92,106", neu="238,164,72", pos="72,190,126", sep="56,59,67"),
}
STYLE = """<style id="current-color-scheme" type="text/css">
.ColorScheme-Text{color:#141c2b;stop-color:#141c2b;}
.ColorScheme-Background{color:#f6f8fc;stop-color:#f6f8fc;}
.ColorScheme-ViewBackground{color:#fafbfe;stop-color:#fafbfe;}
.ColorScheme-ButtonBackground{color:#ffffff;stop-color:#ffffff;}
.ColorScheme-Highlight{color:#3c87e4;stop-color:#3c87e4;}
.ColorScheme-HighlightedText{color:#ffffff;stop-color:#ffffff;}
</style>"""
TEXT, BG, VIEW, BTN, ACC = "Text", "Background", "ViewBackground", "ButtonBackground", "Highlight"
SIDES = ("topleft", "top", "topright", "left", "center", "right", "bottomleft", "bottom", "bottomright")

def n(v): return f"{v:.3f}".rstrip("0").rstrip(".") or "0"
def paint(c, o):
    attr = f'fill="{c}"' if c.startswith(("#", "url")) else f'class="ColorScheme-{c}" fill="currentColor"'
    return attr + (f' opacity="{n(o)}"' if o < 1 else "")
def path(d, c, o=1): return f'<path d="{d}" {paint(c, o)}/>'
def rect(x, y, w, h, c, o=1, rx=0, id_=None):
    return (f'<rect{f" id={chr(34)}{id_}{chr(34)}" if id_ else ""} x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}"'
            + (f' rx="{n(rx)}"' if rx else "") + f' {paint(c, o)}/>')
def circle(cx, cy, r, c, o=1): return f'<circle cx="{n(cx)}" cy="{n(cy)}" r="{n(r)}" {paint(c, o)}/>'
def group(id_, body): return f'<g id="{id_}">{body}</g>'

class Sheet:
    """Lays elements out left to right on one SVG canvas."""
    def __init__(self): self.x, self.h, self.body, self.defs = 4, 0, [], []
    def slot(self, w, h):
        x = self.x; self.x += w + 6; self.h = max(self.h, h); return x
    def add(self, *s): self.body += s
    def hint(self, id_, w, h):
        x = self.slot(max(w, 1), h); self.add(rect(x, 0, w, h, "#ff00ff", .001, id_=id_))
    def margins(self, prefix, t, r, b, l, kind="margin"):
        p = f"{prefix}-" if prefix else ""
        for side, v in zip(("top", "right", "bottom", "left"), (t, r, b, l)):
            self.hint(f"{p}hint-{side}-{kind}", *((3, v) if side in ("top", "bottom") else (v, 3)))
    def write(self, f):
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{n(self.x)}" height="{n(self.h)}" '
                     f'viewBox="0 0 {n(self.x)} {n(self.h)}">\n{STYLE}\n'
                     + (f'<defs>{"".join(self.defs)}</defs>\n' if self.defs else "")
                     + "\n".join(self.body) + "\n</svg>\n")

def corner(cx, cy, qx, qy, r0, r1):
    """Quarter ring around (cx,cy) in quadrant (qx,qy); r0=0 gives a pie."""
    P = lambda r, a: (cx + (qx * r if a else 0), cy + (0 if a else qy * r))
    ax, ay = P(r1, 1); bx, by = P(r1, 0); sw = 1 if qx * qy > 0 else 0
    d = f"M{n(ax)},{n(ay)} A{n(r1)},{n(r1)} 0 0 {sw} {n(bx)},{n(by)} "
    if r0 <= 0: return d + f"L{n(cx)},{n(cy)} Z"
    dx, dy = P(r0, 0); ex, ey = P(r0, 1)
    return d + f"L{n(dx)},{n(dy)} A{n(r0)},{n(r0)} 0 0 {1 - sw} {n(ex)},{n(ey)} Z"

def frame(s, prefix, r, layers, m=None, mid=8, square=(), shade=False):
    """Nine-patch. layers = [(colour, opacity, inset_from, inset_to|None)], where
    inset_to None fills to the middle. `square` lists sides without rounding."""
    m = m or max(r, 2); size = 2 * m + mid; x0 = s.slot(size, size); p = f"{prefix}-" if prefix else ""
    xs, ys = (x0, x0 + m, x0 + m + mid, x0 + size), (0, m, m + mid, size)
    for i, side in enumerate(SIDES):
        cx, cy = i % 3, i // 3; out = []
        X, Y, W, H = xs[cx], ys[cy], xs[cx + 1] - xs[cx], ys[cy + 1] - ys[cy]
        out.append(rect(X, Y, W, H, "#000000", .001))
        for col, op, a, b in layers:
            if side == "center":
                if b is None: out.append(rect(X, Y, W, H, col, op))
            elif side in ("top", "bottom", "left", "right"):
                e = m if b is None else b
                if e <= a: continue
                if side == "top": out.append(rect(X, a, W, e - a, col, op))
                if side == "bottom": out.append(rect(X, size - e, W, e - a, col, op))
                if side == "left": out.append(rect(x0 + a, Y, e - a, H, col, op))
                if side == "right": out.append(rect(x0 + size - e, Y, e - a, H, col, op))
            else:
                qx, qy = (-1 if cx == 0 else 1), (-1 if cy == 0 else 1)
                rr = 0 if ({"top": -1, "bottom": 1}.get(next((q for q in square if q in ("top", "bottom") and q in side), ""), 0)) else r
                ox = x0 if cx == 0 else x0 + size; oy = 0 if cy == 0 else size       # outer corner
                ccx, ccy = ox - qx * m, oy - qy * m                                    # inner corner
                if rr == 0 or m > r:
                    # general outline: square slice with optional arc of radius rr
                    def outline(t):
                        rad = max(rr - t, 0); ex, ey = ox - qx * t, oy - qy * t
                        if rad == 0: return [f"L{n(ex)},{n(ccy)}", f"L{n(ex)},{n(ey)}", f"L{n(ccx)},{n(ey)}"]
                        sw = 1 if qx * qy > 0 else 0
                        return [f"L{n(ex)},{n(ccy)}", f"L{n(ex)},{n(ey - qy * rad)}",
                                f"A{n(rad)},{n(rad)} 0 0 {sw} {n(ex - qx * rad)},{n(ey)}", f"L{n(ccx)},{n(ey)}"]
                    o = outline(a)
                    if b is None: d = f"M{n(ccx)},{n(ccy)} " + " ".join(o) + " Z"
                    else:
                        d = f"M{n(ccx)},{n(ccy)} " + " ".join(o) + " Z " + f"M{n(ccx)},{n(ccy)} " + " ".join(outline(b)) + " Z"
                        out.append(f'<path fill-rule="evenodd" d="{d}" {paint(col, op)}/>'); continue
                    out.append(path(d, col, op))
                else:
                    out.append(path(corner(ccx, ccy, qx, qy, 0 if b is None else r - b, r - a), col, op))
        s.add(group(p + side, "".join(out)))
    return m

def sheen(s, y0, y1, a, b):
    """Vertical gradient between two signed strengths: above 0 lightens, below 0 darkens."""
    g = f"sheen{len(s.defs)}"; stop = lambda o, v: f'<stop offset="{n(o)}" stop-color="{"#ffffff" if v > 0 else "#000000"}" stop-opacity="{n(abs(v))}"/>'
    k = a / (a - b) if a > 0 > b else None
    mid = stop(k, 1e-9) + stop(k, -1e-9) if k else ""       # swap white for black where both are clear
    s.defs.append(f'<linearGradient id="{g}" gradientUnits="userSpaceOnUse" x1="0" y1="{n(y0)}" x2="0" y2="{n(y1)}">{stop(0, a)}{mid}{stop(1, b)}</linearGradient>')
    return f"url(#{g})"

def pill(s, prefix, dx, dy, r, fills, edge=None, solid=False, bar=None, m=None):
    """Nine-patch rounded tile set in from its cell by dx and dy: (colour, opacity) fills and a 1px edge.
    `solid` adds the soft top-to-bottom shading of accent buttons. `bar` = (side, colour, opacity)
    draws the short running-app line on that side. `m` is the size
    of the unstretched corner cells, at least r. Needs hint-stretch-borders on the sheet."""
    m = m or r; mx, my, mid = dx + m, dy + m, 30; w, h = 2 * mx + mid, 2 * my + mid; x0 = s.slot(w, h)
    xs, ws, ys, hs = (x0, x0 + mx, x0 + mx + mid), (mx, mid, mx), (0, my, my + mid), (my, mid, my)
    # Shading runs over the whole button; the middle row is the one that stretches
    rows = [list(fills) for _ in range(3)]
    if solid:
        for row, (y0, y1, a, b) in zip(rows, ((dy, my, .08, .045), (my, my + mid, .045, -.035), (my + mid, h - dy, -.035, -.07))):
            row.append((sheen(s, y0, y1, a, b), 1))
    for i, side in enumerate(SIDES):
        cx, cy = i % 3, i // 3; X, Y, W, H = xs[cx], ys[cy], ws[cx], hs[cy]; fs = rows[cy]
        b = rect(X, Y, W, H, "#000000", .001)
        if side == "center": b += "".join(rect(X, Y, W, H, *f) for f in fs)
        elif side in ("top", "bottom"):
            b += "".join(rect(X, Y + (dy if cy == 0 else 0), W, m, *f) for f in fs)
            if edge: b += rect(X, dy if cy == 0 else h - dy - 1, W, 1, *edge)
        elif side in ("left", "right"):
            b += "".join(rect(X + (dx if cx == 0 else 0), Y, m, H, *f) for f in fs)
            if edge: b += rect(x0 + dx if cx == 0 else x0 + w - dx - 1, Y, 1, H, *edge)
        else:
            qx, qy = cx - 1, cy - 1; ix, iy = xs[1] if cx == 0 else xs[2], ys[1] if cy == 0 else ys[2]
            ox, oy = ix + qx * m, iy + qy * m                       # the tile's outer corner
            d = (f"M{n(ix)},{n(iy)} L{n(ox)},{n(iy)} L{n(ox)},{n(oy - qy * r)} A{n(r)},{n(r)} 0 0 {1 if qx * qy > 0 else 0} "
                 f"{n(ox - qx * r)},{n(oy)} L{n(ix)},{n(oy)} Z")
            b += "".join(path(d, *f) for f in fs)
            if edge:
                b += path(corner(ox - qx * r, oy - qy * r, qx, qy, r - 1, r), *edge)
                if m > r: b += rect(min(ix, ox - qx * r), oy if cy == 0 else oy - 1, m - r, 1, *edge) + rect(ox if cx == 0 else ox - 1, min(iy, oy - qy * r), 1, m - r, *edge)
        if bar and side == bar[0]:
            L, T, gap = 13, 3, 2
            if side in ("top", "bottom"): b += rect(X + (W - L) / 2, gap if side == "top" else h - gap - T, L, T, *bar[1:], rx=T / 2)
            else: b += rect(x0 + gap if side == "left" else x0 + w - gap - T, Y + (H - L) / 2, T, L, *bar[1:], rx=T / 2)
        s.add(group(f"{prefix}-{side}", b))

def shadow(s, prefix, r, pad, strength, hole=True, fill=None, dy=0):
    """Nine-patch shadow of thickness `pad` around a window of corner radius r."""
    m = pad + r; mid = 8; size = 2 * m + mid; x0 = s.slot(size, size); T = m
    k = lambda t: (r + t * pad) / T
    stops = "".join(f'<stop offset="{n(k(i / 14))}" stop-color="#0b1226" stop-opacity="{n(strength * (1 - i / 14) ** 2.4)}"/>' for i in range(15))
    sid = prefix.replace("-", "")
    for i, side in enumerate(SIDES):
        cx, cy = i % 3, i // 3
        xs, ys = (x0, x0 + m, x0 + m + mid, x0 + size), (0, m, m + mid, size)
        X, Y, W, H = xs[cx], ys[cy], xs[cx + 1] - xs[cx], ys[cy + 1] - ys[cy]
        out = [rect(X, Y, W, H, "#000000", .001)]; g = f"{sid}{side}"
        if side in ("top", "bottom", "left", "right"):
            x1, y1, x2, y2 = {"top": (0, m, 0, 0), "bottom": (0, Y, 0, Y + m), "left": (X + m, 0, X, 0), "right": (X, 0, X + m, 0)}[side]
            s.defs.append(f'<linearGradient id="{g}" gradientUnits="userSpaceOnUse" x1="{n(x1)}" y1="{n(y1)}" x2="{n(x2)}" y2="{n(y2)}">{stops}</linearGradient>')
            q = {"top": (X, 0, W, pad), "bottom": (X, Y + r, W, pad), "left": (X, Y, pad, H), "right": (X + r, Y, pad, H)}[side]
            out.append(rect(*q, f"url(#{g})"))
        elif side != "center":
            qx, qy = (-1 if cx == 0 else 1), (-1 if cy == 0 else 1)
            ccx, ccy = (x0 + m if cx == 0 else x0 + m + mid), (m if cy == 0 else m + mid)
            s.defs.append(f'<radialGradient id="{g}" gradientUnits="userSpaceOnUse" cx="{n(ccx)}" cy="{n(ccy)}" r="{n(T)}">{stops}</radialGradient>')
            out.append(path(corner(ccx, ccy, qx, qy, r, T), f"url(#{g})"))
        if fill: out.append(fill(side, X, Y, W, H, m, pad, x0, size))
        s.add(group(f"{prefix}-{side}", "".join(out)))

# ---- Plasma Style --------------------------------------------------------
def surface(f, alpha, r, margins, pad=22, strength=.34, thick=False, colour=VIEW, rim=((TEXT, .10, 0, 1), ("#ffffff", .14, 1, 2)), tint=0):
    s = Sheet(); s.hint("hint-tile-center", 4, 4)
    frame(s, "", r, [(colour, alpha, 0, None), *([(ACC, tint, 0, None)] if tint else []), *rim])
    s.margins("", *margins); s.margins("", 0, 0, 0, 0, "inset")
    frame(s, "mask", r, [("#000000", 1, 0, None)])
    shadow(s, "shadow", r, pad, strength); s.margins("shadow", pad, pad, pad, pad); s.margins("shadow", pad, pad, pad, pad, "inset")
    if thick:
        s.hint("thick-center", 4, 4); s.margins("thick", 8, 1, 8, 1)  # the sides widen tray highlights, which would cover the next icon
    s.write(f)

def heading(f):
    """An accent wash over the blurred dialog, closed by a hairline. The header's
    line is its last pixel row, level with the feet of PlasmaComponents tabs."""
    s = Sheet(); s.hint("hint-stretch-borders", 4, 4); m, mid = R_WINDOW, 8; size = 2 * m + mid
    for name in ("header", "footer"):
        x0 = s.slot(size, size); xs = (x0, x0 + m, x0 + m + mid); ws = (m, mid, m); head = name == "header"
        flat = "bottom" if head else "top"
        for side in SIDES:
            col = 0 if "left" in side else 2 if "right" in side else 1
            row = 0 if "top" in side else 2 if "bottom" in side else 1
            X, W, Y, H = xs[col], ws[col], (0, m, m + mid)[row], (m, mid, m)[row]
            b = rect(X, Y, W, H, "#000000", .001)
            if flat in side:
                b += (rect(X, Y, W, m - 1, ACC, .13) + rect(X, size - 1, W, 1, TEXT, .17)) if head else (rect(X, 1, W, m - 1, ACC, .13) + rect(X, 0, W, 1, TEXT, .17))
            elif row != 1 and col != 1:
                qx, qy = (-1 if col == 0 else 1), (-1 if row == 0 else 1)
                ix, iy = X + (m if col == 0 else 0), Y + (m if row == 0 else 0)
                b += path(corner(ix, iy, qx, qy, 0, m), ACC, .13)
            else: b += rect(X, Y, W, H, ACC, .13)
            s.add(group(f"{name}-{side}", b))
    s.margins("", 5, 5, 5, 5); s.write(f)

def tabbar(f):
    s = Sheet(); s.hint("hint-stretch-borders", 4, 4)
    # North: folder tab, opening into the page, with concave feet.
    r, m, mid = R_TAB, 2 * R_TAB, 8; h = 2 * r + mid; L = s.slot(2 * m + mid, h); R = L + 2 * m + mid
    # Fills only: QtSvg pads the bounds of stroked paths, which would shrink the slices.
    for name, sg, X in (("left", 1, L), ("right", -1, R)):          # X = outer edge of the foot
        e, i, bx = X + sg * r, X + sg * m, min(X, X + sg * m)        # tab edge, inner edge, slice x
        y, fr, fx = r + mid, r - 1, X + sg; cw = 1 if sg > 0 else 0   # foot arc: centre (fx, y), radius f
        cell = lambda Y, H: rect(bx, Y, m, H, "#000000", .001)
        s.add(group(f"north-active-tab-top{name}", cell(0, r) + path(corner(i, r, -sg, -1, 0, r), VIEW) + path(corner(i, r, -sg, -1, r - 1, r), TEXT, .17)),
              group(f"north-active-tab-{name}", cell(r, mid) + rect(min(e, i), r, r, mid, VIEW) + rect(e if sg > 0 else e - 1, r, 1, mid, TEXT, .17)),
              group(f"north-active-tab-bottom{name}", cell(y, r) + path(f"M{n(i)},{y} L{n(e)},{y} A{fr},{fr} 0 0 {cw} {n(fx)},{y + fr} L{n(fx)},{h} L{n(i)},{h} Z", VIEW)
                    + path(corner(fx, y, sg, 1, fr, r), TEXT, .17)))
    s.add(group("north-active-tab-top", rect(L + m, 0, mid, r, VIEW) + rect(L + m, 0, mid, 1, TEXT, .17)),
          rect(L + m, r, mid, mid, VIEW, id_="north-active-tab-center"), rect(L + m, r + mid, mid, r, VIEW, id_="north-active-tab-bottom"))
    # Tall enough to outgrow the header buttons, so the feet always reach the header line.
    s.margins("north-active-tab", 9, 16, 9, 16)
    # Other edges: the open panel widget, matching the active task. Kickoff's footer tabs
    # ask for the same "south" element, so they get this button too.
    for d in ("south", "east", "west"):
        pill(s, f"{d}-active-tab", *((0, 1) if d == "south" else (1, 0)), R_BUTTON, *ACTIVE, solid=True, m=10)
        s.margins(f"{d}-active-tab", 5, 5, 5, 5)
    s.write(f)

def glow(s, cx, cy, r, spread, c, o):
    g = f"glow{len(s.defs)}"
    k = r / (r + spread) if spread else 0
    s.defs.append(f'<radialGradient id="{g}" gradientUnits="userSpaceOnUse" cx="{n(cx)}" cy="{n(cy)}" r="{n(r + spread)}">'
                  + "".join(f'<stop offset="{n(k * .7 + (1 - k * .7) * i / 8)}" '
                            + (f'stop-color="{c}"' if c.startswith("#") else f'class="ColorScheme-{c}" stop-color="currentColor"')
                            + f' stop-opacity="{n(o * (1 - i / 8) ** 2)}"/>' for i in range(9)) + "</radialGradient>")
    return circle(cx, cy, r + spread, f"url(#{g})")

def knob(s, id_, d, ring=(TEXT, .12), accent=False):
    x = s.slot(d + 2, d + 2); c = d / 2 + 1
    s.add(group(id_, circle(x + c, c, d / 2, ring[0], ring[1]) + circle(x + c, c, d / 2 - 1 + (.4 if not accent else 0), "#ffffff")))
def ring(s, id_, d, w, c, o):
    x = s.slot(d + 2 * w, d + 2 * w); k = d / 2 + w
    s.add(group(id_, rect(x, 0, 2 * k, 2 * k, "#000000", .001) + f'<circle cx="{n(x + k)}" cy="{n(k)}" r="{n(d / 2 + w / 2)}" fill="none" class="ColorScheme-{c}" stroke="currentColor" stroke-width="{n(w)}" stroke-opacity="{o}"/>'))
def drop(s, id_, d, spread=5, o=.30, off=1.5):
    k = d / 2 + spread + off; x = s.slot(2 * k, 2 * k)
    s.add(group(id_, rect(x, 0, 2 * k, 2 * k, "#000000", .001) + glow(s, x + k, k + off, d / 2, spread, "#0b1226", o)))

def slider(f):
    s = Sheet(); s.hint("hint-tile-center", 4, 4); d = 20
    frame(s, "groove", 3.5, [(TEXT, .05, 0, None), (TEXT, .11, 0, 1)], m=3.5)
    frame(s, "groove-highlight", 3.5, [(ACC, 1, 0, None), ("#ffffff", .16, 0, 1)], m=3.5)
    for o in ("horizontal", "vertical"):
        knob(s, f"{o}-slider-handle", d); ring(s, f"{o}-slider-hover", d - 1, 1, ACC, .75); ring(s, f"{o}-slider-focus", d, 3, ACC, .35)
        drop(s, f"{o}-slider-shadow", d)
    s.hint("hint-handle-size", d, d); s.write(f)

def switch(f):
    s = Sheet(); s.hint("hint-stretch-borders", 4, 4); h, w, d = 24, 46, 18
    frame(s, "inactive", h / 2, [(TEXT, .05, 0, None), (TEXT, .13, 0, 1)])
    frame(s, "active", h / 2, [(ACC, 1, 0, None), ("#ffffff", .16, 0, 1)])
    s.hint("hint-bar-size", w, h)
    # the 24px cell leaves a 3px inset between knob and track
    for id_ in ("handle", "handle-hover", "handle-pressed", "handle-active"):
        x = s.slot(h, h); s.add(group(id_, rect(x, 0, h, h, "#000000", .001) + circle(x + 12, 12, d / 2, TEXT, .12) + circle(x + 12, 12, d / 2 - .5, "#ffffff")))
    ring(s, "handle-focus", h, 2, ACC, .5); drop(s, "handle-shadow", d, 4, .26, 1); s.write(f)

def radio(f):
    s = Sheet(); d = 20; c = d / 2
    def disc(id_, body):
        x = s.slot(d, d); s.add(group(id_, rect(x, 0, d, d, "#000000", .001) + body(x + c)))
    disc("normal", lambda x: circle(x, c, c, TEXT, .13) + circle(x, c, c - 1, VIEW) + circle(x, c, c - 1, TEXT, .05))
    disc("checked", lambda x: circle(x, c, c, ACC) + circle(x, c, c, "#ffffff", .16) + circle(x, c, c - 1, ACC))
    disc("symbol", lambda x: circle(x, c, 3.6, "#ffffff"))
    ring(s, "hover", d - 2, 1, ACC, .8); ring(s, "focus", d, 2, ACC, .4)
    x = s.slot(d + 8, d + 8); s.add(group("shadow", rect(x, 0, d + 8, d + 8, "#000000", .001) + glow(s, x + 14, 15, c, 3, "#0b1226", .14)))
    s.hint("hint-size", d, d); s.write(f)

# Panel buttons: (fills, edge)
ACTIVE = [(ACC, SOFT)], None
ACTIVE_HOVER = [(ACC, SOFT + .14)], None
HOVERED = [(TEXT, .07)], (TEXT, .16)
URGENT = [(ACC, .32)], (ACC, .85)

def tasks(f):
    s = Sheet(); s.hint("hint-stretch-borders", 4, 4)
    # Plasma asks for "<state>-hover" first and "hover" second; pinned launchers only have "launcher-hover".
    running, asleep = (ACC, 1), (TEXT, .38)
    st = {"normal": (([], None), False, running), "normal-hover": (HOVERED, False, running),
          "minimized": (([], None), False, asleep), "minimized-hover": (HOVERED, False, asleep),
          "launcher-hover": (HOVERED, False, None), "hover": (HOVERED, False, None),
          "focus": (ACTIVE, True, None), "focus-hover": (ACTIVE_HOVER, True, None),
          "attention": (URGENT, False, running), "attention-hover": (([(ACC, .45)], (ACC, 1)), False, running),
          "progress": (([(TEXT, .18)], None), False, None)}
    for edge, side in (("", "bottom"), ("north-", "top"), ("west-", "left"), ("east-", "right")):
        for name, (look, solid, line) in st.items():
            pill(s, edge + name, *((1, 0) if side in ("left", "right") else (0, 1)), R_BUTTON, *look, solid=solid, bar=line and (side, *line), m=10)
            s.margins(edge + name, 4, 4, 4, 4)
    for d, p in (("bottom", "M0,0 L4,4 L8,0"), ("top", "M0,4 L4,0 L8,4"), ("left", "M4,0 L0,4 L4,8"), ("right", "M0,0 L4,4 L0,8")):
        x = s.slot(12, 12)
        s.add(f'<g id="group-expander-{d}"><rect x="{x}" y="0" width="12" height="12" {paint("#000000", .001)}/><path transform="translate({x + 2},3)" d="{p}" fill="none" class="ColorScheme-Text" stroke="currentColor" stroke-width="1.2" stroke-opacity=".7"/></g>')
    s.write(f)

def viewitem(f):
    """Current row or tile in the application menu and other popups. Plasma asks for "hover" there,
    and fades it to 60% while the pointer or focus is elsewhere."""
    s = Sheet(); s.hint("hint-stretch-borders", 4, 4)
    for name, look in (("normal", ([], None)), ("hover", ACTIVE), ("selected", ACTIVE), ("selected+hover", ACTIVE_HOVER)):
        pill(s, name, 0, 0, R_CONTROL, *look, solid=look[0] != []); s.margins(name, 4, 4, 4, 4)
    s.write(f)

def pager(f):
    s = Sheet(); s.hint("hint-stretch-borders", 4, 4)
    for name, look in (("normal", ([(TEXT, .06)], (TEXT, .18))), ("hover", ([(TEXT, .12)], (TEXT, .30))), ("active", ACTIVE)):
        pill(s, name, 0, 0, 5, *look, solid=name == "active"); s.margins(name, 2, 2, 2, 2)
    s.write(f)

def buttons(f):
    s = Sheet(); s.hint("hint-tile-center", 4, 4); r, mg = R_CONTROL, (6, 6, 6, 6)
    spec = {
        "normal": [(BTN, 1, 0, None), (TEXT, .14, 0, 1)],
        "hover": [(ACC, .8, 0, 1)], "focus": [(ACC, .45, 0, 2)],
        "pressed": [(BTN, 1, 0, None), (ACC, .26, 0, None), (ACC, .8, 0, 1)],
        "toolbutton-hover": [(ACC, .12, 0, None), (ACC, .28, 0, 1)],
        "toolbutton-focus": [(ACC, .55, 0, 1)],
        "toolbutton-pressed": [(ACC, .20, 0, None), (ACC, .45, 0, 1)],
        "mask-normal": [("#000000", 1, 0, None)],
    }
    for k, v in spec.items():
        frame(s, k, r, v); s.margins(k, *mg)
    shadow(s, "shadow", r, 3, .12); s.margins("shadow", 3, 3, 3, 3)
    for k in ("normal", "pressed"): s.hint(f"{k}-hint-compose-over-border", 4, 4)
    s.write(f)

def lineedit(f):
    s = Sheet(); s.hint("hint-tile-center", 4, 4); s.hint("hint-focus-over-base", 4, 4)
    for k, v in {"base": [(TEXT, .05, 0, None), (TEXT, .13, 0, 1)], "hover": [(ACC, .7, 0, 1)], "focus": [(ACC, .9, 0, 1)], "focusframe": [(ACC, .35, 0, 2)]}.items():
        frame(s, k, R_CONTROL, v); s.margins(k, *((2,) * 4 if k == "focusframe" else (5, 7, 5, 7)))
    s.write(f)

def line(f):
    s = Sheet()
    for id_, w, h in (("horizontal-line", 8, 1), ("vertical-line", 1, 8)):
        x = s.slot(w, h); s.add(rect(x, 0, w, h, TEXT, .17, id_=id_))
    s.write(f)

def plasma():
    # Popups are solid, so the page and the folder tab opening into it are one white.
    d = OUT / "plasma/desktoptheme" / ID; pop, pan, tip = (6, 6, 6, 6), (2, 1, 2, 1), (7, 7, 7, 7)  # 0 would make Plasma fall back to the corner size
    for sub, a_pop, a_pan in (("", 1, .86), ("translucent/", 1, .86), ("opaque/", 1, 1), ("solid/", 1, 1)):
        surface(d / f"{sub}dialogs/background.svg", a_pop, R_WINDOW, pop)
        surface(d / f"{sub}widgets/panel-background.svg", a_pan, R_WINDOW, pan, pad=16, strength=.26, thick=True, colour=BG, rim=((TEXT, .16, 0, 1),), tint=.05)
        surface(d / f"{sub}widgets/tooltip.svg", .97 if a_pan < 1 else 1, 9, tip, pad=14, strength=.26)
        surface(d / f"{sub}widgets/background.svg", .97 if a_pan < 1 else 1, R_WINDOW, (10,) * 4, pad=16, strength=.26)
    w = d / "widgets"; heading(w / "plasmoidheading.svg"); tabbar(w / "tabbar.svg"); slider(w / "slider.svg")
    switch(w / "switch.svg"); radio(w / "radiobutton.svg"); tasks(w / "tasks.svg"); pager(w / "pager.svg"); buttons(w / "button.svg"); lineedit(w / "lineedit.svg"); line(w / "line.svg")
    viewitem(w / "viewitem.svg")
    (d / "metadata.json").write_text(json.dumps({"KPlugin": {"Id": ID, "Name": "Breeze Revamped", "Description": "Plasma style with folder tabs; follows the colour scheme and accent",
        "Authors": [{"Name": "niruxxdaboi"}], "License": "GPL-3.0-or-later", "Version": "1.0"}, "X-Plasma-API-Minimum-Version": "6.0"}, indent=4) + "\n")
    (d / "plasmarc").write_text("[AdaptiveTransparency]\nenabled=true\n\n[BlurBehindEffect]\nenabled=true\n\n[ContrastEffect]\nenabled=false\n")

# ---- Window decoration ---------------------------------------------------
def aurorae(name, c):
    d = OUT / "aurorae/themes" / f"{ID}{name}"; d.mkdir(parents=True, exist_ok=True)
    rgb = "#%02x%02x%02x" % tuple(map(int, c["header"].split(","))); txt = "#%02x%02x%02x" % tuple(map(int, c["muted"].split(",")))
    pad, r = 36, R_WINDOW
    s = Sheet()
    def fill(side, X, Y, W, H, m, pad, x0, size):
        hi = .55 if name == "Light" else .10
        cx = x0 + m if "left" in side else x0 + size - m
        if side in ("center", "bottom"): return rect(X, Y, W, H if side == "center" else r, rgb, 1)
        if side in ("left", "right"): return rect(X + (pad if side == "left" else 0), Y, r, H, rgb, 1)
        if side == "top": return rect(X, pad, W, r, rgb, 1) + rect(X, pad, W, 1, "#ffffff", hi)
        qx, qy = (-1 if "left" in side else 1), (-1 if "top" in side else 1)
        cy = m if "top" in side else size - m
        out = path(corner(cx, cy, qx, qy, 0, r), rgb, 1)
        if "top" in side: out += path(corner(cx, cy, qx, qy, r - 1, r), "#ffffff", hi)
        return out
    for p, st in (("decoration", .42), ("decoration-inactive", .24)): shadow(s, p, r, pad, st, fill=fill)
    for p in ("decoration-maximized", "decoration-maximized-inactive"):
        x = s.slot(8, 8); s.add(rect(x, 0, 8, 8, rgb, 1, id_=f"{p}-center"))
    # blur region: the mask is the frame inset by the shadow padding
    m, size = pad + r - 1, 2 * (pad + r - 1) + 8; x0 = s.slot(size, size); xs = (x0, x0 + m, x0 + m + 8, x0 + size); ys = (0, m, m + 8, size)
    for i, side in enumerate(SIDES):
        cx, cy = i % 3, i // 3; X, Y, W, H = xs[cx], ys[cy], xs[cx + 1] - xs[cx], ys[cy + 1] - ys[cy]; q = pad - 1
        if side == "center": b = rect(X, Y, W, H, "#000000")
        elif side == "top": b = rect(X, q, W, r, "#000000")
        elif side == "bottom": b = rect(X, Y, W, r, "#000000")
        elif side == "left": b = rect(X + q, Y, r, H, "#000000")
        elif side == "right": b = rect(X, Y, r, H, "#000000")
        else: b = path(corner(xs[1] if cx == 0 else xs[2], ys[1] if cy == 0 else ys[2], cx - 1, cy - 1, 0, r), "#000000")
        s.add(group(f"mask-{side}", rect(X, Y, W, H, "#000000", .001) + b))
    s.write(d / "decoration.svg")
    glyph = {"minimize": "M8,11.5 L14,17.5 L20,11.5", "maximize": "M8,16.5 L14,10.5 L20,16.5", "restore": "M14,8 L20,14 L14,20 L8,14 Z", "close": "M9,9 L19,19 M19,9 L9,19",
             "alldesktops": "M10,14 A4,4 0 1 0 18,14 A4,4 0 1 0 10,14", "keepabove": "M8,14 L14,8 L20,14 M8,20 L14,14 L20,20", "keepbelow": "M8,8 L14,14 L20,8 M8,14 L14,20 L20,14",
             "shade": "M8,9 L20,9 M9,19 L14,14 L19,19", "help": "M10.5,11 A3.5,3.5 0 1 1 14,14.5 L14,16 M14,18.5 L14,20"}
    for g, p in glyph.items():
        s = Sheet()
        for st, bg, fg, o in (("active", None, txt, 1), ("inactive", None, txt, .55), ("hover", "#da3a4c" if g == "close" else txt, "#ffffff" if g == "close" else txt, 1), ("pressed", "#b92c3d" if g == "close" else txt, "#ffffff" if g == "close" else txt, 1)):
            x = s.slot(28, 28); b = rect(x, 0, 28, 28, "#000000", .001)
            if bg: b += circle(x + 14, 14, 13, bg, 1 if g == "close" else (.16 if st == "hover" else .28))
            b += f'<path transform="translate({x},0)" d="{p}" fill="none" stroke="{fg}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" opacity="{o}"/>'
            s.add(group(f"{st}-center", b))
        s.write(d / f"{g}.svg")
    rgba = lambda v, a=255: f"{v},{a}"
    # Aurorae centres the title between the button groups. Pad the left (menu button) to weigh
    # as much as the right (three buttons), so that the title is centred on the window.
    title_left = (10 + 3 * 28 + 2 * 8) - (12 + 24)
    (d / f"{ID}{name}rc").write_text(f"""[General]
ActiveTextColor={rgba(c['muted'])}
InactiveTextColor={rgba(c['muted'], 150)}
TitleAlignment=Center
TitleVerticalAlignment=Center
Animation=120
Shadow=true

[Layout]
BorderLeft=0
BorderRight=0
BorderBottom=0
TitleEdgeTop=6
TitleEdgeBottom=2
TitleEdgeLeft=12
TitleEdgeRight=10
TitleEdgeTopMaximized=6
TitleEdgeBottomMaximized=2
TitleEdgeLeftMaximized=12
TitleEdgeRightMaximized=10
TitleBorderLeft={title_left}
TitleBorderRight=8
TitleHeight=28
ButtonWidth=28
ButtonHeight=28
ButtonWidthMenu=24
ButtonSpacing=8
ButtonMarginTop=0
ExplicitButtonSpacer=8
PaddingTop={pad}
PaddingBottom={pad}
PaddingLeft={pad}
PaddingRight={pad}
""")
    meta = dict(Name=f"Breeze Revamped {name}", Id=f"{ID}{name}")
    (d / "metadata.json").write_text(json.dumps({"KPlugin": {**meta, "Authors": [{"Name": "niruxxdaboi"}], "License": "GPL-3.0-or-later", "Version": "1.0"}}, indent=4) + "\n")
    (d / "metadata.desktop").write_text(f"[Desktop Entry]\nName={meta['Name']}\nX-KDE-PluginInfo-Name={meta['Id']}\nX-KDE-PluginInfo-Version=1.0\nX-KDE-PluginInfo-License=GPL-3.0-or-later\n")

# ---- Colour schemes and global themes ------------------------------------
def colours(name, c):
    def grp(g, bg, alt, fg=None):
        return (f"[Colors:{g}]\nBackgroundNormal={bg}\nBackgroundAlternate={alt}\nDecorationFocus={c['accent']}\nDecorationHover={c['accent2']}\n"
                f"ForegroundNormal={fg or c['text']}\nForegroundInactive={'225,235,250' if fg else c['muted']}\nForegroundActive={fg or c.get('active', c['accent'])}\n"
                f"ForegroundLink={fg or c['link']}\nForegroundVisited={fg or c['visited']}\nForegroundNegative={c['neg']}\nForegroundNeutral={c['neu']}\nForegroundPositive={c['pos']}\n\n")
    out = "[ColorEffects:Disabled]\nColor=112,120,138\nColorAmount=0\nColorEffect=0\nContrastAmount=0.6\nContrastEffect=1\nIntensityAmount=0\nIntensityEffect=0\n\n[ColorEffects:Inactive]\nEnable=false\nChangeSelectionColor=false\n\n"
    out += grp("View", c["view"], c["view2"]) + grp("Window", c["window"], c["view2"]) + grp("Button", c["button"], c["view2"]) + grp("Header", c["header"], c["window"])
    out += grp("Tooltip", c["tip"], c["view2"]) + grp("Complementary", SCHEMES["Dark"]["window"], SCHEMES["Dark"]["view"], SCHEMES["Dark"]["text"]) + grp("Selection", c["accent"], c["accent2"], "255,255,255")
    out += f"[General]\nColorScheme={ID}{name}\nName=Breeze Revamped {name}\naccentActiveTitlebar=false\n\n[KDE]\ncontrast=4\nframeContrast=0.17\n\n"
    out += f"[WM]\nactiveBackground={c['header']}\nactiveForeground={c['muted']}\nactiveBlend={c['muted']}\ninactiveBackground={c['header']}\ninactiveForeground={c['muted']}\ninactiveBlend={c['muted']}\n"
    f = OUT / "color-schemes" / f"{ID}{name}.colors"; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(out)

def global_theme(name):
    d = OUT / "plasma/look-and-feel" / f"{ID}{name}"; (d / "contents").mkdir(parents=True, exist_ok=True)
    (d / "metadata.json").write_text(json.dumps({"KPackageStructure": "Plasma/LookAndFeel", "KPlugin": {"Id": f"{ID}{name}", "Name": f"Breeze Revamped {name}", "Description": "One-colour windows, folder tabs and wallpaper-tinted accents",
        "Authors": [{"Name": "niruxxdaboi"}], "Category": "Plasma Look And Feel", "License": "GPL-3.0-or-later", "Version": "1.0"}, "X-Plasma-APIVersion": "2"}, indent=4) + "\n")
    (d / "contents/defaults").write_text(f"""[kdeglobals][KDE]
widgetStyle=BreezeRevamped

[kdeglobals][General]
ColorScheme={ID}{name}

[kdeglobals][Icons]
Theme={'breeze' if name == 'Light' else 'breeze-dark'}

[plasmarc][Theme]
name={ID}

[kwinrc][org.kde.kdecoration2]
library=org.kde.kwin.aurorae.v2
theme=__aurorae__svg__{ID}{name}
BorderSize=None
BorderSizeAuto=false
""")

if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True); plasma()
    for k, v in SCHEMES.items(): aurorae(k, v); colours(k, v); global_theme(k)
    print("generated", sum(1 for f in OUT.rglob("*") if f.is_file()), "files in", OUT)

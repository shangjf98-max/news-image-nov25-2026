#!/usr/bin/env python3
"""Wednesday 25 November 2026, summed up in one 1024x1024 picture.

A newspaper front page drawn entirely in code: hand-built vector serif
glyphs (thick/thin strokes, serif ticks) for masthead and headlines,
clean vector sans for body text, flat multi-element scene illustrations
on every lead and card, a dotted world map with numbered pins, a UTC
timeline, a numbers strip, a briefs index, a DATE CHECK box and a
confidence legend. Rendered at 3x supersampling and box-downscaled so
edges are anti-aliased. Python standard library only; deterministic.
"""
import math
import os
import struct
import zlib

S = 3            # supersampling factor
W = 1024         # final width / height
H = 1024
CW = W * S       # canvas width in supersampled pixels
CH = H * S

# ---------------------------------------------------------------- palette
PAPER   = (246, 241, 229)
PAPER2  = (238, 231, 214)
INK     = (26, 26, 26)
SOFT    = (74, 74, 66)
NAVY    = (22, 35, 63)
NAVY2   = (31, 50, 87)
RED     = (179, 32, 44)
GOLD    = (201, 162, 39)
GOLD_LT = (232, 196, 90)
RULE    = (190, 180, 158)
WHITE   = (255, 255, 255)
CREAMTX = (250, 246, 236)

REGION_COLOURS = {
    "North America": (36, 86, 166),
    "Europe":        (15, 118, 110),
    "Africa":        (180, 83, 9),
    "Middle East":   (185, 28, 28),
    "East Asia":     (124, 58, 237),
    "South Asia":    (219, 39, 119),
    "Oceania":       (8, 145, 178),
    "SE Asia":       (101, 163, 13),
}

# ---------------------------------------------------------------- canvas
buf = bytearray(CW * CH * 3)
CLIP = None  # (x0, y0, x1, y1) in final pixels, or None


def set_clip(box):
    global CLIP
    CLIP = box


def _fill(c):
    b = bytes(c)
    buf[:] = b * (CW * CH)


def _hline(y, x0, x1, c):
    """Fill supersampled row y from x0 to x1 (exclusive) with colour c."""
    if y < 0 or y >= CH:
        return
    if CLIP is not None:
        if y < int(CLIP[1] * S) or y >= int(CLIP[3] * S):
            return
        x0 = max(x0, int(CLIP[0] * S))
        x1 = min(x1, int(CLIP[2] * S))
    x0 = max(0, x0)
    x1 = min(CW, x1)
    if x1 <= x0:
        return
    base = (y * CW + x0) * 3
    buf[base:base + (x1 - x0) * 3] = bytes(c) * (x1 - x0)


def rect(x0, y0, x1, y1, c):
    """Filled rectangle, coordinates in final (1024) pixels."""
    ya = max(0, int(round(y0 * S)))
    yb = min(CH, int(round(y1 * S)))
    if CLIP is not None:
        ya = max(ya, int(CLIP[1] * S))
        yb = min(yb, int(CLIP[3] * S))
    xa = int(round(x0 * S))
    xb = int(round(x1 * S))
    if CLIP is not None:
        xa = max(xa, int(CLIP[0] * S))
        xb = min(xb, int(CLIP[2] * S))
    for y in range(ya, yb):
        _hline(y, xa, xb, c)


def poly(pts, c):
    """Scanline-filled polygon, points in final pixels."""
    sp = [(x * S, y * S) for (x, y) in pts]
    ys = [p[1] for p in sp]
    ya = max(0, int(math.floor(min(ys))))
    yb = min(CH, int(math.ceil(max(ys))))
    if CLIP is not None:
        ya = max(ya, int(CLIP[1] * S))
        yb = min(yb, int(CLIP[3] * S))
    n = len(sp)
    for yy in range(ya, yb):
        yc = yy + 0.5
        xs = []
        for i in range(n):
            ax, ay = sp[i]
            bx, by = sp[(i + 1) % n]
            if (ay <= yc < by) or (by <= yc < ay):
                t = (yc - ay) / (by - ay)
                xs.append(ax + t * (bx - ax))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            xa = max(0, int(math.ceil(xs[k])))
            xb = min(CW, int(math.floor(xs[k + 1])))
            if xb > xa:
                _hline(yy, xa, xb, c)


def line(x0, y0, x1, y1, w, c):
    """Thick line with round caps, width w in final pixels."""
    dx = x1 - x0
    dy = y1 - y0
    ln = math.hypot(dx, dy)
    if ln < 0.01:
        disc(x0, y0, w / 2.0, c)
        return
    nx = -dy / ln
    ny = dx / ln
    hw = w / 2.0
    poly([(x0 + nx * hw, y0 + ny * hw), (x1 + nx * hw, y1 + ny * hw),
          (x1 - nx * hw, y1 - ny * hw), (x0 - nx * hw, y0 - ny * hw)], c)
    disc(x0, y0, hw, c)
    disc(x1, y1, hw, c)


def disc(cx, cy, r, c):
    """Filled circle, radius r in final pixels."""
    r = r * S
    cx = cx * S
    cy = cy * S
    ya = max(0, int(math.floor(cy - r)))
    yb = min(CH, int(math.ceil(cy + r)))
    if CLIP is not None:
        ya = max(ya, int(CLIP[1] * S))
        yb = min(yb, int(CLIP[3] * S))
    for yy in range(ya, yb):
        dy = yy + 0.5 - cy
        half = math.sqrt(max(0.0, r * r - dy * dy))
        xa = max(0, int(math.ceil(cx - half)))
        xb = min(CW, int(math.floor(cx + half)))
        if xb > xa:
            _hline(yy, xa, xb, c)


def ring(cx, cy, r, c):
    """Thin ring (outline circle)."""
    rr = r * S
    steps = max(24, int(rr * 4))
    for i in range(steps):
        a0 = 2 * math.pi * i / steps
        a1 = 2 * math.pi * (i + 1) / steps
        line(cx + r * math.cos(a0), cy + r * math.sin(a0),
             cx + r * math.cos(a1), cy + r * math.sin(a1), 1.0, c)


# ---------------------------------------------------------------- png out
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path):
    """Box-downscale the Sx canvas to 1024x1024 and write a PNG.

    A faint deterministic newsprint grain (+/-2 per channel, hashed from
    the pixel position) is added as the pixels are written: it keeps the
    flat fills from collapsing to a handful of colours and gives the page
    the tonal variety of printed paper, without changing any drawn shape.
    """
    raw = bytearray()
    n = S * S
    for fy in range(H):
        raw.append(0)  # filter: none
        y0 = fy * S
        for fx in range(W):
            x0 = fx * S
            acc = [0, 0, 0]
            for yy in range(y0, y0 + S):
                base = (yy * CW + x0) * 3
                for xx in range(0, S * 3, 3):
                    acc[0] += buf[base + xx]
                    acc[1] += buf[base + xx + 1]
                    acc[2] += buf[base + xx + 2]
            g = ((fx * 73856093) ^ (fy * 19349663)) & 0xFF
            raw.append(min(255, max(0, (acc[0] + n // 2) // n + (g % 5) - 2)))
            raw.append(min(255, max(0, (acc[1] + n // 2) // n + ((g >> 3) % 5) - 2)))
            raw.append(min(255, max(0, (acc[2] + n // 2) // n + ((g >> 6) % 5) - 2)))
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)

# ---------------------------------------------------------------- font
# Glyphs are polylines on a 10-unit em grid: y 0 = cap top, y 10 = baseline,
# y 13 = descender bottom. Stroke kinds: T = thick stem, t = thin stroke,
# D = dot (single point). Strokes are separated by ';', each stroke is a
# kind letter followed by space-separated x,y pairs.
GLYPHS = {
    # uppercase
    "A": "T 0,10 5,0 10,10; t 3,6.5 7,6.5",
    "B": "T 0,10 0,0; t 0,0 5,0 8,1 9,3 8,5 5,5 0,5; t 0,5 6,5 9,6 9,8 7,10 4,10 0,10",
    "C": "t 9,1.5 7,0 3,0 1,1.5 0,4 0,6 1,8.5 3,10 7,10 9,8.5",
    "D": "T 0,10 0,0; t 0,0 6,0 9,2 10,5 9,8 6,10 0,10",
    "E": "T 0,10 0,0; t 0,0 9,0; t 0,5 7,5; t 0,10 9,10",
    "F": "T 0,10 0,0; t 0,0 9,0; t 0,5 7,5",
    "G": "t 9,1.5 7,0 3,0 1,1.5 0,4 0,6 1,8.5 3,10 7,10 9,8.5 9,6 6,6",
    "H": "T 0,10 0,0; T 10,10 10,0; t 0,5 10,5",
    "I": "T 5,10 5,0; t 2,0 8,0; t 2,10 8,10",
    "J": "t 8,0 8,9 6,10 3,10 1,8",
    "K": "T 0,10 0,0; t 10,0 4,5; t 5,5 10,10",
    "L": "T 0,10 0,0; t 0,10 9,10",
    "M": "T 0,10 0,0; t 0,0 5,5 10,0; T 10,10 10,0",
    "N": "T 0,10 0,0; t 0,0 10,10; T 10,10 10,0",
    "O": "t 5,0 8,1 9.5,3 9.5,7 8,9 5,10 2,9 0.5,7 0.5,3 2,1 5,0",
    "P": "T 0,10 0,0; t 0,0 6,0 9,2 9,4 6,5 0,5",
    "Q": "t 5,0 8,1 9.5,3 9.5,7 8,9 5,10 2,9 0.5,7 0.5,3 2,1 5,0; t 6,7 9.5,10.5",
    "R": "T 0,10 0,0; t 0,0 6,0 9,2 9,4 6,5 0,5; t 6,5 10,10",
    "S": "t 9,1.5 7,0 3,0 1,1.5 0.5,3 1.5,4.5 3.5,5.5 6,5.5 8.5,6 9.5,7.5 9,9 7,10 3,10 1,9",
    "T": "t 0,0 10,0; T 5,10 5,0",
    "U": "T 0,0 0,8; T 10,0 10,8; t 0,8 2,9.5 8,9.5 10,8",
    "V": "t 0,0 5,10 10,0",
    "W": "t 0,0 2.5,10 5,4.5 7.5,10 10,0",
    "X": "t 0,0 10,10; t 10,0 0,10",
    "Y": "t 0,0 5,5 10,0; T 5,10 5,5",
    "Z": "t 0,0 10,0 0,10 10,10",
    # lowercase (x-height 3..10)
    "a": "t 2,4 4,3 7,3 9,5 9,7 7,9 4,9 2,8 1,6 2,4; T 9,10 9,3",
    "b": "T 0,10 0,0; t 0,7 2,5 5,5 7,6 8,8 7,10 4,10 0,10",
    "c": "t 8,4.5 6,3 3,3 1,4.5 1,7 3,9 6,9 8,7.5",
    "d": "t 2,4 4,3 7,3 9,5 9,7 7,9 4,9 2,8 1,6 2,4; T 9,10 9,0",
    "e": "t 9,6.5 8,4 6,3 3,3 1,5 1,7 3,9 6,9 8,8; t 1,6.5 9,6.5",
    "f": "t 8,0 6,0 5,1 5,10; t 2,4 8,4",
    "g": "t 2,4 4,3 7,3 9,5 9,7 7,9 4,9 2,8 1,6 2,4; T 9,3 9,11; t 9,11 7,13 4,13 2,12",
    "h": "T 0,10 0,0; t 0,7 2,4 5,3 7,4 8,6 8,10",
    "i": "T 4,10 4,3; D 4,1",
    "j": "t 7,3 7,10 6,12 3,13; D 7,1",
    "k": "T 0,10 0,0; t 8,3 4,6; t 5,5 8,10",
    "l": "T 4,10 4,0",
    "m": "T 0,10 0,3; t 0,6.5 2,3.5 5,3 6,5 6,10; t 6,6.5 8,3.5 10,4 10,10",
    "n": "T 0,10 0,3; t 0,6.5 2,3.5 5,3 7,4 8,6 8,10",
    "o": "t 5,3 7,4 8,6 7,8 5,9 3,8 1,6 2,4 4,3 5,3",
    "p": "T 0,13 0,3; t 0,6.5 2,4 5,3 7,4 8,6 8,8 6,10 3,10 0,10",
    "q": "t 2,4 4,3 7,3 9,5 9,7 7,9 4,9 2,8 1,6 2,4; T 9,13 9,3",
    "r": "T 0,10 0,3; t 0,6.5 2,3.5 5,3 7,4 8,5",
    "s": "t 8,3.5 6,3 3,3 1,4 1.5,5.5 3,6.5 5,6.8 7,7 8.5,8 8,9.5 6,10 3,10 1,9",
    "t": "T 4,10 4,0; t 1,4 7,4; t 4,10 6,10 8,9",
    "u": "T 0,3 0,8; t 0,8 2,9.5 5,9.5 7,8; T 7,10 7,3",
    "v": "t 0,3 4,10 8,3",
    "w": "t 0,3 2,10 4,5 6,10 8,3",
    "x": "t 0,3 8,10; t 8,3 0,10",
    "y": "t 0,3 4,9; t 8,3 4,9; t 4,9 6,13 3,13",
    "z": "t 0,3 8,3 0,10 8,10",
    # digits
    "0": "t 5,0 8,1 9,3 9,7 8,9 5,10 2,9 1,7 1,3 2,1 5,0",
    "1": "T 5,10 5,0; t 2,2 5,0; t 2,10 8,10",
    "2": "t 1,2 3,0 7,0 9,2 9,4 7,6 1,10 9,10",
    "3": "t 1,1.5 3,0 7,0 9,2 8,4 6,5 8,6 9,8 7,10 3,10 1,9",
    "4": "t 8,0 1,7; t 0,7 8,7; T 7,10 7,0",
    "5": "t 9,0 1,0 1,5 6,5 9,6 9,8 7,10 3,10 1,9",
    "6": "t 8,0 5,0 2,1 1,4 1,7 2,9 4,10 7,10 9,8 9,6 7,5 4,5 2,6 1,7",
    "7": "t 0,0 9,0 4,10",
    "8": "t 5,0 7,1 8,2 7,4 5,5 3,4 2,2 3,1 5,0; t 5,5 8,6 9,8 8,10 5,10 2,9 1,7 2,6 5,5",
    "9": "t 2,10 5,10 8,9 9,6 9,3 8,1 5,0 2,1 1,3 1,6 3,7 6,7 8,6 9,5",
    # punctuation
    ".": "D 5,9.5",
    ",": "D 5,9.5; t 5,10 4,12",
    ":": "D 5,3.5; D 5,9",
    ";": "D 5,3.5; D 5,9; t 5,9.5 4,11.5",
    "!": "T 5,8 5,0; D 5,9.5",
    "?": "t 2,2 4,0 7,0 9,2 8,4 6,6 5,7; t 5,7.5 5,8.5; D 5,10",
    "'": "t 5,0 4,2.5",
    '"': "t 3,0 2,2.5; t 7,0 6,2.5",
    "(": "t 8,0 5,2 4,5 5,8 8,10",
    ")": "t 2,0 5,2 6,5 5,8 2,10",
    "-": "t 1,5.5 9,5.5",
    "\u2014": "t 0,5.5 10,5.5",
    "\u00b7": "D 5,5",
    "/": "t 8,0 2,10",
    "%": "t 2,0.5 3,1.5 2,2.5 1,1.5 2,0.5; t 8,7.5 9,8.5 8,9.5 7,8.5 8,7.5; t 9,0 1,10",
    "$": "t 8,1.5 6,0 3,0 1,1.5 1,3.5 3,5 7,5 9,6.5 9,8.5 7,10 4,10 2,9; T 5,11 5,-1",
    "&": "t 8,0 6,0 4,1 3,3 4,5 6,5 8,4 8,2; t 3,3 1,5 1,8 3,10 6,10 8,8",
    "+": "t 5,1 5,9; t 1,5 9,5",
    "=": "t 1,3.5 9,3.5; t 1,6.5 9,6.5",
    "\u00d7": "t 1,2 9,8; t 9,2 1,8",
    "\u00b0": "t 5,0 6,0.5 6,1.5 5,2 4,1.5 4,0.5 5,0",
}

# Horizontal squeeze for lowercase (they sit on the same 10-unit grid as
# caps but are really ~0.62 em wide), and per-character advances in units.
NARROW = set("iljtf.,:;!'\"()")
WIDE = set("mwMW%@")
SPACE_ADV = 3.6


def _parse_glyph(spec):
    strokes = []
    for part in spec.split(";"):
        part = part.strip()
        if not part:
            continue
        kind = part[0]
        pts = []
        for tok in part[1:].split():
            xs, ys = tok.split(",")
            pts.append((float(xs), float(ys)))
        strokes.append((kind, pts))
    return strokes


FONT = {ch: _parse_glyph(spec) for ch, spec in GLYPHS.items()}


def _advance(ch):
    # Advance = drawn span + padding. Padding must cover the serif stroke
    # half-width (~0.85u) and serif-tick overhang (~1.25u) on BOTH sides and
    # still leave a clear gap of ~15% of the font size, or adjacent letters
    # touch (the 25 Nov image: headline letters collided, 'Netanyahu case'
    # was garbled). Old padding (1.8-2.2u) left <1px of clearance.
    if ch == " ":
        return SPACE_ADV
    strokes = FONT.get(ch)
    if strokes is None:
        return 10.0
    xs = [p[0] for _, pts in strokes for p in pts]
    span = max(xs) - min(xs)
    if ch in NARROW:
        return max(span * 0.55 + 3.4, 5.2)
    if ch in WIDE:
        return span * 0.72 + 4.2
    if ch.islower():
        return span * 0.55 + 3.8
    return span * 0.72 + 4.0


ADV = {ch: _advance(ch) for ch in FONT}
ADV[" "] = SPACE_ADV


def _adv_units(ch, italic=False):
    """Advance in glyph units, including the italic slant allowance.

    Italic leans right by up to 1.8u at the top of the glyph, so an italic
    letter needs that much extra advance or its top pokes into the next
    letter (the 25 Nov kicker did exactly this).
    """
    a = ADV.get(ch, 10.0)
    if italic and ch != " ":
        a += 1.8
    return a


def text_width(s, size, spacing=0.0, italic=False):
    """Width in final pixels of string s at cap-height `size`."""
    unit = size / 10.0
    tot = 0.0
    for ch in s:
        tot += _adv_units(ch, italic) * unit + spacing
    return tot - spacing if s else 0.0


def _draw_stroke(pts, w, c, x0, unit, slant, base_y):
    """Draw one polyline stroke; pts in glyph-grid units."""
    sp = []
    for (gx, gy) in pts:
        sx = x0 + gx * unit + slant * (10.0 - gy) * unit
        sy = base_y - (10.0 - gy) * unit
        sp.append((sx, sy))
    for i in range(len(sp) - 1):
        line(sp[i][0], sp[i][1], sp[i + 1][0], sp[i + 1][1], w, c)
    if len(sp) == 1:
        disc(sp[0][0], sp[0][1], w, c)


def text(x, y, s, size, c, serif=False, italic=False, align="l", spacing=0.0):
    """Draw string s with baseline at (x, y); size = cap height in px."""
    unit = size / 10.0
    slant = 0.18 if italic else 0.0
    total = text_width(s, size, spacing, italic=italic)
    if align == "c":
        x = x - total / 2.0
    elif align == "r":
        x = x - total
    if serif:
        # Thin strokes were 0.07: at kicker size they blurred to pale grey
        # after downscaling (W, e, s, o, v, y and all digits are thin-only
        # and came out faint and wobbly). 0.11 keeps a solid core.
        w_thick = size * 0.15
        w_thin = size * 0.11
        w_dot = size * 0.12
    else:
        w_thick = size * 0.11
        w_thin = size * 0.11
        w_dot = size * 0.11
    cur = x
    for ch in s:
        if ch == " ":
            cur += SPACE_ADV * unit + spacing
            continue
        strokes = FONT.get(ch)
        if strokes is None:
            cur += _adv_units(ch, italic) * unit + spacing
            continue
        xsq = 0.55 if ch.islower() else 0.72
        for kind, pts in strokes:
            if kind == "D":
                gx, gy = pts[0]
                sx = cur + gx * xsq * unit + slant * (10.0 - gy) * unit
                sy = y - (10.0 - gy) * unit
                disc(sx, sy, w_dot, c)
                continue
            w = w_thick if kind == "T" else w_thin
            scaled = [(gx * xsq, gy) for (gx, gy) in pts]
            _draw_stroke(scaled, w, c, cur, unit, slant, y)
            if serif and kind == "T":
                # serif ticks at the ends of tall vertical stems
                allx = [p[0] for p in pts]
                ally = [p[1] for p in pts]
                if max(allx) - min(allx) < 0.01 and max(ally) - min(ally) >= 5:
                    vx = pts[0][0] * xsq
                    tick = size * 0.18
                    for gy in (min(ally), max(ally)):
                        sx = cur + vx * unit + slant * (10.0 - gy) * unit
                        sy = y - (10.0 - gy) * unit
                        line(sx - tick / 2, sy, sx + tick / 2, sy, w_thin, c)
        cur += _adv_units(ch, italic) * unit + spacing
    return total


def wrap(s, size, maxw, spacing=0.0, italic=False):
    """Greedy word wrap; returns a list of lines fitting maxw."""
    words = s.split(" ")
    lines = []
    cur = ""
    for wd in words:
        trial = wd if not cur else cur + " " + wd
        if text_width(trial, size, spacing, italic) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def fit_size(s, size, maxw, spacing=0.0, italic=False):
    """Largest size <= `size` that fits maxw."""
    while size > 6 and text_width(s, size, spacing, italic) > maxw:
        size -= 0.5
    return size


def text_block(x, y, lines, size, c, serif=False, italic=False,
               leading=None, align="l", spacing=0.0):
    """Draw lines top-down; y is the first line's baseline."""
    if leading is None:
        leading = size * 1.25
    for ln in lines:
        text(x, y, ln, size, c, serif=serif, italic=italic,
             align=align, spacing=spacing)
        y += leading
    return y


# ---------------------------------------------------------------- data
# (num, headline, deck, place, region, field, tag, source, art)
LEADS = [
    (1, "Dow erases a 1,100-point plunge",
     "Falls 1,105 intraday, rallies to close +164 at 50,182.95. "
     "Hot PCE and tariffs sparked the rout.",
     "NEW YORK \u00b7 MARKETS", "North America", "Markets",
     "CONFIRMED", "AP \u00b7 Reuters", "dow"),
    (2, "Two tankers hit mines in Hormuz",
     "IRGC says two tankers struck mines and caught fire, unverified. "
     "Houthis claim a hit on Ras Tanura.",
     "STRAIT OF HORMUZ \u00b7 CONFLICT", "Middle East", "Conflict",
     "CLAIM", "Reuters \u00b7 IRNA", "hormuz"),
    (3, "First foreign astronaut boards Tiangong",
     "Launches 00:18, docks 03:56 UTC. Pakistani Muhammad Zeeshan Ali "
     "is the first foreigner aboard Tiangong.",
     "JIUQUAN \u00b7 SCIENCE", "East Asia", "Science",
     "CONFIRMED", "Xinhua \u00b7 NASA Spaceflight", "shenzhou"),
]

CARDS = [
    (4, "Fuel tanker fire kills 31 in Cairo",
     "Tanker overturns in Giza; fire engulfs 27 vehicles, 21 hurt.",
     "CAIRO \u00b7 ACCIDENTS", "Africa", "Accidents",
     "CONFIRMED", "CNN", "cairo"),
    (5, "Boehly group in $10bn Lukoil swap",
     "Eldridge-led group takes Lukoil abroad in a share swap.",
     "LONDON \u00b7 ENERGY", "North America", "Energy",
     "CONFIRMED", "Reuters", "lukoil"),
    (6, "US proposes tariffs on 14 partners",
     "Section 301 probe; highest rates to hit China.",
     "WASHINGTON \u00b7 TRADE", "North America", "Trade",
     "CONFIRMED", "Reuters", "tariffs"),
    (7, "Macy's parade postponed, a first",
     "100th parade moves to Saturday as a nor'easter nears.",
     "NEW YORK \u00b7 WEATHER", "North America", "Weather",
     "CONFIRMED", "AP", "parade"),
    (8, "Solomon Islands signs Australia treaty",
     "Canberra becomes primary partner; A$740m over 10 years.",
     "CANBERRA \u00b7 DIPLOMACY", "Oceania", "Diplomacy",
     "CONFIRMED", "AP", "solomon"),
    (9, "Gukesh-Sindarov Game 2 drawn",
     "Threefold repetition after 15...f5; match stands 1-1.",
     "GENEVA \u00b7 SPORT", "Europe", "Sport",
     "CONFIRMED", "ChessBase", "chess"),
    (10, "Nvidia slides; Anthropic below IPO",
     "Nvidia -3.9% to $149.30, about $2.3tn below its peak.",
     "SANTA CLARA \u00b7 MARKETS", "North America", "Markets",
     "CONFIRMED", "Reuters", "nvidia"),
    (11, "Judges urge dropping Netanyahu case",
     "Judges recommend dropping one bribery case against the PM.",
     "JERUSALEM \u00b7 COURTS", "Middle East", "Courts",
     "REPORTED", "AP", "court"),
    (12, "RSF drone strikes kill 19 in Sudan",
     "Emergency Lawyers: strikes kill 19, wound 20 in two cities.",
     "KHARTOUM \u00b7 CONFLICT", "Africa", "Conflict",
     "REPORTED", "Emergency Lawyers", "sudan"),
    (13, "Bangladesh garment wage up 36% to $139",
     "Board votes 4-2 after protests; minimum rises to 17,000 taka.",
     "DHAKA \u00b7 LABOUR", "South Asia", "Labour",
     "CONFIRMED", "Reuters", "bangladesh"),
]

# (num, one-liner, source)
BRIEFS = [
    (14, "UN evacuates Ebola workers in DRC", "UN"),
    (15, "IS attack kills 2 Syrian security staff", "SANA"),
    (16, "Saudi national kidnapped in Niger", "Reuters"),
    (17, "Protest chief told to prove birthplace", "Reuters"),
    (18, "Hungary-Ukraine 'fresh start' on trade", "Reuters"),
    (19, "Pope Leo XIV laments COP31 failure", "AP"),
    (20, "US confidence hits near two-year high", "Reuters"),
    (21, "Abrego Garcia leaves US for Spain", "Reuters"),
    (22, "Second judge blocks birthright order", "AP"),
    (23, "CIA and ODNI hit by cyber breach", "Reuters"),
    (24, "Nigeria seizes $200m meth; 5 Mexicans held", "AP"),
    (25, "Sinner to miss Australian Open", "Reuters"),
    (26, "Next cyber breach came via supplier", "Company"),
    (27, "US famine monitor to halt reporting", "AP"),
    (28, "Gold falls below $3,500", "FXStreet"),
    (29, "Oil jumps on Hormuz fears: Brent +3.5%", "Reuters"),
    (30, "Trump pardons turkeys Freedom, Feathers", "Reuters"),
    (31, "Storm threatens Thanksgiving travel", "NWS"),
    (32, "Lakers beat Jazz as Doncic scores 28", "Reuters"),
    (33, "Hong Kong fire survivors mourn, one year on", "Reuters"),
    (34, "Myanmar rebel vows to fight on", "Reuters"),
    (35, "Taiwan comedian performs under guard", "Reuters"),
    (36, "London Museum reopens in market venue", "Reuters"),
]

NUMBERS = [
    ("1,100", "points the Dow plunged"),
    ("50,182.95", "Dow close, +164 (+0.33%)"),
    ("4.3%", "US Q3 GDP, up from 3.4%"),
    ("3.3%", "October core PCE, y/y"),
    ("31", "dead in the Cairo fire"),
    ("$10bn", "Lukoil assets in swap"),
]

TIMELINE = [
    ("00:18", "Shenzhou-24 up"),
    ("03:56", "Shenzhou-24 docks"),
    ("13:30", "US GDP 4.3%, PCE 3.3%"),
    ("14:00", "Chess Game 2 starts"),
    ("16:00", "Lukoil deal"),
    ("16:08", "Cairo tanker fire"),
    ("21:00", "Dow closes +164"),
]

DATE_CHECK = [
    "Huawei guilty on 10 of 12 counts \u2014 Tue 24 Nov",
    "Iran mine claims: 3 tankers Mon 23 Nov \u2014 Tue 24 Nov",
    "PIF tower hit, 11 hurt \u2014 Tue 24 Nov",
    "Cartagena hostages \u2014 Tue 24 Nov",
    "Senegal win back AFCON title \u2014 Tue 24 Nov",
    "Dow first closes above 50,000 \u2014 Tue 24 Nov",
    "Krakow shooting, 6 killed \u2014 Sat 8 Nov",
    "Ahmadi flogged 74 lashes \u2014 Sun 23 Nov",
]

REGIONS = [
    ("North America", 14), ("Europe", 6), ("Africa", 5), ("Middle East", 4),
    ("East Asia", 3), ("South Asia", 2), ("Oceania", 1), ("SE Asia", 1),
]

# Dotted world map: 24 rows x 48 cols, '#' = land. Coarse but recognisable.
MAP_GRID = [
    "................................................",
    "........#####......####.......###########........",
    ".....##########....#####.....#############.......",
    "....#############...###.....###############......",
    ".....############..........################.....",
    "......###########.........################......",
    ".......#########....##....###############.......",
    ".......##########...###...##############........",
    "........#########...#####..#############........",
    ".........########....###############...........",
    ".........#######.....##############............",
    "..........######.....#############.............",
    "...........#####......##########...............",
    "...........#####......#########....####........",
    "............####.......########...######.......",
    "............####........######....######.......",
    ".............###.........#####.....####.........",
    ".............###..........####......##..........",
    "..............##..........###..................",
    "..............##..........##...................",
    "...............#..........#....................",
    "................................................",
    "................................................",
    "................................................",
]

# (story num, lon, lat, nudge dx, nudge dy) in map pixels
PINS = [
    (1, -74, 41, 0, 0),
    (2, 56, 27, 0, 0),
    (3, 100, 40, 0, 0),
    (4, 31, 30, 0, 0),
    (5, -0.1, 51.5, 0, 0),
    (6, -77, 39, -14, -5),
    (7, -74, 41, 11, 9),
    (8, 149, -35, 0, 0),
    (9, 6, 46, 7, 5),
    (10, -122, 37, 0, 0),
    (11, 34.8, 32, 0, 0),
    (12, 32.5, 15.6, 0, 0),
    (13, 90.4, 23.8, 0, 0),
]


# ---------------------------------------------------------------- scenes
def banner(x, y, w, label, c=NAVY):
    """Dark label strip at the bottom of an art box."""
    rect(x, y, x + w, y + 17, c)
    size = fit_size(label, 10.5, w - 14)
    text(x + 7, y + 12.5, label, size, WHITE, serif=False)


def tag_pill(x, y, label):
    """Confidence tag pill, top-right of an art box."""
    w = text_width(label, 8) + 10
    col = {"CONFIRMED": (46, 125, 50), "OFFICIAL": (46, 125, 50),
           "REPORTED": (180, 130, 20), "CLAIM": (179, 32, 44)}.get(label, SOFT)
    rect(x - w, y, x, y + 14, col)
    text(x - w + 5, y + 10.5, label, 8, WHITE)


def num_badge(x, y, n):
    disc(x + 11, y + 11, 11, RED)
    ring(x + 11, y + 11, 11, WHITE)
    text(x + 11, y + 14.5, str(n), 12, WHITE, align="c")


def art_dow(x, y, w, h):
    rect(x, y, x + w, y + h, (214, 226, 238))
    rect(x, y + h - 26, x + w, y + h, (168, 176, 188))
    # skyline
    for bx, bw, bh in [(6, 22, 20), (32, 16, 30), (52, 26, 16), (82, 14, 26),
                       (100, 20, 34), (124, 18, 22), (146, 24, 28), (174, 16, 20),
                       (194, 22, 30), (220, 18, 24), (242, 26, 18), (272, 20, 26)]:
        rect(x + bx, y + h - 26 - bh, x + bx + bw, y + h - 26, (52, 64, 84))
    # plunging then rallying line
    pts = [(x + 8, y + 22), (x + 60, y + 34), (x + 110, y + 52),
           (x + 160, y + 62), (x + 210, y + 44), (x + 260, y + 26),
           (x + w - 8, y + 14)]
    for i in range(len(pts) - 1):
        col = RED if i < 3 else (34, 139, 34)
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 3.0, col)
        disc(pts[i][0], pts[i][1], 2.5, col)
    disc(pts[-1][0], pts[-1][1], 3.0, (34, 139, 34))
    text(x + w - 62, y + 12, "+164", 12, (34, 139, 34))
    banner(x, y + h - 17, w, "1,100 POINTS ERASED, THEN WON BACK")


def art_hormuz(x, y, w, h):
    rect(x, y, x + w, y + h, (238, 196, 140))
    rect(x, y + h * 0.55, x + w, y + h, (24, 64, 96))
    disc(x + w - 40, y + 24, 16, (232, 180, 90))  # low sun
    # tanker hull
    poly([(x + 18, y + h * 0.55), (x + w - 60, y + h * 0.55),
          (x + w - 78, y + h * 0.78), (x + 34, y + h * 0.78)], (30, 30, 34))
    rect(x + w - 88, y + h * 0.34, x + w - 66, y + h * 0.55, (179, 32, 44))
    rect(x + 60, y + h * 0.40, x + 84, y + h * 0.55, (240, 240, 240))
    # fire and smoke
    for fx, fy, fr in [(x + 70, y + h * 0.36, 9), (x + 88, y + h * 0.30, 12),
                       (x + 106, y + h * 0.36, 8)]:
        disc(fx, fy, fr, (240, 120, 20))
        disc(fx, fy - 4, fr * 0.6, (250, 200, 60))
    for sx, sy, sr in [(x + 120, y + h * 0.22, 10), (x + 138, y + h * 0.14, 13),
                       (x + 158, y + h * 0.08, 11)]:
        disc(sx, sy, sr, (120, 120, 116))
    # spiked mine in the water
    mx, my = x + w - 30, y + h * 0.86
    disc(mx, my, 7, (20, 20, 22))
    for a in range(0, 360, 45):
        r = math.radians(a)
        line(mx, my, mx + 11 * math.cos(r), my + 11 * math.sin(r), 1.6, (20, 20, 22))
    banner(x, y + h - 17, w, "2 TANKERS HIT \u00b7 CLAIM")


def art_shenzhou(x, y, w, h):
    rect(x, y, x + w, y + h, (16, 24, 52))
    for sx, sy in [(20, 14), (60, 30), (110, 10), (160, 26), (210, 12),
                   (260, 32), (300, 16), (90, 44), (190, 46), (240, 8)]:
        disc(x + sx, y + sy, 1.2, WHITE)
    # Earth arc at the bottom
    disc(x + w * 0.5, y + h + 150, 190, (52, 110, 180))
    rect(x, y + h - 12, x + w, y + h, (52, 110, 180))
    # rocket
    rx = x + w * 0.62
    poly([(rx, y + 18), (rx + 12, y + 18), (rx + 12, y + 52),
          (rx + 6, y + 62), (rx, y + 52)], (240, 240, 240))
    disc(rx + 6, y + 66, 5, (240, 140, 30))
    disc(rx + 6, y + 72, 3, (250, 210, 80))
    rect(rx + 2, y + 30, rx + 10, y + 38, RED)
    # station modules
    rect(x + 24, y + 26, x + 88, y + 36, (170, 176, 184))
    rect(x + 40, y + 18, x + 56, y + 44, (150, 156, 164))
    line(x + 24, y + 31, x + 10, y + 31, 1.6, (200, 200, 200))
    line(x + 88, y + 31, x + 102, y + 31, 1.6, (200, 200, 200))
    banner(x, y + h - 17, w, "FIRST FOREIGNER ABOARD TIANGONG")


def art_cairo(x, y, w, h):
    rect(x, y, x + w, y + h, (38, 34, 46))
    rect(x, y + h * 0.62, x + w, y + h, (64, 60, 58))
    # overturned tanker truck
    rect(x + 20, y + h * 0.30, x + 92, y + h * 0.52, (220, 130, 40))
    poly([(x + 96, y + h * 0.34), (x + 122, y + h * 0.34),
          (x + 130, y + h * 0.52), (x + 96, y + h * 0.52)], (200, 90, 30))
    disc(x + 44, y + h * 0.54, 5, INK)
    disc(x + 76, y + h * 0.54, 5, INK)
    # flames and smoke
    for fx, fy, fr in [(x + 60, y + h * 0.24, 10), (x + 84, y + h * 0.18, 13),
                       (x + 108, y + h * 0.24, 9)]:
        disc(fx, fy, fr, (240, 120, 20))
        disc(fx, fy - 3, fr * 0.55, (250, 200, 60))
    for sx, sy, sr in [(x + 130, y + h * 0.12, 9), (x + 148, y + h * 0.06, 11)]:
        disc(sx, sy, sr, (110, 110, 108))
    # traffic behind
    for cx in range(150, int(w) - 8, 18):
        rect(x + cx, y + h * 0.66, x + cx + 12, y + h * 0.74, (140, 140, 134))
    banner(x, y + h - 17, w, "31 DEAD, 27 VEHICLES")


def art_lukoil(x, y, w, h):
    rect(x, y, x + w, y + h, (226, 232, 236))
    rect(x, y + h * 0.66, x + w, y + h, (120, 128, 134))
    # refinery columns and tanks
    rect(x + 18, y + h * 0.30, x + 34, y + h * 0.66, (90, 96, 104))
    rect(x + 44, y + h * 0.18, x + 62, y + h * 0.66, (70, 76, 84))
    rect(x + 74, y + h * 0.38, x + 96, y + h * 0.66, (100, 106, 112))
    disc(x + 130, y + h * 0.48, 20, (150, 158, 164))
    rect(x + 110, y + h * 0.48, x + 150, y + h * 0.66, (150, 158, 164))
    # flare stack flame
    rect(x + 168, y + h * 0.10, x + 174, y + h * 0.66, (80, 86, 92))
    disc(x + 171, y + h * 0.06, 7, (240, 140, 30))
    disc(x + 171, y + h * 0.10, 4, (250, 210, 80))
    line(x + 34, y + h * 0.30, x + 62, y + h * 0.26, 2.0, (70, 76, 84))
    banner(x, y + h - 17, w, "$10BN SHARE SWAP")


def art_tariffs(x, y, w, h):
    rect(x, y, x + w, y + h, (200, 220, 232))
    rect(x, y + h * 0.60, x + w, y + h, (30, 70, 110))
    # container stacks
    cols = [(200, 60, 40), (60, 120, 170), (200, 120, 60), (40, 90, 160)]
    for i, (r, g, b) in enumerate(cols):
        cx = x + 14 + i * 44
        rect(cx, y + h * 0.28, cx + 40, y + h * 0.44, (r, g, b))
        rect(cx, y + h * 0.44, cx + 40, y + h * 0.60, (r + 30, g + 30, b + 30))
    # crane
    line(x + 16, y + h * 0.08, x + 16, y + h * 0.60, 2.5, (40, 40, 44))
    line(x + 16, y + h * 0.08, x + w - 12, y + h * 0.08, 2.5, (40, 40, 44))
    line(x + w - 40, y + h * 0.08, x + w - 40, y + h * 0.26, 1.6, (40, 40, 44))
    rect(x + w - 52, y + h * 0.26, x + w - 28, y + h * 0.40, (200, 60, 40))
    banner(x, y + h - 17, w, "14 TRADING PARTNERS")


def art_parade(x, y, w, h):
    rect(x, y, x + w, y + h, (170, 205, 235))
    # buildings
    for bx, bw, bh in [(8, 24, 26), (36, 18, 34), (58, 26, 22), (150, 20, 30),
                       (174, 22, 24)]:
        rect(x + bx, y + h * 0.62 - bh, x + bx + bw, y + h * 0.62, (96, 108, 130))
    rect(x, y + h * 0.62, x + w, y + h, (110, 110, 104))
    # big balloon, sized to the box
    br = h * 0.26
    bcx, bcy = x + w * 0.52, y + h * 0.34
    disc(bcx, bcy, br, (200, 40, 50))
    disc(bcx, bcy, br * 0.68, (240, 240, 240))
    disc(bcx, bcy, br * 0.36, (200, 40, 50))
    line(bcx, bcy + br, bcx - 8, y + h * 0.58, 1.4, INK)
    line(bcx, bcy + br, bcx + 8, y + h * 0.58, 1.4, INK)
    # confetti
    for cx, cy, cc in [(24, 16, RED), (48, 26, GOLD), (140, 14, (40, 120, 60)),
                       (168, 30, RED), (120, 8, GOLD), (76, 12, (40, 120, 60))]:
        disc(x + cx, y + cy, 2.2, cc)
    banner(x, y + h - 17, w, "100TH PARADE POSTPONED")


def art_solomon(x, y, w, h):
    rect(x, y, x + w, y + h, (150, 195, 225))
    rect(x, y + h * 0.64, x + w, y + h, (30, 90, 140))
    # island
    poly([(x + 30, y + h * 0.64), (x + 70, y + h * 0.44), (x + 130, y + h * 0.50),
          (x + 165, y + h * 0.64)], (60, 140, 80))
    # palm
    line(x + 96, y + h * 0.50, x + 96, y + h * 0.30, 2.0, (90, 60, 30))
    for a in (-50, -20, 10, 40):
        r = math.radians(a)
        line(x + 96, y + h * 0.30, x + 96 + 18 * math.cos(r),
             y + h * 0.30 + 10 * math.sin(r), 1.8, (40, 120, 60))
    # two flags on poles
    line(x + 40, y + h * 0.30, x + 40, y + h * 0.56, 1.8, INK)
    rect(x + 40, y + h * 0.30, x + 66, y + h * 0.42, (0, 40, 120))
    disc(x + 53, y + h * 0.36, 3, WHITE)
    line(x + 140, y + h * 0.30, x + 140, y + h * 0.56, 1.8, INK)
    rect(x + 140, y + h * 0.30, x + 166, y + h * 0.42, (0, 90, 160))
    disc(x + 153, y + h * 0.36, 3, GOLD)
    banner(x, y + h - 17, w, "NO FOREIGN MILITARY BASE")


def art_chess(x, y, w, h):
    rect(x, y, x + w, y + h, (232, 222, 200))
    # board 8x8, sized to the box
    bs = min(h - 10, w * 0.42)
    bx0, by0, cs = x + 10, y + (h - bs) / 2.0, bs / 8.0
    for r in range(8):
        for c in range(8):
            if (r + c) % 2 == 0:
                rect(bx0 + c * cs, by0 + r * cs, bx0 + (c + 1) * cs,
                     by0 + (r + 1) * cs, (240, 235, 220))
            else:
                rect(bx0 + c * cs, by0 + r * cs, bx0 + (c + 1) * cs,
                     by0 + (r + 1) * cs, (110, 82, 54))
    # two pieces
    disc(bx0 + 2.5 * cs, by0 + 2.5 * cs, cs * 0.38, (250, 250, 250))
    disc(bx0 + 5.5 * cs, by0 + 5.5 * cs, cs * 0.38, (30, 30, 30))
    # clock on the right
    cx = x + w - 34
    disc(cx, y + h * 0.42, 12, WHITE)
    ring(cx, y + h * 0.42, 12, INK)
    line(cx, y + h * 0.42, cx, y + h * 0.42 - 8, 1.6, INK)
    line(cx, y + h * 0.42, cx + 6, y + h * 0.42, 1.6, INK)
    text(x + w - 52, y + h * 0.42 + 24, "20", 13, INK)
    banner(x, y + h - 17, w, "1-1 AFTER TWO GAMES")


def art_nvidia(x, y, w, h):
    rect(x, y, x + w, y + h, (20, 28, 44))
    # chip, sized to the box
    s = h * 0.72
    rect(x + 14, y + 5, x + 14 + s, y + 5 + s, (40, 130, 70))
    rect(x + 14 + s * 0.28, y + 5 + s * 0.28, x + 14 + s * 0.72,
         y + 5 + s * 0.72, (20, 28, 44))
    for i in range(4):
        px = x + 18 + i * (s / 4.0)
        line(px, y + 5, px, y + 1, 1.6, (120, 200, 140))
        line(px, y + 5 + s, px, y + 5 + s + 4, 1.6, (120, 200, 140))
    # falling red line
    pts = [(x + 58, y + 8), (x + 100, y + 14), (x + 140, y + 24),
           (x + w - 14, y + h - 12)]
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 3.0, RED)
    poly([(pts[-1][0], pts[-1][1]), (pts[-1][0] - 12, pts[-1][1]),
          (pts[-1][0] - 6, pts[-1][1] + 12)], RED)
    banner(x, y + h - 17, w, "NVIDIA -3.9%")


def art_court(x, y, w, h):
    rect(x, y, x + w, y + h, (228, 224, 210))
    # courthouse
    poly([(x + 30, y + 14), (x + w / 2, y + 2), (x + w - 30, y + 14)], (90, 90, 86))
    for cx in (44, 76, 108, 140):
        rect(x + cx, y + 16, x + cx + 10, y + h * 0.62, (190, 186, 176))
    rect(x + 30, y + h * 0.62, x + w - 30, y + h * 0.68, (150, 146, 136))
    # scales
    sx = x + w - 34
    stop = y + h * 0.34
    sbar = y + h * 0.44
    span = y + h * 0.74
    line(sx, stop, sx, span, 1.8, INK)
    line(sx - 12, sbar, sx + 12, sbar, 1.8, INK)
    poly([(sx - 16, span + 4), (sx - 8, span + 4), (sx - 12, sbar + 6)], INK)
    poly([(sx + 8, span + 4), (sx + 16, span + 4), (sx + 12, sbar + 6)], INK)
    banner(x, y + h - 17, w, "CASE IN DOUBT")


def art_sudan(x, y, w, h):
    rect(x, y, x + w, y + h, (235, 205, 160))
    rect(x, y + h * 0.60, x + w, y + h, (190, 160, 110))
    # city silhouette
    for bx, bw, bh in [(10, 20, 18), (34, 14, 26), (52, 24, 14), (120, 18, 24),
                       (142, 26, 16), (172, 16, 22)]:
        rect(x + bx, y + h * 0.60 - bh, x + bx + bw, y + h * 0.60, (120, 100, 80))
    # drone
    dx, dy = x + w * 0.55, y + 20
    disc(dx, dy, 6, (40, 40, 44))
    for ox, oy in [(-14, -8), (14, -8), (-14, 8), (14, 8)]:
        line(dx + ox, dy + oy, dx + ox - 6, dy + oy, 1.6, (40, 40, 44))
        line(dx + ox, dy + oy, dx + ox + 6, dy + oy, 1.6, (40, 40, 44))
    # smoke plumes
    for sx, sy, sr in [(x + 40, y + h * 0.30, 9), (x + 58, y + h * 0.20, 12),
                       (x + 150, y + h * 0.28, 10)]:
        disc(sx, sy, sr, (120, 116, 110))
    banner(x, y + h - 17, w, "19 CIVILIANS KILLED")


def art_bangladesh(x, y, w, h):
    rect(x, y, x + w, y + h, (220, 232, 220))
    # factory
    rect(x + 14, y + h * 0.30, x + w - 60, y + h * 0.68, (150, 90, 70))
    for wx in range(26, int(w) - 70, 22):
        rect(x + wx, y + h * 0.38, x + wx + 12, y + h * 0.52, (240, 240, 230))
    poly([(x + 14, y + h * 0.30), (x + w - 60, y + h * 0.30),
          (x + w - 60, y + h * 0.18), (x + 14, y + h * 0.18)], (120, 70, 55))
    # garment rack
    line(x + w - 44, y + h * 0.24, x + w - 44, y + h * 0.62, 2.0, (80, 80, 80))
    line(x + w - 44, y + h * 0.24, x + w - 14, y + h * 0.24, 2.0, (80, 80, 80))
    for hx, cc in [(w - 40, RED), (w - 30, GOLD), (w - 20, (40, 120, 60))]:
        poly([(x + hx, y + h * 0.24), (x + hx - 5, y + h * 0.44),
              (x + hx + 5, y + h * 0.44)], cc)
    banner(x, y + h - 17, w, "WAGE +36% TO $139")


ARTS = {
    "dow": art_dow, "hormuz": art_hormuz, "shenzhou": art_shenzhou,
    "cairo": art_cairo, "lukoil": art_lukoil, "tariffs": art_tariffs,
    "parade": art_parade, "solomon": art_solomon, "chess": art_chess,
    "nvidia": art_nvidia, "court": art_court, "sudan": art_sudan,
    "bangladesh": art_bangladesh,
}


# ---------------------------------------------------------------- layout
M = 14
CWID = W - 2 * M  # 996


def draw_top_band():
    rect(0, 0, W, 24, NAVY)
    text(M + 4, 17, "THE WORLD IN ONE DAY", 12, GOLD_LT)
    text(W - M - 4, 17, "36 STORIES \u00b7 8 REGIONS \u00b7 20 FIELDS",
         12, WHITE, align="r")


def draw_masthead():
    day = "Wednesday 25 November 2026"
    size = fit_size(day, 52, CWID)
    # Tighten the tracking a touch: the wide advance leaves the letters
    # so far apart the words stop grouping (25 Nov image).
    text(W / 2, 76, day, size, INK, serif=True, align="c",
         spacing=-0.05 * size)
    kicker = ("Dow erases a 1,100-point plunge \u00b7 Two tankers hit mines "
              "in Hormuz \u00b7 First foreign astronaut boards Tiangong")
    ks = fit_size(kicker, 19, CWID, italic=True)
    text(W / 2, 100, kicker, ks, RED, serif=True, italic=True, align="c")
    rect(M, 108, W - M, 109.5, RULE)


def draw_numbers(y0, h):
    rect(M, y0, W - M, y0 + h, NAVY)
    cell = CWID / 6.0
    for i, (num, label) in enumerate(NUMBERS):
        cx = M + i * cell
        # Figure sized to its cell: with the wider advance "50,182.95" at
        # size 20 is wider than one cell. Label sits lower: the comma in
        # "1,100" / "50,182.95" descends 2u below the baseline and used to
        # touch the label (25 Nov image).
        ns = fit_size(num, 20, cell - 10)
        text(cx + cell / 2, y0 + 21, num, ns, GOLD_LT, serif=True, align="c")
        lw = text_width(label, 9)
        ls = 9 if lw <= cell - 12 else 8
        text(cx + cell / 2, y0 + 38, label, ls, WHITE, align="c")
        if i:
            rect(cx, y0 + 8, cx + 1, y0 + h - 8, NAVY2)


def draw_timeline(y0, h):
    rect(M, y0, W - M, y0 + h, NAVY2)
    text(M + 8, y0 + 19, "THE DAY IN UTC", 11, GOLD_LT)
    x0 = M + 176
    cell = (W - M - x0) / 7.0
    for i, (tm, label) in enumerate(TIMELINE):
        cx = x0 + i * cell
        text(cx + 6, y0 + 12, tm, 11, GOLD_LT)
        ls = fit_size(label, 8.5, cell - 12)
        text(cx + 6, y0 + 27, label, ls, WHITE)
        if i:
            rect(cx, y0 + 6, cx + 1, y0 + h - 6, NAVY)


def draw_chips(y0):
    parts = []
    total = 0
    for name, n in REGIONS:
        label = "%s %d" % (name.upper(), n)
        wch = text_width(label, 10) + 16
        parts.append((label, wch))
        total += wch
    total += 8 * (len(parts) - 1)
    x = (W - total) / 2.0
    for label, wch in parts:
        name = label.rsplit(" ", 1)[0]
        # match region colour by full name
        col = None
        for rname, cnt in REGIONS:
            if rname.upper() == name:
                col = REGION_COLOURS[rname]
                break
        rect(x, y0, x + wch, y0 + 20, col or SOFT)
        text(x + 8, y0 + 14.5, label, 10, WHITE)
        x += wch + 8


def draw_lead(story, x, y, w):
    num, headline, deck, place, region, field, tag, source, art = story
    ah = 76
    set_clip((x, y, x + w, y + ah))
    ARTS[art](x, y, w, ah)
    set_clip(None)
    num_badge(x + 2, y + 2, num)
    tag_pill(x + w - 4, y + 2, tag)
    text(x, y + ah + 14, place, 10.5, RED)
    hs = 22
    hl = wrap(headline, hs, w)
    while len(hl) > 2 and hs > 15:
        hs -= 1
        hl = wrap(headline, hs, w)
    yy = text_block(x, y + ah + 40, hl, hs, INK, serif=True, leading=hs * 1.15)
    dl = wrap(deck, 11.5, w)
    yy = text_block(x, yy + 2, dl, 11.5, SOFT, leading=14)
    text(x, yy + 13, source, 10, SOFT)
    return yy + 13


def draw_card(story, x, y, w):
    num, headline, deck, place, region, field, tag, source, art = story
    ah = 38
    set_clip((x, y, x + w, y + ah))
    ARTS[art](x, y, w, ah)
    set_clip(None)
    num_badge(x + 1, y + 1, num)
    tag_pill(x + w - 4, y + 1, tag)
    text(x, y + ah + 11, place, 8, RED)
    hs = 13.5
    hl = wrap(headline, hs, w)
    while len(hl) > 2 and hs > 10:
        hs -= 0.5
        hl = wrap(headline, hs, w)
    yy = text_block(x, y + ah + 25, hl, hs, INK, serif=True, leading=hs * 1.18)
    dl = wrap(deck, 9, w)
    yy = text_block(x, yy + 2, dl, 9, SOFT, leading=10.5)
    text(x, yy + 10, source, 8.5, SOFT)
    return yy + 15


def draw_map(x, y, w, h):
    rect(x, y, x + w, y + h, (198, 214, 226))
    rows = len(MAP_GRID)
    cols = max(len(r) for r in MAP_GRID)
    for r, row in enumerate(MAP_GRID):
        for c, ch in enumerate(row):
            if ch == "#":
                dx = x + (c + 0.5) * w / cols
                dy = y + (r + 0.5) * h / rows
                disc(dx, dy, 2.3, (70, 90, 110))
    for (num, lon, lat, nx, ny) in PINS:
        px = x + (lon + 180.0) / 360.0 * w + nx
        py = y + (90.0 - lat) / 150.0 * h + ny
        disc(px, py, 8, RED)
        ring(px, py, 8, WHITE)
        text(px, py + 3.5, str(num), 9.5, WHITE, align="c")


def draw_briefs(x, y, w):
    text(x, y, "ALSO ON WEDNESDAY \u2014 STORIES 14\u201336", 15, INK,
         serif=True)
    text(x + w, y, "every line dated Wed 25 Nov 2026", 9, SOFT, align="r")
    colw = (w - 10) / 2.0
    for idx, (num, line, source) in enumerate(BRIEFS):
        col = 0 if idx < 12 else 1
        row = idx if idx < 12 else idx - 12
        bx = x + col * (colw + 10)
        by = y + 16 + row * 12
        text(bx, by, str(num), 10, RED)
        s = "%s (%s)" % (line, source)
        bs = fit_size(s, 10, colw - 20)
        text(bx + 20, by, s, bs, INK)


def draw_bottom(y0):
    # HOW SURE legend
    text(M, y0, "HOW SURE:", 11, RED)
    rest = ("  OFFICIAL = on the record  \u00b7  CONFIRMED = 2+ outlets  "
            "\u00b7  REPORTED = one outlet  \u00b7  CLAIM = one side, unverified")
    text(M + text_width("HOW SURE:", 11), y0, rest, 11, INK)
    # DATE CHECK box
    by = y0 + 6
    items = "  \u00b7  ".join(DATE_CHECK)
    lines = wrap(items, 9, CWID - 150)
    bh = 20 + len(lines) * 11.5
    rect(M, by, W - M, by + bh, PAPER2)
    rect(M, by, W - M, by + 1.5, RED)
    rect(M, by + bh - 1.5, W - M, by + bh, RED)
    rect(M, by, M + 1.5, by + bh, RED)
    rect(W - M - 1.5, by, W - M, by + bh, RED)
    text(M + 8, by + 15, "DATE CHECK", 11, RED)
    text_block(M + 150, by + 15, lines, 9, INK, leading=11.5)
    # footer
    fy = by + bh + 12
    text(M, fy, "Every story here happened, or was first reported, on "
         "Wednesday 25 November 2026 (UTC); claims are attributed.",
         10, INK)
    text(M, fy + 12, "Sources: Reuters, AP, CNN, WSJ, Xinhua, FIDE, "
         "ChessBase, UN, NWS and others. Pictures drawn in code, not photos.",
         10, SOFT)


def main():
    _fill(PAPER)
    draw_top_band()
    draw_masthead()
    draw_numbers(112, 42)
    draw_timeline(160, 30)
    draw_chips(194)
    # leads
    colw = (CWID - 20) / 3.0
    yend = 0
    for i, st in enumerate(LEADS):
        x = M + i * (colw + 10)
        yend = max(yend, draw_lead(st, x, 220, colw))
    # cards: 5 columns x 2 rows; each row starts below the actual
    # bottom of the row above (decks wrap to 2-3 lines, so a fixed
    # pitch overpaints row-0 sources with row-1 art and row-1 decks
    # with the headers below -- fixed 2026-11-26 evening recheck)
    cardw = (CWID - 4 * 8) / 5.0
    bottom0 = 0
    for col, st in enumerate(CARDS[:5]):
        x = M + col * (cardw + 8)
        bottom0 = max(bottom0, draw_card(st, x, yend + 12, cardw))
    bottom1 = 0
    for col, st in enumerate(CARDS[5:]):
        x = M + col * (cardw + 8)
        bottom1 = max(bottom1, draw_card(st, x, bottom0 + 8, cardw))
    map_y = bottom1 + 12
    text(M, map_y, "WHERE IT HAPPENED", 14, INK, serif=True)
    text(M, map_y + 14, "pins carry story numbers 1\u201313", 9, SOFT)
    draw_map(M, map_y + 18, 308, 124)
    draw_briefs(334, map_y, W - M - 334)
    draw_bottom(map_y + 154)
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    n = write_png(path)
    print("wrote %s (%d bytes)" % (path, n))


if __name__ == "__main__":
    main()

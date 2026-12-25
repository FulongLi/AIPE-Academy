#!/usr/bin/env python3
"""Take the geometry of a few circuit symbols out of the CC0 symbol sheet into scripts/schematic_symbols.json.

Not part of the build: the build reads the JSON file, which is committed. Run this only to add a symbol.

    python scripts/tools/extract_schematic_symbols.py <path to Inkscape_Symbols_All.svg> [--inspect ID ...]

The sheet is "Electric Symbols for Inkscape" of the Department of Power Electronics and Electrical Drives (LEA) of
Paderborn University, https://github.com/upb-lea/Inkscape_electric_Symbols, dedicated to the public domain under
CC0 1.0. The copy read here is the one in FulongLi/AIPE-Sketcher (assets/master/), whose pin map (aipe_sketch/pins.py,
MIT) names the symbol ids, the anchors and the terminals used below. See THIRD_PARTY_NOTICES.md.

What is taken is the outline of each symbol: every path, ellipse and line of the symbol is written as absolute
straight and curved segments, moved so that the symbol's reference point is the origin and scaled so that one unit
is the sheet's grid step G (2.6458 mm). A two-terminal symbol is 4 G tall with its terminals at (0, -2) and (0, 2).
Nothing is redrawn and nothing is smoothed; the one addition is the arrowhead of the transistor symbols, which
the sheet draws with a marker and which is written here as a small filled triangle.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "scripts" / "schematic_symbols.json"
NS = "{http://www.w3.org/2000/svg}"
XLINK = "{http://www.w3.org/1999/xlink}href"
G = 2.6458333  # the sheet's grid step, mm
H = 5.29165    # half the height of a two-terminal symbol, mm
GATE = (-6.615, 2.6465)
ARROW_LENGTH, ARROW_HALF = 1.15, 0.5  # arrowhead of a transistor symbol, mm

# name -> symbol id in the sheet, reference point in the symbol's own coordinates, terminals relative to it (mm).
# The first block is the pin map of AIPE Sketcher; the entries after it were measured from the sheet with --inspect.
SYMBOLS = {
    "mosfet": dict(sym="g4046", anchor=(33.073, 15.875), pins={"d": (0, -H), "s": (0, H), "g": GATE}),
    "igbt": dict(sym="g13197", anchor=(31.750, 148.1665), pins={"c": (0, -H), "e": (0, H), "g": GATE}),
    "diode": dict(sym="g13419", anchor=(80.698, 70.7815), pins={"k": (0, -H), "a": (0, H)}),
    "inductor": dict(sym="g6472", anchor=(76.729, 58.875), pins={"a": (0, -H), "b": (0, H)}),
    "capacitor": dict(sym="g8210", anchor=(30.427, -18.5205), pins={"a": (0, -H), "b": (0, H)}),
    "resistor": dict(sym="use3315", anchor=(30.427, -95.9065), pins={"a": (0, -H), "b": (0, H)}),
    "source": dict(sym="g11181", anchor=(60.854, 78.7185), pins={"p": (0, -H), "n": (0, H)}),
    "transformer": dict(sym="g7138", anchor=(57.392, 20.159),
                        keep=("path5742", "path5744", "use6557-2", "use6557-0", "g6472-8", "g6472-7"),
                        pins={"p1": (-3.307, -H), "p2": (-3.307, H), "s1": (3.307, -H), "s2": (3.307, H)}),
    "ground": dict(sym="g9386", anchor=(37.175, 96.578), pins={"t": (0, 0)}),
    "ground_signal": dict(sym="g9380", anchor=(31.884, 96.578), pins={"t": (0, 0)}),
    # Measured from the sheet with --inspect (reference point between the terminals, terminals on the sheet's grid).
    "opamp_body": dict(sym="g7857", anchor=(261.9375, 134.281), pins={"top": (-2 * G, -G), "bottom": (-2 * G, G), "out": (2 * G, 0)}),
    "fuse": dict(sym="symbol11904", anchor=(30.272, -51.2785), pins={"a": (0, -H), "b": (0, H)}),
    "schottky": dict(sym="Schottky_Diode", anchor=(64.823, 85.9895), pins={"k": (0, -H), "a": (0, H)}),
    "zener": dict(sym="Z-Diode", anchor=(52.917, 85.9895), pins={"k": (0, -H), "a": (0, H)}),
    "thyristor": dict(sym="g10763", anchor=(93.927, 84.0105), pins={"k": (0, -H), "a": (0, H), "g": (G, -G)}),
    "npn": dict(sym="g14738-9", anchor=(37.042, 53.5835), pins={"c": (0, -H), "e": (0, H), "b": (-2.5 * G, 0)}),
    "ground_chassis": dict(sym="g9393", anchor=(42.467, 96.578), pins={"t": (0, 0)}),
    "ground_earth": dict(sym="g9400", anchor=(47.759, 95.255), pins={"t": (0, 0)}),
}

NUMBER = re.compile(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")
TOKEN = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")
IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def multiply(m, n):
    a, b, c, d, e, f = m
    g, h, i, j, k, l = n
    return (a * g + c * h, b * g + d * h, a * i + c * j, b * i + d * j, a * k + c * l + e, b * k + d * l + f)


def parse_transform(text: str | None):
    m = IDENTITY
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", text or ""):
        v = [float(x) for x in NUMBER.findall(args)]
        if name == "translate":
            t = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0.0)
        elif name == "scale":
            t = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "rotate":
            c, s = math.cos(math.radians(v[0])), math.sin(math.radians(v[0]))
            t = (c, s, -s, c, 0, 0)
            if len(v) == 3:
                t = multiply(multiply((1, 0, 0, 1, v[1], v[2]), t), (1, 0, 0, 1, -v[1], -v[2]))
        elif name == "matrix":
            t = tuple(v)
        else:
            raise ValueError(f"transform {name} is not handled")
        m = multiply(m, t)
    return m


def apply(m, p):
    a, b, c, d, e, f = m
    return (a * p[0] + c * p[1] + e, b * p[0] + d * p[1] + f)


def arc_to_cubics(p0, rx, ry, rotation, large, sweep, p1):
    """An elliptical arc as cubic segments (the construction of the SVG implementation notes)."""
    if rx == 0 or ry == 0 or p0 == p1:
        return [("L", p1)]
    phi = math.radians(rotation)
    cp, sp = math.cos(phi), math.sin(phi)
    dx, dy = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2
    x1, y1 = cp * dx + sp * dy, -sp * dx + cp * dy
    rx, ry = abs(rx), abs(ry)
    lam = x1 * x1 / (rx * rx) + y1 * y1 / (ry * ry)
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = max(rx * rx * ry * ry - rx * rx * y1 * y1 - ry * ry * x1 * x1, 0.0)
    k = math.sqrt(num / (rx * rx * y1 * y1 + ry * ry * x1 * x1)) * (-1 if large == sweep else 1)
    cx1, cy1 = k * rx * y1 / ry, -k * ry * x1 / rx
    cx, cy = cp * cx1 - sp * cy1 + (p0[0] + p1[0]) / 2, sp * cx1 + cp * cy1 + (p0[1] + p1[1]) / 2
    a0 = math.atan2((y1 - cy1) / ry, (x1 - cx1) / rx)
    a1 = math.atan2((-y1 - cy1) / ry, (-x1 - cx1) / rx)
    da = a1 - a0
    if sweep and da < 0:
        da += 2 * math.pi
    if not sweep and da > 0:
        da -= 2 * math.pi
    out, n = [], max(1, math.ceil(abs(da) / (math.pi / 2) - 1e-9))
    for i in range(n):
        t0, t1 = a0 + da * i / n, a0 + da * (i + 1) / n
        alpha = 4 / 3 * math.tan((t1 - t0) / 4)

        def point(t, dt=0.0, at=0.0):
            x, y = rx * (math.cos(t) - at * math.sin(t)), ry * (math.sin(t) + at * math.cos(t))
            return (cp * x - sp * y + cx, sp * x + cp * y + cy)

        out.append(("C", point(t0, at=alpha), point(t1, at=-alpha), point(t1)))
    return out


def path_segments(d: str):
    """A path as absolute segments: ('M', p), ('L', p), ('C', c1, c2, p), ('Z',)."""
    tokens, i, out = TOKEN.findall(d), 0, []
    cur, start, cmd, last_ctrl = (0.0, 0.0), (0.0, 0.0), None, None

    def take(n):
        nonlocal i
        values = [float(t) for t in tokens[i:i + n]]
        i += n
        return values

    while i < len(tokens):
        if tokens[i].isalpha():
            cmd = tokens[i]
            i += 1
            if cmd in "Zz":
                out.append(("Z",))
                cur = start
                continue
        rel = cmd.islower()
        base = cur if rel else (0.0, 0.0)
        kind = cmd.upper()
        if kind == "M":
            x, y = take(2)
            cur = start = (base[0] + x, base[1] + y)
            out.append(("M", cur))
            cmd = "l" if rel else "L"
        elif kind == "L":
            x, y = take(2)
            cur = (base[0] + x, base[1] + y)
            out.append(("L", cur))
        elif kind == "H":
            (x,) = take(1)
            cur = (x + (cur[0] if rel else 0.0), cur[1])
            out.append(("L", cur))
        elif kind == "V":
            (y,) = take(1)
            cur = (cur[0], y + (cur[1] if rel else 0.0))
            out.append(("L", cur))
        elif kind == "C":
            v = take(6)
            c1, c2, p = [(base[0] + v[k], base[1] + v[k + 1]) for k in (0, 2, 4)]
            out.append(("C", c1, c2, p))
            cur, last_ctrl = p, c2
            continue
        elif kind == "S":
            v = take(4)
            c1 = (2 * cur[0] - last_ctrl[0], 2 * cur[1] - last_ctrl[1]) if last_ctrl else cur
            c2, p = [(base[0] + v[k], base[1] + v[k + 1]) for k in (0, 2)]
            out.append(("C", c1, c2, p))
            cur, last_ctrl = p, c2
            continue
        elif kind == "Q":
            v = take(4)
            q, p = [(base[0] + v[k], base[1] + v[k + 1]) for k in (0, 2)]
            c1 = (cur[0] + 2 / 3 * (q[0] - cur[0]), cur[1] + 2 / 3 * (q[1] - cur[1]))
            c2 = (p[0] + 2 / 3 * (q[0] - p[0]), p[1] + 2 / 3 * (q[1] - p[1]))
            out.append(("C", c1, c2, p))
            cur = p
        elif kind == "A":
            rx, ry, rot, large, sweep, x, y = take(7)
            p = (base[0] + x, base[1] + y)
            out.extend(arc_to_cubics(cur, rx, ry, rot, bool(large), bool(sweep), p))
            cur = p
        else:
            raise ValueError(f"path command {cmd} is not handled")
        last_ctrl = None
    return out


def ellipse_segments(cx, cy, rx, ry):
    k = 0.5522847498
    return [("M", (cx + rx, cy)), ("C", (cx + rx, cy + k * ry), (cx + k * rx, cy + ry), (cx, cy + ry)),
            ("C", (cx - k * rx, cy + ry), (cx - rx, cy + k * ry), (cx - rx, cy)),
            ("C", (cx - rx, cy - k * ry), (cx - k * rx, cy - ry), (cx, cy - ry)),
            ("C", (cx + k * rx, cy - ry), (cx + rx, cy - k * ry), (cx + rx, cy)), ("Z",)]


def style_of(element, inherited):
    style = dict(inherited)
    for part in (element.get("style") or "").split(";"):
        if ":" in part:
            key, value = part.split(":", 1)
            style[key.strip()] = value.strip()
    for key in ("fill", "stroke"):
        if element.get(key):
            style[key] = element.get(key)
    return style


def shapes(element, ids, matrix=IDENTITY, style=None, keep=None, top=True):
    """Every drawn shape below an element: (segments in sheet coordinates, filled, stroked)."""
    tag = element.tag.replace(NS, "")
    if tag in ("title", "desc", "metadata", "text", "tspan", "defs"):
        return
    if top and keep is not None:
        for child in element:
            if child.get("id") in keep:
                yield from shapes(child, ids, matrix, style or {}, None, False)
        return
    matrix = multiply(matrix, parse_transform(element.get("transform")))
    style = style_of(element, style or {})
    if tag == "use":
        target = ids[element.get(XLINK).lstrip("#")]
        moved = multiply(matrix, (1, 0, 0, 1, float(element.get("x", 0)), float(element.get("y", 0))))
        yield from shapes(target, ids, moved, style, None, False)
        return
    segments = None
    if tag == "path" and element.get("d"):
        segments = path_segments(element.get("d"))
    elif tag in ("circle", "ellipse"):
        r = element.get("r")
        segments = ellipse_segments(float(element.get("cx", 0)), float(element.get("cy", 0)),
                                    float(r or element.get("rx")), float(r or element.get("ry")))
    elif tag == "rect":
        x, y, w, h = (float(element.get(k, 0)) for k in ("x", "y", "width", "height"))
        segments = [("M", (x, y)), ("L", (x + w, y)), ("L", (x + w, y + h)), ("L", (x, y + h)), ("Z",)]
    elif tag == "line":
        segments = [("M", (float(element.get("x1", 0)), float(element.get("y1", 0)))),
                    ("L", (float(element.get("x2", 0)), float(element.get("y2", 0))))]
    if segments is not None:
        moved = [(s[0], *[apply(matrix, p) for p in s[1:]]) for s in segments]
        filled = style.get("fill", "#000000") not in ("none", "")
        stroked = style.get("stroke", "none") not in ("none", "")
        if filled or stroked:
            yield moved, filled, stroked
        if "marker-start" in style and style["marker-start"] != "none" and len(moved) > 1:
            # The sheet draws an arrowhead as a marker at the start of a stroke, pointing back along it. A marker is a
            # reference inside the sheet; here it becomes a small filled triangle with its tip at that start.
            tip, towards = moved[0][1], moved[1][-1]
            length = math.hypot(towards[0] - tip[0], towards[1] - tip[1])
            ux, uy = (towards[0] - tip[0]) / length, (towards[1] - tip[1]) / length
            back = (tip[0] + ARROW_LENGTH * ux, tip[1] + ARROW_LENGTH * uy)
            yield [("M", tip), ("L", (back[0] - ARROW_HALF * uy, back[1] + ARROW_HALF * ux)),
                   ("L", (back[0] + ARROW_HALF * uy, back[1] - ARROW_HALF * ux)), ("Z",)], True, False
        return
    for child in element:
        yield from shapes(child, ids, matrix, style, None, False)


def points_of(segments):
    return [p for s in segments for p in s[1:]]


def to_units(segments, anchor):
    def unit(p):
        return (round((p[0] - anchor[0]) / G, 3) + 0.0, round((p[1] - anchor[1]) / G, 3) + 0.0)

    return [(s[0], *[unit(p) for p in s[1:]]) for s in segments]


def path_text(segments) -> str:
    def number(x):
        return f"{x:.3f}".rstrip("0").rstrip(".") if "." in f"{x:.3f}" else f"{x:.3f}"

    return " ".join(s[0] + " ".join(f"{number(p[0])} {number(p[1])}" for p in s[1:]) for s in segments).replace("Z ", "Z").strip()


def extract(sheet: Path) -> dict:
    root = ET.parse(sheet).getroot()
    ids = {e.get("id"): e for e in root.iter() if e.get("id")}
    symbols = {}
    for name, spec in SYMBOLS.items():
        outline, xs, ys = [], [], []
        for segments, filled, stroked in shapes(ids[spec["sym"]], ids, keep=spec.get("keep")):
            near = spec.get("within")
            centre = [sum(c) / len(c) for c in zip(*points_of(segments))]
            if near and math.hypot(centre[0] - spec["anchor"][0], centre[1] - spec["anchor"][1]) > near:
                continue  # geometry of a neighbouring drawing that the wrapper encloses
            moved = to_units(segments, spec["anchor"])
            outline.append({"d": path_text(moved), **({"fill": True} if filled else {}), **({} if stroked else {"stroke": False})})
            xs += [p[0] for p in points_of(moved)]
            ys += [p[1] for p in points_of(moved)]
        symbols[name] = {
            "sheet_id": spec["sym"],
            "pins": {pin: [round(x / G, 3) + 0.0, round(y / G, 3) + 0.0] for pin, (x, y) in spec["pins"].items()},
            "box": [round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)],
            "outline": outline,
        }
    return {
        "source": {
            "sheet": "Electric Symbols for Inkscape, Paderborn University, Department of Power Electronics and Electrical Drives (LEA)",
            "url": "https://github.com/upb-lea/Inkscape_electric_Symbols",
            "licence": "CC0 1.0 Universal",
            "copy": "FulongLi/AIPE-Sketcher, assets/master/Inkscape_Symbols_All.svg",
            "sha256": hashlib.sha256(sheet.read_bytes()).hexdigest(),
            "pin_map": "FulongLi/AIPE-Sketcher, aipe_sketch/pins.py (MIT)",
            "extracted_by": "scripts/tools/extract_schematic_symbols.py",
        },
        "unit": "one grid step of the sheet (2.6458 mm); a two-terminal symbol is 4 units tall",
        "symbols": symbols,
    }


def inspect(sheet: Path, names: list[str]) -> None:
    root = ET.parse(sheet).getroot()
    ids = {e.get("id"): e for e in root.iter() if e.get("id")}
    for name in names:
        ends: dict[tuple, int] = {}
        xs, ys = [], []
        for segments, filled, stroked in shapes(ids[name], ids):
            pts = points_of(segments)
            xs += [p[0] for p in pts]
            ys += [p[1] for p in pts]
            if not filled:
                for p in (pts[0], pts[-1]):
                    ends[(round(p[0], 3), round(p[1], 3))] = ends.get((round(p[0], 3), round(p[1], 3)), 0) + 1
        print(name, "box", [round(v, 3) for v in (min(xs), min(ys), max(xs), max(ys))])
        print("  free ends", sorted(k for k, n in ends.items() if n == 1))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if "--inspect" in sys.argv:
        inspect(Path(sys.argv[1]), sys.argv[sys.argv.index("--inspect") + 1:])
    else:
        OUT.write_text(json.dumps(extract(Path(sys.argv[1])), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{len(SYMBOLS)} symbols in {OUT.relative_to(ROOT)}")

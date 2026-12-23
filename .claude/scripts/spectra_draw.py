#!/usr/bin/env python3
"""Draw a system design diagram as SVG from a short text spec (no packages needed).

Used by `spectra draw`: it renders every ```spectra-draw <name> block of the docs into <doc>-<name>.svg next to the doc.
The look is fixed here (see .claude/references/architecture/diagrams.md); what is drawn comes from the spec.

Spec, one item per line (a line starting with '#' is a comment):
  title: Court booking - containers
  <id> <kind> "Name" [technology or type] @ row,col     a component on the grid (row 1 = top)
  group <id> "Label" [type]: id id id                   a dashed boundary around those components
  note <id> "first | second" @ row,col -> target        a dashed note with bullets, joined to target
  <from> -> <to> "Verb [protocol]" (kind)               an arrow; (kind) optional: client call async data external

Kinds: person users mobile web gateway lb service worker job search db cache queue files cdn
       payment sms mail auth analytics external
"""
from __future__ import annotations

import re
import sys
from html import escape
from pathlib import Path

CW, RH = 250, 200          # grid cell
W, H = 168, 92             # box
X0, Y0 = 40, 70            # grid origin (top-left margin)
FONT = "'Patrick Hand','Segoe Print','Comic Neue','Comic Relief','Comic Sans MS',sans-serif"

BLUE, GREEN, RED, PURPLE, INK = "#2f3f9e", "#2e7d32", "#c62828", "#7b4bc4", "#1d2a5c"
ROLE = {
    "person": BLUE, "users": BLUE, "mobile": BLUE, "web": BLUE, "db": BLUE, "files": BLUE, "cdn": BLUE,
    "payment": BLUE, "sms": BLUE, "mail": BLUE, "auth": BLUE, "analytics": BLUE, "external": BLUE,
    "gateway": GREEN, "lb": GREEN, "service": GREEN, "worker": GREEN, "job": GREEN, "search": GREEN,
    "cache": RED, "queue": RED,
}
EDGE = {"client": "#e0606f", "call": "#2f5bd3", "async": "#2f5bd3", "data": "#8a4a1c", "external": "#1f8a4c"}
OUTSIDE = {"payment", "sms", "mail", "auth", "analytics", "external", "cdn"}
CLIENTS = {"person", "users", "mobile", "web"}
STORES = {"db", "cache", "files"}


# ------------------------------------------------------------------ icons (28 x 28, line art, centred at 0,0)
def icon(kind: str, c: str) -> str:
    s = f'fill="none" stroke="{c}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"'
    person = lambda dx: (f'<circle cx="{dx}" cy="-6" r="4.5" {s}/>'
                         f'<path d="M{dx-8},10 Q{dx-8},0 {dx},0 Q{dx+8},0 {dx+8},10" {s}/>')
    icons = {
        "person": person(0),
        "users": person(-11) + person(0) + person(11),
        "mobile": f'<rect x="-7" y="-13" width="14" height="26" rx="3" {s}/><path d="M-2,9 H2" {s}/>',
        "web": f'<rect x="-14" y="-11" width="28" height="22" rx="2" {s}/><path d="M-14,-5 H14 M-9,0 H-1 M-9,5 H9" {s}/>',
        "gateway": f'<rect x="-13" y="-12" width="26" height="24" rx="3" {s}/><path d="M-7,-3 H7 M3,-7 L7,-3 L3,1 M7,5 H-7 M-3,1 L-7,5 L-3,9" {s}/>',
        "lb": f'<rect x="-5" y="-13" width="10" height="7" rx="1" {s}/><path d="M0,-6 V-1 M-11,-1 H11 M-11,-1 V4 M0,-1 V4 M11,-1 V4" {s}/>'
              f'<rect x="-15" y="4" width="8" height="7" rx="1" {s}/><rect x="-4" y="4" width="8" height="7" rx="1" {s}/><rect x="7" y="4" width="8" height="7" rx="1" {s}/>',
        "service": f'<circle r="5" {s}/>' + "".join(
            f'<path d="M{6.5*a:.1f},{6.5*b:.1f} L{11*a:.1f},{11*b:.1f}" {s}/>'
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (.71, .71), (-.71, .71), (.71, -.71), (-.71, -.71))),
        "worker": f'<path d="M-9,6 Q-9,-10 0,-10 Q9,-10 9,6 L11,8 H-11 Z M-3,11 Q0,14 3,11" {s}/>',
        "job": f'<circle r="11" {s}/><path d="M0,-6 V0 L5,3" {s}/>',
        "search": f'<circle cx="-3" cy="-3" r="8" {s}/><path d="M3,3 L11,11" {s}/>',
        "cache": f'<path d="M-12,6 A12,12 0 0 1 12,6" {s}/><path d="M0,6 L6,-4" {s}/><circle cx="0" cy="6" r="1.5" fill="{c}"/>',
        "files": f'<path d="M-13,-8 H-4 L-1,-4 H13 V10 H-13 Z" {s}/>',
        "cdn": f'<path d="M-12,6 Q-17,6 -16,0 Q-15,-5 -10,-5 Q-8,-12 0,-12 Q9,-12 10,-4 Q16,-4 16,1 Q16,6 11,6 Z" {s}/>',
        "payment": f'<rect x="-14" y="-9" width="28" height="18" rx="3" {s}/><path d="M-14,-3 H14 M-9,4 H-2" {s}/>',
        "sms": f'<path d="M-13,-9 H13 V5 H-3 L-8,10 V5 H-13 Z M-7,-3 H7 M-7,1 H3" {s}/>',
        "mail": f'<rect x="-13" y="-9" width="26" height="18" rx="2" {s}/><path d="M-13,-8 L0,2 L13,-8" {s}/>',
        "auth": f'<circle cx="-6" cy="0" r="6" {s}/><path d="M0,0 H13 M9,0 V5 M13,0 V4" {s}/>',
        "analytics": f'<path d="M-12,11 H12" {s}/><rect x="-10" y="-1" width="5" height="10" {s}/><rect x="-2" y="-7" width="5" height="16" {s}/><rect x="6" y="-12" width="5" height="21" {s}/>',
        "external": f'<circle r="11" {s}/><path d="M-11,0 H11 M0,-11 Q-7,0 0,11 M0,-11 Q7,0 0,11" {s}/>',
    }
    return icons.get(kind, icons["service"])


# ------------------------------------------------------------------ parsing
NODE = re.compile(r'^(\w[\w-]*)\s+(\w+)\s+"([^"]+)"\s*(?:\[([^\]]*)\])?\s*@\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*$')
GROUP = re.compile(r'^group\s+(\w[\w-]*)\s+"([^"]+)"\s*(?:\[([^\]]*)\])?\s*:\s*(.+)$')
NOTE = re.compile(r'^note\s+(\w[\w-]*)\s+"([^"]+)"\s*@\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*(?:->\s*(\w[\w-]*))?\s*$')
LINK = re.compile(r'^(\w[\w-]*)\s*->\s*(\w[\w-]*)\s*(?:"([^"]*)")?\s*(?:\((\w+)\))?\s*$')


def parse(text: str) -> dict:
    d = {"title": "", "nodes": {}, "groups": [], "notes": [], "links": [], "errors": []}
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("title:"):
            d["title"] = line[6:].strip()
        elif m := GROUP.match(line):
            d["groups"].append({"id": m[1], "label": m[2], "type": m[3] or "", "members": m[4].split()})
        elif m := NOTE.match(line):
            d["notes"].append({"id": m[1], "lines": [x.strip() for x in m[2].split("|")],
                               "row": float(m[3]), "col": float(m[4]), "target": m[5]})
        elif m := NODE.match(line):
            d["nodes"][m[1]] = {"id": m[1], "kind": m[2], "name": m[3], "tech": m[4] or "",
                                "row": float(m[5]), "col": float(m[6])}
        elif m := LINK.match(line):
            d["links"].append({"a": m[1], "b": m[2], "label": m[3] or "", "kind": m[4]})
        else:
            d["errors"].append(f"line {n}: not understood: {raw.strip()}")
    for l in d["links"]:
        for end in (l["a"], l["b"]):
            if end not in d["nodes"]:
                d["errors"].append(f"arrow {l['a']} -> {l['b']}: unknown component '{end}'")
    return d


def edge_kind(d: dict, l: dict) -> str:
    if l["kind"] in EDGE:
        return l["kind"]
    a, b = d["nodes"][l["a"]]["kind"], d["nodes"][l["b"]]["kind"]
    if a in CLIENTS:
        return "client"
    if "queue" in (a, b):
        return "async"
    if b in STORES:
        return "data"
    if b in OUTSIDE:
        return "external"
    return "call"


# ------------------------------------------------------------------ geometry
def size(n: dict) -> tuple[float, float]:
    text_w = max(len(n["name"]) * 9.5, len(n["tech"]) * 7.2 + 14) + 28
    if n["kind"] == "queue":
        return max(W + 40, text_w + 30), H - 14
    if n["kind"] == "db":
        return max(W - 40, text_w), H + 10
    return max(W, text_w), H


def centre(n: dict) -> tuple[float, float]:
    return X0 + (n["col"] - 0.5) * CW, Y0 + (n["row"] - 0.5) * RH


def box(n: dict) -> tuple[float, float, float, float]:
    (cx, cy), (w, h) = centre(n), size(n)
    return cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2


def text_lines(x, y, lines, color, size_px=15, weight="400", anchor="middle"):
    out = []
    for i, (t, sz, wt, col) in enumerate(lines):
        out.append(f'<text x="{x:.1f}" y="{y + i * (sz + 4):.1f}" text-anchor="{anchor}" font-size="{sz}" '
                   f'font-weight="{wt}" fill="{col}">{escape(t)}</text>')
    return "".join(out)


def draw_node(n: dict) -> str:
    c = ROLE.get(n["kind"], GREEN)
    x1, y1, x2, y2 = box(n)
    cx, cy = centre(n)
    w, h = x2 - x1, y2 - y1
    dash = ' stroke-dasharray="7 5"' if n["kind"] == "cache" else ""
    out = []
    if n["kind"] == "db":
        e = 9
        out.append(f'<path d="M{x1},{y1+e} A{w/2},{e} 0 0 1 {x2},{y1+e} V{y2-e} A{w/2},{e} 0 0 1 {x1},{y2-e} Z" '
                   f'fill="#ffffff" stroke="{c}" stroke-width="2.2"/>'
                   f'<path d="M{x1},{y1+e} A{w/2},{e} 0 0 0 {x2},{y1+e}" fill="none" stroke="{c}" stroke-width="2.2"/>')
        ty = cy - 2
    elif n["kind"] == "queue":
        e = 14
        out.append(f'<path d="M{x1+e},{y1} H{x2-e} A{e},{h/2} 0 0 1 {x2-e},{y2} H{x1+e} A{e},{h/2} 0 0 1 {x1+e},{y1} Z" '
                   f'fill="#ffffff" stroke="{c}" stroke-width="2.2"/>'
                   f'<path d="M{x1+e},{y1} A{e},{h/2} 0 0 1 {x1+e},{y2}" fill="none" stroke="{c}" stroke-width="2.2"/>')
        env = "".join(f'<g transform="translate({cx - 22 + i * 22:.1f},{cy + 14:.1f}) scale(.55)">{icon("mail", c)}</g>'
                      for i in range(3))
        out.append(env)
        ty = cy - 14
    else:
        out.append(f'<rect x="{x1}" y="{y1}" width="{w}" height="{h}" rx="12" fill="#ffffff" '
                   f'stroke="{c}" stroke-width="2.2"{dash}/>')
        ty = cy - 22
    lines = [(n["name"], 16, "700", c)]
    if n["tech"]:
        lines.append((f'[{n["tech"]}]', 12, "400", "#5f5e5a"))
    out.append(text_lines(cx, ty, lines, c))
    if n["kind"] not in ("db", "queue"):
        out.append(f'<g transform="translate({cx:.1f},{y2 - 22:.1f})">{icon(n["kind"], c)}</g>')
    return "".join(out)


def anchor(n: dict, side: str) -> tuple[float, float]:
    x1, y1, x2, y2 = box(n)
    cx, cy = centre(n)
    return {"top": (cx, y1), "bottom": (cx, y2), "left": (x1, cy), "right": (x2, cy)}[side]


def route(a: dict, b: dict) -> list[tuple[float, float]]:
    (ax, ay), (bx, by) = centre(a), centre(b)
    if abs(ay - by) < 1:                                     # same row: straight across
        s, t = ("right", "left") if bx > ax else ("left", "right")
        return [anchor(a, s), anchor(b, t)]
    if abs(ax - bx) < 1:                                     # same column: straight down or up
        s, t = ("bottom", "top") if by > ay else ("top", "bottom")
        return [anchor(a, s), anchor(b, t)]
    if abs(by - ay) < RH * 0.75 and abs(bx - ax) >= CW:       # nearly the same row: side, then turn
        s = "right" if bx > ax else "left"
        p, t = anchor(a, s), anchor(b, "top" if by > ay else "bottom")
        return [p, (t[0], p[1]), t]
    down = by > ay                                           # different row and column: down, across, down
    p, t = anchor(a, "bottom" if down else "top"), anchor(b, "top" if down else "bottom")
    my = (p[1] + t[1]) / 2
    return [p, (p[0], my), (t[0], my), t]


def crosses(d: dict, l: dict) -> list[str]:
    """Components (other than the two ends) that the arrow's path goes through."""
    pts = route(d["nodes"][l["a"]], d["nodes"][l["b"]])
    hit = []
    for n in d["nodes"].values():
        if n["id"] in (l["a"], l["b"]):
            continue
        x1, y1, x2, y2 = box(n)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            if ax == bx and x1 < ax < x2 and min(ay, by) < y2 and max(ay, by) > y1:
                hit.append(n["id"]); break
            if ay == by and y1 < ay < y2 and min(ax, bx) < x2 and max(ax, bx) > x1:
                hit.append(n["id"]); break
    return hit


def draw_link(d: dict, l: dict, markers: set) -> tuple[str, str]:
    a, b = d["nodes"][l["a"]], d["nodes"][l["b"]]
    k = edge_kind(d, l)
    col = EDGE[k]
    markers.add(col)
    pts = route(a, b)
    path = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    dash = ' stroke-dasharray="6 5"' if k == "async" else ""
    line = (f'<path d="{path}" fill="none" stroke="{col}" stroke-width="2"{dash} '
            f'marker-end="url(#m{col[1:]})"/>')
    label = ""
    if l["label"]:
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        m = re.match(r"^(.*?)\s*(\[[^\]]*\])?\s*$", l["label"])
        parts = [(m[1], 12.5, "700", "#2c2c2a")] + ([(m[2], 11.5, "400", "#5f5e5a")] if m[2] else [])
        wpx = max(len(t) for t, *_ in parts) * 7 + 12
        hpx = len(parts) * 16 + 6
        if y1 == y2:                                  # horizontal: label sits above the line
            my = y1 - hpx / 2 - 3
        elif abs(y2 - y1) < hpx + 24:                 # short vertical: label beside the line
            mx = x1 + wpx / 2 + 6
        label = (f'<rect x="{mx - wpx/2:.1f}" y="{my - hpx/2:.1f}" width="{wpx}" height="{hpx}" fill="#ffffff"/>'
                 + text_lines(mx, my - hpx / 2 + 15, parts, "#2c2c2a"))
    return line, label


def draw_group(d: dict, g: dict) -> str:
    ms = [d["nodes"][i] for i in g["members"] if i in d["nodes"]]
    if not ms:
        return ""
    bs = [box(n) for n in ms] + [note_box(nt) for nt in d["notes"] if nt["target"] in g["members"]]
    x1, y1 = min(b[0] for b in bs) - 26, min(b[1] for b in bs) - 30
    x2, y2 = max(b[2] for b in bs) + 26, max(b[3] for b in bs) + 46
    lab = [(g["label"], 14, "700", "#2c2c2a")] + ([(f'[{g["type"]}]', 12, "400", "#5f5e5a")] if g["type"] else [])
    return (f'<rect x="{x1:.1f}" y="{y1:.1f}" width="{x2-x1:.1f}" height="{y2-y1:.1f}" rx="14" fill="none" '
            f'stroke="#8fa3d6" stroke-width="1.6" stroke-dasharray="7 6"/>'
            + text_lines(x1 + 14, y2 - 26, lab, "#2c2c2a", anchor="start"))


def note_box(nt: dict) -> tuple[float, float, float, float]:
    cx, cy = X0 + (nt["col"] - 0.5) * CW, Y0 + (nt["row"] - 0.5) * RH
    w = max(len(t) for t in nt["lines"]) * 7.5 + 40
    h = len(nt["lines"]) * 22 + 18
    return cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2


def draw_note(d: dict, nt: dict) -> str:
    x1, y1, x2, y2 = note_box(nt)
    w, h = x2 - x1, y2 - y1
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    out = [f'<rect x="{x1:.1f}" y="{y1:.1f}" width="{w:.1f}" height="{h:.1f}" rx="10" fill="#ffffff" '
           f'stroke="{PURPLE}" stroke-width="1.8" stroke-dasharray="6 5"/>']
    for i, t in enumerate(nt["lines"]):
        out.append(f'<circle cx="{x1 + 18:.1f}" cy="{y1 + 20 + i*22:.1f}" r="2.6" fill="{PURPLE}"/>'
                   f'<text x="{x1 + 28:.1f}" y="{y1 + 25 + i*22:.1f}" font-size="14" fill="{PURPLE}">{escape(t)}</text>')
    if nt["target"] and nt["target"] in d["nodes"]:
        t = d["nodes"][nt["target"]]
        tx1, ty1, tx2, ty2 = box(t)
        tcx, tcy = centre(t)
        if cx > tx2:
            p, q = (x1, cy), (tx2, tcy)
        elif cx < tx1:
            p, q = (x1 + w, cy), (tx1, tcy)
        elif cy > ty2:
            p, q = (cx, y1), (tcx, ty2)
        else:
            p, q = (cx, y1 + h), (tcx, ty1)
        out.insert(0, f'<path d="M{p[0]:.1f},{p[1]:.1f} L{q[0]:.1f},{q[1]:.1f}" stroke="{PURPLE}" '
                      f'stroke-width="1.5" stroke-dasharray="3 4" fill="none"/>')
    return "".join(out)


def render(text: str, tag: str = "") -> tuple[str, list[str]]:
    d = parse(text)
    if not d["errors"]:
        for l in d["links"]:
            for n in crosses(d, l):
                d["errors"].append(f"arrow {l['a']} -> {l['b']} goes through '{n}': move one of them "
                                   "(arrows should join neighbours on the grid)")
    if d["errors"]:
        return "", d["errors"]
    items = list(d["nodes"].values())
    rows = max([n["row"] for n in items] + [nt["row"] for nt in d["notes"]] + [1])
    cols = max([n["col"] for n in items] + [nt["col"] for nt in d["notes"]] + [1])
    width, height = X0 * 2 + cols * CW, Y0 + rows * RH + 60
    markers: set = set()
    groups = "".join(draw_group(d, g) for g in d["groups"])
    lines, labels = zip(*[draw_link(d, l, markers) for l in d["links"]]) if d["links"] else ((), ())
    defs = "".join(f'<marker id="m{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                   f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>' for c in markers)
    title = (f'<text x="{X0}" y="40" font-size="24" font-weight="700" fill="#1d1d1b">{escape(d["title"])}</text>'
             if d["title"] else "")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
           f'viewBox="0 0 {width:.0f} {height:.0f}" font-family="{FONT}">'
           f'<desc>{escape(tag)}</desc><defs>{defs}</defs><rect width="100%" height="100%" fill="#ffffff"/>{title}{groups}'
           + "".join(lines) + "".join(draw_note(d, nt) for nt in d["notes"])
           + "".join(draw_node(n) for n in items) + "".join(labels) + "</svg>")
    return svg, []


if __name__ == "__main__":
    src = Path(sys.argv[1])
    svg, errs = render(src.read_text(encoding="utf-8"))
    if errs:
        sys.exit("\n".join(errs))
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else src.with_suffix(".svg")
    out.write_text(svg, encoding="utf-8")
    print(f"wrote {out}")

"""Vector paths of one region of a PDF page (a catalog drawing), in page points, with pypdf only.

A small content-stream interpreter: the graphics state stack (q / Q), the matrix (cm), line width (w), stroke and fill colors
(RG / rg / K / k / G / g / SC / sc / SCN / scn), path construction (m l c v y h re) and painting (S s f F f* B B* b b* n), into
form XObjects (Do). Text and images are ignored. Output: a list of paths, each {"op": "stroke" | "fill" | "fillstroke", "width":
line width in points (scaled by the matrix), "stroke": rgb, "fill": rgb, "items": [("l", p0, p1) | ("c", p0, p1, p2, p3)]},
points in PDF user space of the page converted to top-left origin (y down, as a page image is), so the clip rectangle reads the
same as on a rendered page.
"""
from __future__ import annotations
import math

def _mul(a, b):
    return [a[0]*b[0] + a[1]*b[2], a[0]*b[1] + a[1]*b[3], a[2]*b[0] + a[3]*b[2], a[2]*b[1] + a[3]*b[3],
            a[4]*b[0] + a[5]*b[2] + b[4], a[4]*b[1] + a[5]*b[3] + b[5]]

def _rgb(op, args):
    v = [float(a) for a in args if not hasattr(a, "startswith") or False]
    v = [x for x in v]
    if op in ("G", "g") or len(v) == 1: return (v[0],) * 3
    if op in ("K", "k") or len(v) == 4:
        c, m, y, k = v; return ((1 - c) * (1 - k), (1 - m) * (1 - k), (1 - y) * (1 - k))
    return tuple(v[:3]) if len(v) >= 3 else (0.0, 0.0, 0.0)

def _box(items):
    pts = [p for it in items for p in it[1:]]
    return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))

def _meet(a, b):
    return b if a is None else (max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3]))

def _hidden(items, clip):
    """True when the whole path lies outside the active clipping path's box (the page does not draw it: a path kept under a clip only to be hidden)."""
    if clip is None: return False
    x0, y0, x1, y1 = _box(items)
    return x1 < clip[0] or x0 > clip[2] or y1 < clip[1] or y0 > clip[3]

def page_paths(pdf_path, page_index=0):
    # imported here so that tests and checks which open no PDF can load this module without the library
    from pypdf import PdfReader
    from pypdf.generic import ContentStream
    rd = PdfReader(pdf_path)
    page = rd.pages[page_index]
    h = float(page.mediabox.height); x0, y0 = float(page.mediabox.left), float(page.mediabox.bottom)
    out = []

    def run(content, resources, ctm, clip0=None):
        st = {"ctm": ctm, "w": 1.0, "sc": (0, 0, 0), "fc": (0, 0, 0), "clip": clip0}
        stack = []; items = []; cur = None; start = None; set_clip = False
        def P(x, y):
            m = st["ctm"]; return (m[0]*x + m[2]*y + m[4], m[1]*x + m[3]*y + m[5])
        def paint(kind):
            nonlocal items
            if items and not _hidden(items, st["clip"]):
                m = st["ctm"]; scale = math.sqrt(abs(m[0]*m[3] - m[1]*m[2]))
                out.append({"op": kind, "width": st["w"] * scale, "stroke": st["sc"], "fill": st["fc"],
                            "items": [(it[0],) + tuple((p[0] - x0, h - (p[1] - y0)) for p in it[1:]) for it in items]})
            items = []
        for args, op in ContentStream(content, rd).operations:
            op = op.decode() if isinstance(op, bytes) else op
            if op == "q": stack.append(dict(st))
            elif op == "Q": st.update(stack.pop()) if stack else None
            elif op == "cm": st["ctm"] = _mul([float(a) for a in args], st["ctm"])
            elif op == "w": st["w"] = float(args[0])
            elif op in ("RG", "K", "G"): st["sc"] = _rgb(op, args)
            elif op in ("rg", "k", "g"): st["fc"] = _rgb(op, args)
            elif op in ("SC", "SCN"):
                nums = [a for a in args if isinstance(a, (int, float)) or type(a).__name__ in ("FloatObject", "NumberObject")]
                if nums: st["sc"] = _rgb(op, nums)
            elif op in ("sc", "scn"):
                nums = [a for a in args if isinstance(a, (int, float)) or type(a).__name__ in ("FloatObject", "NumberObject")]
                if nums: st["fc"] = _rgb(op, nums)
            elif op == "m": cur = start = P(float(args[0]), float(args[1]))
            elif op == "l":
                p = P(float(args[0]), float(args[1])); items.append(("l", cur, p)); cur = p
            elif op == "c":
                a = [float(v) for v in args]; p1, p2, p3 = P(a[0], a[1]), P(a[2], a[3]), P(a[4], a[5])
                items.append(("c", cur, p1, p2, p3)); cur = p3
            elif op == "v":
                a = [float(v) for v in args]; p2, p3 = P(a[0], a[1]), P(a[2], a[3]); items.append(("c", cur, cur, p2, p3)); cur = p3
            elif op == "y":
                a = [float(v) for v in args]; p1, p3 = P(a[0], a[1]), P(a[2], a[3]); items.append(("c", cur, p1, p3, p3)); cur = p3
            elif op == "h":
                if cur is not None and start is not None and math.dist(cur, start) > 1e-9: items.append(("l", cur, start))
                cur = start
            elif op == "re":
                x, y, w, hh = (float(v) for v in args)
                c = [P(x, y), P(x + w, y), P(x + w, y + hh), P(x, y + hh)]
                items += [("l", c[i], c[(i + 1) % 4]) for i in range(4)]; cur = start = c[0]
            elif op in ("S", "s"):
                if op == "s" and cur is not None and start is not None and math.dist(cur, start) > 1e-9: items.append(("l", cur, start))
                paint("stroke")
            elif op in ("f", "F", "f*"): paint("fill")
            elif op in ("B", "B*", "b", "b*"): paint("fillstroke")
            elif op in ("W", "W*"): set_clip = True
            elif op == "n":
                if set_clip and items: st["clip"] = _meet(st["clip"], _box(items))     # a clipping path: nothing outside it is drawn
                set_clip = False; items = []
            elif op == "Do":
                xo = resources.get("/XObject", {}) if resources else {}
                xo = xo.get_object() if hasattr(xo, "get_object") else xo
                obj = xo.get(args[0]) if xo else None
                obj = obj.get_object() if obj is not None else None
                if obj is not None and obj.get("/Subtype") == "/Form":
                    m = [float(v) for v in obj.get("/Matrix", [1, 0, 0, 1, 0, 0])]
                    run(obj, obj.get("/Resources", resources), _mul(m, st["ctm"]), st["clip"])
    res = page.get("/Resources"); res = res.get_object() if res is not None else {}
    run(page.get_contents(), res, [1, 0, 0, 1, 0, 0])
    return out

def in_clip(path, clip):
    x0, y0, x1, y1 = clip
    return all(x0 <= p[0] <= x1 and y0 <= p[1] <= y1 for it in path["items"] for p in it[1:])

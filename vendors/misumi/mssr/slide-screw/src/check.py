"""Spec check of an inserted slide screw, nut or nut bracket against MISUMI 2019 US pp.850 and 851, read from data/ on its own.

The sides are named from the page, not from the recipe. Screws lie along X, the left end of the drawing at x = 0: F and V are the left
journal, S and Q the right one. The nut's flange is on its +X end (the S, Q side), H is along Z and B along Y. The bracket's face A
(M holes) is at x = 0, the M1 holes and the recess are on top (+Z). Position of the nut along the screw is not a printed dimension.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = 1e-5
SCREW_SRC = "S850 2019 US p."


def rings(edges):
    """(radius, x) of every circular edge or arc around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < TOL:
            continue
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


def axis_of(cylinder):
    return max(range(3), key=lambda i: abs(cylinder["axis"][i]))


def holes(faces, axis, radius):
    """Centers (the two coordinates across the axis) of the cylinders of this radius along this axis."""
    others = [i for i in range(3) if i != axis]
    return sorted({tuple(round(c["origin"][i], 4) + 0.0 for i in others) for c in hole_cylinders(faces)
                   if axis_of(c) == axis and abs(c["radius"] - radius) < 2e-3})


def bores(faces, axis, under):
    """Centers of the cylinders along this axis with a diameter under `under`: a tapped hole's, whatever drill it has."""
    others = [i for i in range(3) if i != axis]
    return sorted({tuple(round(c["origin"][i], 4) + 0.0 for i in others) for c in hole_cylinders(faces)
                   if axis_of(c) == axis and 2 * c["radius"] < under})


def pattern(rows, name, expected, got, src):
    ok = len(expected) == len(got) and all(any(math.dist(e, g) < 1e-3 for g in got) for e in expected)
    rows.true(name, ok, src, "expected " + " ".join(f"({a:.3f}, {b:.3f})" for a, b in sorted(expected))
              + "; got " + " ".join(f"({a:.3f}, {b:.3f})" for a, b in got))


def span(box, i):
    return box["max"][i] - box["min"][i] if box else None


def only(values):
    values = sorted(values)
    return values[0] if values and values[-1] - values[0] < TOL else None


def nut_rows(rows, part, box, faces, edges):
    nut, src = part.nut, SCREW_SRC + part.page
    rows.num("A nut length", nut["A"], span(box, 0), TOL, src)
    rows.num("B flange width (Y)", nut["B"], span(box, 1), TOL, src)
    rows.num("H flange height (Z)", nut["H"], span(box, 2), TOL, src)
    left = box["min"][0] if box else 0.0
    right = left + nut["A"]
    found = rings(edges)
    at = lambda x: sorted(r for r, s in found if abs(s - x) < TOL)
    rows.num("D1 nut body at the left face", nut["D1"], 2 * at(left)[-1] if at(left) else None, TOL, src,
             "printed 0/-0.2; drawn at the nominal value")
    rows.num("D bore at the left face", part.d, 2 * at(left)[0] if at(left) else None, TOL, src, "drawn at the screw diameter")
    rows.num("H flange at the right (+X) end", nut["H"], 2 * at(right)[-1] if at(right) else None, TOL, src,
             "the flange is on the right of the nut")
    stations = sorted(s for r, s in found if abs(r - nut["H"] / 2) < TOL)
    rows.num("T flange thickness", nut["T"], stations[-1] - stations[0] if stations else None, TOL, src)
    body = [s for r, s in found if abs(r - nut["D1"] / 2) < TOL]
    rows.num("R0.2 between nut body and flange", 0.2, stations[0] - max(body) if stations and body else None, TOL, src)
    offset_y, offset_z = nut["P"] / 2 * math.sin(math.radians(30)), nut["P"] / 2 * math.cos(math.radians(30))
    pattern(rows, "4-d holes on P, 30 degrees from the H direction", [(a * offset_y, b * offset_z) for a in (1, -1) for b in (1, -1)],
            holes(faces, 0, nut["hole"] / 2), src)


def screw_rows(rows, part, box, edges, nut_box):
    src = SCREW_SRC + part.page
    rows.num("L overall length", part.length, span(box, 0), TOL, src)
    rows.num("left end at x = 0", 0, box["min"][0] if box else None, TOL, src)
    rows.num("D screw diameter (Y)", part.d, span(box, 1), TOL, src, "plain cylinder; the thread is not modeled")
    found = rings(edges)
    screw = [x for r, x in found if abs(r - part.d / 2) < TOL]
    rows.num("F left step length", part.f, min(screw) if screw else None, TOL, src,
             "0 where the page draws no left step")
    rows.num("S right step length", part.s, part.length - max(screw) if screw else None, TOL, src,
             "0 where the page draws no right step")
    for letter, size, length, end, shoulder, sign in (("V", part.v, part.f, 0.0, part.f, -1), ("Q", part.q, part.s, part.length,
                                                      part.length - part.s, 1)):
        if not length:
            continue
        radius = only([r for r, x in found if abs(x - end) < TOL])
        side = "left" if sign < 0 else "right"
        rows.num(f"{letter} {side} journal diameter", size, 2 * radius if radius else None, TOL, src, "h7; drawn at the nominal value")
        tangent = [x for r, x in found if abs(r - size / 2) < TOL and abs(x - end) > TOL
                   and (x < shoulder if sign < 0 else x > shoulder)]       # this journal only: V may equal Q
        got = abs(only(tangent) - shoulder) if only(tangent) is not None else None
        rows.num(f"R0.3 at the {side} journal root", 0.3, got, TOL, src)
    middle = (nut_box["min"][0] + nut_box["max"][0]) / 2 if nut_box else None
    rows.true("nut centered on the threaded length", middle is not None and abs(middle - (part.f + part.length - part.s) / 2) < TOL,
              src, "its position is not dimensioned; on a short thread it reaches over the journals")


def along(thread, index):
    at, axis = thread["axis_point"], thread["axis"]
    return sorted(at[index] + axis[index] * thread[key] for key in ("start", "end"))


def threads_at(threads, designation, axis, center):
    others = [i for i in range(3) if i != axis]
    return [t for t in threads if t.get("designation") == designation and abs(abs(t["axis"][axis]) - 1) < 1e-9
            and math.dist([t["axis_point"][i] for i in others], center) < 1e-3]


def reaches(edge, center, axis, under, floor, deeper):
    """The edge is a circle of less than `under` across around `center`, at `floor` along the axis or past it (`deeper` is +1 or -1)."""
    points = [edge.get(k) for k in ("start", "mid", "end")]
    if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
        return False
    if max(math.dist(p, points[0]) for p in points) < TOL:
        return False
    others = [i for i in range(3) if i != axis]
    radii = [math.dist([p[i] for i in others], center) for p in points]
    level = points[0][axis]
    return (max(radii) - min(radii) < TOL and TOL < radii[0] < under / 2 and all(abs(p[axis] - level) < TOL for p in points)
            and (level - floor) * deeper >= -TOL)


def tapped(rows, label, centers, axis, faces, edges, threads, size, span_wanted, floor, deeper, src):
    pattern(rows, f"{label} pattern", centers, bores(faces, axis, size), src)
    for n, center in enumerate(centers):
        rows.true(f"{label} hole {n + 1} bore reaches the printed thread depth",
                  any(reaches(e, center, axis, size, floor, deeper) for e in edges), src)
        found = threads_at(threads, f"M{size}", axis, center)
        rows.eq(f"{label} hole {n + 1} M{size} thread", 1, len(found), src)
        got = along(found[0], axis) if len(found) == 1 else [None, None]
        for name, want, have in zip(("from", "to"), span_wanted, got):
            rows.num(f"{label} hole {n + 1} thread {name}", want, have, .01, src)


def bracket_rows(rows, part, box, faces, edges, threads):
    b, src = part.bracket, SCREW_SRC + part.page
    rows.num("L bracket length", b["L"], span(box, 0), TOL, src)
    rows.num("face A at x = 0", 0, box["min"][0] if box else None, TOL, src)
    rows.num("B width (Y)", b["B"], span(box, 1), TOL, src)
    rows.num("T height (Z)", b["T"], span(box, 2), TOL, src)
    rows.gap("bore axis above the bottom face", b["T"] - b["axis"], -box["min"][2] if box else None, src,
             "not dimensioned; scaled from the front view")
    top = box["max"][2] if box else 0.0
    bore = [c for c in hole_cylinders(faces) if axis_of(c) == 0 and math.hypot(c["origin"][1], c["origin"][2]) < TOL]
    diameter = 2 * bore[0]["radius"] if len(bore) == 1 else None
    rows.num("D bore (+0.2 to +0.5)", b["D"] + .35, diameter, .15, src, "drawn at the middle of the printed limits")
    floor = [e for e in edges if e.get("start") and e.get("end") and abs(e["start"][0] - e["end"][0]) > TOL
             and all(abs(e["start"][i] - e["end"][i]) < TOL for i in (1, 2))
             and e["start"][2] > top - 1 and abs(e["start"][1]) < b["B"] / 2 - .01]
    ys, zs = [e["start"][1] for e in floor], [e["start"][2] for e in floor]
    rows.num("W1 recess width in the top face", b["W1"], max(ys) - min(ys) if ys else None, TOL, src)
    rows.num("recess depth 0.5", .5, top - min(zs) if zs else None, TOL, src)
    half = b["PCD"] / 2
    c, s = half * math.cos(math.radians(30)), half * math.sin(math.radians(30))
    m, m1 = int(b["M"]), int(b["M1"])
    tapped(rows, "M (face A)", [(i * c, j * s) for i in (1, -1) for j in (1, -1)], 0, faces, edges, threads, m, (0, b["M_depth"]),
           b["M_depth"], 1, src)
    xs = (b["L"] / 2 - b["L1"] / 2, b["L"] / 2 + b["L1"] / 2)
    tapped(rows, "M1 (top face)", [(x, j * b["W"] / 2) for x in xs for j in (1, -1)], 2, faces, edges, threads, m1,
           (top - b["M1_depth"], top), top - b["M1_depth"], -1, src)
    rows.eq("tapped holes in all", 8, len(threads), src)
    rows.rows.append((GAP, "tap drill bores, their diameter and floor below the thread", "not printed", "-", "", src, "appearance, approximate; never checked"))


def names(part):
    if part.part_type == "MSSRH":
        return ["Bracket"]
    return ["Nut"] if part.part_type == "MSSRN" else ["Screw", "Nut"]


def evaluate(part, measurement, faces, edges, threads=()):
    """faces and edges are {body name: model.faces / model.edges list}."""
    rows, src = Rows(), SCREW_SRC + part.page
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", sorted(names(part)), sorted(n for n, b in bodies.items() if b.get("closed")), src)
    box = {n: b.get("bbox") for n, b in bodies.items()}
    if part.part_type == "MSSRH":
        bracket_rows(rows, part, box.get("Bracket"), faces.get("Bracket", []), edges.get("Bracket", []), list(threads))
        return rows
    nut_rows(rows, part, box.get("Nut"), faces.get("Nut", []), edges.get("Nut", []))
    if part.part_type != "MSSRN":
        screw_rows(rows, part, box.get("Screw"), edges.get("Screw", []), box.get("Nut"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    bodies = names(part)
    commands = [{"command": "inspect.measure", "params": {}}]
    for name in bodies:
        commands += [{"command": "model.faces", "params": {"body": name}}, {"command": "model.edges", "params": {"body": name}}]
    commands.append({"command": "model.threads", "params": {}})
    result = run_measure(design, commands, out, "slide-screw")
    faces = {name: _reply(result[1 + 2 * i], "faces") for i, name in enumerate(bodies)}
    edges = {name: _reply(result[2 + 2 * i], "edges") for i, name in enumerate(bodies)}
    return evaluate(part, result[0], faces, edges, _reply(result[-1], "threads"))

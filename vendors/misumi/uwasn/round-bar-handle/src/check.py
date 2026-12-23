"""Spec check of an inserted round bar handle against MISUMI 2019 US pp.3240-3241, read from data/ on its own (never the tables of the design).

The holes and legs lie along X, symmetric about x = 0; the mounting face is z = 0 and the grip is toward +Z. Checked: the bodies and their
extents; the leg ends and the height of the grip, with the bar diameter; the holes, countersinks and threads with the face each opens in.
The oval grip handles are checked at the section outlines where the bends start and end.
The bend radius of the round bar, the tab corner radius, the corners of the oval section, the pedestal ends and the countersink angle are not printed and are not checked.
"""
import math

from runtime.check import GAP, Rows, run_measure

from .catalogue import DRAWING

TOL = .002


def _circle(points):
    """(center, radius, unit normal) of a circular edge from its start, middle and end points, or None."""
    a, m, b = points
    if math.dist(a, b) < 1e-6:                            # a full circle: the middle is opposite the start
        if math.dist(a, m) < 1e-6:
            return None
        return [(a[i] + m[i]) / 2 for i in range(3)], math.dist(a, m) / 2, None
    u, v = [m[i] - a[i] for i in range(3)], [b[i] - a[i] for i in range(3)]
    n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
    nn = sum(c * c for c in n)
    if nn < 1e-12:
        return None
    uu, vv = sum(c * c for c in u), sum(c * c for c in v)
    left = [uu * v[i] - vv * u[i] for i in range(3)]
    off = [(left[1] * n[2] - left[2] * n[1]) / (2 * nn), (left[2] * n[0] - left[0] * n[2]) / (2 * nn), (left[0] * n[1] - left[1] * n[0]) / (2 * nn)]
    return [a[i] + off[i] for i in range(3)], math.hypot(*off), [c / math.sqrt(nn) for c in n]


def circles(edges):
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            found = _circle(points)
            if found:
                out.append(found)
    return out


def _axis(normal):
    return None if normal is None else max(range(3), key=lambda i: abs(normal[i]))


def has(found, x, z, radius, axis=2):
    """A circle of this radius centered on (x, 0, z), square to the axis (a full circle reports no direction)."""
    return any(math.dist(c, (x, 0, z)) < TOL and abs(r - radius) < TOL and _axis(n) in (None, axis) for c, r, n in found)


def threads_at(threads):
    """[(x, designation, first z, last z)] of the threads along Z."""
    out = []
    for thread in threads:
        axis, at = thread["axis"], thread["axis_point"]
        if abs(abs(axis[2]) - 1) < 1e-9:
            out.append((round(at[0], 3), thread.get("designation"), *sorted(at[2] + axis[2] * thread[key] for key in ("start", "end"))))
    return sorted(out)


def _extent(rows, name, body, lo, hi, src):
    box = body.get("bbox", {}) if body else {}
    for i, axis in enumerate("XYZ"):
        rows.num(f"{name} from {axis}", lo[i], box["min"][i] if box.get("min") else None, .005, src)
        rows.num(f"{name} to {axis}", hi[i], box["max"][i] if box.get("max") else None, .005, src)


def _sides(x):
    return (("left", -x), ("right", x))


def outline(edges, axis, value):
    """[min, max] on each axis of the edge points lying at `value` on `axis`, or None."""
    points = [p for edge in edges for p in (edge.get(k) for k in ("start", "mid", "end")) if p and abs(p[axis] - value) < TOL]
    return [[min(p[i] for p in points), max(p[i] for p in points)] for i in range(3)] if points else None


def _section(rows, name, edges, axis, value, want, src):
    """The edges at `value` on `axis` within the box `want` (one (lo, hi) per axis) reach each of its sides."""
    near = [e for e in edges if all(p and all(want[i][0] - 1 <= p[i] <= want[i][1] + 1 for i in range(3))
                                    for p in (e.get(k) for k in ("start", "mid", "end")))]
    got = outline(near, axis, value)
    for i, letter in enumerate("XYZ"):
        if i != axis:
            rows.num(f"{name} from {letter}", want[i][0], got[i][0] if got else None, .005, src)
            rows.num(f"{name} to {letter}", want[i][1], got[i][1] if got else None, .005, src)


def _height(body):
    return body.get("bbox", {}).get("max", [0, 0, 0])[2]


def evaluate(part, measurement, edges, threads=()):
    """`edges`: {body name: its edges}."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    d = DRAWING
    r = d["bar_d"] / 2          # the round bar types
    bodies = measurement.get("bodies", [])
    count = 3 if part.family == "uwang" else 1
    rows.eq("closed bodies", count, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    handle = max(bodies, key=_height) if bodies else None
    found = circles(edges.get(handle.get("name"), [])) if handle else []

    if part.family == "ugfn":
        leg, base, top = part.length / 2, 0, d["ugfn_height"]
        half, wide = part.overall / 2, r
    elif part.family == "uwasn":
        leg, base, top = (part.span - d["bar_d"]) / 2, d["tab_t"], d["tab_t"] + d["uwasn_clear"] + d["bar_d"]
        half, wide = part.overall / 2, d["tab_w"] / 2
    elif part.family == "usast":
        leg, base, top = (part.span - d["usast_t"]) / 2, d["usast_tab_t"], d["usast_tab_t"] + d["usast_top"]
        half, wide = part.overall / 2, d["usast_tab_w"] / 2
    else:
        leg, base, top = part.length / 2, d["ped_t"], d["ped_t"] + d["uwang_height"]
        half, wide = part.length / 2 + r, r
    _extent(rows, "handle", handle, (-half, -wide, 0 if part.family != "uwang" else base), (half, wide, top), src)
    round_bar = part.family != "usast"
    if not round_bar:
        own = edges.get(handle.get("name"), []) if handle else []
        t, w, bend = d["usast_t"], d["usast_w"], d["usast_outer_r"] - d["usast_t"] / 2
        under = base + d["usast_clear"]
        for side, x in _sides(leg):
            sign = -1 if x < 0 else 1
            joint = top - d["usast_outer_r"]
            _section(rows, f"{side} leg section under the bend", own, 2, joint, [(x - t / 2, x + t / 2), (-w / 2, w / 2), (joint, joint)], src)
            inner = x - sign * bend
            _section(rows, f"{side} grip section past the bend", own, 0, inner, [(inner, inner), (-w / 2, w / 2), (under, top)], src)
    for side, x in _sides(leg) if round_bar else ():
        rows.true(f"{side} leg of the bar stands on z = {base:g}", has(found, x, base, r), src)
        # The bend radius is not printed: the section where the bend meets the grip is found by its height, on this side of the middle.
        meets = any(abs(c[1]) < TOL and abs(c[2] - (top - r)) < TOL and abs(rad - r) < TOL and _axis(n) in (None, 0) and 0 < c[0] * x < x * x
                    for c, rad, n in found)
        rows.true(f"{side} bend meets the grip at the printed height", meets, src)
    if round_bar:
        rows.rows.append((GAP, "bend radius of the bar", "not printed", "-", "", src, "scaled from the drawing; never checked"))

    placed = threads_at(threads)
    if part.family in ("ugfn", "uwang"):
        size, depth = (d["ugfn_thread"], d["ugfn_depth"]) if part.family == "ugfn" else (d["uwang_thread"], d["uwang_depth"])
        rows.eq("threads", 2, len(threads), src)
        for i, (side, x) in enumerate(_sides(leg)):
            one = placed[i] if len(placed) == 2 else (None, None, None, None)
            rows.num(f"{side} thread on the leg axis", x, one[0], .005, src)
            rows.eq(f"{side} thread size", f"M{size:g}", one[1], src)
            rows.num(f"{side} thread opens in the leg end", base, one[2], .01, src)
            rows.num(f"{side} thread depth", depth, None if one[2] is None else one[3] - one[2], .01, src)
    else:
        rows.eq("threads", 0, len(threads), src)

    if part.family in ("uwasn", "usast"):
        hole = d["tab_hole" if round_bar else "usast_tab_hole"] / 2
        for side, x in _sides(part.length / 2):
            rows.true(f"{side} tab hole, underside", has(found, x, 0, hole), src)
            rows.true(f"{side} tab hole, top of the tab", has(found, x, base, hole), src)
        rows.num("L1 tab end beyond its hole", d["tab_end"], (part.overall - part.length) / 2, .001, src)

    if part.family == "uwang":
        rest = [b for b in bodies if b is not handle]
        mouth, hole = d["ped_sink"] / 2, d["ped_hole"] / 2
        for side, sign in (("left", -1), ("right", 1)):
            own = [b for b in rest if b.get("bbox", {}).get("max") and sign * (b["bbox"]["max"][0] + b["bbox"]["min"][0]) > 0]
            body = own[0] if len(own) == 1 else None
            ends = sorted((sign * part.overall / 2, sign * (part.overall / 2 - d["ped_l"])))
            _extent(rows, f"{side} pedestal", body, (ends[0], -d["ped_w"] / 2, 0), (ends[1], d["ped_w"] / 2, d["ped_t"]), src)
            cut = circles(edges.get(body.get("name"), [])) if body else []
            screw, mount = sign * part.length / 2, sign * part.pitch / 2
            rows.true(f"{side} pedestal screw countersink, underside", has(cut, screw, 0, mouth), src, "countersink angle not printed")
            rows.true(f"{side} pedestal screw hole, top", has(cut, screw, d["ped_t"], hole), src)
            rows.true(f"{side} pedestal mounting countersink, top", has(cut, mount, d["ped_t"], mouth), src, "countersink angle not printed")
            rows.true(f"{side} pedestal mounting hole, underside", has(cut, mount, 0, hole), src)
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    first = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out, "handle")
    names = [b.get("name") for b in first[0].get("bodies", [])]
    replies = run_measure(design, [{"command": "model.edges", "params": {"body": n}} for n in names], out, "handle-edges")
    edges = {n: _reply(reply, "edges") for n, reply in zip(names, replies)}
    return evaluate(part, first[0], edges, _reply(first[1], "threads"))

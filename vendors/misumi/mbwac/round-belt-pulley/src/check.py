"""Spec check of an inserted round belt pulley or idler against MISUMI 2019 US p.1330 and p.1331, read from data/ (never the design's tables).

The axis is X. Pulley: x = 0 is the free end of the grooved disk, the hub is toward +X; as the side view draws them, +Z is up and -Y is
toward the viewer. The side view is a section: the hub has one set screw hole up and one, seen end-on, in the far wall (+Y). Idler: x = 0 is the end the bearing goes in from
(retaining ring side), the shoulder with the opening dh is right of the bearing. Sides are measured with signs, so a mirrored part fails.

The grooves are measured from three different things: the wall stations give the widths, the inner edge of the walls gives the height of the
arc centers, and the area of the groove bottom gives its lowest diameter. A half circle of radius R at the height h has the area
2 pi (pi R h - 2 R^2) when turned about the axis.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

from .catalogue import DRAWING, PILOTS

TOL = 5e-3
BOTTOM_TOL = .02           # the groove bottom comes from a face area, which is less exact when the face is a spline


def near(a, b, tol=TOL):
    return a is not None and b is not None and abs(a - b) <= tol


def rings(edges):
    """(radius, x) of the circular edges around the X axis. A closed edge gives only two opposite points, so callers leave out the
    places where a drill enters the hub or the bore."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < 1e-6:
            continue
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < 1e-6 and max(stations) - min(stations) < 1e-6:
            out.append((radii[0], stations[0]))
    return out


def distinct(values, tol=1e-3):
    out = []
    for v in sorted(values):
        if not out or v - out[-1] > tol:
            out.append(v)
    return out


def stations(circles, radius):
    return distinct(x for r, x in circles if near(r, radius))


def radii_at(circles, x):
    return distinct(r for r, at in circles if near(at, x))


def on_axis(faces):
    """Radii of the cylinders about the X axis."""
    return distinct(c["radius"] for c in hole_cylinders(faces) if abs(c["axis"][0]) > .999999 and math.hypot(*c["origin"][1:]) < TOL)


def minus(a, b):
    return None if a is None or b is None else a - b


def bottom_diameter(faces, left, right):
    """Lowest diameter of the groove between two wall stations, from the area of its round bottom."""
    area = sum(f["area"] for f in faces if f.get("area") and f.get("centroid") and left < f["centroid"][0] < right
               and f.get("surface_type") not in ("plane", "cylinder", "cone") and not f.get("cylinder"))
    radius = (right - left) / 2
    if not area or radius < TOL:
        return None
    return 2 * ((area / (2 * math.pi) + 2 * radius ** 2) / (math.pi * radius) - radius)


def grooves(rows, part, box, faces, circles, src):
    """The checks both kinds share; returns the x of the four groove walls, or None."""
    lo, hi = box["min"], box["max"]
    outside = "DC cut outside" if part.dc else ("D1 outside" if part.design == "pulley" else "D outside")
    for axis, label in ((1, "Y"), (2, "Z")):
        rows.num(f"{outside} diameter ({label})", part.rim_d, hi[axis] - lo[axis], TOL, src)
    edges = stations(circles, part.rim_d / 2)
    rows.eq("rims: two edges on each of the three", 6, len(edges), src)
    walls = edges[1:5] if len(edges) == 6 else [None] * 4
    a, b, c, d = walls
    rows.num("2xR width of the left groove", 2 * part.R, minus(b, a), TOL, src)
    rows.num("1.8 between the grooves", DRAWING["land"], minus(c, b), TOL, src)
    rows.num("2xR width of the right groove", 2 * part.R, minus(d, c), TOL, src)
    rows.num("S groove center to groove center", part.S, None if a is None else (c + d - a - b) / 2, TOL, src)
    for name, left, right in (("left", a, b), ("right", c, d)):
        if a is None:
            ends = []
        else:
            inner = [[r for r in radii_at(circles, x) if r < part.rim_d / 2 - TOL] for x in (left, right)]
            ends = [max(r) for r in inner if r]
        high = max(ends, key=lambda r: abs(r - part.PD / 2)) if len(ends) == 2 else None
        rows.num(f"P.D. in the {name} groove, 0.1 inside the arc centers", part.PD,
                 None if high is None else 2 * (high - DRAWING["above"]), TOL, src, "where the straight walls end")
        rows.num(f"{'D2' if part.design == 'pulley' else 'D1'} bottom of the {name} groove", part.root_d,
                 None if a is None else bottom_diameter(faces, left, right), BOTTOM_TOL, src, "from the area of the round bottom")
    return edges if len(edges) == 6 else [None] * 6


def cylinders(faces, axis):
    """(diameter, origin, centroid) of every cylinder face along the axis (0, 1 or 2)."""
    return [(2 * f["cylinder"]["radius"], f["cylinder"]["origin"], f["centroid"]) for f in faces
            if f.get("cylinder") and abs(f["cylinder"]["axis"][axis]) > .999999 and f.get("centroid")]


def set_screws(rows, part, faces, threads, end, src):
    x = end - part.l
    radial = {axis: cylinders(faces, axis) for axis in (1, 2)}
    rows.eq("2-M: two threads", 2, len(threads), src)
    for axis, sense, label in ((2, 1, "+Z, up"), (1, 1, "+Y, away from the viewer")):
        holes = [dia for dia, o, c in radial[axis] if near(o[0], x) and near(o[3 - axis], 0) and sense * c[axis] > 0]
        rows.true(f"l set screw hole toward {label}", bool(holes), src, f"{part.l:g} from the hub end, x = {x:g}")
        found = [t for t in threads if abs(abs(t["axis"][axis]) - 1) < 1e-6 and near(t["axis_point"][0], x)
                 and near(t["axis_point"][3 - axis], 0) and (t["axis_point"][axis] + t["axis"][axis] * t["start"]) * sense > 0]
        rows.eq(f"M thread toward {label}", [part.M], [t.get("designation") for t in found], src)
        ends = sorted(sense * (found[0]["axis_point"][axis] + found[0]["axis"][axis] * found[0][k]) for k in ("start", "end")) \
            if len(found) == 1 else [None, None]
        rows.true(f"thread toward {label} reaches the hub surface", near(ends[1], part.D / 2, 1.0), src, f"near {part.D / 2:g}: {ends[1]}")
        r = max(holes, default=0) / 2
        low = math.sqrt(max((part.P / 2) ** 2 - r * r, 0))
        rows.true(f"thread toward {label} runs into the bore", ends[0] is not None and low - .5 <= ends[0] <= part.P / 2 + .5, src,
                  f"between {low:g} and {part.P / 2:g}: {ends[0]}")
    stray = [o for axis, sense in ((2, 1), (1, 1)) for dia, o, c in radial[axis]
             if not (near(o[0], x) and near(o[3 - axis], 0) and sense * c[axis] > 0)]
    rows.true("no other radial hole", not stray, src, f"{stray}")
    pilots = [dia for axis in (1, 2) for dia, o, c in radial[axis]]
    rows.gap(f"tap drill of {part.M}", PILOTS[part.M], pilots[0] if pilots else None, src, "not printed; appearance, approximate; never checked")


def pulley(rows, part, box, faces, edges, threads, src):
    circles = rings(edges)
    start, end = box["min"][0], box["max"][0]
    rows.num("free end of the disk at x = 0", 0, start, TOL, src)
    rows.num("L overall length", part.L, end - start, TOL, src)
    rim = grooves(rows, part, box, faces, circles, src)
    rows.num("1 rim at the free end, x = 0", DRAWING["rim"], minus(rim[1], start), TOL, src)
    rows.num("1 rim at the hub", DRAWING["rim"], minus(rim[5], rim[4]), TOL, src)
    rows.num("B hub length, from the disk to the +X end", part.B, minus(end, rim[5]), TOL, src)
    hub = max((r for r in radii_at(circles, end)), default=None)
    rows.num("D hub diameter at the +X end", part.D, None if hub is None else 2 * hub, TOL, src)
    # The set screw holes cut the hub at x = L - l; their edges there are not the hub's ends.
    ends = [x for x in stations(circles, part.D / 2) if not near(x, end - part.l, PILOTS[part.M] / 2 + TOL)]
    rows.true("D hub runs from the disk to the +X end", len(ends) == 2 and near(ends[0], rim[5]) and near(ends[1], end), src, f"{ends}")
    inside = on_axis(faces)
    rows.num("P shaft bore", part.P, 2 * inside[0] if inside else None, TOL, src)
    rows.true("P shaft bore open at both ends", all(any(near(r, part.P / 2) for r in radii_at(circles, x)) for x in (start, end)), src)
    rows.eq("no other cylinder about the axis", [part.P, part.D, part.rim_d],
            [round(2 * r, 3) + 0.0 for r in inside if not near(r, part.PD / 2 + DRAWING["above"])], src)
    set_screws(rows, part, faces, threads, end, src)
    for name, why in (("hub end chamfer", "drawn without a size; left out"), ("angle between the set screws", "drawn on the center lines"),
                      ("set screws", "accessories; not modeled")):
        rows.rows.append((GAP, name, "not printed", "-", "", src, why + "; never checked"))


def idler(rows, part, found, faces, edges, src):
    box, ring = found["Main"], found["Bearing"]
    circles = rings(edges["Main"])
    start, end = box["min"][0], box["max"][0]
    rows.num("open end at x = 0", 0, start, TOL, src)
    rows.num("T overall width", part.T, end - start, TOL, src)
    rim = grooves(rows, part, box, faces["Main"], circles, src)
    middle = None if rim[1] is None else (rim[1] + rim[4]) / 2 - start
    rows.gap("middle of the groove pair along T", part.T / 2, middle, src, "drawn centered, no printed number; never checked")
    shoulder = start + part.C + part.B
    seat = stations(circles, part.P / 2)
    rows.true("P bearing seat from the x = 0 end to C + B", len(seat) == 2 and near(seat[0], start) and near(seat[1], shoulder), src, f"{seat}")
    opening = stations(circles, part.dh / 2)
    rows.true("dh opening from C + B to the +X end", len(opening) == 2 and near(opening[0], shoulder) and near(opening[1], end), src, f"{opening}")
    rows.eq("cylinders about the axis: dh, P and the outside", [part.dh, part.P, part.rim_d],
            [round(2 * r, 3) + 0.0 for r in on_axis(faces["Main"])], src)
    rows.num("C left: x = 0 end to the bearing", part.C, ring["min"][0] - start, TOL, src)
    rows.num("C right: bearing to the +X end", part.C, end - ring["max"][0], TOL, src)
    rows.num("B bearing width", part.B, ring["max"][0] - ring["min"][0], TOL, src)
    rows.num("bearing outer diameter in the seat P", part.P, ring["max"][1] - ring["min"][1], TOL, src, f"bearing {part.bearing}")
    inside = on_axis(faces["Bearing"])
    rows.num("d bearing bore", part.d, 2 * inside[0] if inside else None, TOL, src)
    for name, why in (("retaining ring left of the bearing and its groove", "drawn without a size; left out"),
                      ("balls, cage, shields and edge radii of the bearing", "appearance, approximate")):
        rows.rows.append((GAP, name, "not printed", "-", "", src, why + "; never checked"))


def body_names(part):
    return ["Main"] if part.design == "pulley" else ["Bearing", "Main"]


def evaluate(part, measurement, faces, edges, threads=()):
    """faces, edges: body name -> list of the model.faces and model.edges reply."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    names = body_names(part)
    closed = sorted(str(b.get("name")) for b in bodies if b.get("closed") and b.get("bbox"))
    rows.eq("closed bodies", names, closed, src)
    if closed != names:
        return rows
    found = {b["name"]: b["bbox"] for b in bodies}
    if part.design == "pulley":
        pulley(rows, part, found["Main"], faces["Main"], edges["Main"], threads, src)
    else:
        idler(rows, part, found, faces, edges, src)
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    names = body_names(part)
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}]
    commands += [{"command": f"model.{what}", "params": {"body": n}} for what in ("faces", "edges") for n in names]
    result = run_measure(design, commands, out, "round-belt-pulley")
    faces = {n: _reply(r, "faces") for n, r in zip(names, result[2:])}
    edges = {n: _reply(r, "edges") for n, r in zip(names, result[2 + len(names):])}
    return evaluate(part, result[0], faces, edges, _reply(result[1], "threads"))

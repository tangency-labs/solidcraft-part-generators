"""Spec check of an inserted hinge against MISUMI 2019 US pp.3260-3261, read from data/ on its own (never the design's tables).

Seen from the front, as on the page: x to the right, y up, z toward you; hinge axis x = 0, lower ends of the leaves y = 0, lowest face z = 0.
Every row that has a side measures it with its sign, on the body it belongs to, so a mirrored hinge, swapped leaves or two swapped letters
fail. Everything is read from faces and edges of the inserted bodies, never from the parameters given to the recipe.
Lengths scaled from the drawing (data/readings.csv) and a volume that depends on them are listed as gaps, never compared.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

TOL = .005
UNPRINTED = "appearance, approximate; never checked"


def _gap(rows, what, src):
    rows.rows.append((GAP, what, "not printed", "-", "", src, UNPRINTED))


def bodies_of(part):
    return [b.name for b in part.bodies] + (["Pin"] if part.pin_d else [])


def extent(body):
    """The box around a body: ((x0, x1), (y0, y1), (z0, z1))."""
    xs, ys, zs = [], [], []
    for s in body.segments:
        ys += [s.y0, s.y1]
        for x0, x1, z0, z1 in s.rects:
            xs += [x0, x1]
            zs += [z0, z1]
        for z, r in s.disks:
            xs += [-r, r]
            zs += [z - r, z + r]
    return (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs))


def _union(spans):
    out = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return sum(b - a for a, b in out)


def area(segment, steps=1500):
    """Area of the section of a segment, summed column by column between the straight walls."""
    cuts = {v for x0, x1, _, _ in segment.rects for v in (x0, x1)} | {v for _, r in segment.disks + segment.bores for v in (-r, r)}
    cuts = sorted(cuts)
    total = 0
    for a, b in zip(cuts, cuts[1:]):
        step = (b - a) / steps
        for i in range(steps):
            x = a + (i + .5) * step
            spans = [(z0, z1) for x0, x1, z0, z1 in segment.rects if x0 < x < x1]
            spans += [(z - math.sqrt(r * r - x * x), z + math.sqrt(r * r - x * x)) for z, r in segment.disks if abs(x) < r]
            bore = sum(2 * math.sqrt(r * r - x * x) for _, r in segment.bores if abs(x) < r)
            total += (_union(spans) - bore) * step
    return total


def volume(body):
    total = sum(area(s) * (s.y1 - s.y0) for s in body.segments)
    for h in body.holes:
        total -= math.pi * h.d ** 2 / 4 * (h.z1 - h.z0) + (math.pi * (h.wide ** 2 - h.d ** 2) / 4 * h.depth if h.depth else 0)
    return total - sum((1 - math.pi / 4) * r * r * (z1 - z0) for _, _, r, z0, z1 in body.corners)


def _middle(p, q, r):
    """Center of the arc from p over q to r; p = r is a full circle. None for a straight line."""
    if math.dist(p, r) < 1e-6:
        return (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    d = 2 * (p[0] * (q[1] - r[1]) + q[0] * (r[1] - p[1]) + r[0] * (p[1] - q[1]))
    if abs(d) < 1e-9:
        return None
    s, t, u = (v[0] ** 2 + v[1] ** 2 for v in (p, q, r))
    return (s * (q[1] - r[1]) + t * (r[1] - p[1]) + u * (p[1] - q[1])) / d, (s * (r[0] - q[0]) + t * (p[0] - r[0]) + u * (q[0] - p[0])) / d


def circles(edges, axis, center):
    """(radius, station) of every circular edge or arc around a line along Y or Z through `center`: (x, z) for Y, (x, y) for Z."""
    a, b, c = (0, 2, 1) if axis == "y" else (0, 1, 2)
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points) or math.dist(points[0], points[1]) < 1e-6:
            continue
        if max(p[c] for p in points) - min(p[c] for p in points) > 1e-5:
            continue
        flat = [(p[a], p[b]) for p in points]
        middle = _middle(*flat)
        if middle and math.dist(middle, center) <= TOL:
            out.append((math.dist(middle, flat[0]), points[0][c]))
    return out


def at_radius(rings, r):
    return uniq([s for radius, s in rings if abs(radius - r) <= TOL], tol=TOL)


def nearest(values, want):
    return min(values, key=lambda v: abs(v - want), default=None)


def _solid(segment, x, z):
    if any(math.hypot(x, z - cz) < r for cz, r in segment.bores):
        return False
    return any(x0 < x < x1 and z0 < z < z1 for x0, x1, z0, z1 in segment.rects) or any(math.hypot(x, z - cz) < r for cz, r in segment.disks)


def _shows(segment, x, z0, z1):
    """Whether the upright side of a rectangle at x is a face of the solid anywhere, and not buried in another part of the section."""
    heights = (z0 + (i + .5) * (z1 - z0) / 200 for i in range(200))
    return any(_solid(segment, x - 1e-4, z) != _solid(segment, x + 1e-4, z) for z in heights)


def walls(body):
    """x of the upright faces that place a leaf, a web or the upright of a vane, and z of the faces of the leaf."""
    xs, zs = set(), set()
    box = extent(body)
    outer = {round(v, 6) for v in box[0]}
    for s in body.segments:
        for x0, x1, z0, z1 in s.rects:
            for x in (x0, x1):
                if x and round(x, 6) not in outer and _shows(s, x, z0, z1):
                    xs.add(round(x, 6))
            if z1 - z0 < abs(x1 - x0):
                zs.update((round(z0, 6), round(z1, 6)))
    return sorted(xs), sorted(zs)


def _outline(rows, part, body, box, edges, src):
    want = extent(body)
    lo, hi = (box["min"], box["max"]) if box else ([None] * 3, [None] * 3)
    for i, (axis, text) in enumerate((("x", "left and right"), ("y", "lower and upper"), ("z", "lowest and highest"))):
        for j, (side, got) in enumerate(((text.split()[0], lo[i]), (text.split()[2], hi[i]))):
            rows.num(f"{body.name}: {side} {axis}", want[i][j], got, TOL, src)
    points = [p for e in edges for p in (e.get("start"), e.get("end")) if p]
    xs, zs = walls(body)
    for x in xs:
        if any(abs(abs(x) - v) < 1e-5 for v in part.scaled_x):
            _gap(rows, f"{body.name}: upright face at a scaled x = {x:g}", src)
            continue
        rows.num(f"{body.name}: upright face at x = {x:g} (leaf cut back, web or upright)", x, nearest([p[0] for p in points], x), TOL, src)
    for z in zs:
        rows.num(f"{body.name}: face of the leaf at z = {z:g}", z, nearest([p[2] for p in points], z), TOL, src)


def _knuckles(rows, part, body, faces, edges, src):
    radii = [c["radius"] for c in hole_cylinders(faces)
             if abs(c["axis"][1]) > .999999 and math.hypot(c["origin"][0], c["origin"][2] - part.axis_h) < TOL]
    rows.num(f"{body.name}: knuckle radius around the axis", part.knuckle_r, nearest(radii, part.knuckle_r), TOL, src)
    for _, r in next((s.bores for s in body.segments if s.bores), []):
        if part.scaled_bore:
            _gap(rows, f"{body.name}: bore diameter", src)
        else:
            rows.num(f"{body.name}: bore diameter around the same axis", 2 * r, 2 * nearest(radii, r) if radii else None, TOL, src)
    spans = []
    for s in body.segments:
        if s.disks:
            if spans and abs(spans[-1][1] - s.y0) < TOL:
                spans[-1][1] = s.y1
            else:
                spans.append([s.y0, s.y1])
    want = [y for span in spans for y in span]
    got = at_radius(circles(edges, "y", (0, part.axis_h)), part.knuckle_r)
    rows.eq(f"{body.name}: ends of its knuckles along the axis", len(want), len(got), src, "which leaf has which knuckle")
    for i, y in enumerate(want):
        if TOL < y < part.L - TOL:          # only an end level with an end of the leaves has a printed place
            _gap(rows, f"{body.name}: knuckle end {i + 1} inside the length", src)
            continue
        rows.num(f"{body.name}: knuckle end {i + 1}", y, got[i] if len(got) == len(want) else nearest(got, y), TOL, src, "level with the leaf")


def _holes(rows, part, body, faces, edges, src):
    upright = [c for c in hole_cylinders(faces) if abs(c["axis"][2]) > .999999]
    corners = []                    # the cylinders that round the corners
    for i, (x, y, r, _, _) in enumerate(body.corners):
        if part.scaled_corner:      # any radius: its axis lies that far in from the outer side and from the same end of the leaf
            here = [c for c in upright if abs(c["origin"][0] - math.copysign(part.W / 2 - c["radius"], x)) < TOL
                    and abs(c["origin"][1] - (c["radius"] if y < part.L / 2 else part.L - c["radius"])) < TOL]
            rows.eq(f"{body.name}: corner {i + 1} rounded", 1, len(here), src)
            _gap(rows, f"{body.name}: corner radius {i + 1}", src)
        else:
            here = [c for c in upright if math.hypot(c["origin"][0] - x, c["origin"][1] - y) < TOL]
            rows.num(f"{body.name}: corner radius {i + 1}", r, here[0]["radius"] if len(here) == 1 else None, TOL, src)
        corners += here
    holes = [c for c in upright if c not in corners]
    rows.eq(f"{body.name}: hole walls", sum(2 if h.depth else 1 for h in body.holes), len(holes), src)
    for i, hole in enumerate(body.holes):
        label = f"{body.name}: hole {i + 1}"
        near = min(holes, key=lambda c: (round(math.hypot(c["origin"][0] - hole.x, c["origin"][1] - hole.y), 3), c["radius"]), default=None)
        x, y = near["origin"][:2] if near else (None, None)
        rows.num(f"{label}, across from the hinge axis", hole.x, x, TOL, src, "with its side")
        rows.num(f"{label}, height", hole.y, y, TOL, src)
        rows.num(f"{label}, through diameter", hole.d, 2 * near["radius"] if near else None, TOL, src)
        rings = circles(edges, "z", (x, y)) if near else []
        rows.num(f"{label}, lower face of the leaf", hole.z0, min(at_radius(rings, hole.d / 2), default=None), TOL, src)
        if not hole.depth:
            rows.num(f"{label}, upper face of the leaf", hole.z1, max(at_radius(rings, hole.d / 2), default=None), TOL, src)
            continue
        wide = max((r for r, _ in rings), default=None)
        level = at_radius(rings, wide) if wide else []
        rows.num(f"{label}, counterbore diameter", hole.wide, 2 * wide if wide else None, TOL, src)
        rows.num(f"{label}, counterbore opens at the front face", hole.z1, max(level, default=None), TOL, src)
        rows.num(f"{label}, counterbore depth", hole.depth, max(level) - min(level) if level else None, TOL, src, "3.5 - 2")


def _pin(rows, part, box, faces, src):
    walls_ = [c for c in hole_cylinders(faces) if abs(c["axis"][1]) > .999999]
    pin = walls_[0] if len(walls_) == 1 else None
    if part.scaled_bore:
        rows.true("Pin: one round pin", pin, src)
        _gap(rows, "Pin: diameter", src)
    else:
        rows.num("Pin: diameter", part.pin_d, 2 * pin["radius"] if pin else None, TOL, src)
    rows.num("Pin: on the hinge axis, across", 0, pin["origin"][0] if pin else None, TOL, src)
    rows.num("Pin: height of the axis", part.axis_h, pin["origin"][2] if pin else None, TOL, src)
    for text, i, want in (("lower", "min", 0), ("upper", "max", part.L)):
        rows.num(f"Pin: {text} end", want, box[i][1] if box else None, TOL, src, "level with the leaves, as drawn")


def _upright_side(rows, part, faces, src):
    """Where the upright stands is scaled; that it stands to the right of the axis is how the hinge is drawn. Its walls are the flat faces
    across x that rise above the leaf, inside the width."""
    _, t = part.upright
    walls_ = [f["centroid"][0] for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][0]) > .999999
              and f["centroid"][2] > t + TOL and abs(f["centroid"][0]) < part.W / 2 - TOL]
    rows.true("upright of the right vane to the right of the axis only", walls_ and min(walls_) > TOL, src)


def evaluate(part, measurement, faces, edges):
    """`faces`, `edges`: body name -> reply list of model.faces and model.edges."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    found = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", ", ".join(sorted(bodies_of(part))), ", ".join(sorted(str(n) for n, b in found.items() if b.get("closed"))), src)
    boxes = {n: found.get(n, {}).get("bbox") for n in bodies_of(part)}
    all_boxes = [boxes[b.name] for b in part.bodies]
    rows.num("W overall width, open flat", part.W, max(b["max"][0] for b in all_boxes) - min(b["min"][0] for b in all_boxes)
             if all(all_boxes) else None, TOL, src)
    for body in part.bodies:
        _outline(rows, part, body, boxes[body.name], edges.get(body.name, []), src)
        _knuckles(rows, part, body, faces.get(body.name, []), edges.get(body.name, []), src)
        _holes(rows, part, body, faces.get(body.name, []), edges.get(body.name, []), src)
        _gap(rows, f"{body.name}: volume (it depends on the scaled lengths)", src)
    if part.upright:
        _upright_side(rows, part, faces.get(part.bodies[0].name, []), src)
    if part.pin_d:
        _pin(rows, part, boxes["Pin"], faces.get("Pin", []), src)
    for what, why in (("springs, friction parts, bushings, screw heads", "not modeled"),
                      ("mass, load and torque values", "no density is printed; stated as printed, never checked")):
        rows.rows.append((GAP, what, "-", "-", "", src, why))
    return rows


def _reply(result, key):
    return (result[0] if isinstance(result, list) else result).get(key, [])


def check(part, design, out):
    names = bodies_of(part)
    commands = [{"command": "inspect.measure", "params": {}}]
    commands += [{"command": f"model.{what}", "params": {"body": n}} for n in names for what in ("faces", "edges")]
    result = run_measure(design, commands, out, "hinge")
    faces = {n: _reply(result[1 + 2 * i], "faces") for i, n in enumerate(names)}
    edges = {n: _reply(result[2 + 2 * i], "edges") for i, n in enumerate(names)}
    return evaluate(part, result[0], faces, edges)

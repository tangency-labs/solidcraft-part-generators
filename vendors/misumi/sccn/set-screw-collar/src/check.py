"""Spec check of an inserted set screw shaft collar against MISUMI 2019 US p.330 and p.331, read from data/ on its own (never the
design's tables).

Frame: axis Z, faces at z = 0 and z = B; the end with the 30 degree chamfer from d1 is at z = B. Checked: one closed body; B; D1; the
bore inside its printed limits; C on the outside circle of the face z = 0 and on the bore of both faces; at z = B the end face diameter
d1 and the 30 degree angle (where the page prints d1), C (compact with a dash for d1) or a sharp edge (d1 = D1); two radial threads of
the printed size at B/2. The angle between the two set screws is drawn without a dimension and is never checked.
"""
import math

from runtime.check import GAP, Rows, run_measure

from .catalogue import DRAWING, DRILLS

TOL = .002


def rings(edges):
    """(radius about Z, z) of every circular edge or arc centered on the collar axis."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < 1e-6:
            continue
        radii, stations = [math.hypot(p[0], p[1]) for p in points], [p[2] for p in points]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


def radii_at(circles, z):
    out = []
    for r, s in sorted(circles):
        if abs(s - z) < TOL and (not out or r - out[-1] > TOL):
            out.append(r)
    return out


def has(circles, radius, z):
    return any(abs(r - radius) < TOL and abs(s - z) < TOL for r, s in circles)


def screw_holes(threads):
    """(designation, radial, z) of each thread: radial means its axis lies across the collar axis and meets it."""
    out = []
    for thread in threads:
        p, a = thread["axis_point"], thread["axis"]
        flat = math.hypot(a[0], a[1])
        radial = abs(a[2]) < 1e-6 and flat > 0 and abs(p[0] * a[1] - p[1] * a[0]) / flat < .01
        out.append((thread.get("designation"), radial, p[2], (a[0] / flat, a[1] / flat) if flat else (0, 0), p))
    return out


def evaluate(part, bodies, faces, edges, threads):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    outer, bore, b, c = part.d1 / 2, part.bore / 2, part.b, part.c
    rows.eq("one closed collar body", 1, len(bodies) if all(x.get("closed") for x in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min") or [None] * 3, box.get("max") or [None] * 3
    rows.num("face at z = 0", 0, lo[2], .001, src)
    rows.num("B width", b, None if hi[2] is None else hi[2] - lo[2], .001, src)
    # The set screw holes open toward +X and +Y, so the full outside circle is measured on the other two sides.
    rows.num("D1 outside circle, -X side", -outer, lo[0], .001, src)
    rows.num("D1 outside circle, -Y side", -outer, lo[1], .001, src)
    axial = [f["cylinder"] for f in faces if f.get("cylinder") and abs(f["cylinder"]["axis"][2]) > .999999
             and math.hypot(*f["cylinder"]["origin"][:2]) < TOL]
    radii = sorted({round(x["radius"], 6) for x in axial})
    rows.eq("coaxial cylinders (bore and outside)", 2, len(radii), src)
    got_bore, got_outer = (radii[0], radii[1]) if len(radii) == 2 else (None, None)
    low, high = part.bore_limits
    rows.num("D bore", (low + high) / 2, None if got_bore is None else 2 * got_bore, (high - low) / 2, src,
             f"printed limits {low:.6g} to {high:.6g} mm")
    rows.num("D1 outside diameter", part.d1, None if got_outer is None else 2 * got_outer, .001, src)
    circles = rings(edges)
    for z, inward in ((0, c), (b, b - c)):
        rows.true(f"C {c:g} on the bore, face z = {z:g}", has(circles, bore + c, z) and has(circles, bore, inward), src)

    def rim(z):
        """The outside edge of an end face: the one ring there that is not the bore chamfer."""
        found = [r for r in radii_at(circles, z) if abs(r - (bore + c)) > TOL]
        return found[0] if len(found) == 1 else None

    near = rim(0)
    rows.num("C chamfer, face z = 0, radial leg", c, None if near is None else outer - near, .001, src)
    rows.true("C chamfer, face z = 0, axial leg", has(circles, outer, c), src)
    far = rim(b)
    if part.angled:
        rows.num("d1 end face diameter at z = B", part.face_d, None if far is None else 2 * far, .001, src)
        walls = [b - s for r, s in circles if abs(r - outer) < TOL and s > b / 2]
        angle = None
        if walls and far is not None and outer - far > TOL:
            angle = math.degrees(math.atan2(min(walls), outer - far))
        rows.num("chamfer angle to the end face at z = B", DRAWING["face_angle"], angle, .05, src, "from d1 to D1")
    elif part.plain:
        rows.num("end face at z = B reaches D1 (d1 = D1)", part.d1, None if far is None else 2 * far, .001, src,
                 "the note: no 30 degree chamfer")
    else:
        rows.num("C chamfer, face z = B, radial leg", c, None if far is None else outer - far, .001, src, "d1 is a dash: 2-C")
        rows.true("C chamfer, face z = B, axial leg", has(circles, outer, b - c), src)
    holes = screw_holes(threads)
    rows.eq("set screw threads", f"{part.m} {part.m}", " ".join(str(h[0]) for h in holes), src)
    rows.true("both set screw threads radial", len(holes) == 2 and all(h[1] for h in holes), src)
    for i, hole in enumerate(holes[:2], 1):
        rows.num(f"set screw {i} at B/2", b / 2, hole[2], .001, src)
    apart = len(holes) == 2 and abs(holes[0][3][0] * holes[1][3][1] - holes[0][3][1] * holes[1][3][0]) > .1
    rows.true("two separate set screw holes", apart, src, "2-M")
    for name, spec, why in (
            ("angle between the set screws (deg)", "90 as drawn", "drawn toward +X and +Y with no angle printed; never checked"),
            (f"tap drill of {part.m} (mm)", f"{DRILLS[part.m]:g}", "not printed; appearance, approximate; never checked"),
            ("set screw length (mm)", f"{part.screw_length}", "the screws are accessories and are not modeled; never checked"),
            ("surface roughness and perpendicularity 0.02", "printed", "not shape; never checked")):
        rows.rows.append((GAP, name, spec, "-", "", src, why))
    return rows


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out,
                         "set-screw-collar")
    bodies = result[0].get("bodies", [])
    commands = [{"command": command, "params": {"body": body["name"]}} for body in bodies for command in ("model.faces", "model.edges")]
    geometry = run_measure(design, commands, out, "set-screw-collar-geometry") if commands else []
    return evaluate(part, bodies, [f for reply in geometry for f in reply.get("faces", [])],
                    [e for reply in geometry for e in reply.get("edges", [])], result[1].get("threads", []))

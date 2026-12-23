"""Spec check of an inserted bumper or collar against MISUMI 2019 US pp.2580-2581, read from data/ on its own (never the design's tables).

Both parts lie along X from x = 0. Every letter is measured on the feature its extension lines end at:
  bumper  D outside; V the bore that is open at x = 0; G the bore that is open at x = L; H from x = 0 to the flat floor of the counterbore
          (the material under it, not its depth); L end face to end face
  collar  h the outside at x = 0 (flange); D the outside at x = L (sleeve); d the bore at both ends; T from x = 0 to the flange's far face;
          H from that face to the other end; L end face to end face
A part turned end for end has every number right and fails here, because the features are looked for at a named end.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

TOL = 1e-6
NEAR = .002                    # the design draws nominal values


def rings(edges):
    """(radius, x) of every circular edge around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        if max(math.dist(p, q) for p in points for q in points) < TOL:
            continue                                      # a collapsed edge, not a circle
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


class Shape:
    """What both parts are measured by: the two end faces, the one step between them and the radii open at each."""

    def __init__(self, rows, measurement, faces, edges, src, walls):
        bodies = measurement.get("bodies", [])
        rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
        self.body = bodies[0] if len(bodies) == 1 else {}
        box = self.body.get("bbox", {})
        self.lo, self.hi = box.get("min"), box.get("max")
        self.start, self.end = (self.lo[0], self.hi[0]) if self.lo and self.hi else (None, None)
        self.circles = uniq_rings(rings(edges))
        flats = uniq([f["centroid"][0] for f in faces if f.get("plane_normal") and abs(f["plane_normal"][0]) > 1 - TOL], tol=TOL)
        between = [x for x in flats if self.lo and self.start + TOL < x < self.end - TOL]
        self.step = between[0] if len(between) == 1 else None
        radii = {round(c["radius"], 6) for c in hole_cylinders(faces)
                 if abs(c["axis"][0]) > 1 - TOL and math.hypot(c["origin"][1], c["origin"][2]) < TOL}
        rows.num("starts at x = 0", 0, self.start, NEAR, src)
        rows.eq("coaxial cylinder walls", walls, len(radii), src)
        rows.eq("flat faces across the axis: two ends and one step", 3, len(flats), src)
        rows.eq("circular edges, all of them sharp corners", 6, len(self.circles), src, "every edge is drawn sharp; an edge break would add edges")
        for axis, k in (("Y", 1), ("Z", 2)):
            setattr(self, axis.lower(), self.hi[k] - self.lo[k] if self.lo and self.hi else None)

    def open_at(self, x):
        """(inner, outer) diameter of the end face at x."""
        found = sorted(r for r, s in self.circles if x is not None and abs(s - x) < TOL)
        return (2 * found[0], 2 * found[1]) if len(found) == 2 else (None, None)


def uniq_rings(found):
    out = []
    for r, x in sorted(found):
        if not any(abs(r - a) < TOL and abs(x - b) < TOL for a, b in out):
            out.append((r, x))
    return out


def gap_between(a, b):
    return b - a if a is not None and b is not None else None


def ring(outer, inner, length):
    return math.pi / 4 * (outer**2 - inner**2) * length


def evaluate(part, measurement, faces, edges):
    return (bumper if hasattr(part, "counterbore_d") else collar)(part, measurement, faces, edges)


def _printed(part, letter, text):
    if letter not in part.limits:
        return text + "; no tolerance printed"
    low, high = part.limits[letter]
    return f"{text}; printed limits {low:.6g} to {high:.6g} mm, drawn at the nominal value"


def bumper(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    shape = Shape(rows, measurement, faces, edges, src, 3)
    hole, start_outer = shape.open_at(shape.start)
    counterbore, end_outer = shape.open_at(shape.end)
    rows.num("L total height", part.height, gap_between(shape.start, shape.end), NEAR, src, _printed(part, "L", "end face to end face"))
    for where, got in (("at the V end", start_outer), ("at the counterbore end", end_outer), ("across Y", shape.y), ("across Z", shape.z)):
        rows.num(f"D outer diameter, {where}", part.outer_d, got, NEAR, src, _printed(part, "D", "outside walls"))
    rows.num("V hole, open at x = 0", part.hole_d, hole, NEAR, src, _printed(part, "V", "the narrow bore, at the end H is measured from"))
    rows.num("G counterbore, open at x = L", part.counterbore_d, counterbore, NEAR, src, _printed(part, "G", "the wide bore, at the other end"))
    rows.num("H from the V end to the counterbore floor", part.floor, gap_between(shape.start, shape.step), NEAR, src,
             _printed(part, "H", "the material under the counterbore, not its depth"))
    want = ring(part.outer_d, part.hole_d, part.floor) + ring(part.outer_d, part.counterbore_d, part.height - part.floor)
    rows.num("volume of the nominal shape", want, shape.body.get("volume_mm3"), want * 1e-5, src, "derived from the printed values; mm3")
    rows.rows.append((GAP, "hardness", part.hardness, "-", "", src, "a property of the material, not of the shape; never checked"))
    return rows


def collar(part, measurement, faces, edges):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    shape = Shape(rows, measurement, faces, edges, src, 3)
    start_bore, flange = shape.open_at(shape.start)
    end_bore, sleeve = shape.open_at(shape.end)
    rows.num("L total length", part.length, gap_between(shape.start, shape.end), NEAR, src, _printed(part, "L", "end face to end face"))
    for where, got in (("at x = 0", flange), ("across Y", shape.y), ("across Z", shape.z)):
        rows.num(f"h flange diameter, {where}", part.flange_d, got, NEAR, src, _printed(part, "h", "outside of the flange"))
    rows.num("D sleeve diameter, at x = L", part.sleeve_d, sleeve, NEAR, src, _printed(part, "D", "outside of the sleeve"))
    for where, got in (("flange end", start_bore), ("sleeve end", end_bore)):
        rows.num(f"d bore, {where}", part.bore_d, got, NEAR, src, _printed(part, "d", "one bore over the whole length"))
    rows.num("T flange thickness, from x = 0", part.flange_t, gap_between(shape.start, shape.step), NEAR, src,
             _printed(part, "T", "end face to the far face of the flange"))
    rows.num("H sleeve length without the flange", part.sleeve_l, gap_between(shape.step, shape.end), NEAR, src,
             _printed(part, "H", "far face of the flange to the other end"))
    want = ring(part.flange_d, part.bore_d, part.flange_t) + ring(part.sleeve_d, part.bore_d, part.sleeve_l)
    rows.num("volume of the nominal shape", want, shape.body.get("volume_mm3"), want * 1e-5, src, "derived from the printed values; mm3")
    rows.rows.append((GAP, "surface roughness 25 and 6.3", "printed", "-", "", src, "not geometry; never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.edges", "params": {"body": part.code}}], out, "counterbored-bumper")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "edges"))

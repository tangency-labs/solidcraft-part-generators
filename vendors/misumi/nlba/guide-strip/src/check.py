"""Measure printed features of the inserted body; never read design tables or parameters."""
import math
from runtime.check import GAP, Rows, hole_cylinders, run_measure
from .catalogue import GAPS, PAGE, SERIES

TOL = .005


def flats(faces, normal, region=lambda c: True):
    """Only actual planes, restricted to this feature's region; no cylindrical seams."""
    out = []
    for face in faces:
        n, c = face.get("plane_normal"), face.get("centroid")
        if face.get("surface_type") != "plane" or not n or not c:
            continue
        if sum(a*b for a, b in zip(n, normal)) > .99999 and region(c):
            out.append((round(sum(a*b for a, b in zip(c, normal)), 6) + 0.0, c))
    return out


def evaluate(part, measurement, faces):
    rows = Rows()
    src = "S1 2019 US p." + PAGE
    r = part.row
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    body = bodies[0] if len(bodies) == 1 else {}
    box = body.get("bbox", {})
    lo, hi = box.get("min", [None]*3), box.get("max", [None]*3)
    spans = [hi[i] - lo[i] if hi[i] is not None and lo[i] is not None else None for i in range(3)]
    labels = ("A", "B", "T") if SERIES == "fsrp" else ("L", "W" if SERIES == "nlba" else "B", "T")
    limits = [(r.get("length_lower", 0), r.get("length_upper", 0)),
              (r.get("width_lower", 0), r.get("width_upper", 0)), (0, 0)]
    for axis, expected in enumerate((part.length, part.width, part.height)):
        lower, upper = limits[axis]
        note = "printed limits" if lower or upper else "nominal; no manufacturing tolerance inferred"
        rows.num(labels[axis] + " envelope", expected + (lower+upper)/2, spans[axis],
                 (upper-lower)/2 + 1e-6 if lower or upper else TOL, src, note)
    origin = (0, -part.width/2, -part.width/2) if SERIES == "cgr" else (0, 0, 0)
    for axis, expected in enumerate(origin):
        rows.num("origin " + "XYZ"[axis], expected, lo[axis], TOL, src, "orientation convention")

    def face_positions(name, normal, expected, region=lambda c: True):
        got = sorted(set(x for x, _ in flats(faces, normal, region)))
        rows.eq(name + " planes", len(expected), len(got), src)
        for i, value in enumerate(sorted(expected)):
            rows.num(name + f" position {i+1}", value, got[i] if len(got) == len(expected) else None, TOL, src)

    face_positions("start end (-X)", (-1, 0, 0), [0])
    face_positions("far end (+X)", (1, 0, 0), [part.length])
    if SERIES == "cgr":
        cylinders = hole_cylinders(faces)
        coaxial = [c for c in cylinders if abs(c["axis"][0]) > .99999
                   and math.hypot(c["origin"][1], c["origin"][2]) < TOL]
        rows.eq("one coaxial outside cylinder", 1, len(coaxial), src)
        rows.eq("no other cylinders", len(coaxial), len(cylinders), src)
        diameter = 2*coaxial[0]["radius"] if len(coaxial) == 1 else None
        rows.num("12 outside diameter", part.width, diameter, TOL, src)
    elif SERIES in ("nll", "cgl"):
        h, w, t, lip = part.height, part.width, part.wall, part.lip
        # The inner wall is below the lip; the tip is above it. Swapping them must fail.
        mid = lambda c: TOL < c[0] < part.length-TOL
        face_positions("outside vertical leg (-Y)", (0, -1, 0), [0], mid)
        face_positions("inside vertical wall (+Y)", (0, 1, 0), [t],
                       lambda c: mid(c) and c[2] < h-lip-TOL)
        face_positions("free lip tip (+Y)", (0, 1, 0), [w],
                       lambda c: mid(c) and c[2] > h-lip+TOL)
        face_positions("vertical leg bottom (-Z)", (0, 0, -1), [0],
                       lambda c: mid(c) and c[1] < t-TOL)
        face_positions("underside of top lip (-Z)", (0, 0, -1), [-(h-lip)],
                       lambda c: mid(c) and c[1] > t+TOL)
        face_positions("outside top lip (+Z)", (0, 0, 1), [h], mid)
        if SERIES == "nll":
            volume = part.length*(t*h+(w-t)*lip)
            rows.num("volume from the printed L section", volume, body.get("volume_mm3"), volume*1e-6, src)
            rows.eq("flat face count", 8, len(faces), src)
        else:
            chamfers(part, faces, rows, src)
    else:
        face_positions("lower width edge (-Y)", (0, -1, 0), [0])
        face_positions("upper width edge (+Y)", (0, 1, 0), [part.width])
        face_positions("back broad face (-Z)", (0, 0, -1), [0])
        face_positions("front broad face (+Z)", (0, 0, 1), [part.height])
        rows.eq("six flat faces", 6, len(faces), src)
        volume = part.length*part.width*part.height
        rows.num("volume from printed dimensions", volume, body.get("volume_mm3"), volume*1e-6, src)
    if SERIES != "cgr":
        rows.eq("no cylindrical holes", 0, len(hole_cylinders(faces)), src)
    for gap in GAPS:
        rows.rows.append((GAP, gap, "-", "-", "", src, "never checked"))
    return rows


def chamfers(part, faces, rows, src):
    """CGL free-tip chamfers: measure each slope and both projected legs, on its own leg."""
    s = math.sqrt(.5)
    for side, sx, x in (("start", -1, 0), ("far", 1, part.length)):
        # Top-view free edge of the horizontal leg is at Y=W.
        # Side-view free edge of the vertical leg is at Z=0.
        for leg, normal, axis, edge, region in (
            ("horizontal", (sx*s, s, 0), 1, part.width,
             lambda c: c[1] > part.width-2*part.corner and c[2] > part.height-part.lip-TOL),
            ("vertical", (sx*s, 0, -s), 2, 0,
             lambda c: c[2] < 2*part.corner and c[1] < part.wall+TOL)):
            candidates = [f for f in faces if f.get("surface_type") == "plane"
                          and f.get("plane_normal") and f.get("centroid") and region(f["centroid"])
                          and sx*(f["centroid"][0]-part.length/2) > 0
                          and (f["plane_normal"][axis] > .1 if axis == 1 else f["plane_normal"][axis] < -.1)
                          and abs(f["plane_normal"][0]) > .1]
            label = f"C2 {side} {leg}"
            rows.eq(label + " face", 1, len(candidates), src)
            face = candidates[0] if len(candidates) == 1 else {}
            n, c = face.get("plane_normal"), face.get("centroid")
            for k in (0, axis):
                rows.num(label + " normal " + "XYZ"[k], normal[k], n[k] if n else None, 1e-6, src)
            # Intersect its plane with each of the two uncut edge lines.
            axial = transverse = None
            if n and c and abs(n[0]) > .1 and abs(n[axis]) > .1:
                support = sum(n[i]*c[i] for i in (0, axis))
                axial = -sx*((support-n[axis]*edge)/n[0]-x)
                transverse = abs(edge-(support-n[0]*x)/n[axis])
            rows.num(label + " axial leg", part.corner, axial, TOL, src)
            rows.num(label + " transverse leg", part.corner, transverse, TOL, src)


def check(part, design, out):
    replies = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": "Main"}}], out, SERIES)
    response = replies[1]
    if isinstance(response, list):
        response = response[0]
    return evaluate(part, replies[0], response.get("faces", []))

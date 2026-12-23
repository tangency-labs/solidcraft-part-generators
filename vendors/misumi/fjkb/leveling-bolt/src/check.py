"""Spec check of an inserted leveling bolt against MISUMI 2019 US p.3181, read from data/ on its own (never the design's tables).

The bolt lies along X, the end you turn (square, hexagon or plain thread end) at x = 0 and the top of the spherical tip at x = L.
Two bodies: the bolt and its loose nut. Every station is read from the faces and circular edges of the inserted bodies. Values that
are not printed (scaled lengths, the place of the loose nut) and printed values the shape cannot carry are GAP rows, never passes.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure, uniq

TOL = 1e-5
BAND = 0.002
ROOT3 = math.sqrt(3)


def points(edge):
    found = [edge.get(k) for k in ("start", "mid", "end")]
    return found if all(isinstance(p, (list, tuple)) and len(p) == 3 for p in found) else []


def rings(edges):
    """(radius, x) of every circular edge or arc around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        found = points(edge)
        if not found or max(math.dist(p, q) for p in found for q in found) < TOL:
            continue
        radii, stations = [math.hypot(p[1], p[2]) for p in found], [p[0] for p in found]
        if max(radii) - min(radii) < TOL and max(stations) - min(stations) < TOL:
            out.append((radii[0], stations[0]))
    return out


def one(values):
    values = uniq(values, tol=1e-4)
    return values[0] if len(values) == 1 else None


def flats(faces):
    """(outward normal y, z, distance from the axis, x of the centroid) of every flat face that runs along the axis."""
    out = []
    for face in faces:
        n, c = face.get("plane_normal"), face.get("centroid")
        # SolidCraft can give a plane_normal on a cylinder face too (the trimmed corners), so those are left out.
        if n and c and abs(n[0]) < 1e-6 and not face.get("cylinder"):
            out.append((n[1], n[2], n[1] * c[1] + n[2] * c[2], c[0]))
    return out


def across(found, directions):
    """The distance across opposite flats: every one of the listed normals is there once, all at one distance from the axis."""
    if len(found) != len(directions):
        return None
    for y, z in directions:
        if sum(1 for f in found if math.hypot(f[0] - y, f[1] - z) < 1e-4) != 1:
            return None
    half = one([f[2] for f in found])
    return None if half is None else 2 * half


HEXAGON = [(1, 0), (-1, 0), (.5, ROOT3 / 2), (.5, -ROOT3 / 2), (-.5, ROOT3 / 2), (-.5, -ROOT3 / 2)]
SQUARE = [(y / math.sqrt(2), z / math.sqrt(2)) for y in (1, -1) for z in (1, -1)]


def radii_of(faces):
    return [c["radius"] for c in hole_cylinders(faces)
            if abs(c["axis"][0]) > .999999 and math.hypot(c["origin"][1], c["origin"][2]) < 1e-4]


def has_radius(faces, radius):
    return radius is not None and any(abs(r - radius) < 1e-4 for r in radii_of(faces))


def sphere_radius(length, ring):
    """The radius of the sphere that has its top at x = L on the axis and passes through the ring (r, x)."""
    if ring is None or length is None or length - ring[1] <= TOL:
        return None
    height = length - ring[1]
    return (height * height + ring[0] * ring[0]) / (2 * height)


def num(rows, name, spec, got, src, note=""):
    rows.num(name, float(spec), got, BAND, src, note)


def never(rows, name, spec, src, why):
    rows.rows.append((GAP, name, str(spec), "-", "", src, "DECLARED GAP: " + why + "; never checked"))


def thread_rows(rows, threads, mm, pitch, start, end, src):
    rows.eq("one thread on the bolt", 1, len(threads), src)
    thread = threads[0] if len(threads) == 1 else {}
    name = str(thread.get("designation", "")).replace(" ", "")
    fine = name in (f"M{mm}x{pitch:g}",)
    coarse = name == f"M{mm}" and pitch == {12: 1.75, 16: 2.0, 20: 2.5, 24: 3.0}.get(mm)
    rows.true(f"thread M{mm} x {pitch:g}", fine or coarse, src, f"the thread reads {name or '-'}")
    got = None
    if thread and start is not None and end is not None:
        axis, at = thread["axis"], thread["axis_point"]
        got = sorted(at[0] + axis[0] * thread[key] for key in ("start", "end"))
    rows.true("thread runs over the whole threaded length", got and abs(got[0] - start) < .01 and abs(got[1] - end) < .01, src)


def nut_rows(rows, part, box, faces, src):
    r = part.row
    num(rows, "T loose nut thickness", r["T"], box[1][0] - box[0][0] if box else None, src)
    num(rows, "B loose nut across flats, corners up and down", r["B"], across(flats(faces), HEXAGON), src)
    rows.true("loose nut bore at M", has_radius(faces, r["M"] / 2), src, "a plain bore; the thread in the nut is not modeled")
    rows.gap("(e) across the corners of the nut", r["e"], r["B"] * 2 / ROOT3, src, "a reference dimension in parentheses")


def tip_rows(rows, length, ring_top, ring_tip, pilot, sr, src):
    """SR from the ring where the sphere ends, and the edge round that joins it to the pilot (ring_top, on the pilot)."""
    got_sr = sphere_radius(length, ring_tip)
    num(rows, "SR spherical tip", sr, got_sr, src, "a sphere with its top at x = L")
    got = None
    if got_sr and ring_top is not None and pilot is not None and got_sr - pilot > TOL:
        q = ring_top - (length - got_sr)
        got = (got_sr * got_sr - q * q - pilot * pilot) / (2 * (got_sr - pilot))
    return got_sr, got


def squared_rows(rows, part, length, faces, circles, threads, src):
    r = part.row
    mm, major = r["M"], r["M"] / 2
    thread_x = [x for radius, x in circles if abs(radius - major) < 1e-4]
    start, end = (min(thread_x), max(thread_x)) if thread_x else (None, None)
    num(rows, "l from the square end face to the thread", r["l"], start, src)
    half = [(radius, x) for radius, x in circles if start is not None and x <= start + TOL and radius < major - 1e-4]
    face = one([radius for radius, x in half if abs(x) < TOL])
    chamfered = r["J"] < r["H"]      # J = H: a chamfer from J would only touch the flats, so it is left out
    if chamfered:
        num(rows, "J end face diameter", r["J"], 2 * face if face else None, src)
    else:
        never(rows, "J end face diameter", r["J"], src, "J equals H, the chamfer is left out and the end face is trimmed at K")
    num(rows, "H across the flats of the square, corners at the sides and top", r["H"], across(flats(faces), SQUARE), src)
    if r["K"] < r["H"] * math.sqrt(2):
        outer = one([radius for radius, x in half if x > TOL])
        num(rows, "K diameter across the trimmed corners", r["K"], 2 * outer if outer else None, src)
        if chamfered:
            knee = min((x for radius, x in half if x > TOL), default=None)
            angle = math.degrees(math.atan2(outer - face, knee)) if outer and face and knee else None
            rows.num("30 degree chamfer on the square end", 30, angle, .01, src)
        else:
            rows.true("end face trimmed at K, no chamfer", face and outer and abs(face - outer) < 1e-4, src)
            never(rows, "30 degree chamfer on the square end", 30, src, "J equals H: it would only touch the flats, so it is left out")
    else:
        never(rows, "K diameter", r["K"], src, f"it is more than the {r['H'] * math.sqrt(2):.2f} mm the corners of an H {r['H']} square reach")
        never(rows, "30 degree chamfer on the square end", 30, src, "no circular edge is left where K is beyond the corners")
    right = [(radius, x) for radius, x in circles if end is not None and x > end + TOL]
    found = uniq([radius for radius, x in right], tol=1e-4)
    rows.eq("tip rings: sphere end, pilot, chamfer root", 3, len(found), src)
    tip, pilot, root = found if len(found) == 3 else (None, None, None)
    num(rows, "d pilot diameter", r["d"], 2 * pilot if has_radius(faces, pilot) else None, src)
    on_pilot = uniq([x for radius, x in right if pilot and abs(radius - pilot) < 1e-4], tol=1e-4)
    near, far = (on_pilot[0], on_pilot[-1]) if len(on_pilot) == 2 else (None, None)
    root_x = one([x for radius, x in right if root and abs(radius - root) < 1e-4])
    angle = math.atan2(major - root, root_x - end) if root and root_x else None
    rows.num("60 degree chamfer from the thread to the pilot, from the axis", 60, math.degrees(angle) if angle else None, .01, src)
    corner = end + (major - pilot) / math.tan(angle) if angle and pilot else None
    num(rows, "E foot of the chamfer to the top of the tip", r["E"], length - corner if corner else None, src)
    num(rows, "r round at the root of the pilot", r["r"], (near - corner) * ROOT3 if near and corner else None, src)
    ring_tip = (tip, one([x for radius, x in right if tip and abs(radius - tip) < 1e-4])) if tip else None
    if ring_tip and ring_tip[1] is None:
        ring_tip = None
    sr, edge = tip_rows(rows, length, far, ring_tip, pilot, r["SR"], src)
    num(rows, "r round at the edge of the tip", r["r"], edge, src)
    height = sr - math.sqrt(sr * sr - pilot * pilot) if sr and pilot else None
    rows.gap("F height of the spherical tip", r["F"], height, src, "it follows from SR and d, and the page prints it rounded")
    thread_rows(rows, threads, mm, r["pitch"], start, end, src)


def hex_rows(rows, part, length, faces, circles, threads, drawing, src):
    r = part.row
    mm, major = r["M"], r["M"] / 2
    found = flats(faces)
    num(rows, "A across the flats of the hexagon, corners up and down", r["A"], across(found, HEXAGON), src)
    middle = one([f[3] for f in found])
    num(rows, "10 hexagon length from the end face", drawing["hex_length"], 2 * middle if middle is not None else None, src)
    thread_x = [x for radius, x in circles if abs(radius - major) < 1e-4]
    start, end = (min(thread_x), max(thread_x)) if thread_x else (None, None)
    right = [(radius, x) for radius, x in circles if end is not None and x > end + TOL and radius < major - 1e-4]
    pilot = one([radius for radius, x in right])
    num(rows, "d pilot diameter", r["d"], 2 * pilot if has_radius(faces, pilot) else None, src)
    ends = uniq([x for radius, x in right], tol=1e-4)
    foot, top = (ends[0], ends[-1]) if len(ends) == 2 else (None, None)
    num(rows, "6 foot of the thread end chamfer to the top of the tip", drawing["hex_foot"], length - foot if foot else None, src)
    sr = sphere_radius(length, (pilot, top) if pilot and top else None)
    num(rows, "SR spherical tip", r["SR"], sr, src, "a sphere with its top at x = L")
    lead = start - 2 * middle if start is not None and middle is not None else None
    rows.gap("cone from the hexagon to the thread, axial length", drawing["hex_lead"], lead, src, "scaled from the drawing, never checked")
    rows.gap("thread end chamfer, axial length", drawing["hex_tip_chamfer"], foot - end if foot and end else None, src,
             "scaled from the drawing, never checked")
    thread_rows(rows, threads, mm, r["pitch"], start, end, src)


def flanged_rows(rows, part, length, faces, circles, threads, src):
    r = part.row
    mm, major = r["M"], r["M"] / 2
    num(rows, "B flange across flats, corners up and down", r["B"], across(flats(faces), HEXAGON), src)
    walls = uniq([f["centroid"][0] for f in faces if f.get("plane_normal") and f.get("centroid")
                  and abs(f["plane_normal"][0]) > .999999 and f["centroid"][0] > TOL], tol=1e-4)
    back, face = (walls[0], walls[-1]) if len(walls) == 2 else (None, None)
    num(rows, "T flange thickness", r["T"], face - back if face else None, src)
    num(rows, "E outer face of the flange to the top of the tip", r["E"], length - face if face else None, src)
    right = [(radius, x) for radius, x in circles if face is not None and x > face - TOL]
    found = uniq([radius for radius, x in right], tol=1e-4)
    rows.eq("tip rings: sphere end, pilot, round on the flange face", 3, len(found), src)
    tip, pilot, root = found if len(found) == 3 else (None, None, None)
    num(rows, "d pilot diameter", r["d"], 2 * pilot if has_radius(faces, pilot) else None, src)
    on_pilot = uniq([x for radius, x in right if pilot and abs(radius - pilot) < 1e-4], tol=1e-4)
    near, far = (on_pilot[0], on_pilot[-1]) if len(on_pilot) == 2 else (None, None)
    num(rows, "r round at the root of the pilot, on the flange face", r["r"], root - pilot if root else None, src)
    num(rows, "r round at the root of the pilot, along the pilot", r["r"], near - face if near else None, src)
    ring_tip = (tip, one([x for radius, x in right if tip and abs(radius - tip) < 1e-4])) if tip else None
    if ring_tip and ring_tip[1] is None:
        ring_tip = None
    _, edge = tip_rows(rows, length, far, ring_tip, pilot, r["SR"], src)
    num(rows, "r round at the edge of the tip", r["r"], edge, src)
    end = length - r["L1"]
    num(rows, "M thread diameter", mm, 2 * major if has_radius(faces, major) else None, src)
    thread_rows(rows, threads, mm, r["pitch"], 0, end, src)
    placed = [sorted(t["axis_point"][0] + t["axis"][0] * t[k] for k in ("start", "end")) for t in threads]
    num(rows, "L1 end of the thread to the top of the tip", r["L1"], length - placed[0][1] if len(placed) == 1 else None, src)


def evaluate(part, measurement, faces, edges, threads):
    """`faces` and `edges` are (bolt's, nut's)."""
    from .catalogue import DRAWING
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = sorted(measurement.get("bodies", []), key=extent, reverse=True)
    rows.eq("two closed bodies, the bolt and its loose nut", 2, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    boxes = [(b["bbox"]["min"], b["bbox"]["max"]) for b in bodies]
    box = boxes[0] if boxes else None
    num(rows, "end you turn at x = 0", 0, box[0][0] if box else None, src, "the spherical tip is at the other end")
    length = box[1][0] - box[0][0] if box else None
    num(rows, "L from the end face to the top of the tip", part.length, length, src)
    circles = rings(edges[0])
    if part.design == "squared-bolt":
        squared_rows(rows, part, length, faces[0], circles, threads, src)
    elif part.design == "hex-bolt":
        hex_rows(rows, part, length, faces[0], circles, threads, DRAWING, src)
    else:
        flanged_rows(rows, part, length, faces[0], circles, threads, src)
    nut_rows(rows, part, boxes[1] if len(boxes) == 2 else None, faces[1], src)
    never(rows, "place of the loose nut on the thread", "no dimension", src, "appearance, approximate")
    never(rows, "nut chamfers and thread end rounds", "no size", src, "drawn without a size, left out")
    never(rows, "load capacity and mass", f"{part.row['load_kn']} kN, {part.row['mass_g']} g", src, "not geometry")
    return rows


def extent(body):
    return body["bbox"]["max"][0] - body["bbox"]["min"][0]


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    measured = run_measure(design, [{"command": "inspect.measure", "params": {}}], out, "leveling-bolt")[0]
    names = [b["name"] for b in sorted(measured.get("bodies", []), key=extent, reverse=True)]
    commands = [{"command": command, "params": {"body": name}} for name in names for command in ("model.faces", "model.edges")]
    replies = run_measure(design, commands + [{"command": "model.threads", "params": {}}], out, "leveling-bolt-faces")
    faces = [_reply(replies[2 * i], "faces") if i < len(names) else [] for i in range(2)]
    edges = [_reply(replies[2 * i + 1], "edges") if i < len(names) else [] for i in range(2)]
    return evaluate(part, measured, faces, edges, replies[-1]["threads"])

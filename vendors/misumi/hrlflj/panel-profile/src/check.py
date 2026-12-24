"""Spec check of an inserted panel rail, connector, holder, spacer or door extrusion against data/profiles.csv (MISUMI 2019 US p.2910-2911, p.2981).

The bar lies along X from x = 0 to x = L. The page is third angle (the side view right of HRLFL shows its slot face), so the section as
drawn is the view from the left end, x = 0: the right of the drawing is -Y, +Z is up. Below, y counts to the right of the drawing. The door
extrusions have their bore on the X axis; every other section stands on z = 0, centered on y = 0. The section is measured from the flat faces
(normal across X: a straight line of the section; its length is area / L), the cylinder faces and the threads of the inserted body; the
recipe and its outline table are never read. Unprinted values (data/scaled.csv, scaled from the drawings) are GAP rows: shown, never counted.
"""
from runtime.check import GAP, Rows, run_measure, uniq

from .catalogue import SCALED

TOL = 0.005


class Section:
    """The straight lines of the section: walls (normal along Y) and floors (normal along Z), and the round faces."""

    def __init__(self, faces, length):
        self.walls, self.floors, self.rounds, self.end_areas = [], [], [], []
        for face in faces:
            cylinder, c, area = face.get("cylinder"), face.get("centroid"), face.get("area")
            if cylinder:
                if abs(cylinder["axis"][0]) > .999999:
                    self.rounds.append((cylinder["radius"], -c[1], c[2]))
                continue
            n = face.get("plane_normal")
            if not n or face.get("surface_type", "plane") != "plane":
                continue
            if abs(n[0]) > .999999:
                self.end_areas.append(area)
                continue
            run = area / length
            if abs(n[2]) < 1e-6:
                self.walls.append((-c[1], c[2] - run / 2, c[2] + run / 2))
            elif abs(n[1]) < 1e-6:
                self.floors.append((c[2], -c[1] - run / 2, -c[1] + run / 2))

    def floor_at(self, y, low, high):
        """Heights of the floors that lie over the point y, between low and high."""
        return uniq([z for z, a, b in self.floors if a - TOL < y < b + TOL and low < z < high], tol=TOL)


def diff(values, i, j):
    return values[j] - values[i] if values and max(i, j) < len(values) else None


def one(values):
    return values[0] if len(values) == 1 else None


def scaled_gap(rows, part, name, got, src):
    rows.gap(name, SCALED[part.key][name], got, src, "not printed; scaled from the drawing")


def rail(rows, part, s, top, src):
    d = part.size
    half, base, grooves = d["width"] / 2, d["base"], int(d["rows"])
    ys = uniq([y for y, z0, z1 in s.walls if abs(z1 - top) < TOL], tol=TOL)
    rows.eq("wall faces that reach the top", 2 * (grooves + 1), len(ys), src)
    ys = ys if len(ys) == 2 * (grooves + 1) else []
    for i in range(grooves + 1):
        rows.num(f"wall {i + 1} from the left, thickness", d["wall"], diff(ys, 2 * i, 2 * i + 1), TOL, src)
    for i in range(grooves):
        rows.num(f"panel groove {i + 1} width", d["groove"], diff(ys, 2 * i + 1, 2 * i + 2), TOL, src)
        floor = one(s.floor_at((ys[2 * i + 1] + ys[2 * i + 2]) / 2, base - 1.5, top - TOL)) if ys else None
        rows.num(f"panel groove {i + 1} floor above the bottom face", base, floor, TOL, src, f"groove depth {d['height'] - base:g}")
    mouth = uniq([y for y, z0, z1 in s.walls if abs(z0) < 1 and z1 < base and abs(y) < half / 2], tol=TOL)
    rows.num("bottom slot width", d["mouth"], diff(mouth, 0, 1) if len(mouth) == 2 else None, TOL, src)
    cavity = s.floor_at(d["mouth"] / 2 + 1, TOL, base - TOL)
    rows.num("connector cavity height", d["cavity"], diff(cavity, 0, 1) if len(cavity) == 2 else None, TOL, src)
    scaled_gap(rows, part, "lip under the connector cavity", cavity[0] if cavity else None, src)
    inner = [abs(y) for y, z0, z1 in s.walls if z1 < base and abs(y) > d["mouth"] / 2 + TOL]
    scaled_gap(rows, part, "connector cavity width", 2 * min(inner) if inner else None, src)


def clip(rows, part, s, top, src):
    d = part.size
    half, head = d["width"] / 2, d["head"]
    under = max(s.floor_at(half - 0.5, TOL, top - TOL), default=None)       # CN: its only floor; CS: the outer end of the head
    rows.num("head thickness at its end", head, top - under if under is not None else None, TOL, src)
    upright = [(y, z0, z1) for y, z0, z1 in s.walls if z1 > top - head - 0.5 and z0 < d["height"] / 3]
    stem = uniq([y for y, z0, z1 in upright], tol=TOL)
    rows.num("stem thickness", d["stem"], diff(stem, 0, 1) if len(stem) == 2 else None, TOL, src)
    feet = [abs(y) for y, z0, z1 in s.walls if abs(z0) < TOL]
    rows.num("width across the legs at the bottom", d["bottom"], 2 * max(feet) if feet else None, TOL, src)


def spacer(rows, part, s, top, src):
    d = part.size
    ys = uniq([y for y, z0, z1 in s.walls], tol=TOL)
    zs = uniq([z for z, a, b in s.floors], tol=TOL)
    for name, values in (("left", ys[:2]), ("right", ys[2:]), ("bottom", zs[:2]), ("top", zs[2:])):
        rows.num(f"{name} wall thickness", d["wall"], diff(values, 0, 1), TOL, src)


def ribs(s, top):
    """Y of the noses of the ribs: a 2 mm straight piece whose middle lies 3 mm below the top."""
    return uniq([y for y, z0, z1 in s.walls if abs((z1 - z0) - 2) < TOL and abs((z0 + z1) / 2 - (top - 3)) < TOL], tol=TOL)


def round_faces(rows, s, radius, count, where, src, name):
    found = [r for r in s.rounds if abs(r[0] - radius) < TOL and where(r[1], r[2])]
    rows.eq(name, count, len(found), src)


def slide_rail(rows, part, s, top, src):
    d = part.size
    half, base, wall, groove = d["width"] / 2, d["base"], d["wall"], d["groove"]
    ys = uniq([y for y, z0, z1 in s.walls if z0 < base + 1.5 and z1 - z0 > 10 and y < half / 2], tol=TOL)
    rows.eq("wall and panel groove faces", 5, len(ys), src)
    ys = ys if len(ys) == 5 else []
    for name, spec, i, j in (("outer wall thickness", wall, 0, 1), ("panel groove 1 width", groove, 1, 2),
                             ("middle wall thickness", wall, 2, 3), ("panel groove 2 width", groove, 3, 4)):
        rows.num(name, spec, diff(ys, i, j), TOL, src)
    rows.num("from panel groove 2 to the right face", 12, half - ys[4] if ys else None, TOL, src)
    for i, (a, b) in enumerate(((1, 2), (3, 4)), 1):
        floor = one(s.floor_at((ys[a] + ys[b]) / 2, TOL, top - TOL)) if ys else None
        rows.num(f"panel groove {i} depth", top - base, top - floor if floor is not None else None, TOL, src)
    noses = ribs(s, top)
    for i, wall_face in enumerate((2, 4), 0):
        got = ys[wall_face] - noses[i] if ys and len(noses) == 2 else None
        rows.num(f"rib {i + 1}, out from the left face of its wall", d["rib"], got, TOL, src, "2 mm flat, from 2 to 4 mm below the top")
    core = uniq([y for y, z0, z1 in s.walls if z1 - z0 > 5 and half / 5 < y < half - 3], tol=TOL)
    lip = uniq([y for y, z0, z1 in s.walls if half - 3 < y < half - 1], tol=TOL)
    rows.num("from panel groove 2 to the slot floor face", 3, core[0] - ys[4] if core and ys else None, TOL, src)
    rows.num("slot floor to the lip", 7, one(lip) - core[0] if core and len(lip) == 1 else None, TOL, src)
    rows.num("slot lip thickness", 2, half - one(lip) if len(lip) == 1 else None, TOL, src)
    mouth = s.floor_at(half - 1, 3 + TOL, top - 3)
    rows.num("slot mouth", d["mouth"], diff(mouth, 0, 1) if len(mouth) == 2 else None, TOL, src)
    rows.num("slot axis above the bottom face", d["axis_z"], sum(mouth) / 2 if len(mouth) == 2 else None, TOL, src)
    rows.num("slot axis below the top face", 10, top - sum(mouth) / 2 if len(mouth) == 2 else None, TOL, src)
    cavity = uniq([z for z, a, b in s.floors if one(lip) is not None and abs(b - lip[0]) < TOL and b - a > 2], tol=TOL)
    rows.num("slot cavity height", d["cavity"], diff(cavity, 0, 1) if len(cavity) == 2 else None, TOL, src)
    round_faces(rows, s, 0.5, 1, lambda y, z: y < -half + 1 and z > top - 1, src, "R0.5 at the top of the left wall")
    round_faces(rows, s, 1, 3, lambda y, z: abs(y) > half - 1 and (z < 1 or y > 0 and z > top - 1), src, "R1 corners")


def door(rows, part, s, low, top, src):
    d = part.size
    half, wall, groove, grooves = d["width"] / 2, d["wall"], d["groove"], int(d["rows"])
    axis, height = d["axis_z"], d["height"]
    rows.num("bore axis above the bottom face", axis, -low if low is not None else None, TOL, src)
    rows.num("bore axis below the top face", height - axis, top, TOL, src)
    bores = [r for r, y, z in s.rounds if abs(y) < TOL and abs(z) < TOL]
    rows.num("bore diameter", d["bore"], 2 * bores[0] if bores else None, TOL, src)
    chain = [-half + d["edge"], -half + d["edge"] + d["outer_wall"]]
    for i in range(grooves):
        chain.append(chain[-1] + groove)
        chain.append(chain[-1] + (wall if i < grooves - 1 else d["outer_wall"]))
    ys = uniq([y for y, z0, z1 in s.walls if abs(z1 - top) < TOL], tol=TOL)
    rows.eq("wall faces that reach the top", len(chain), len(ys), src)
    ys = ys if len(ys) == len(chain) else []
    rows.num("from the left face to the first wall", d["edge"], ys[0] + half if ys else None, TOL, src)
    rows.num("from the last wall to the right face", d["edge"], half - ys[-1] if ys else None, TOL, src)
    for i in range(grooves + 1):
        spec = d["outer_wall"] if i in (0, grooves) else wall
        rows.num(f"wall {i + 1} from the left, thickness", spec, diff(ys, 2 * i, 2 * i + 1), TOL, src)
    floor_z = top - 18
    noses = ribs(s, top)
    for i in range(grooves):
        rows.num(f"panel groove {i + 1} width", groove, diff(ys, 2 * i + 1, 2 * i + 2), TOL, src)
        floor = one(s.floor_at((ys[2 * i + 1] + ys[2 * i + 2]) / 2, floor_z - 1.5, top - TOL)) if ys else None
        rows.num(f"panel groove {i + 1} depth", 18, top - floor if floor is not None else None, TOL, src)
        rows.num(f"panel groove {i + 1} floor above the bottom face", d["base"], floor - low if floor is not None else None, TOL, src)
        got = ys[2 * i + 2] - noses[i] if ys and len(noses) == grooves else None
        rows.num(f"rib in groove {i + 1}, out from the wall on its right", d["rib"], got, TOL, src)
    for side, sign in (("right", 1), ("left", -1)):
        here = [(z, *sorted((sign * a, sign * b))) for z, a, b in s.floors]
        mouth = uniq([z for z, a, b in here if half - 1.5 < (a + b) / 2 < half and abs(z) < axis - 2], tol=TOL)
        rows.num(f"{side} slot mouth", d["mouth"], diff(mouth, 0, 1) if len(mouth) == 2 else None, TOL, src)
        rows.num(f"{side} slot mouth, center on the bore axis", 0, sum(mouth) / 2 if len(mouth) == 2 else None, TOL, src)
        lips = uniq([sign * y for y, z0, z1 in s.walls if half - 3 < sign * y < half - 1 and z0 < d["mouth"] / 2 + 0.5 < z1], tol=TOL)
        cavity = uniq([z for z, a, b in here if len(lips) == 1 and abs(b - lips[0]) < TOL and d["mouth"] / 2 + TOL < abs(z) < floor_z - TOL], tol=TOL)
        got = diff(cavity, 0, 1) if len(cavity) == 2 else None
        if d["cavity"] is None:
            rows.gap(f"{side} slot cavity height", SCALED[part.key]["side slot cavity height"], got, src,
                     "not printed for this size; scaled from the drawing")
        else:
            rows.num(f"{side} slot cavity height", d["cavity"], got, TOL, src)
    if d["shoulder"] is not None:
        shoulder = one(s.floor_at(half - 2.5, floor_z + 1, top - 5))
        rows.num("shoulder above the bottom face", d["shoulder"], shoulder - low if shoulder is not None else None, TOL, src)
        rows.num("shoulder below the top face", 13, top - shoulder if shoulder is not None else None, TOL, src)
    radius = d["radius"]
    round_faces(rows, s, radius, 2, lambda y, z: abs(y) > half - radius and z < -axis + radius, src, f"R{radius:g} bottom corners")
    if d["shoulder"] is not None:
        round_faces(rows, s, radius, 2, lambda y, z: abs(y) > half - radius and z > -axis + radius, src, f"R{radius:g} shoulder corners")


def threads_of(rows, part, threads, length, src):
    d = part.size
    for side, wanted in (("left", part.tap_left), ("right", part.tap_right)):
        found = []
        for t in threads:
            a, p = t["axis"], t["axis_point"]
            start, end = sorted(p[0] + a[0] * t[k] for k in ("start", "end"))
            if (start < 1) if side == "left" else (end > length - 1):
                found.append((t.get("designation"), end - start))
        if not wanted:
            rows.eq(f"{side} end: no thread", 0, len(found), src)
            continue
        rows.eq(f"{side} end: thread", d["tap"], ", ".join(n for n, _ in found), src)
        rows.num(f"{side} end: thread depth", d["tap_depth"], found[0][1] if len(found) == 1 else None, .01, src)


def evaluate(part, measurement, faces, threads):
    rows = Rows()
    d = part.size
    src = f"{d['source']} 2019 US p.{d['page']}"
    bodies = measurement.get("bodies", [])
    rows.eq("one closed body", 1, len(bodies) if all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min"), box.get("max")
    size = [hi[i] - lo[i] for i in range(3)] if lo and hi else [None] * 3
    rows.num("L length", part.length, size[0], TOL, src)
    rows.num("width", d["width"], size[1], TOL, src)
    rows.num("height", d["height"], size[2], TOL, src)
    rows.num("width centered on the X axis", 0, (hi[1] + lo[1]) / 2 if lo else None, TOL, src)
    s = Section(faces, part.length)
    top, low = (hi[2], lo[2]) if lo else (0, 0)
    if part.family != "door":
        rows.num("bottom face at z = 0", 0, low, TOL, src)
    if part.family == "rail":
        rail(rows, part, s, top, src)
    elif part.family in ("connector", "holder"):
        clip(rows, part, s, top, src)
    elif part.family == "spacer":
        spacer(rows, part, s, top, src)
    elif part.family == "slide_rail":
        slide_rail(rows, part, s, top, src)
    else:
        door(rows, part, s, low, top, src)
    if part.family == "door":
        threads_of(rows, part, threads, part.length, src)
    for name, value in SCALED[part.key].items():       # those no row above measures
        if not any(r[1].endswith(name) for r in rows.rows):
            rows.rows.append((GAP, name, f"{value:g}", "-", "", src, "not printed; scaled from the drawing, never checked"))
    area = s.end_areas[0] if s.end_areas else None
    if d["area_mm2"] is not None:
        rows.gap("sectional area, mm2", d["area_mm2"], area, src, "printed; the section here has unprinted details and sharp corners")
    if d["mass_kg_m"] is not None:
        rows.rows.append((GAP, "mass per meter", f"{d['mass_kg_m']:g}", "-", "", src, "printed; no density is printed, so never checked"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}},
                                  {"command": "model.faces", "params": {"body": part.code}},
                                  {"command": "model.threads", "params": {}}], out, "panel-profile")
    return evaluate(part, result[0], _reply(result[1], "faces"), _reply(result[2], "threads"))

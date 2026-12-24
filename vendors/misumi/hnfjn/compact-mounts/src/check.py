"""Spec check of an inserted part against MISUMI 2019 US pp.2930-2931, read from data/ on its own (never the design's tables).

Frames. Leveling mounts: axis Z, pad bottom z = 0, stud up. Door caster: back face of the upright x = 0, bottom face of the leg z = 0,
leg toward +x, caster below. Anchor feet: back face x = 0, foot toward +x (away from the extrusion), floor z = 0.
Scaled and appearance values (pad outline, caster, nut place, slope and curves of the anchor feet) are GAP rows, never checked.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = 1e-6
BAND = .01


def points(edges):
    return [p for e in edges for p in (e.get(k) for k in ("start", "mid", "end")) if isinstance(p, (list, tuple)) and len(p) == 3]


def span(values):
    """(width, middle) of a set of coordinates."""
    return (max(values) - min(values), (max(values) + min(values)) / 2) if values else (None, None)


def highest(values):
    return max(values) if values else None


def lowest(values):
    return min(values) if values else None


def diff(a, b):
    return None if a is None or b is None else a - b


def cylinders(faces, axis, radius=None):
    out = hole_cylinders([f for f in faces if f.get("cylinder") and abs(f["cylinder"]["axis"][axis]) > .999999])
    return out if radius is None else [c for c in out if abs(c["radius"] - radius) < BAND]


def never(rows, name, spec, src, why):
    rows.rows.append((GAP, name, spec, "-", "", src, why))


def thread_rows(rows, threads, mm, pitch, start, end, src):
    rows.eq("one thread on the stud", 1, len(threads), src)
    thread = threads[0] if len(threads) == 1 else {}
    rows.eq("M thread size", f"M{mm}", str(thread.get("designation", "")).split("x")[0].strip(), src, f"coarse pitch {pitch}")
    ends = [None, None]
    if thread:
        ends = sorted(thread["axis_point"][2] + thread["axis"][2] * thread[k] for k in ("start", "end"))
    rows.num("thread starts on the stud", start, ends[0], BAND, src)
    rows.num("thread reaches the free end of the stud", end, ends[1], BAND, src)


def leveling_rows(rows, part, bodies, faces, edges, threads, src):
    r = part.row
    d, mm, total = r["D"], r["M"], r["H_" + part.part_type]
    l1, l2, b, a = r["l1"], r["l2"], r["B"], part.length
    rows.eq("two closed bodies: the mount and its loose nut", 2, len(bodies) if all(x.get("closed") for x in bodies) else 0, src)
    order = sorted(range(len(bodies)), key=lambda i: bodies[i]["bbox"]["min"][2])
    box = bodies[order[0]]["bbox"] if order else None
    nut = bodies[order[1]]["bbox"] if len(order) == 2 else None
    main_faces, main = (faces[order[0]], points(edges[order[0]])) if order else ([], [])
    rows.num("pad bottom at z = 0", 0, box["min"][2] if box else None, BAND, src)
    radius = highest([c["radius"] for c in cylinders(main_faces, 2)])
    rows.num("D pad diameter", d, 2 * radius if radius else None, BAND, src)
    corner = b / math.sqrt(3)
    zs = [p[2] for p in main if abs(abs(p[0]) - corner) < BAND and abs(p[1]) < BAND]
    top = highest(zs)
    rows.num("H pad bottom to the top of the lower hexagon", total, top, BAND, src)
    rows.num("l1 thickness of the lower hexagon", l1, diff(top, lowest(zs)), BAND, src)
    face = [p for p in main if top is not None and abs(p[2] - top) < BAND]
    rows.num("B across the flats, lower hexagon (Y)", b, span([p[1] for p in face])[0], BAND, src)
    rows.num("lower hexagon across the corners (X)", 2 * corner, span([p[0] for p in face])[0], BAND, src)
    rows.num("A stud above the lower hexagon", a, diff(box["max"][2] if box else None, top), BAND, src)
    stud = cylinders(main_faces, 2, mm / 2)
    rows.num("M stud diameter", mm, 2 * stud[0]["radius"] if stud else None, BAND, src)
    thread_rows(rows, threads, mm, r["pitch"], total, total + a, src)
    rows.num("l2 thickness of the loose nut", l2, diff(nut["max"][2], nut["min"][2]) if nut else None, BAND, src)
    rows.num("B across the flats, loose nut (Y)", b, diff(nut["max"][1], nut["min"][1]) if nut else None, BAND, src)
    rows.true("loose nut on the stud, above the hexagon", nut and nut["min"][2] > total - TOL and nut["max"][2] < total + a + TOL, src)
    rows.true("loose nut bored to M", nut and cylinders(faces[order[1]], 2, mm / 2), src)
    never(rows, "pad outline and joint", "not dimensioned", src, "appearance, approximate")
    never(rows, "swivel angle", "7 deg" if part.part_type == "HNFJN" else "15 deg", src, "a motion range; drawn upright")
    never(rows, "place of the loose nut", "no dimension", src, "appearance, approximate")
    never(rows, "allowable load and mass", f"{r['load_kn']} kN", src, "not geometry")


def door_rows(rows, part, bodies, faces, edges, threads, drawing, src):
    r = part.row
    b, t, d, wheel, caster = r["B"], r["T"], r["d"], r["D"], r["H"]
    height, edge, pitch, leg = (drawing[k] for k in ("door_height", "door_edge", "door_pitch", "door_leg"))
    rows.eq("one closed body", 1, len(bodies) if all(x.get("closed") for x in bodies) else 0, src)
    box = bodies[0]["bbox"] if len(bodies) == 1 else None
    faces, pts = (faces[0], points(edges[0])) if len(bodies) == 1 else ([], [])
    sides = [p for p in pts if abs(abs(p[1]) - b / 2) < BAND]
    width, middle = span([p[1] for p in pts if p[2] > height / 2])
    rows.num("B plate width", b, width, BAND, src)
    rows.num("plate centered across (y)", 0, middle, BAND, src)
    rows.num("150 leg bottom face to the top of the plate", height, box["max"][2] if box else None, BAND, src)
    rows.num("leg bottom face at z = 0", 0, lowest([p[2] for p in sides]), BAND, src)
    rows.num("back face of the upright at x = 0", 0, lowest([p[0] for p in sides]), BAND, src)
    rows.num("36 back face to the end of the leg", leg, highest([p[0] for p in sides if p[2] < t + BAND]), BAND, src)
    rows.num("T leg thickness", t, highest([p[2] for p in sides if abs(p[0] - leg) < BAND]), BAND, src)
    holes = sorted(cylinders(faces, 0, d / 2), key=lambda c: -c["origin"][2])
    rows.eq("two holes of diameter d in the upright", 2, len(holes), src)
    zs = [c["origin"][2] for c in holes]
    rows.num("15 top edge to the upper hole", edge, height - zs[0] if len(zs) == 2 else None, BAND, src)
    rows.num("35 upper hole to the lower hole", pitch, zs[0] - zs[1] if len(zs) == 2 else None, BAND, src)
    rows.num("W side face to the hole axis", r["W"], b / 2 - holes[0]["origin"][1] if len(holes) == 2 else None, BAND, src)
    xs = [p[0] for p in pts if len(zs) == 2 and abs(math.hypot(p[1], p[2] - zs[0]) - d / 2) < BAND]
    rows.num("T upright thickness (length of a hole)", t, span(xs)[0], BAND, src)
    radius = highest([c["radius"] for c in cylinders(faces, 1)])
    tread = cylinders(faces, 1, radius) if radius else []
    rows.num("D wheel diameter", wheel, 2 * radius if radius else None, BAND, src)
    rows.num("H leg bottom face to the wheel bottom", caster, -box["min"][2] if box else None, BAND, src)
    rows.num("wheel axle below the leg (H - D/2)", -(caster - wheel / 2), tread[0]["origin"][2] if len(tread) == 1 else None, BAND, src)
    stud = cylinders(faces, 2, drawing["door_stud"] / 2)
    rows.num("M8 stud diameter", drawing["door_stud"], 2 * stud[0]["radius"] if len(stud) == 1 else None, BAND, src)
    rows.true("wheel trails the stud toward the upright side (-x)",
              len(stud) == 1 and len(tread) == 1 and tread[0]["origin"][0] < stud[0]["origin"][0] - 1, src)
    rows.eq("one M8 thread on the stud", ["M8"], [str(x.get("designation", "")).split("x")[0].strip() for x in threads], src)
    ups = [highest([x["axis_point"][2] + x["axis"][2] * x[k] for k in ("start", "end")]) for x in threads]
    rows.true("the stud rises above the leg", len(ups) == 1 and ups[0] > t, src)
    never(rows, "stud position, stud length and wheel trail", "not printed", src, "scaled from the drawing")
    never(rows, "swivel race, fork, axle and wheel width", "not printed", src, "appearance, approximate")
    never(rows, "caster load and mass", f"{r['load_n']} N", src, "not geometry")


def anchor_rows(rows, part, bodies, faces, edges, src):
    r = part.row
    h, hole_x, depth = r["height"], r["hole_x"], r["hole_x"] + r["end_x"]
    fw, tw, ft, lt = r["foot_w"], r["top_w"], r["foot_t"], r["leg_t"]
    lo, up, gap = r["slot_lo"], r["slot_lo"] + r["slot_len"], r["hole_gap"]
    rows.eq("one closed body", 1, len(bodies) if all(x.get("closed") for x in bodies) else 0, src)
    box = bodies[0]["bbox"] if len(bodies) == 1 else None
    faces, pts = (faces[0], points(edges[0])) if len(bodies) == 1 else ([], [])
    rows.num("overall height", h, box["max"][2] if box else None, BAND, src)
    rows.num("floor at z = 0", 0, box["min"][2] if box else None, BAND, src)
    rows.num("back face at x = 0", 0, box["min"][0] if box else None, BAND, src)
    rows.num("back face to the free end of the foot", depth, box["max"][0] if box else None, BAND, src)
    rows.num("width of the foot", fw, diff(box["max"][1], box["min"][1]) if box else None, BAND, src)
    rows.num("centered across (y)", 0, box["max"][1] + box["min"][1] if box else None, BAND, src)
    top = [p for p in pts if abs(p[2] - h) < BAND]
    corners = cylinders(faces, 0, r["r_top"])
    axes = [c["origin"][1] for c in corners if abs(c["origin"][2] - (h - r["r_top"])) < BAND]
    rows.num("width of the upright at the top (R5 axes + 2 R)", tw, span(axes)[0] + 2 * r["r_top"] if len(axes) == 2 else None, BAND, src)
    rows.eq("two R5 top corners", 2, len(axes), src)
    rows.num("half width", r["half_w"], highest([p[1] for p in pts if abs(p[2]) < BAND]), BAND, src)
    feet = [c for c in cylinders(faces, 2, r["r_end"]) if abs(c["origin"][0] - (depth - r["r_end"])) < BAND
            and abs(abs(c["origin"][1]) - (fw / 2 - r["r_end"])) < BAND]
    rows.eq("two R5 corners at the free end of the foot", 2, len(feet), src)
    rows.num("top chamfer width, on the front side", r["ledge"], diff(lt, highest([p[0] for p in top])), BAND, src)
    rows.num("top face reaches the back face", 0, lowest([p[0] for p in top]), BAND, src)
    # the slot ends and the round hole stand on y = 0; on HFDANK6 all three have the same radius, so the hole is the highest
    def on_middle(radius):
        return sorted(c["origin"][2] for c in cylinders(faces, 0, radius) if abs(c["origin"][1]) < BAND)
    narrow, wide = on_middle(r["slot_w"] / 2), on_middle(r["hole_d"] / 2)
    same = abs(r["slot_w"] - r["hole_d"]) < TOL
    ends, round_holes = (narrow[:2], wide[2:]) if same else (narrow, wide)
    hz = round_holes[0] if len(round_holes) == 1 else None
    rows.num("round hole diameter", r["hole_d"], r["hole_d"] if hz is not None else None, BAND, src)
    rows.num("round hole above the upper slot end", gap, diff(hz, up), BAND, src)
    ring = [p[0] for p in pts if hz is not None and abs(math.hypot(p[1], p[2] - hz) - r["hole_d"] / 2) < BAND]
    rows.num("upright thickness (length of the round hole)", lt, span(ring)[0], BAND, src)
    rows.eq("two slot ends", 2, len(ends), src)
    rows.num("floor to the lower slot end center", lo, ends[0] if len(ends) == 2 else None, BAND, src)
    rows.num("slot end center to center", r["slot_len"], ends[1] - ends[0] if len(ends) == 2 else None, BAND, src)
    flat = cylinders(faces, 0, r["face_w"] / 2)
    rows.num("flat around the slot: its width", r["face_w"], 2 * flat[0]["radius"] if len(flat) == 1 else None, BAND, src)
    rows.num("flat round end centered on the lower slot end", lo, flat[0]["origin"][2] if len(flat) == 1 else None, BAND, src)
    low = [p[0] for p in pts if abs(math.hypot(p[1], p[2] - lo) - r["face_w"] / 2) < BAND and p[2] < lo - BAND]
    rows.num("flat lies at the upright thickness, on the front face", lt, lowest(low), BAND, src)
    foot = cylinders(faces, 2, r["foot_hole"] / 2)
    fx = foot[0]["origin"][0] if len(foot) == 1 else None
    rows.num("floor hole diameter", r["foot_hole"], 2 * foot[0]["radius"] if fx is not None else None, BAND, src)
    rows.num("floor hole axis from the back face", hole_x, fx, BAND, src)
    rows.num("free end of the foot to the floor hole", r["end_x"], diff(depth, fx), BAND, src)
    under = [p[2] for p in pts if fx is not None and abs(math.hypot(p[0] - fx, p[1]) - r["foot_hole"] / 2) < BAND]
    rows.num("foot thickness (length of the floor hole)", ft, span(under)[0], BAND, src)
    rows.num("back face to the end of the floor face", r["relief"], lowest([p[0] for p in pts if abs(p[2]) < BAND]), BAND, src)
    never(rows, "slope, its foot radius, back curve, chamfer lengths, width change height", "not printed", src, "scaled from the drawing")
    never(rows, "small edge chamfers", "no size", src, "left out")
    never(rows, "mass", f"{r['mass_g']} g", src, "not geometry")


def evaluate(part, measurement, faces, edges, threads=(), drawing=None):
    """faces and edges: one list per body, in the order of measurement['bodies']."""
    if drawing is None:
        from .catalogue import DRAWING as drawing
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    bodies = measurement.get("bodies", [])
    if part.design == "hnfjn-leveling-mount":
        leveling_rows(rows, part, bodies, faces, edges, list(threads), src)
    elif part.design == "hnfjn-door-caster":
        door_rows(rows, part, bodies, faces, edges, list(threads), drawing, src)
    else:
        anchor_rows(rows, part, bodies, faces, edges, src)
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    measured = run_measure(design, [{"command": "inspect.measure", "params": {}}], out, "compact-mounts")[0]
    names = [b["name"] for b in measured.get("bodies", [])]
    commands = [{"command": command, "params": {"body": name}} for name in names for command in ("model.faces", "model.edges")]
    replies = run_measure(design, commands + [{"command": "model.threads", "params": {}}], out, "compact-mounts-faces")
    faces = [_reply(replies[2 * i], "faces") for i in range(len(names))]
    edges = [_reply(replies[2 * i + 1], "edges") for i in range(len(names))]
    return evaluate(part, measured, faces, edges, _reply(replies[-1], "threads"))

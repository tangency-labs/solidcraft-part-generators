"""Spec check of an inserted bracket of the HBLBS5 family against MISUMI 2019 US pp.2704 and 2705, read from data/ on its own.

Frames. Blind, sheet metal and post-assembly brackets: the two legs run along +Y (base) and +Z (upright), their outer faces are
y = 0 and z = 0, and the width lies along X around x = 0. Free angle bracket: the mounting face is x = 0, the arms point to +X,
z = 0 is the bottom edge of the face and the pivot axis lies along Z.
Each body is compared with the complete list of its flat faces across X, Y and Z, its round faces, its threads and its box, so a
swapped letter, a feature on the wrong side or a mirrored part fails. Values the page does not print are shown as GAP rows.
"""
import math

from runtime.check import GAP, Rows, hole_cylinders, run_measure

TOL = .005
AXES = "XYZ"


def _planes(faces):
    """(axis, position) of every flat face that is square to an axis."""
    out = set()
    for face in faces:
        normal, center = face.get("plane_normal"), face.get("centroid")
        if normal and center:
            for axis in range(3):
                if abs(normal[axis]) > .99999:
                    out.add((axis, round(center[axis], 3) + 0.0))
    return out


def _rounds(faces):
    """(axis, first other coordinate, second other coordinate, radius) of every cylinder."""
    out = []
    for c in hole_cylinders(faces):
        axis = max(range(3), key=lambda i: abs(c["axis"][i]))
        out.append((axis, *(c["origin"][i] for i in range(3) if i != axis), c["radius"]))
    return out


def _near(a, b):
    return all(abs(p - q) <= TOL for p, q in zip(a, b))


def _blind(v):
    w, tw, t, deep, leg, far = v["width"] / 2, v["tongue_w"] / 2, v["thick"], v["tongue"], v["leg"], v["leg"] - v["flange_len"]
    along = [(0, "outer face"), (deep, "back face of the side flanges"), (t - deep, "front face of the side flanges"),
             (t, "inner face"), (far, "heel end of the side flanges"), (leg, "free end of the leg")]
    planes = [(0, -w, "left flange edge"), (0, -tw, "left side of the tongue"), (0, tw, "right side of the tongue"),
              (0, w, "right flange edge")]
    for axis, leg_name in ((1, "Y"), (2, "Z")):
        planes += [(axis, at, f"{name} ({leg_name})") for at, name in along]
    middle = t + v["fillet"]
    rounds = [(0, middle, middle, v["fillet"], "inner radius")]
    holes = [v["hole1"]] + ([v["hole1"] + v["pitch"]] if v["pitch"] else [])
    threads = []
    for at in holes:
        rounds += [(1, 0, at, v["tap_drill"] / 2, f"upright hole at {at:g}"), (2, 0, at, v["tap_drill"] / 2, f"base hole at {at:g}")]
        threads += [(f"upright M4 at {at:g}", (0, None, at), 1, 0, t), (f"base M4 at {at:g}", (0, at, None), 2, 0, t)]
    return {"Main": (planes, rounds, threads, ([-w, 0, 0], [w, leg, leg]))}


def _sheet(v):
    w, neck, t, leg = v["width"] / 2, v["neck_w"] / 2, v["thick"], v["leg"]
    planes = [(0, -w, "left edge"), (0, -neck, "left side of the neck"), (0, neck, "right side of the neck"), (0, w, "right edge")]
    for axis, leg_name in ((1, "Y"), (2, "Z")):
        planes += [(axis, at, f"{name} ({leg_name})") for at, name in
                   ((0, "outer face"), (t, "inner face"), (v["neck_len"], "end of the neck"), (leg, "free end of the leg"))]
    inner, outer, at = t + v["bend_in"], v["bend_out"], v["hole1"]
    rounds = [(0, inner, inner, v["bend_in"], "inner bend radius"), (0, outer, outer, v["bend_out"], "outer bend radius"),
              (1, 0, at, v["tap_drill"] / 2, "upright hole"), (2, 0, at, v["tap_drill"] / 2, "base hole")]
    threads = [("upright M4", (0, None, at), 1, 0, t), ("base M4", (0, at, None), 2, 0, t)]
    return {"Main": (planes, rounds, threads, ([-w, 0, 0], [w, leg, leg]))}


def _post(v):
    w, leg, far = v["width"] / 2, v["leg"], v["leg"] - v["end_len"]
    planes = [(0, -w, "left side"), (0, w, "right side")]
    for axis, leg_name in ((1, "Y"), (2, "Z")):
        planes += [(axis, at, f"{name} ({leg_name})") for at, name in
                   ((0, "outer face"), (v["end_t"], "inner face of the thin end"), (leg, "free end of the leg"))]
    # The two steps are alike; each face is named by the direction it looks across.
    planes += [(1, v["back"], "upright front of the middle block"), (2, v["mid_t"], "top of the middle block on the base"),
               (1, far, "end of the step on the base"), (2, far, "end of the step on the upright")]
    ci, cm, co = v["back"] + v["round_in"], v["mid_t"] + v["round_in"], v["round_out"]
    rounds = [(0, ci, cm, v["round_in"], "inner radius"), (0, co, co, co, "outer radius")]
    out = {"Main": (planes, rounds, [], ([-w, 0, 0], [w, leg, leg]))}
    for name, at in (("Nut A", v["nut_a"]), ("Nut B", v["nut_b"])):
        half, top, length, middle = v["nut_w"] / 2, v["nut_top_w"] / 2, v["nut_len"], v["nut_len"] / 2
        nut = [(0, at - half, "left side"), (0, at - top, "left side of the top"), (0, at + top, "right side of the top"),
               (0, at + half, "right side"), (1, 0, "one end"), (1, length, "other end"), (2, 0, "low face"),
               (2, v["nut_step"], "shoulders"), (2, v["nut_h"], "top face")]
        out[name] = (nut, [(2, at, middle, v["tap_drill"] / 2, "tap hole")], [("M4", (at, middle, None), 2, 0, v["nut_h"])],
                     ([at - half, 0, 0], [at + half, length, v["nut_h"]]))
    return out


def _pivot(v):
    half, height, plate, reach, pivot = v["plate_w"] / 2, v["plate_h"], v["plate_t"], v["reach"], v["pivot"]
    top = height - v["top_t"]
    low1 = top - v["gap"]
    low0 = low1 - v["low_t"]
    floor = low0 + v["wall"]
    open_w, gap, span = v["channel_w"] / 2, v["rib_gap"] / 2, v["rib_span"] / 2
    planes = [(0, -v["rib_h"], "outer face of the anti-spin boss"), (0, 0, "mounting face"), (0, v["cbore_from"], "counterbore floor"),
              (0, plate, "inner face of the plate"), (1, -half, "side -Y"), (1, half, "side +Y"), (1, -open_w, "opening side -Y"),
              (1, open_w, "opening side +Y"), (1, -span, "boss, outer side -Y"), (1, -gap, "boss gap -Y"), (1, gap, "boss gap +Y"),
              (1, span, "boss, outer side +Y"), (2, 0, "bottom of the plate"), (2, low0, "underside of the lower arm"),
              (2, floor, "top of the threaded wall"), (2, low1, "top of the lower arm"), (2, height - v["rib_len"], "lower end of the boss"),
              (2, top, "underside of the upper arm"), (2, height, "top face")]
    end = reach - v["end_r"]
    low_end = (reach - v["end_low_r"], low0 + v["end_low_r"])
    rounds = [(2, end, 0, v["end_r"], "round end of the arms"), (1, plate + v["gap_r"], top - v["gap_r"], v["gap_r"], "radius below the upper arm"),
              (1, low_end[0], low_end[1], v["end_low_r"], "radius at the end of the lower arm"), (0, 0, height / 2, v["bore_d"] / 2, "screw bore"),
              (0, 0, height / 2, v["cbore_d"] / 2, "counterbore"), (2, pivot, 0, v["pivot_hole_d"] / 2, "pivot hole"),
              (2, pivot, 0, v["tap_drill"] / 2, "tap hole")]
    return {"Main": (planes, rounds, [("pivot M4", (pivot, 0, None), 2, low0, floor)],
                     ([-v["rib_h"], -half, 0], [reach, half, height]))}


EXPECTED = {"hblbs-blind": _blind, "hblbs-sheet": _sheet, "hblbs-post": _post, "hblbs-pivot": _pivot}
SCALED = {"hblbs-blind": ("tongue", "fillet", "flange_len"), "hblbs-sheet": ("bend_out", "bend_in"),
          "hblbs-post": ("slant", "nut_low_w", "nut_chamfer"), "hblbs-pivot": ("sink_d", "pivot_hole_d", "wall", "channel_w")}


def _nudged(part):
    """The values with every scaled or chosen one moved a little, so the expected items that rest on them can be told apart."""
    v = dict(part.values)
    keys = SCALED[part.design] + ("tap_drill",) + (("thick",) if part.config == "long" else ())
    for key in keys:
        if key in v:
            v[key] = v[key] * 1.013 + .0071
    return v


def _unprinted(rows):
    """A match that rests on a scaled or chosen value is a gap, never a pass; a mismatch stays a failure."""
    ok, name, spec, got, tol, src, _ = rows.rows[-1]
    if ok:
        rows.rows[-1] = (GAP, name, spec, got, tol, src, "rests on a scaled or chosen value; never checked against a printed value")


def evaluate(part, measurement, faces, threads, edges=()):
    """faces: body name -> its model.faces; threads: model.threads; edges: model.edges of the body Main."""
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    v = part.values
    expected = EXPECTED[part.design](v)
    nudged = EXPECTED[part.design](_nudged(part))
    bodies = {b.get("name"): b for b in measurement.get("bodies", [])}
    rows.eq("closed bodies", sorted(expected), sorted(n for n, b in bodies.items() if b.get("closed")), src)
    used = 0
    for body, (planes, rounds, wanted, box) in expected.items():
        have = _planes(faces.get(body, []))
        for i, (axis, at, name) in enumerate(planes):
            rows.true(f"{body}: {name} at {AXES[axis]} = {at:g}", any(a == axis and abs(p - at) <= TOL for a, p in have), src)
            if nudged[body][0][i][1] != at:
                _unprinted(rows)
        extra = sorted(f"{AXES[a]}={p:g}" for a, p in have if not any(a == axis and abs(p - at) <= TOL for axis, at, _ in planes))
        rows.eq(f"{body}: no other flat face across an axis", "", ", ".join(extra), src)
        found = _rounds(faces.get(body, []))
        for i, (axis, first, second, radius, name) in enumerate(rounds):
            rows.true(f"{body}: {name}, radius {radius:g} along {AXES[axis]} at {first:g}, {second:g}",
                      any(f[0] == axis and _near(f[1:], (first, second, radius)) for f in found), src)
            if nudged[body][1][i][1:4] != (first, second, radius):
                _unprinted(rows)
        rows.eq(f"{body}: number of round faces", len(rounds), len(found), src)
        for i, (name, point, axis, start, stop) in enumerate(wanted):
            used += 1
            mine = [t for t in threads if abs(t["axis"][axis]) > .99999
                    and all(p is None or abs(t["axis_point"][i] - p) <= TOL for i, p in enumerate(point))
                    and start - TOL <= t["axis_point"][axis] + t["axis"][axis] * (t["start"] + t["end"]) / 2 <= stop + TOL]
            rows.eq(f"{body}: thread {name}", "M4", ", ".join(t.get("designation", "") for t in mine), src)
            reach = sorted(t["axis_point"][axis] + t["axis"][axis] * t[k] for t in mine[:1] for k in ("start", "end"))
            for end, want, label in ((0, start, "from"), (1, stop, "to")):
                rows.num(f"{body}: thread {name}, {label}", want, reach[end] if reach else None, .01, src)
                if nudged[body][2][i][3 + end] != want:
                    _unprinted(rows)
        got = bodies.get(body, {}).get("bbox", {})
        for label, key, want in (("lowest", "min", box[0]), ("highest", "max", box[1])):
            for axis in range(3):
                rows.num(f"{body}: {label} {AXES[axis]}", want[axis], got[key][axis] if got else None, .005, src)
    rows.eq("threads in the part", used, len(threads), src)
    if part.design == "hblbs-post":
        for body in ("Nut A", "Nut B"):
            at = v["nut_a" if body == "Nut A" else "nut_b"]
            for width, below, name in ((v["nut_w"], True, "wide sides below the shoulders"),
                                       (v["nut_top_w"], False, "narrow sides above the shoulders")):
                heights = [f["centroid"][2] for f in faces.get(body, []) if f.get("plane_normal") and abs(f["plane_normal"][0]) > .99999
                           and abs(abs(f["centroid"][0] - at) - width / 2) <= TOL]
                rows.true(f"{body}: {name}", heights and all((h < v["nut_step"]) == below for h in heights), src)
    if part.design == "hblbs-pivot":
        for x, diameter, name in ((0, v["bore_d"], "screw bore opens on the mounting face"),
                                  (v["plate_t"], v["cbore_d"], "counterbore opens on the inner face of the plate")):
            rows.true(f"Main: {name}", any(all(abs(p[0] - x) <= TOL and abs(math.hypot(p[1], p[2] - v["plate_h"] / 2) - diameter / 2) <= TOL
                                               for p in (e["start"], e["mid"], e["end"]))
                                           for e in edges if e.get("mid")), src)
    if part.design == "hblbs-pivot":
        circles = []
        for edge in edges:
            points = [edge.get(k) for k in ("start", "mid", "end")]
            if all(points) and all(abs(p[2] - v["plate_h"]) <= TOL for p in points):
                circles.append(all(abs(math.hypot(p[0] - v["pivot"], p[1]) - v["sink_d"] / 2) <= TOL for p in points))
        rows.true("Main: countersink mouth on the top face at the pivot", any(circles), src)
        _unprinted(rows)
    for key in SCALED[part.design]:
        note = "chosen, not on the page" if key == "channel_w" else "scaled from the drawing"
        rows.rows.append((GAP, key, f"{v[key]:g}", "-", "", src, note + "; never checked against a printed value"))
    rows.rows.append((GAP, "set screws, screws, nuts of the sets, tap drill", "-", "-", "", src, "not modeled or not printed"))
    return rows


def _reply(result, key):
    reply = result[0] if isinstance(result, list) else result
    return reply.get(key, [])


def check(part, design, out):
    names = list(EXPECTED[part.design](part.values))
    commands = [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}},
                {"command": "model.edges", "params": {"body": "Main"}}]
    commands += [{"command": "model.faces", "params": {"body": n}} for n in names]
    result = run_measure(design, commands, out, "hblbs-bracket")
    faces = {n: _reply(result[3 + i], "faces") for i, n in enumerate(names)}
    return evaluate(part, result[0], faces, _reply(result[1], "threads"), _reply(result[2], "edges"))

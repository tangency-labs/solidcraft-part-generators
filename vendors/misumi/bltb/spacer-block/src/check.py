"""Spec check of an inserted MISUMI spacer block against 2019 US p.2228, read from data/ on its own (never the design's tables).

The block stands as the front view draws it: A along X from x = 0 (left), T along Y with the middle of the thickness at y = 0, B up along Z from
z = 0, the lower end face (datum A of the page), to z = B, the upper one. The holes run along Z, X from each side face and T/2 from the wide
faces. NC leaves the taps of the upper end face, as the small figure of the alteration draws it.
Checked: one closed body; A, B and T with the place of every face; the two hole centers; on each end face, whether the hole opens there; the
floor of each blind bore at the thread depth; N of the through holes; the threads with size, start and end. The tap drill is not printed.
"""
import math

from runtime.check import GAP, Rows, run_measure

TOL = .002
SIDES = (("left hole", 0), ("right hole", 1))


def circles(edges):
    """((x, y), z, radius) of every full circle in a plane across Z."""
    out = []
    for edge in edges:
        a, b, c = (edge.get(k) for k in ("start", "mid", "end"))
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in (a, b, c)):
            continue
        if math.dist(a, c) > TOL or math.dist(a, b) < TOL or abs(a[2] - b[2]) > TOL:
            continue
        out.append((((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), (a[2] + b[2]) / 2, math.dist(a, b) / 2))
    return out


def bores(faces):
    """((x, y), radius) of every cylinder face along Z."""
    return [((c["origin"][0], c["origin"][1]), c["radius"]) for c in (f.get("cylinder") for f in faces) if c and abs(c["axis"][2]) > .999999]


def placed(threads):
    """(x, y, low z, high z, designation) of every thread along Z."""
    out = []
    for t in threads:
        if abs(t["axis"][2]) < .999999:
            continue
        low, high = sorted(t["axis_point"][2] + t["axis"][2] * t[k] for k in ("start", "end"))
        out.append((t["axis_point"][0], t["axis_point"][1], low, high, t.get("designation")))
    return out


def stations(part):
    """The heights at which each hole has an edge: its openings and, for a blind bore, its floor."""
    if not part.tapped or part.open:
        return [0.0, part.b]
    if part.one_side:
        return [part.b - part.thread_depth, part.b]
    return [0.0, part.thread_depth, part.b - part.thread_depth, part.b]


def spans(part):
    """(name, low z, high z) of the threads in each hole."""
    if not part.tapped:
        return []
    if part.open == "taps":
        return [("thread from face to face", 0.0, part.b)]
    upper = ("upper thread", part.b - part.thread_depth, part.b)
    return [upper] if part.one_side else [("lower thread", 0.0, part.thread_depth), upper]


def evaluate(part, bodies, faces, edges, threads):
    rows = Rows()
    src = f"{part.source} 2019 US p.{part.page}"
    rows.eq("one closed body", 1, len(bodies) if bodies and all(b.get("closed") for b in bodies) else 0, src)
    box = bodies[0].get("bbox", {}) if len(bodies) == 1 else {}
    lo, hi = box.get("min") or [None] * 3, box.get("max") or [None] * 3
    for name, want, got in (("left side face at x = 0", 0, lo[0]), ("A, right side face", part.a, hi[0]), ("T/2, front face", -part.t / 2, lo[1]),
                            ("T/2, rear face", part.t / 2, hi[1]), ("lower end face at z = 0", 0, lo[2]), ("B, upper end face", part.b, hi[2])):
        rows.num(name, want, got, TOL, src)

    walls, rings, found = bores(faces), circles(edges), placed(threads)
    centers = {(round(x, 2) + 0.0, round(y, 2) + 0.0) for (x, y), _ in walls}
    rows.eq("hole centers", 2, len(centers), src)
    for name, right in SIDES:
        at = (part.a - part.x if right else part.x, 0.0)
        near = lambda x, y: math.hypot(x - at[0], y - at[1]) < TOL
        radii = [r for c, r in walls if near(*c)]
        rows.true(f"{name}: X {part.x:g} mm from the {'right' if right else 'left'} side face, T/2 from the wide faces", radii, src)
        heights = sorted({round(z, 3) + 0.0 for c, z, _ in rings if near(*c)})
        rows.eq(f"{name}: edges at z", spelled(stations(part)), spelled(heights), src, _words(part))
        if part.tapped:
            fits = radii and all(.375 * part.hole < r < .5 * part.hole - TOL for r in radii)
            rows.true(f"{name}: bore for M{part.hole:g}, smaller than the thread", fits, src)
        else:
            rows.num(f"{name}: N", part.hole, 2 * max(radii) if radii and max(radii) - min(radii) < TOL else None, TOL, src)
        here = sorted((t for t in found if near(t[0], t[1])), key=lambda t: t[2])
        wanted = spans(part)
        rows.eq(f"{name}: threads", len(wanted), len(here), src)
        for index, (label, low, high) in enumerate(wanted):
            seen = here[index] if index < len(here) else (None,) * 5
            rows.eq(f"{name}, {label}: size", f"M{part.hole:g}", seen[4], src)
            rows.num(f"{name}, {label}: from z", low, seen[2], .01, src)
            rows.num(f"{name}, {label}: to z", high, seen[3], .01, src)
    rows.eq("threads of the block", 2 * len(spans(part)), len(threads), src)
    for name in _left_out(part):
        rows.rows.append((GAP, name, "not printed", "-", "", src, "never checked"))
    for name, value in (("parallelism of the end faces", "0.02"), ("material", part.material)):
        rows.rows.append((GAP, name, value, "-", "", src, "not geometry; never checked"))
    return rows


def spelled(heights):
    return ", ".join(f"{z + 0.0:.3f}" for z in heights)


def _words(part):
    if not part.tapped:
        return "open on both end faces"
    if part.open == "taps":
        return "the taps go through"
    if part.open == "pilots":
        return "only the tap pilots go through"
    return "taps in the upper end face only" if part.one_side else "a blind tap in each end face"


def _left_out(part):
    if not part.tapped:
        return []
    return ["tap drill diameter"] if part.open else ["tap drill diameter", "drill beyond the thread depth, and its point"]


def check(part, design, out):
    result = run_measure(design, [{"command": "inspect.measure", "params": {}}, {"command": "model.threads", "params": {}}], out, "spacer-block")
    bodies = result[0].get("bodies", [])
    commands = [{"command": command, "params": {"body": body["name"]}} for body in bodies for command in ("model.faces", "model.edges")]
    geometry = run_measure(design, commands, out, "spacer-block-geometry") if commands else []
    return evaluate(part, bodies, [f for reply in geometry for f in reply.get("faces", [])],
                    [e for reply in geometry for e in reply.get("edges", [])], result[1].get("threads", []))

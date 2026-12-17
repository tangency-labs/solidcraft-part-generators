"""runtime.proof.section: exact section properties of a planar face from model.edges (lines and three-point arcs).

Every expected value is a closed form or an independent shoelace and circular-segment calculation written out here; nothing is
read back from section.py. Faces are built in the plane x = 0 unless a test says otherwise, with (u, v) = (y, z).
"""
import math, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from runtime.proof.section import properties, face_edges, loops, Edge

PI = math.pi
REL = 1e-9


# ---- building SolidCraft-shaped edge replies --------------------------------------------------------------------------------

def P(u, v, plane="x", at=0.0):
    """A 3D point whose section coordinates are (u, v) on the given plane."""
    p = [0.0, 0.0, 0.0]
    k, i, j = {"x": (0, 1, 2), "y": (1, 2, 0), "z": (2, 0, 1)}[plane]
    p[k], p[i], p[j] = at, u, v
    return p


def line(a, b, **kw):
    return {"start": P(*a, **kw), "end": P(*b, **kw), "mid": P(*[(x + y) / 2 for x, y in zip(a, b)], **kw),
            "length": math.dist(a, b), "index": 0}


def arc(c, r, t0, sweep, **kw):
    """An arc about centre c, from angle t0 through a signed sweep (radians); length from r * |sweep|, not from section.py."""
    at = lambda t: (c[0] + r * math.cos(t), c[1] + r * math.sin(t))
    return {"start": P(*at(t0), **kw), "end": P(*at(t0 + sweep), **kw), "mid": P(*at(t0 + sweep / 2), **kw),
            "length": r * abs(sweep), "index": 0}


def circle(c, r, **kw):
    a, m = (c[0] + r, c[1]), (c[0] - r, c[1])
    return {"start": P(*a, **kw), "end": P(*a, **kw), "mid": P(*m, **kw), "length": 2 * PI * r, "index": 0}


def poly(pts, **kw):
    return [line(pts[k], pts[(k + 1) % len(pts)], **kw) for k in range(len(pts))]


def reply(*groups):
    es = []
    for g in groups:
        es += g if isinstance(g, list) else [g]
    for n, e in enumerate(es):
        e["index"] = n
    return {"edges": es}


def rect_pts(u0, v0, w, h):
    return [(u0, v0), (u0 + w, v0), (u0 + w, v0 + h), (u0, v0 + h)]


class Case(unittest.TestCase):
    def close(self, got, want, rel=REL, what=""):
        self.assertLessEqual(abs(got - want), rel * max(abs(want), 1e-300), f"{what}: got {got!r}, want {want!r}")

    def check(self, p, area, centroid, Iu, Iv, rel=REL):
        self.close(p["area"], area, rel, "area")
        for g, w, n in zip(p["centroid"], centroid, "uv"):
            self.assertLessEqual(abs(g - w), rel * max(abs(area) ** 0.5, 1), f"centroid {n}: {g!r} vs {w!r}")
        self.close(p["Iu"], Iu, rel, "Iu")
        self.close(p["Iv"], Iv, rel, "Iv")


class Rectangle(Case):
    def test_rectangle(self):
        w, h = 30.0, 12.0
        p = properties(reply(poly(rect_pts(0, 0, w, h))))
        self.check(p, w * h, (w / 2, h / 2), w * h ** 3 / 12, h * w ** 3 / 12)
        self.close(p["Zu"], w * h ** 3 / 12 / (h / 2), what="Zu")
        self.close(p["Zv"], h * w ** 3 / 12 / (w / 2), what="Zv")
        self.assertEqual(p["bbox"], [0, w, 0, h])
        self.assertEqual((p["lines"], p["arcs"], p["radii"]), (4, 0, {}))
        self.assertEqual(p["plane"], "x = 0")

    def test_off_origin_centroid_uses_parallel_axis(self):
        # Moments are taken about the centroid however far the shape sits from the origin.
        w, h = 20.0, 8.0
        for u0, v0 in [(10, -7), (-250, 400), (1000, 1000)]:
            p = properties(reply(poly(rect_pts(u0, v0, w, h))))
            self.check(p, w * h, (u0 + w / 2, v0 + h / 2), w * h ** 3 / 12, h * w ** 3 / 12, rel=1e-8)
            self.close(p["Zu"], w * h ** 2 / 6, 1e-8, "Zu")

    def test_reversed_loop_gives_the_same_section(self):
        pts = rect_pts(3, 4, 30, 12)
        ccw = properties(reply(poly(pts)))
        cw = properties(reply(poly(pts[::-1])))
        for k in ("area", "centroid", "Iu", "Iv", "Zu", "Zv", "bbox"):
            self.assertEqual(ccw[k], cw[k], k)
        # the loops handed to the drawing are counter-clockwise either way
        a = sum(e.a[0] * e.b[1] - e.b[0] * e.a[1] for e in cw["loops"][0])
        self.assertGreater(a, 0)

    def test_edges_in_any_order_and_direction(self):
        es = poly(rect_pts(0, 0, 30, 12))
        flipped = [dict(es[1], start=es[1]["end"], end=es[1]["start"]), es[3], es[0], es[2]]
        p = properties(reply(flipped))
        self.check(p, 360, (15, 6), 30 * 12 ** 3 / 12, 12 * 30 ** 3 / 12)

    def test_other_planes_use_their_own_axes(self):
        # y -> (z, x) and z -> (x, y); a plane not at zero.
        w, h = 30.0, 12.0
        for plane in "xyz":
            p = properties(reply(poly(rect_pts(0, 0, w, h), plane=plane, at=5.0)), plane, 5.0)
            self.check(p, w * h, (w / 2, h / 2), w * h ** 3 / 12, h * w ** 3 / 12)
            self.assertEqual(p["plane"], f"{plane} = 5")

    def test_edges_off_the_plane_are_ignored(self):
        es = poly(rect_pts(0, 0, 30, 12)) + poly(rect_pts(0, 0, 50, 50), at=100.0)
        p = properties(reply(es))
        self.close(p["area"], 360)


class CurvedFaces(Case):
    def test_rectangle_with_centred_round_hole(self):
        w, h, r = 40.0, 30.0, 6.0
        p = properties(reply(poly(rect_pts(0, 0, w, h)), circle((w / 2, h / 2), r)))
        hole = PI * r ** 4 / 4
        self.check(p, w * h - PI * r * r, (w / 2, h / 2), w * h ** 3 / 12 - hole, h * w ** 3 / 12 - hole)
        self.assertEqual((p["lines"], p["arcs"], p["radii"]), (4, 1, {"6": 1}))
        self.assertEqual(len(p["loops"]), 2)

    def test_hole_off_centre_shifts_the_centroid(self):
        w, h, r, cu, cv = 40.0, 30.0, 5.0, 10.0, 8.0
        p = properties(reply(poly(rect_pts(0, 0, w, h)), circle((cu, cv), r)))
        Ar, Ah = w * h, PI * r * r
        A = Ar - Ah
        uc, vc = (Ar * w / 2 - Ah * cu) / A, (Ar * h / 2 - Ah * cv) / A
        Ixx = Ar * (h * h / 12 + (h / 2 - vc) ** 2) - Ah * (r * r / 4 + (cv - vc) ** 2)
        Iyy = Ar * (w * w / 12 + (w / 2 - uc) ** 2) - Ah * (r * r / 4 + (cu - uc) ** 2)
        self.check(p, A, (uc, vc), Ixx, Iyy)

    def test_annulus(self):
        ro, ri, c = 20.0, 12.0, (7.0, -3.0)
        p = properties(reply(circle(c, ro), circle(c, ri)))
        I = PI * (ro ** 4 - ri ** 4) / 4
        self.check(p, PI * (ro ** 2 - ri ** 2), c, I, I)
        self.close(p["Zu"], I / ro, what="Zu")
        self.assertEqual(p["radii"], {"12": 1, "20": 1})

    def test_solid_disc(self):
        r = 9.0
        p = properties(reply(circle((0, 0), r)))
        self.check(p, PI * r * r, (0, 0), PI * r ** 4 / 4, PI * r ** 4 / 4)

    def test_quarter_disc(self):
        # quarter round with its corner at the origin: legs along +u and +v
        r = 15.0
        p = properties(reply(line((0, 0), (r, 0)), arc((0, 0), r, 0, PI / 2), line((0, r), (0, 0))))
        c = 4 * r / (3 * PI)
        I = (PI / 16 - 4 / (9 * PI)) * r ** 4
        self.check(p, PI * r * r / 4, (c, c), I, I)
        self.assertEqual((p["lines"], p["arcs"]), (2, 1))

    def test_square_with_one_rounded_corner(self):
        s, r = 20.0, 5.0
        # corner (s, s) rounded: arc centre (s - r, s - r), from (s, s - r) to (s - r, s)
        pts = [line((0, 0), (s, 0)), line((s, 0), (s, s - r)), arc((s - r, s - r), r, 0, PI / 2),
               line((s - r, s), (0, s)), line((0, s), (0, 0))]
        p = properties(reply(pts))
        # square minus the r x r corner block plus the quarter disc, about the origin
        Aq, cq = PI * r * r / 4, 4 * r / (3 * PI)
        Iq = (PI / 16 - 4 / (9 * PI)) * r ** 4
        blocks = [(s * s, s / 2, s / 2, s ** 4 / 12), (-r * r, s - r / 2, s - r / 2, -r ** 4 / 12),
                  (Aq, s - r + cq, s - r + cq, Iq)]
        A = sum(b[0] for b in blocks)
        uc = sum(b[0] * b[1] for b in blocks) / A
        vc = sum(b[0] * b[2] for b in blocks) / A
        I = sum(b[3] + b[0] * (b[2] - vc) ** 2 for b in blocks)
        Iv = sum(b[3] + b[0] * (b[1] - uc) ** 2 for b in blocks)
        self.check(p, A, (uc, vc), I, Iv)

    def test_arc_middle_point_picks_the_long_way_round(self):
        # three-quarter disc: the arc from 45 deg to 315 deg through 180 deg, closed by two radii. The same end points with
        # the middle on the right-hand side give the remaining quarter, so only the middle point decides.
        r = 10.0
        t = PI / 4
        end0, end1 = (r * math.cos(t), r * math.sin(t)), (r * math.cos(-t), r * math.sin(-t))
        major = reply(arc((0, 0), r, t, 3 * PI / 2), line(end1, (0, 0)), line((0, 0), end0))
        p = properties(major)
        al = 3 * PI / 4                                    # half angle of the sector
        uc = -2 * r * math.sin(al) / (3 * al)              # centroid lies towards the bisector (the -u axis)
        A = r * r * al
        Iu = r ** 4 / 8 * (2 * al - math.sin(2 * al))      # integral v^2 about the centre; vc = 0
        Iv = r ** 4 / 8 * (2 * al + math.sin(2 * al)) - A * uc * uc
        self.check(p, A, (uc, 0), Iu, Iv)
        self.assertEqual(p["arcs"], 1)

        minor = reply(arc((0, 0), r, -t, PI / 2), line(end0, (0, 0)), line((0, 0), end1))
        q = properties(minor)
        self.close(q["area"], r * r * PI / 4)
        self.close(p["area"] + q["area"], PI * r * r)

    def test_arc_sweeping_clockwise(self):
        # the same quarter disc with its arc reported from the other end (90 deg down to 0 deg)
        r = 15.0
        p = properties(reply(line((0, 0), (r, 0)), arc((0, 0), r, PI / 2, -PI / 2), line((0, r), (0, 0))))
        c = 4 * r / (3 * PI)
        I = (PI / 16 - 4 / (9 * PI)) * r ** 4
        self.check(p, PI * r * r / 4, (c, c), I, I)


class Composite(Case):
    def test_l_section(self):
        # 40 x 30 L, 6 thick: legs along +u (40) and +v (30)
        a, b, t = 40.0, 30.0, 6.0
        p = properties(reply(poly([(0, 0), (a, 0), (a, t), (t, t), (t, b), (0, b)])))
        parts = [(a * t, a / 2, t / 2, a, t), ((b - t) * t, t / 2, t + (b - t) / 2, t, b - t)]
        A = sum(x[0] for x in parts)
        uc = sum(x[0] * x[1] for x in parts) / A
        vc = sum(x[0] * x[2] for x in parts) / A
        Iu = sum(x[3] * x[4] ** 3 / 12 + x[0] * (x[2] - vc) ** 2 for x in parts)
        Iv = sum(x[4] * x[3] ** 3 / 12 + x[0] * (x[1] - uc) ** 2 for x in parts)
        self.check(p, A, (uc, vc), Iu, Iv)
        self.close(p["Zu"], Iu / max(b - vc, vc), what="Zu")
        self.close(p["Zv"], Iv / max(a - uc, uc), what="Zv")

    def test_profile_with_slot_and_rounds(self):
        # 40 x 20 block, a 16-wide, 8-deep slot in the top whose floor is a round cut into the material (sagitta 2), and a round
        # on the bottom face (chord 10..30, sagitta 3). Reference: shoelace on the polygon of chords, plus or minus
        # circular segments (sector minus triangle), all taken about the origin.
        sag_b, sag_s = 3.0, 2.0
        def segment(c0, c1, y, sag):
            """Area and moments about the origin of the segment below the horizontal chord (c0..c1 at height y), depth sag."""
            ch = c1 - c0; r = (ch * ch / 4 + sag * sag) / (2 * sag); al = math.asin(ch / (2 * r))
            h, w = r * math.cos(al), ch / 2
            A = r * r * al - w * h
            along = r ** 4 / 8 * (2 * al + math.sin(2 * al)) - w * h ** 3 / 2        # integral of d^2, d down from the centre
            perp = r ** 4 / 8 * (2 * al - math.sin(2 * al)) - w ** 3 * h / 6
            cx, cy = (c0 + c1) / 2, y + (r - sag)                                    # circle centre, above the chord
            dc = 4 * r * math.sin(al) ** 3 / (3 * (2 * al - math.sin(2 * al)))        # centroid below the centre
            # integral of (y)^2 about the origin: along + 2 cy * (-A dc) + A cy^2 ; x: perp + A cx^2
            return A, A * cx, A * (cy - dc), perp + A * cx * cx, along - 2 * cy * A * dc + A * cy * cy
        P0 = [(0, 0), (40, 0), (40, 20), (28, 20), (28, 12), (12, 12), (12, 20), (0, 20)]
        A = Su = Sv = Iuu = Ivv = 0.0
        for k in range(len(P0)):                                                      # shoelace + polygon moments
            (x0, y0), (x1, y1) = P0[k], P0[(k + 1) % len(P0)]; cr = x0 * y1 - x1 * y0
            A += cr / 2; Su += cr * (x0 + x1) / 6; Sv += cr * (y0 + y1) / 6
            Iuu += cr * (x0 * x0 + x0 * x1 + x1 * x1) / 12; Ivv += cr * (y0 * y0 + y0 * y1 + y1 * y1) / 12
        for sign, seg in ((1, segment(10, 30, 0, sag_b)), (-1, segment(12, 28, 12, sag_s))):
            A += sign * seg[0]; Su += sign * seg[1]; Sv += sign * seg[2]; Iuu += sign * seg[3]; Ivv += sign * seg[4]
        uc, vc = Su / A, Sv / A
        want = (A, (uc, vc), Ivv - A * vc * vc, Iuu - A * uc * uc)

        def chord_arc(c0, c1, y, sag):
            r = ((c1 - c0) ** 2 / 4 + sag * sag) / (2 * sag); al = math.asin((c1 - c0) / (2 * r))
            return arc(((c0 + c1) / 2, y + r - sag), r, 1.5 * PI - al if c0 < c1 else 1.5 * PI + al, 2 * al if c0 < c1 else -2 * al)
        es = [line((0, 0), (10, 0)), chord_arc(10, 30, 0, sag_b), line((30, 0), (40, 0)), line((40, 0), (40, 20)),
              line((40, 20), (28, 20)), line((28, 20), (28, 12)), chord_arc(28, 12, 12, sag_s), line((12, 12), (12, 20)),
              line((12, 20), (0, 20)), line((0, 20), (0, 0))]
        p = properties(reply(es))
        self.check(p, *want)
        self.assertEqual((p["lines"], p["arcs"]), (8, 2))
        self.assertEqual(sorted(p["radii"]), sorted({f"{(100 + 9) / 6:g}": 1, f"{(64 + 4) / 4:g}": 1}))


class EdgeChecks(Case):
    def test_arc_length_must_match_solidcrafts(self):
        es = reply(line((0, 0), (10, 0)), arc((0, 0), 10, 0, PI / 2), line((0, 10), (0, 0)))
        es["edges"][1]["length"] *= 1.001
        with self.assertRaisesRegex(ValueError, "not a line or a circular arc"):
            properties(es)

    def test_arc_length_within_tolerance_is_accepted(self):
        es = reply(line((0, 0), (10, 0)), arc((0, 0), 10, 0, PI / 2), line((0, 10), (0, 0)))
        es["edges"][1]["length"] *= 1 + 1e-9
        self.close(properties(es)["area"], PI * 100 / 4)

    def test_line_with_a_wrong_length_is_refused(self):
        # A straight edge whose reported length disagrees with its end points is neither a line nor an arc (its middle point is
        # collinear, so no circle passes through the three points). It is refused with the same ValueError as an arc with a
        # wrong length, naming the edge, not a ZeroDivisionError.
        es = reply(poly(rect_pts(0, 0, 10, 5)))
        es["edges"][0]["length"] = 11.0
        es["edges"][0]["name"] = "side1"
        with self.assertRaisesRegex(ValueError, "side1.*not a line or a circular arc"):
            properties(es)

    def test_error_names_the_edge(self):
        es = reply(line((0, 0), (10, 0)), arc((0, 0), 10, 0, PI / 2), line((0, 10), (0, 0)))
        es["edges"][1]["length"] = 99.0
        es["edges"][1]["name"] = "round1"
        with self.assertRaisesRegex(ValueError, "round1"):
            properties(es)

    def test_circle_length_is_checked_too(self):
        c = circle((0, 0), 5)
        c["length"] = 31.0
        with self.assertRaises(ValueError):
            properties(reply(c))

    def test_edge_length_matches_geometry(self):
        self.close(Edge((0, 0), (3, 4)).length(), 5)
        self.close(Edge((10, 0), (0, 10), (10 * math.cos(PI / 4), 10 * math.sin(PI / 4))).length(), 10 * PI / 2)
        self.close(Edge((10, 0), (0, 10), (-10 * math.cos(PI / 4), -10 * math.sin(PI / 4))).length(), 10 * 3 * PI / 2)

    def test_no_edges_in_the_plane(self):
        with self.assertRaisesRegex(ValueError, "no edges in the plane"):
            properties(reply(poly(rect_pts(0, 0, 5, 5), at=3.0)), "x", 0.0)

    def test_face_edges_tolerance(self):
        es = reply(poly(rect_pts(0, 0, 5, 5), at=5e-7))
        self.assertEqual(len(face_edges(es)), 4)
        with self.assertRaises(ValueError):
            face_edges(reply(poly(rect_pts(0, 0, 5, 5), at=5e-6)))


class OpenLoops(Case):
    # Current behaviour, documented: a face whose edges do not close is refused with a ValueError, never integrated as if closed.
    def test_open_polyline_is_refused(self):
        es = reply(line((0, 0), (10, 0)), line((10, 0), (10, 5)), line((10, 5), (0, 5)))     # fourth side missing
        with self.assertRaisesRegex(ValueError, "do not close into loops"):
            properties(es)

    def test_single_line_is_refused(self):
        with self.assertRaisesRegex(ValueError, "do not close"):
            properties(reply(line((0, 0), (10, 0))))

    def test_gap_larger_than_tolerance_is_refused(self):
        es = reply(poly(rect_pts(0, 0, 10, 5)))
        es["edges"][3]["end"] = P(0, 1e-5)
        es["edges"][3]["length"] = math.dist((0, 5), (0, 1e-5))
        with self.assertRaisesRegex(ValueError, "do not close"):
            properties(es)

    def test_gap_within_tolerance_closes(self):
        es = reply(poly(rect_pts(0, 0, 10, 5)))
        es["edges"][3]["end"] = P(0, 5e-8)
        es["edges"][3]["length"] = math.dist((0, 5), (0, 5e-8))
        self.close(properties(es)["area"], 50, 1e-6)

    def test_open_hole_is_refused_even_when_the_outer_loop_closes(self):
        es = reply(poly(rect_pts(0, 0, 40, 30)), line((10, 10), (20, 10)), line((20, 10), (20, 20)))
        with self.assertRaisesRegex(ValueError, "do not close"):
            properties(es)

    def test_loops_groups_edges(self):
        es = face_edges(reply(poly(rect_pts(0, 0, 40, 30)), poly(rect_pts(10, 10, 5, 5))))
        self.assertEqual(sorted(len(l) for l in loops(es)), [4, 4])


class BoundingBox(unittest.TestCase):
    def slit_ring(self, ro=20.0, ri=10.0, w=1.58):
        """A slit collar's end face: outer and bore arcs broken by a slit at the bottom, in one loop."""
        ao, ai = math.asin(w / 2 / ro), math.asin(w / 2 / ri)
        t0o, t0i = -PI / 2 + ao, -PI / 2 + ai
        at = lambda r, t: (r * math.cos(t), r * math.sin(t))
        return reply(arc((0, 0), ro, t0o, 2 * PI - 2 * ao), line(at(ro, -PI / 2 - ao), at(ri, -PI / 2 - ai)),
                     arc((0, 0), ri, -PI / 2 - ai, -(2 * PI - 2 * ai)), line(at(ri, t0i), at(ro, t0o)))

    def test_long_arc_reaches_its_true_extent(self):
        # A slit collar of D1 = 40: sampling its outer arc at nine points gave a width of 38.42.
        p = properties(self.slit_ring())
        u0, u1, v0, v1 = p["bbox"]
        self.assertAlmostEqual(u1 - u0, 40.0, places=9)
        self.assertAlmostEqual(v1, 20.0, places=9)
        self.assertAlmostEqual(v0, -math.sqrt(20.0 ** 2 - 0.79 ** 2), places=9)

    def test_arc_extremes_stay_inside_its_sweep(self):
        # A quarter arc from 10 to 80 degrees passes no axis: its box is set by its ends alone.
        r, t0, sw = 5.0, math.radians(10), math.radians(70)
        e = Edge(*[(r * math.cos(t), r * math.sin(t)) for t in (t0, t0 + sw, t0 + sw / 2)][:2],
                 m=(r * math.cos(t0 + sw / 2), r * math.sin(t0 + sw / 2)))
        us = [p[0] for p in e.extremes()]; vs = [p[1] for p in e.extremes()]
        self.assertAlmostEqual(max(us), r * math.cos(t0), places=12)
        self.assertAlmostEqual(max(vs), r * math.sin(t0 + sw), places=12)

    def test_arc_through_an_axis_adds_that_extreme(self):
        r = 5.0
        e = Edge((r * math.cos(-0.3), r * math.sin(-0.3)), (r * math.cos(0.3), r * math.sin(0.3)), m=(r, 0.0))
        self.assertAlmostEqual(max(p[0] for p in e.extremes()), r, places=12)
        self.assertAlmostEqual(e.reversed().extremes()[0][0], r * math.cos(0.3), places=12)
        self.assertAlmostEqual(max(p[0] for p in e.reversed().extremes()), r, places=12)


if __name__ == "__main__":
    unittest.main()

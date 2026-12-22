"""CALCULATED replies of model.faces, model.edges and model.threads for the proof tests of three MISUMI families. SolidCraft did not make them.

Each function takes the place of every face as a number of its own, with the printed catalog value as the default, so a test can move one
face and leave the others. Shapes follow the reply format of the recorded files in tests/fixtures. The real replies come from CI
(.github/workflows/proof-build.yml).
"""
import math


class Calculated:
    def __init__(self):
        self.faces, self.edges = [], []

    def replies(self):
        return {"faces": self.faces}, {"edges": self.edges}

    def plane(self, axis, sign, *centroid):
        normal = [0.0, 0.0, 0.0]
        normal[axis] = float(sign)
        self.faces.append({"plane_normal": normal, "centroid": list(centroid), "surface_type": "plane"})

    def wall(self, axis, center, r, a, b):
        """A cylinder wall from a to b along the axis, without its edges."""
        middle, direction = list(center), [0.0, 0.0, 0.0]
        middle[axis], direction[axis] = (a + b) / 2, 1.0
        self.faces.append({"plane_normal": None, "centroid": middle, "surface_type": "cylinder",
                           "cylinder": {"axis": direction, "origin": list(center), "radius": r}})

    def cone(self, axis, center, a, b):
        middle = list(center)
        middle[axis] = (a + b) / 2
        self.faces.append({"plane_normal": None, "centroid": middle, "surface_type": "cone"})

    def circle(self, axis, center, r, at, first=0.0, sweep=2 * math.pi):
        i, j = [k for k in range(3) if k != axis]
        points = []
        for t in (0, .5, 1):
            p = list(center)
            p[axis] = at
            p[i] += r * math.cos(first + sweep * t)
            p[j] += r * math.sin(first + sweep * t)
            points.append(p)
        if sweep == 2 * math.pi:
            points[2] = list(points[0])
        self.edges.append({"index": len(self.edges), "start": points[0], "mid": points[1], "end": points[2], "length": r * abs(sweep)})

    def line(self, a, b):
        self.edges.append({"index": len(self.edges), "start": list(a), "mid": [(p + q) / 2 for p, q in zip(a, b)], "end": list(b), "length": math.dist(a, b)})


def flat_shaft(x0=0, x1=60, d=5, first=.5, last=59.5, disc0=4, disc1=4, start=1, stop=21, flat=2):
    """SFR5-60-FC1-G20: end faces x0 and x1, cylinder d from first to last, end face diameters disc0 and disc1, flat at y = flat."""
    c, o, r = Calculated(), (0, 0, 0), d / 2
    c.plane(0, -1, x0, 0, 0)
    c.plane(0, 1, x1, 0, 0)
    c.circle(0, o, disc0 / 2, x0)
    c.circle(0, o, disc1 / 2, x1)
    c.cone(0, o, x0, first)
    c.cone(0, o, last, x1)
    c.wall(0, o, r, first, last)
    c.circle(0, o, r, first)
    c.circle(0, o, r, last)
    half, away = math.sqrt(r * r - flat * flat), math.acos(flat / r)
    c.plane(1, 1, (start + stop) / 2, flat, 0)
    for x, sign in ((start, 1), (stop, -1)):
        c.plane(0, sign, x, (flat + r) / 2, 0)
        c.circle(0, o, r, x, -away, 2 * away)
        c.line((x, flat, -half), (x, flat, half))
    for z in (-half, half):
        c.line((start, flat, z), (stop, flat, z))
    faces, edges = c.replies()
    return {"faces": faces, "edges": edges}


def stepped_shaft(x0=-44, shoulder=0, x1=60, p=11, d=35, bore_m=6.8, bore_n=17.5, end_m=-24, end_n=10, thread_m=-28, thread_n=20, size_m=8, size_n=20,
                  p_end=None, d_start=None, d_end=None):
    """SFAA35-60-F44-P11-M8-N20: faces across the shaft at x0, shoulder and x1; bores to end_m and end_n, full threads to thread_m and thread_n.
    p_end, d_start and d_end end the step's and start and end the long section's cylinder off the face, as a corner radius or a chamfer would."""
    c, o = Calculated(), (0, 0, 0)
    p_end, d_start, d_end = (at if v is None else v for v, at in ((p_end, shoulder), (d_start, shoulder), (d_end, x1)))
    for x, sign in ((x0, -1), (shoulder, -1), (x1, 1), (end_m, -1), (end_n, 1)):
        c.plane(0, sign, x, 0, 0)
    for diameter, a, b in ((p, x0, p_end), (d, d_start, d_end), (bore_m, x0, end_m), (bore_n, end_n, x1)):
        c.wall(0, o, diameter / 2, a, b)
        for x in (a, b):
            c.circle(0, o, diameter / 2, x)
    for x, diameter in ((shoulder, d), (x1, d)):
        if all(abs(x - v) > 1e-9 for v in (d_start, d_end)):
            c.circle(0, o, diameter / 2 - .2, x)
    faces, edges = c.replies()
    threads = [{"designation": f"M{size_m}", "axis": [1.0, 0.0, 0.0], "axis_point": [x0, 0.0, 0.0], "start": 0.0, "end": thread_m - x0},
               {"designation": f"M{size_n}", "axis": [-1.0, 0.0, 0.0], "axis_point": [x1, 0.0, 0.0], "start": 0.0, "end": x1 - thread_n}]
    return {"faces": faces, "edges": edges, "records": {"threads": {"threads": threads}}}


def l_shaped_housing(foot=-12, front=0, seat=2, ring=10, ring_far=11, back=15, bottom=0, foot_top=10, top=47, left=-19, right=19, dh=22, D=26, groove=27,
                     seat_y=0, seat_z=30, dh_y=0, dh_z=30, hole_x1=-6, hole_x2=-6, hole_y1=-13, hole_y2=13, hole_d1=5.5, hole_d2=5.5,
                     low1=37, low2=37, in1=-9, in2=9, b0=2, b1=10, bearing_d=10, bearing_D=26, bearing_y=0, bearing_z=30, ring0=10, ring1=11):
    """BGLF6000ZZ-30-KKC: the housing's faces, its corner chamfers (from low1/low2 at the sides to in1/in2 at the top), bearing and retaining ring."""
    h = Calculated()
    for x, sign in ((foot, -1), (front, -1), (seat, 1), (ring, 1), (ring_far, -1), (back, 1)):
        h.plane(0, sign, x, 0, foot_top / 2 if x == foot else seat_z)
    for z, sign in ((bottom, -1), (foot_top, 1), (top, 1)):
        h.plane(2, sign, 0, 0, z)
    for y, sign in ((left, -1), (right, 1)):
        h.plane(1, sign, 0, y, 10)
    for y, z, side in ((left, low1, in1), (right, low2, in2)):
        n = [0.0, math.copysign(math.sqrt(.5), y), math.sqrt(.5)]
        h.faces.append({"plane_normal": n, "centroid": [(front + back) / 2, (y + side) / 2, (z + top) / 2], "surface_type": "plane"})
        for x in (front, back):
            h.line((x, y, z), (x, side, top))
            h.line((x, y, foot_top if x == front else bottom), (x, y, z))
        h.line((front, y, z), (back, y, z))
        h.line((front, side, top), (back, side, top))
        for a, b in (((foot, y, bottom), (back, y, bottom)), ((foot, y, foot_top), (front, y, foot_top)), ((foot, y, bottom), (foot, y, foot_top))):
            h.line(a, b)
    for x in (front, back):
        h.line((x, in1, top), (x, in2, top))
    for x, z in ((foot, bottom), (foot, foot_top), (front, foot_top), (back, bottom)):
        h.line((x, left, z), (x, right, z))
    for (y, z), diameter, a, b in (((dh_y, dh_z), dh, front, seat), ((seat_y, seat_z), D, seat, ring), ((seat_y, seat_z), groove, ring, ring_far),
                                   ((seat_y, seat_z), D, ring_far, back)):
        h.wall(0, (0, y, z), diameter / 2, a, b)
        for x in (a, b):
            h.circle(0, (0, y, z), diameter / 2, x)
    for x, y, diameter in ((hole_x1, hole_y1, hole_d1), (hole_x2, hole_y2, hole_d2)):
        h.wall(2, (x, y, 0), diameter / 2, bottom, foot_top)
        for z in (bottom, foot_top):
            h.circle(2, (x, y, 0), diameter / 2, z)
    out = {"Housing": h}
    for name, a, b, outer, inner in (("Bearing", b0, b1, bearing_D, bearing_d), ("Retaining ring", ring0, ring1, 27, 22)):
        body = out[name] = Calculated()
        body.plane(0, -1, a, bearing_y, bearing_z)
        body.plane(0, 1, b, bearing_y, bearing_z)
        for diameter in (outer, inner):
            body.wall(0, (0, bearing_y, bearing_z), diameter / 2, a, b)
            for x in (a, b):
                body.circle(0, (0, bearing_y, bearing_z), diameter / 2, x)
    records = {}
    for name, body in out.items():
        records[f"{name} faces"], records[f"{name} edges"] = body.replies()
    return {"faces": records["Housing faces"], "edges": records["Housing edges"], "records": records}

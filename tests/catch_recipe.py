"""Answer like inspect.measure, model.faces and model.edges for the catch recipes. No CAD kernel and nothing from src/check.py.

Each feature gives its own surfaces, untrimmed: the planes of boxes and extrusions, the round faces of cylinders and arcs, the end circles
of cones. Bounding boxes are those of the added features. That is enough to hold positions, not to prove the solid; SolidCraft does that.
Any command not listed here raises an error.
"""
import math

DEG = {"sqrt": math.sqrt}


def number(text, values):
    if isinstance(text, (int, float)):
        return float(text)
    return float(eval(text.replace(" mm", "").replace("^", "**"), {"__builtins__": {}}, dict(values, **DEG)))


def parameters(steps, configuration, extra):
    values, texts = {}, {c["params"]["name"] for c in steps if c["command"] == "parameters.add" and c["params"]["unit"] == "text"}
    row = next(c["params"]["values"] for c in steps if c["command"] == "config.row" and c["params"]["name"] == configuration)
    given = {k.removeprefix("param:"): v for k, v in row.items()} | extra
    for c in steps:
        if c["command"] == "parameters.add" and c["params"]["name"] not in texts:
            name = c["params"]["name"]
            values[name] = number(given.get(name, c["params"]["expression"]), values)
    return values


def circle_through(p, q, r):
    d = 2 * (p[0] * (q[1] - r[1]) + q[0] * (r[1] - p[1]) + r[0] * (p[1] - q[1]))
    s, t, u = (v[0] ** 2 + v[1] ** 2 for v in (p, q, r))
    center = ((s * (q[1] - r[1]) + t * (r[1] - p[1]) + u * (p[1] - q[1])) / d, (s * (r[0] - q[0]) + t * (p[0] - r[0]) + u * (q[0] - p[0])) / d)
    return center, math.dist(center, p)


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def reply(steps, configuration, extra):
    """(measurement, faces by body, edges by body)."""
    v = parameters(steps, configuration, extra)
    n = lambda e: number(e, v)
    faces, edges, corners, sketches, sketch = {}, {}, {}, {}, None

    def plane(body, normal, point):
        faces[body].append({"plane_normal": list(normal), "centroid": list(point)})

    def cylinder(body, axis, origin, radius):
        faces[body].append({"cylinder": {"axis": list(axis), "radius": radius, "origin": list(origin)}, "centroid": list(origin)})

    for c in steps:
        kind, p = c["command"], c["params"]
        if kind in ("parameters.add", "component.create", "config.configure", "config.row", "config.activate", "sketch.finish"):
            continue
        if kind == "sketch.create":
            plane_of = p["plane"]
            sketch = sketches[p["name"]] = {"origin": [n(x) for x in plane_of["origin"]], "x": plane_of["x_dir"], "y": plane_of["y_dir"],
                                            "curves": []}
            continue
        if kind == "sketch.line":
            sketch["curves"].append([[n(x) for x in point] for point in p["points"]])
            continue
        if kind == "sketch.arc.three_point":
            sketch["curves"].append([[n(x) for x in p[k]] for k in ("start", "through", "end")])
            continue
        if p["operation"] == "new":
            faces[p["body_name"]], edges[p["body_name"]], corners[p["body_name"]] = [], [], []
        body = p.get("body_name") or p["targets"][0]
        if kind == "solid.box":
            low = [n(x) for x in p["corner"]]
            size = [n(p[k]) for k in ("length", "width", "height")]
            assert min(size) > 0, p["name"]
            for i in range(3):
                for at in (low[i], low[i] + size[i]):
                    point = [low[j] + size[j] / 2 for j in range(3)]
                    point[i] = at
                    plane(body, [1 if j == i else 0 for j in range(3)], point)
            if p["operation"] != "cut":
                corners[body] += [low, [a + b for a, b in zip(low, size)]]
        elif kind == "solid.cylinder":
            assert p["operation"] == "cut", p["name"]
            axis = [1 if a == p["axis"] else 0 for a in "XYZ"]
            cylinder(body, axis, [n(x) for x in p["base"]], n(p["diameter"]) / 2)
        elif kind == "solid.cone":
            assert p["operation"] == "cut" and p["axis"] == "Y", p["name"]
            base, height = [n(x) for x in p["base"]], n(p["height"])
            ends = n(p["diameter"]) / 2, n(p["top_diameter"]) / 2
            mine = [f["centroid"][1] for f in faces[body] if f.get("plane_normal") == [0, 1, 0]]
            for y in (min(mine), max(mine)):                         # the circles on the two faces of the plate
                r = ends[0] + (ends[1] - ends[0]) * (y - base[1]) / height
                points = [[base[0] + r, y, base[2]], [base[0] - r, y, base[2]], [base[0] + r, y, base[2]]]
                edges[body].append(dict(zip(("start", "mid", "end"), points)))
        elif kind == "solid.extrude":
            s, height = sketches[p["sketch"]], n(p["distance"])
            normal = cross(s["x"], s["y"])
            world = lambda uv: [s["origin"][i] + uv[0] * s["x"][i] + uv[1] * s["y"][i] for i in range(3)]
            curves = s["curves"]
            for i, curve in enumerate(curves):
                assert math.dist(curve[-1], curves[(i + 1) % len(curves)][0]) < 1e-6, p["name"] + " is not one closed loop"
            points = [world(curve[0]) for curve in curves] + [world(curve[1]) for curve in curves if len(curve) == 3]
            swept = points + [[a + height * b for a, b in zip(point, normal)] for point in points]
            for end in (0, height):
                plane(body, normal, [a + end * b for a, b in zip(points[0], normal)])
            for curve in curves:
                if len(curve) == 2:
                    a, b = world(curve[0]), world(curve[1])
                    side = cross([y - x for x, y in zip(a, b)], normal)
                    size = math.hypot(*side)
                    plane(body, [x / size for x in side], [(x + y) / 2 for x, y in zip(a, b)])
                else:
                    center, radius = circle_through(*curve)
                    cylinder(body, normal, world(center), radius)
            if p["operation"] != "cut":
                corners[body] += swept
        else:
            raise AssertionError(kind)
    bodies = []
    for name, points in corners.items():
        bodies.append({"name": name, "closed": True, "bbox": {"min": [min(q[i] for q in points) for i in range(3)],
                                                              "max": [max(q[i] for q in points) for i in range(3)]}})
    return {"bodies": bodies}, faces, edges

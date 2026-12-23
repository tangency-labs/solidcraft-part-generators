"""Answer like inspect.measure and model.faces for the gas spring and bracket recipes. No CAD kernel and nothing from src/check.py.

Each feature gives its own surfaces, untrimmed: planes of boxes, cylinder ends and extrusions, round faces of cylinders and arcs. Bounding
boxes are those of the added features. That is enough to hold positions, not to prove the solid; SolidCraft does that. Any command not
listed here raises an error.
"""
import math

AXIS = {"X": 0, "Y": 1, "Z": 2}


def number(text, values):
    if isinstance(text, (int, float)):
        return float(text)
    return float(eval(text.replace("^", "**"), {"__builtins__": {}}, dict(values, sqrt=math.sqrt)))


def parameters(steps, configuration):
    values = {}
    row = next(c["params"]["values"] for c in steps if c["command"] == "config.row" and c["params"]["name"] == configuration)
    for c in steps:
        p = c["params"]
        if c["command"] == "parameters.add" and p["unit"] != "text":
            values[p["name"]] = number(row.get("param:" + p["name"], p["expression"]), values)
    return values


def circle_through(p, q, r):
    d = 2 * (p[0] * (q[1] - r[1]) + q[0] * (r[1] - p[1]) + r[0] * (p[1] - q[1]))
    s, t, u = (v[0] ** 2 + v[1] ** 2 for v in (p, q, r))
    center = ((s * (q[1] - r[1]) + t * (r[1] - p[1]) + u * (p[1] - q[1])) / d, (s * (r[0] - q[0]) + t * (p[0] - r[0]) + u * (q[0] - p[0])) / d)
    return center, math.dist(center, p)


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def reply(steps, configuration):
    """(measurement, faces by body)."""
    v = parameters(steps, configuration)
    n = lambda e: number(e, v)
    faces, corners, sketches, sketch = {}, {}, {}, None

    def plane(body, normal, point):
        faces[body].append({"plane_normal": list(normal), "centroid": list(point)})

    def round_face(body, axis, origin, radius):
        faces[body].append({"cylinder": {"axis": list(axis), "radius": radius, "origin": list(origin)}, "centroid": list(origin)})

    for c in steps:
        kind, p = c["command"], c["params"]
        if kind in ("parameters.add", "component.create", "config.configure", "config.row", "config.activate", "sketch.finish"):
            continue
        if kind == "sketch.create":
            where = p["plane"]
            sketch = sketches[p["name"]] = {"origin": [n(x) for x in where["origin"]], "x": where["x_dir"], "y": where["y_dir"],
                                            "curves": []}
            continue
        if kind == "sketch.line":
            sketch["curves"].append([[n(x) for x in point] for point in p["points"]])
            continue
        if kind == "sketch.arc.three_point":
            sketch["curves"].append([[n(x) for x in p[k]] for k in ("start", "through", "end")])
            continue
        if kind == "solid.revolve":                                        # a half disc about X: a ball
            assert p["axis"] == "X"
            arc = next(curve for curve in sketches[p["sketch"]]["curves"] if len(curve) == 3)
            center, radius = circle_through(*arc)
            assert abs(center[1]) < 1e-9
            body = p["body_name"]
            faces[body], corners[body] = [], [[center[0] - radius, -radius, -radius], [center[0] + radius, radius, radius]]
            continue
        body = p.get("body_name") or p["targets"][0]
        if p["operation"] == "new":
            faces[body], corners[body] = [], []
        add = p["operation"] != "cut"
        if kind == "solid.box":
            low = [n(x) for x in p["corner"]]
            size = [n(p[k]) for k in ("length", "width", "height")]
            assert min(size) > 0, p["name"]
            for i in range(3):
                for at in (low[i], low[i] + size[i]):
                    point = [low[j] + size[j] / 2 for j in range(3)]
                    point[i] = at
                    plane(body, [1 if j == i else 0 for j in range(3)], point)
            if add:
                corners[body] += [low, [a + b for a, b in zip(low, size)]]
        elif kind == "solid.cylinder":
            axis = AXIS[p["axis"]]
            base, radius, height = [n(x) for x in p["base"]], n(p["diameter"]) / 2, n(p["height"])
            assert radius > 0 and height > 0, p["name"]
            direction = [1 if i == axis else 0 for i in range(3)]
            round_face(body, direction, base, radius)
            for at in (0, height):
                plane(body, direction, [base[i] + at * direction[i] for i in range(3)])
            if add:
                corners[body] += [[base[i] + (0 if i == axis else sign * radius) + (height * (sign > 0) if i == axis else 0)
                                   for i in range(3)] for sign in (-1, 1)]
        elif kind == "solid.extrude":
            s, height = sketches[p["sketch"]], n(p["distance"])
            normal = cross(s["x"], s["y"])
            world = lambda uv: [s["origin"][i] + uv[0] * s["x"][i] + uv[1] * s["y"][i] for i in range(3)]
            segments = []
            for curve in s["curves"]:
                segments += [curve] if len(curve) == 3 else [list(pair) for pair in zip(curve, curve[1:])]
            for i, seg in enumerate(segments):
                assert math.dist(seg[-1], segments[(i + 1) % len(segments)][0]) < 1e-6, p["name"] + " is not one closed loop"
            points = [world(seg[0]) for seg in segments] + [world(seg[1]) for seg in segments if len(seg) == 3]
            for end in (0, height):
                plane(body, normal, [a + end * b for a, b in zip(points[0], normal)])
            for seg in segments:
                if len(seg) == 2:
                    a, b = world(seg[0]), world(seg[1])
                    side = cross([y - x for x, y in zip(a, b)], normal)
                    size = math.hypot(*side)
                    plane(body, [x / size for x in side], [(x + y) / 2 for x, y in zip(a, b)])
                else:
                    center, radius = circle_through(*seg)
                    round_face(body, normal, world(center), radius)
            if add:
                corners[body] += points + [[a + height * b for a, b in zip(point, normal)] for point in points]
        else:
            raise AssertionError(kind)
    bodies = [{"name": name, "closed": True, "bbox": {"min": [min(q[i] for q in points) for i in range(3)],
                                                       "max": [max(q[i] for q in points) for i in range(3)]}}
              for name, points in corners.items()]
    return {"bodies": bodies}, faces

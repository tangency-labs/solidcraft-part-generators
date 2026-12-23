"""Measurements and check rows shared by the socket head screw checkers. The screw lies along X, its head toward -X."""
import math

from runtime.check import Rows


def rings(edges):
    """(radius, x) of every circular edge around the X axis, from its start, middle and end points."""
    out = []
    for edge in edges:
        points = [edge.get(k) for k in ("start", "mid", "end")]
        if not all(isinstance(p, (list, tuple)) and len(p) == 3 for p in points):
            continue
        radii, stations = [math.hypot(p[1], p[2]) for p in points], [p[0] for p in points]
        if max(radii) - min(radii) < 1e-6 and max(stations) - min(stations) < 1e-6 and math.dist(points[0], points[1]) > 1e-6:
            out.append((radii[0], stations[0]))
    return out


def countersink(size, edges):
    """(small-end x, large-end x, included angle) of the cone under a flat head of thread size `size`, from the circles at both ends of it.

    The small end is the first circle of diameter M behind the head top; the large end is the circle of the largest diameter nearest to it.
    A cylindrical head has its largest circle level with the small end: an angle of 180 degrees.
    """
    circles = rings(edges)
    small = [x for r, x in circles if abs(r - size / 2) <= .005]
    if not small:
        return None
    start = min(small)
    wide = max((r for r, x in circles), default=0)
    large = [x for r, x in circles if wide - r <= .005 and x <= start + 1e-6]
    if not large or wide <= size / 2:
        return None
    end = max(large)
    return start, end, 2 * math.degrees(math.atan2(wide - size / 2, start - end))


def plane_stations(faces):
    """The x of every planar face that lies across the screw's axis."""
    return [f["centroid"][0] for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][0]) > .999]


def flat_head_rows(rows: Rows, size, head_d, head_h, cone_half_deg, faces, edges, lo, src):
    """The countersink under a flat head of diameter `head_d` and height `head_h` (from the head top at lo to the foot at x = 0)."""
    cone = countersink(size, edges)
    rows.eq("one conical face", 1, sum(f.get("surface_type") == "cone" for f in faces), src)
    rows.num("countersink included angle (degrees)", 2 * cone_half_deg, cone[2] if cone else None, .05, src,
             f"printed {cone_half_deg:g} degrees to the axis; from the circles at both ends of the cone")
    rows.num("countersink meets the shank at the foot of the head (x)", 0, cone[0] if cone else None, .005, src, "E ends here")
    rows.num("cylindrical rim above the countersink", head_h - (head_d - size) / 2 / math.tan(math.radians(cone_half_deg)),
             cone[1] - lo[0] if cone and lo else None, .005, src, "not drawn: what the printed E, A, M and angle leave")


def hex_socket_rows(rows: Rows, head_h, across_flats, min_depth, faces, src):
    """The hex socket in the head top face at x = -head_h: six flats, B across them and, when printed, the minimum depth C."""
    ends = plane_stations(faces)
    walls = [f for f in faces if f.get("plane_normal") and f.get("centroid") and abs(f["plane_normal"][0]) < .01]
    flats = [abs(f["plane_normal"][1] * f["centroid"][1] + f["plane_normal"][2] * f["centroid"][2]) for f in walls]
    rows.eq("hex socket flats", 6, len(flats), src)
    floor = [x for x in ends if -head_h + .005 < x < -.005]
    # A flat's centroid lies half way down the socket, so the flat starts at 2 * centroid - floor: the head's top face.
    rows.true("hex socket opens at the head top face",
              len(floor) == 1 and bool(walls) and all(abs(2 * f["centroid"][0] - floor[0] + head_h) <= .005 for f in walls), src,
              "the socket is in the head, not at the tip")
    for index, distance in enumerate(flats):
        rows.num(f"B across flats {index}", across_flats, 2 * distance, .005, src)
    if min_depth:
        depth = floor[0] + head_h if len(floor) == 1 else None
        rows.true("C socket depth at least the printed minimum", depth is not None and depth >= min_depth - .005, src,
                  f"measured {depth}, printed minimum {min_depth:g}")
    return bool(min_depth)

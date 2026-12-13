"""Measure an axis-aligned rail body, independently of insertion tables.

Input is one inspect.measure body, that body's model.faces response and
optionally its model.edges list for trimmed hole depths. The caller must select the rail body, not the whole assembly. X rails run along X,
Y rails along Y; their mounting holes run along Z. Translation is unrestricted.
This adapter does not invoke SolidCraft or construct geometry.
"""
import math

from runtime.check import Rows, hole_cylinders, uniq
from runtime.proof.section import Edge
from .rail import requirements


def valid_edge(edge):
    """Only finite, complete inspection records can establish a hole rim."""
    if not isinstance(edge, dict):
        return False
    for key in ('start', 'end', 'mid'):
        point = edge.get(key)
        if not isinstance(point, (list, tuple)) or len(point) != 3:
            return False
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool)
                   and math.isfinite(v) for v in point):
            return False
    length = edge.get('length')
    return (isinstance(length, (int, float)) and not isinstance(length, bool)
            and math.isfinite(length) and length > 0)


def rim_levels(cylinder, edges):
    """Trim elevations from circular edges on a cylinder, never its axis origin.

    Reconstruct each arc and verify its reported length before using it. Seam
    lines, unrelated concentric features and nonhorizontal edges do not define
    a rim. Only a complete circular union establishes a rim. Split arcs and reversed
    edges give the same unique elevations; duplicates cannot close a gap.
    """
    rims = []
    tau = 2 * math.pi
    for edge in edges:
        if not valid_edge(edge):
            continue
        points = [edge[key] for key in ('start', 'end', 'mid')]
        if max(p[2] for p in points) - min(p[2] for p in points) > 1e-6:
            continue
        try:
            arc = Edge(*[(p[0], p[1]) for p in points])
        except ZeroDivisionError:
            continue
        if abs(arc.length() - edge['length']) > 1e-7 * max(1., edge['length']):
            continue
        if (abs(arc.r - cylinder['radius']) <= .005 and
                math.dist(arc.c, cylinder['origin'][:2]) <= .005):
            z = points[0][2]
            for level, intervals in rims:
                if abs(level-z) <= 1e-6:
                    break
            else:
                intervals = []
                rims.append((z, intervals))
            # Union angular intervals, rather than summing lengths: duplicate
            # or overlapping arcs cannot fill a missing part of a rim.
            start = (arc.t0 + min(0., arc.sw)) % tau
            end = start + abs(arc.sw)
            intervals.append((start, min(end, tau)))
            if end > tau:
                intervals.append((0., end-tau))
    levels = []
    for z, intervals in rims:
        covered = 0.
        complete = True
        for start, end in sorted(intervals):
            if start > covered + 1e-7:
                complete = False
                break
            covered = max(covered, end)
        if complete and covered >= tau-1e-7:
            levels.append(z)
    return uniq(levels, tol=1e-6)


def evaluate(part, axis, body, faces, edges=None):
    if axis not in ('x', 'y'):
        raise ValueError('Rail axis must be x or y')
    spec = requirements(part, axis)
    rows = Rows()
    source = 'S210 p.210'
    prefix = axis + ' rail '
    longitudinal = 0 if axis == 'x' else 1
    transverse = 1 - longitudinal
    bounds = body.get('bbox')
    bounds = bounds if isinstance(bounds, dict) else {}
    lo, hi = bounds.get('min'), bounds.get('max')
    valid_bounds = (isinstance(lo, (list, tuple))
                    and isinstance(hi, (list, tuple)) and len(lo) == len(hi) == 3)
    if valid_bounds:
        valid_bounds = all(isinstance(v, (int, float)) and not isinstance(v, bool)
                           and math.isfinite(v) for v in (*lo, *hi))
    if valid_bounds:
        valid_bounds = all(a < b for a, b in zip(lo, hi))
    if not valid_bounds:
        # No coordinate from a malformed box is a usable datum. Preserve all
        # dimension rows and the independent hole checks instead of raising.
        lo = hi = None
    rows.true(prefix + 'closed body', body.get('closed', False), source)
    for name, coordinate in (('length', longitudinal), ('width', transverse), ('height', 2)):
        value = hi[coordinate] - lo[coordinate] if lo and hi else None
        rows.num(prefix + name, spec[name], value, .005,
                 'S209 p.209' if name == 'length' else source)
    valid_faces = []
    invalid = 0
    for face in faces:
        cylinder = face.get('cylinder')
        if cylinder:
            direction = cylinder.get('axis', [])
            valid = (len(direction) == 3
                     and all(isinstance(v, (int, float)) and not isinstance(v, bool)
                             and math.isfinite(v) for v in direction))
            if not valid or not math.isfinite(math.hypot(*direction)) or math.hypot(*direction) == 0:
                invalid += 1
                continue
        valid_faces.append(face)
    if invalid:
        rows.eq(prefix + 'valid cylinder axes', 0, invalid, source)
    holes = hole_cylinders(valid_faces)
    def is_vertical(hole):
        direction = hole['axis']
        norm = math.sqrt(sum(value*value for value in direction))
        return (math.isfinite(norm) and norm > 0
                and all(abs(direction[i]/norm) <= 1e-7 for i in (0, 1)))
    vertical = [h for h in holes if is_vertical(h)]
    rows.eq(prefix + 'non-vertical cylindrical walls', 0, len(holes)-len(vertical), source)
    # Group coaxial cylinders without using expected diameters to select them:
    # otherwise a wrongly sized hole could silently disappear from the check.
    groups = []
    for hole in vertical:
        point = hole['origin']
        for group in groups:
            if all(abs(point[i]-group[0]['origin'][i]) <= .005 for i in (0, 1)):
                group.append(hole)
                break
        else:
            groups.append([hole])
    groups.sort(key=lambda group: group[0]['origin'][longitudinal])
    rows.eq(prefix + 'hole count', len(spec['centres']), len(groups), 'S209 p.209')
    for index in range(max(len(groups), len(spec['centres']))):
        label = prefix + 'hole ' + str(index+1) + ' '
        group = groups[index] if index < len(groups) else []
        rows.eq(label + 'two cylindrical walls', 2, len(group), source)
        ordered = sorted(group, key=lambda h: h['radius'])
        for rank, name in enumerate(('bore', 'counterbore')):
            value = 2*ordered[rank]['radius'] if len(ordered) == 2 else None
            rows.num(label + name, spec[name], value, .005, source)
        if edges is not None:
            levels = [rim_levels(wall, edges) for wall in ordered]
            for rank, name in enumerate(('bore', 'counterbore')):
                trims = levels[rank] if len(levels) == 2 else []
                rows.eq(label + name + ' rim levels', 2, len(trims), source)
                if len(trims) != 2:
                    trims = [None, None]
                if name == 'counterbore':
                    depth = trims[1]-trims[0] if trims[0] is not None else None
                    rows.num(label + 'counterbore depth', spec['counterbore_depth'], depth, .005, source)
                    rows.num(label + 'counterbore top', hi[2] if hi else 0,
                             trims[1] if hi else None, .005, source)
                else:
                    rows.num(label + 'bore bottom', lo[2] if lo else 0,
                             trims[0] if lo else None, .005, source)
            joint = None
            if len(levels) == 2 and all(len(z) == 2 for z in levels):
                joint = levels[0][1]-levels[1][0]
            rows.num(label + 'bore meets counterbore', 0, joint, .005, source)
        point = group[0]['origin'] if group else None
        actual = point[longitudinal]-lo[longitudinal] if point and lo else None
        if index < len(spec['centres']):
            rows.num(label + 'axial center', spec['centres'][index], actual, .005, 'S209 p.209')
        actual = point[transverse]-(lo[transverse]+hi[transverse])/2 if point and lo and hi else None
        rows.num(label + 'transverse center', 0, actual, .005, source + '; centered in drawing')
    # Report the printed pitch and both end distances explicitly. Absolute
    # centers alone can hide which source requirement a misplaced hole breaks.
    positions = [g[0]['origin'][longitudinal] for g in groups]
    end_source = 'S209 p.209'
    first = positions[0]-lo[longitudinal] if positions and lo else None
    last = hi[longitudinal]-positions[-1] if positions and hi else None
    rows.num(prefix + 'first end', spec['end'], first, .005, end_source)
    rows.num(prefix + 'last end', spec['end'], last, .005, end_source)
    for index in range(len(spec['centres'])-1):
        pitch = positions[index+1]-positions[index] if index+1 < len(positions) else None
        rows.num(prefix + 'pitch ' + str(index+1), spec['pitch'], pitch, .005, end_source)
    if edges is None:
        # h is printed: unavailable inspection is a failed requirement.
        rows.num(prefix + 'counterbore depth', spec['counterbore_depth'],
                 None, .005, source)
    return rows

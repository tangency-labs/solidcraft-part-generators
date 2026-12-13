"""Inspect nominal block mounting holes without using insertion tables.

The caller selects one block and its longitudinal axis explicitly. Both
perpendicular mounting faces are checked. Thread flanks are not modeled:
the p.210 M label is checked against nominal cylindrical holes only.
"""
import math

from runtime.check import Rows, hole_cylinders
from .catalogue import SIZES


def evaluate(model, faces, longitudinal=0, edges=None):
    """Check M, B, C and mounting-hole patterns on both mounting faces.

    Cylinder groups are selected by direction, never by expected radius or
    position. Split walls on one infinite cylinder are deduplicated by the
    runtime helper. Translation and reversed cylinder axes have no effect.
    Optional model edges establish nominal hole depth l from two complete
    circular rims. Without edges, depth is not inspected. This is not a thread
    engagement check. Other printed dimensions require separate probes; this
    is not a complete block check. Noncylindrical faces are ignored.
    """
    if longitudinal not in (0, 1):
        raise ValueError('Block longitudinal axis must be X or Y')
    spec = SIZES[model]
    rows = Rows()
    source = 'S210 p.210'
    walls = hole_cylinders(faces)
    mounting_axes = (1-longitudinal, 2)
    groups = {axis: [] for axis in mounting_axes}
    other = 0
    for wall in walls:
        direction = wall['axis']
        norm = math.sqrt(sum(v*v for v in direction))
        for axis in mounting_axes:
            # Check transverse components too: a slightly tilted hole must
            # not pass solely because its principal component is near one.
            if norm and all(abs(direction[i]/norm) <= 1e-7
                            for i in range(3) if i != axis):
                groups[axis].append(wall)
                break
        else:
            other += 1
    rows.eq('block unexpected cylinder directions', 0, other, source)
    count = 5 if model.endswith('H') else 2
    centers = []
    for axis, holes in groups.items():
        prefix = 'block ' + 'XYZ'[axis] + ' mounting '
        rows.eq(prefix + 'hole count', count, len(holes), source)
        for index, hole in enumerate(holes):
            rows.num(prefix + str(index+1) + ' M', float(spec['M']),
                     2*hole['radius'], .005, source)
        if edges is not None:
            # Permute the mounting axis onto Z so the same complete-circle
            # reconstruction used for rail counterbores measures blind holes.
            # Cylinder origins alone cannot establish a trimmed depth.
            from .rail_measure import rim_levels, valid_edge
            order = [i for i in range(3) if i != axis] + [axis]
            projected = [dict(edge, **{
                key: [edge[key][i] for i in order]
                for key in ('start', 'end', 'mid')}) for edge in edges
                         if valid_edge(edge)]
            for index, hole in enumerate(holes):
                cylinder = dict(hole, origin=[hole['origin'][i] for i in order])
                levels = rim_levels(cylinder, projected)
                label = prefix + str(index+1) + ' '
                rows.eq(label + 'rim levels', 2, len(levels), source)
                depth = levels[1]-levels[0] if len(levels) == 2 else None
                rows.num(label + 'l', float(spec['l']), depth, .005, source)
        positions = [h['origin'][longitudinal] for h in holes]
        span = max(positions)-min(positions) if len(positions) >= 2 else None
        rows.num(prefix + 'B', float(spec['B']), span, .005, source)
        # Check the complete pattern, not just its bounding span. Cylinder
        # origins may move along their axes, so use only in-plane coordinates.
        across = next(i for i in range(3) if i not in (axis, longitudinal))
        bands = []
        for hole in sorted(holes, key=lambda h: h['origin'][across]):
            value = hole['origin'][across]
            if not bands or abs(value - bands[-1][0]) > .005:
                bands.append((value, []))
            bands[-1][1].append(hole['origin'][longitudinal])
        rows.eq(prefix + 'row count', 2 if model.endswith('H') else 1,
                len(bands), source)
        if model.endswith('H'):
            spacing = bands[1][0]-bands[0][0] if len(bands) == 2 else None
            rows.num(prefix + 'C', float(spec['C']), spacing, .005, source)
        # Either mounting face can reverse the transverse row order. The
        # H pattern has one three-hole row and one two-hole row; C has one
        # two-hole row. All rows share the same longitudinal midpoint.
        sizes = sorted(len(band[1]) for band in bands)
        rows.eq(prefix + 'row populations', [2, 3] if model.endswith('H') else [2],
                sizes, source)
        center = (min(positions)+max(positions))/2 if positions else 0
        centers.append(center if positions else None)
        for index, (_, values) in enumerate(bands):
            ordered = sorted(values)
            offsets = [-float(spec['B'])/2, float(spec['B'])/2]
            if len(ordered) == 3:
                offsets.insert(1, 0)
            for n, expected in enumerate(offsets):
                actual = ordered[n]-center if n < len(ordered) else None
                rows.num(prefix + f'row {index+1} hole {n+1} offset',
                         expected, actual, .005, source)
    # Both perpendicular mounting patterns use the same longitudinal datum
    # in the p.210 views. Checking each pattern about its own midpoint alone
    # would accept a whole face's holes shifted along the block.
    offset = centers[1]-centers[0] if all(c is not None for c in centers) else None
    rows.num('block mounting longitudinal alignment', 0, offset, .005, source)
    return rows


def envelope(model, body, longitudinal=0):
    """Measure printed L from the selected block's complete bounding box.

    End caps belong to the printed total length even when their shape is
    simplified. Do not substitute the assembly box or the metal core L1.
    Other envelope labels use different datums and are deliberately left to
    separate probes. Invalid or missing bounds fail rather than declare GAP.
    """
    if longitudinal not in (0, 1):
        raise ValueError('Block longitudinal axis must be X or Y')
    bounds = body.get('bbox')
    bounds = bounds if isinstance(bounds, dict) else {}
    lo, hi = bounds.get('min'), bounds.get('max')
    valid = (isinstance(lo, (list, tuple)) and isinstance(hi, (list, tuple))
             and len(lo) == len(hi) == 3)
    if valid:
        valid = all(isinstance(v, (int, float)) and not isinstance(v, bool)
                    and math.isfinite(v) for v in (*lo, *hi))
    if valid:
        valid = all(a < b for a, b in zip(lo, hi))
    actual = hi[longitudinal] - lo[longitudinal] if valid else None
    rows = Rows()
    rows.num('block L', float(SIZES[model]['L']), actual, .005, 'S210 p.210')
    return rows

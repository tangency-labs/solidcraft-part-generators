"""Inspect nominal block mounting holes without using insertion tables.

The caller selects one block and its longitudinal axis explicitly. Both
perpendicular mounting faces are checked. Thread flanks are not modeled:
the p.210 M label is checked against nominal cylindrical holes only.
"""
import math

from runtime.check import Rows, hole_cylinders
from .catalogue import SIZES


def evaluate(model, faces, longitudinal=0):
    """Check M, B and mounting-hole multiplicity on both mounting faces.

    Cylinder groups are selected by direction, never by expected radius or
    position. Split walls on one infinite cylinder are deduplicated by the
    runtime helper. Translation and reversed cylinder axes have no effect.
    Other printed dimensions require separate probes; this is not a complete
    block check. Noncylindrical faces are ignored.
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
    for axis, holes in groups.items():
        prefix = 'block ' + 'XYZ'[axis] + ' mounting '
        rows.eq(prefix + 'hole count', count, len(holes), source)
        for index, hole in enumerate(holes):
            rows.num(prefix + str(index+1) + ' M', float(spec['M']),
                     2*hole['radius'], .005, source)
        positions = [h['origin'][longitudinal] for h in holes]
        span = max(positions)-min(positions) if len(positions) >= 2 else None
        rows.num(prefix + 'B', float(spec['B']), span, .005, source)
    return rows

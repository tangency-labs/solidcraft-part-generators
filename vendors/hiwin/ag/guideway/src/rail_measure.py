"""Measure an axis-aligned rail body, independently of insertion tables.

Input is one inspect.measure body and that body's model.faces response. The
caller must select the rail body, not the whole assembly. X rails run along X,
Y rails along Y; their mounting holes run along Z. Translation is unrestricted.
This adapter does not invoke SolidCraft or construct geometry.
"""
from runtime.check import Rows, hole_cylinders
from .rail import requirements
from .check import declared_gap


def evaluate(part, axis, body, faces):
    spec = requirements(part, axis)
    rows = Rows()
    source = 'S210 p.210'
    prefix = axis + ' rail '
    longitudinal = 0 if axis == 'x' else 1
    transverse = 1 - longitudinal
    bounds = body.get('bbox', {})
    lo, hi = bounds.get('min'), bounds.get('max')
    rows.true(prefix + 'closed body', body.get('closed', False), source)
    for name, coordinate in (('length', longitudinal), ('width', transverse), ('height', 2)):
        value = hi[coordinate] - lo[coordinate] if lo and hi else None
        rows.num(prefix + name, spec[name], value, .005,
                 'S209 p.209' if name == 'length' else source)
    holes = hole_cylinders(faces)
    vertical = [h for h in holes if abs(h['axis'][2]) > .999999]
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
        point = group[0]['origin'] if group else None
        actual = point[longitudinal]-lo[longitudinal] if point and lo else None
        if index < len(spec['centres']):
            rows.num(label + 'axial centre', spec['centres'][index], actual, .005, 'S209 p.209')
        actual = point[transverse]-(lo[transverse]+hi[transverse])/2 if point and lo and hi else None
        rows.num(label + 'transverse centre', 0, actual, .005, source + '; centred in drawing')
    declared_gap(rows, prefix + 'counterbore depth', spec['counterbore_depth'], source,
                 'Cylinder axes do not establish trimmed face extent; depth probe not implemented')
    return rows

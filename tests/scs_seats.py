"""Mounting screw seats of the MISUMI counterbored collars as model.faces and model.edges report them, calculated from the catalog row.

`seats(spec)` has the open seats of shape revision 2, `seats(spec, opened=False)` the closed round counterbores as released. `open_seats` turns a
recorded reply of a released collar into the open shape. Both are calculated, never a measurement of a built part.
"""
import copy
import math

SIDES = {'left': (-1, 0), 'right': (1, 0), 'top': (0, 1)}          # from the bore center toward the outside


def sides(spec):
    return ('left', 'right') + (('top',) if spec['holes'] == '3' else ())


def _at(side, along, across, z):
    x, y = SIDES[side]
    return [x * along + (0 if x else across), y * along + (across if x else 0), z]


def _plane(side, along, across, z, normal_across):
    n = [0, 0, 1.0]
    if normal_across:
        n = [0, 1.0, 0] if SIDES[side][0] else [1.0, 0, 0]
    return {'plane_normal': n, 'centroid': _at(side, along, across, z)}


def _mouth(side, radius, half, z):
    """The floor's boundary on the outside cylinder; the right one is split at the cylinder's seam."""
    def point(across):
        return _at(side, math.sqrt(radius**2 - across**2), across, z)
    cuts = [-half, 0, half] if side == 'right' else [-half, half]
    return [{'start': point(a), 'mid': point((a + b) / 2), 'end': point(b)} for a, b in zip(cuts, cuts[1:])]


def _numbers(spec, opened):
    outer, pitch, d2, t = (float(spec[k]) / n for k, n in (('D1', 2), ('P', 2), ('d2', 2), ('t', 1)))
    half = d2 if opened else 0
    if not opened and pitch + d2 > outer:          # D50, B22: the round counterbore already cuts through the outside
        along = (outer**2 + pitch**2 - d2**2) / (2 * pitch)
        half = math.sqrt(outer**2 - along**2)
    return outer, pitch, d2, t, half


def seats(spec, opened=True):
    outer, pitch, d2, t, half = _numbers(spec, opened)
    width = float(spec['B'])
    faces = [{'cylinder': {'axis': [0, 0, 1], 'origin': [0, 0, 0], 'radius': r}} for r in (float(spec['D']) / 2 + .015, outer)]
    faces += [{'plane_normal': [0, 0, 1.0], 'centroid': [0, 0, z]} for z in (0, width)]
    edges = []
    for side in sides(spec):
        faces += [{'cylinder': {'axis': [0, 0, 1], 'origin': _at(side, pitch, 0, 0), 'radius': r}} for r in (float(spec['d1']) / 2, d2)]
        faces.append(_plane(side, pitch, 0, t, False))
        if opened:
            faces += [_plane(side, (pitch + outer) / 2, s * d2, t / 2, True) for s in (-1, 1)]
        if half:
            edges += _mouth(side, outer, half, t)
    return faces, edges


def open_seats(fixture, spec):
    """A recorded reply set with the walls and mouths of open seats added and the closed counterbore circles removed."""
    fixture = copy.deepcopy(fixture)
    outer, pitch, d2, t, half = _numbers(spec, True)
    faces, edges = fixture['replies'][1]['faces'], fixture['replies'][2]['edges']
    centers = [_at(side, pitch, 0, 0)[:2] for side in sides(spec)]
    edges[:] = [e for e in edges if not any(all(abs(math.dist(p[:2], c) - d2) < 1e-6 for p in e.values()) for c in centers)]
    for side in sides(spec):
        faces += [_plane(side, (pitch + outer) / 2, s * d2, t / 2, True) for s in (-1, 1)]
        edges += _mouth(side, outer, half, t)
    return head_from_the_right(fixture)


def head_from_the_right(fixture):
    """The clamp screw of a recorded reply set turned around to -X, as shape revision 2 has it. Only the floor of its head seat tells the side:
    a cylinder's origin may lie anywhere on its axis."""
    floors = [f for f in fixture['replies'][1]['faces'] if f.get('plane_normal') and abs(f['plane_normal'][0]) > .99 and f['centroid'][1] < 0]
    far = max(abs(f['centroid'][0]) for f in floors)
    for face in floors:
        if abs(abs(face['centroid'][0]) - far) < 1e-7:
            face['centroid'][0], face['plane_normal'][0] = -face['centroid'][0], -face['plane_normal'][0]
    return fixture

"""Independent catalog checks of the inserted casting, never design tables."""
from runtime.check import Rows, run_measure, hole_cylinders, uniq
from .bracket import SIZES, DATA, read

SPEC = {key: {name: float(row[name]) for name in (
    'leg', 'width', 'hole_d', 'hole_from_heel', 'cover_from_heel',
    'toe_height', 'tab_projection', 'mass_g')} for key, row in SIZES.items()}
RIB = {r['key']: float(r['rib']) for r in read(DATA / 'casting.csv')}
COVER = {r['key']: r for r in read(DATA / 'cover-taps.csv')}


def rib_walls(faces):
    """The X positions of the flat casting walls square to the width, from side to side: outer, pocket, pocket, outer.

    The tabs have walls of the same direction, but lie outside the two mounting faces (y > 0 or z < 0).
    """
    return sorted(uniq([f['centroid'][0] for f in faces if f.get('plane_normal') and f.get('centroid')
                        and abs(abs(f['plane_normal'][0])-1) < 1e-9 and f['centroid'][1] < 0 < f['centroid'][2]], tol=1e-6))


def cover_taps(faces, threads, size):
    """{'left' | 'right': (bore walls, threads)} on the axis the page gives the M5 taps, across the width. Left is x below half the width.

    The two taps share one axis, so a bore wall is placed by its centroid and a thread by the middle of its length. The inner heel round
    of the 8 series lies on the same axis; it is wider than the thread and no bore.
    """
    s, major = SPEC[size], float(COVER[size]['thread'].removeprefix('M'))

    def on_axis(axis, point):
        return (abs(abs(axis[0]) - 1) < 1e-6 and abs(point[1] + s['cover_from_heel']) < .02
                and abs(point[2] - s['cover_from_heel']) < .02)
    out = {'left': ([], []), 'right': ([], [])}
    for f in faces:
        c = f.get('cylinder')
        if c and on_axis(c['axis'], c['origin']) and 2*c['radius'] < major:
            out['left' if f['centroid'][0] < s['width']/2 else 'right'][0].append(c)
    for t in threads:
        if on_axis(t['axis'], t['axis_point']):
            # start and end are given along the thread's own axis from its axis point
            low, high = sorted(t['axis_point'][0] + t['axis'][0]*t[e] for e in ('start', 'end'))
            out['left' if low + high < s['width'] else 'right'][1].append((t.get('designation'), low, high, t['axis_point']))
    return out


def cover_rows(r, part, faces, threads, source):
    """Option C: one M5 tap in each side wall, 12 from both mounting faces, from the outer face to the pocket. Without C: none."""
    s, tap, rib = SPEC[part.size], COVER[part.size], RIB[part.size]
    found = cover_taps(faces, threads, part.size)
    if not part.cover:
        r.eq('cover taps (option C not ordered)', 0, len(threads) + sum(len(bores) for bores, _ in found.values()), source)
        return
    r.eq('threads in all', int(tap['sides']), len(threads), source, 'M5 on both sides')
    for side, low, high in (('left', 0, rib), ('right', s['width']-rib, s['width'])):
        bores, mine = found[side]
        one = mine[0] if len(mine) == 1 else (None, None, None, None)
        name = side + ' cover tap'
        r.eq(name + ' thread', tap['thread'], one[0], source)
        for label, k, sign in (('upright face', 1, -1), ('base face', 2, 1)):
            r.num(f'{name} from the {label}', s['cover_from_heel'], sign*one[3][k] if one[3] else None, .005, source)
        for label, want, got in (('from', low, one[1]), ('to', high, one[2])):
            r.num(f'{name} {label}', want, got, .01, source, 'through the side wall, read from the drawing, not printed (data/cover-taps.csv)')
        radii = uniq([b['radius'] for b in bores])
        r.gap(name + ' bore diameter', float(tap['drill']), 2*radii[0] if len(radii) == 1 else None, source,
              'not printed: coarse M5 less its pitch; never checked')


def evaluate(part, measurement, faces, thickness, threads=()):
    """Read actual body bounds and cylinder axes; absent geometry fails the row."""
    r = Rows()
    s = SPEC[part.size]
    source = part.spec['source'] + ' ' + part.spec['page']
    bodies = measurement.get('bodies', [])
    r.eq('one closed casting', 1, len(bodies) if all(b.get('closed') for b in bodies) else 0, source)
    body = bodies[0] if bodies else {}
    bounds = body.get('bbox', {})
    lo, hi = bounds.get('min', [None]*3), bounds.get('max', [None]*3)
    for name, expected, actual in [
        ('width', s['width'], None if lo[0] is None else hi[0]-lo[0]),
        ('base leg', s['leg'], None if lo[1] is None else -lo[1]),
        ('upright leg', s['leg'], hi[2]),
        ('base tab projection', s['tab_projection'], None if lo[2] is None else -lo[2]),
        ('upright tab projection', s['tab_projection'], hi[1]),
    ]:
        r.num(name, expected, actual, .005, source)
    holes = hole_cylinders(faces)
    for axis in (1, 2):
        candidates = [h for h in holes if abs(h['axis'][axis]) > .999]
        hole = candidates[0] if len(candidates) == 1 else None
        label = 'upright' if axis == 1 else 'base'
        r.num(label+' mounting hole diameter', s['hole_d'], 2*hole['radius'] if hole else None, .005, source)
        centre = hole['origin'] if hole else None
        r.num(label+' hole from heel', s['hole_from_heel'], abs(centre[3-axis]) if centre else None, .005, source)
        for edge, x in [('left', centre[0] if centre else None), ('right', s['width']-centre[0] if centre else None)]:
            r.num(label+' width half '+edge, s['width']/2, x, .005, source)
    for label, value in zip(('base', 'upright'), thickness):
        r.num(label+' toe thickness', s['toe_height'], value, .005, source)
    walls = rib_walls(faces)
    for label, i in (('left', 0), ('right', 2)):
        r.num('rib thickness '+label, RIB[part.size], walls[i+1]-walls[i] if len(walls) == 4 else None, .005, source,
              'measured from the drawing, not printed (data/casting.csv)')
    cover_rows(r, part, faces, threads, source)
    return r


def check(part, design, out):
    s = SPEC[part.size]
    # Probe the printed plate inside the rib envelope, away from the drawn toe
    # fillet and the mounting hole. The rib end is not a plate-thickness datum.
    x, leg, t = s['width']/2, s['hole_from_heel']-s['hole_d'], s['toe_height']
    commands = [{'command': 'inspect.measure', 'params': {}},
                {'command': 'model.faces', 'params': {'body': part.code}}]
    for a, b in [([x, -leg+1, 0], [x, -leg+1, t]),
                 ([x, 0, leg-1], [x, -t, leg-1])]:
        commands.append({'command': 'inspect.measure', 'params': {'items': [
            {'type': 'face', 'body': part.code, 'point': a},
            {'type': 'face', 'body': part.code, 'point': b}]}})
    commands.append({'command': 'model.threads', 'params': {}})
    result = run_measure(design, commands, out, 'hblfs-casting')
    faces = result[1]['faces'] if isinstance(result[1], dict) else result[1][0]['faces']
    return evaluate(part, result[0], faces, [v.get('distance_mm') for v in result[2:4]], result[4]['threads'])

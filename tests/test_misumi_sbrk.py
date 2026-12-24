"""MISUMI sensor brackets, flag rods and disc flags: the printed values, the refusals, the two code readers, the recipes and the check."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry, rhai_static
from runtime.check import label
from tests import rhai_reader

ID = 'misumi.sbrk.sensor-bracket'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGNS = ('sbrk-bracket', 'sbrk-flag-bracket', 'sbrk-flag-rod', 'sbrk-set-disc', 'sbrk-slit-disc')
RECIPES = {d: json.loads((GEN.dir / f'parametric/{d}/{d}.recipe.json').read_text())['commands'] for d in DESIGNS}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READERS[design].parse(code)[0]['properties']['part_number'], None


# ---- the recipe as plain numbers ----

def value(expression, names):
    if not isinstance(expression, str):
        return float(expression)
    return float(eval(expression.replace(' mm', ''), {'__builtins__': {}}, dict(names)))


def solve(code):
    """(recipe, parameter values, suppressed features) with the row and the parameters the reader gives for `code`."""
    design, message = rhai_reader.read(GEN.dir, code)
    assert design, message
    reply, commands = READERS[design].parse(code)[0], RECIPES[design]
    row = next(c['params']['values'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    given = {k[6:]: v for k, v in row.items() if k.startswith('param:')}
    given.update(reply['parameters'])
    names = {}
    for c in commands:
        if c['command'] == 'parameters.add' and c['params'].get('unit') != 'text':
            names[c['params']['name']] = value(given.get(c['params']['name'], c['params']['expression']), names)
    return commands, names, {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}


def circle_of(a, b, c):
    """(center, radius) of the circle through three points of a plane."""
    d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    sq = [p[0] ** 2 + p[1] ** 2 for p in (a, b, c)]
    center = ((sq[0] * (b[1] - c[1]) + sq[1] * (c[1] - a[1]) + sq[2] * (a[1] - b[1])) / d,
              (sq[0] * (c[0] - b[0]) + sq[1] * (a[0] - c[0]) + sq[2] * (b[0] - a[0])) / d)
    return center, math.dist(center, a)


def profile(commands, name, at):
    """The outline of a sketch as [(points)]: two points for a line, three for an arc. "l3.end" and "a1.end" are looked up."""
    out, ends, inside = [], {}, False
    lines = arcs = 0
    point = lambda p: ends[p] if isinstance(p, str) else (at(p[0]), at(p[1]))
    for c in commands:
        p = c['params']
        if c['command'] == 'sketch.create':
            inside = p['name'] == name
        elif inside and c['command'] == 'sketch.line':
            for a, b in zip(p['points'], p['points'][1:]):
                lines += 1
                out.append((point(a), point(b)))
                ends[f'l{lines}.end'] = out[-1][1]
        elif inside and c['command'] == 'sketch.arc.three_point':
            arcs += 1
            out.append(tuple(point(p[k]) for k in ('start', 'through', 'end')))
            ends[f'a{arcs}.end'] = out[-1][2]
    return out


# The cylinder each thread is cut on.
HOST = {'sbrk-bracket': {'Tap': 'SensorBore'}, 'sbrk-flag-bracket': {'Tap': 'FlagBore'}, 'sbrk-flag-rod': {'Thread': 'Rod'},
        'sbrk-set-disc': {'Tap': 'Bore', 'SetTapUp': 'SetHoleUp', 'SetTapDown': 'SetHoleDown'},
        'sbrk-slit-disc': {'Tap': 'Bore', 'ClampTap': 'ClampThreadHole'}}


def host(design, thread):
    return HOST[design].get(thread) or next(cylinder for start, cylinder in HOST[design].items() if thread.rstrip('0123456789') == start)


def design_of(code):
    return 'sbrk-' + GEN.parse(code).figure


class Model:
    """What SolidCraft measures on the recipe, worked out from its boxes, cylinders, cones and sketches."""

    def __init__(self, code):
        self.design = design_of(code)
        self.commands, self.names, self.off = solve(code)
        self.faces, self.edges, self.threads = [], [], []
        self.low, self.high = [math.inf] * 3, [-math.inf] * 3
        self.features = {c['params']['name']: c for c in self.commands if c['command'].startswith('solid.')}
        self.features = {n: c for n, c in self.features.items() if n not in self.off}
        self.outline()
        for step in (lambda op: op in ('new', 'join', 'add'), lambda op: op == 'cut'):
            for name, c in self.features.items():
                kind, p = c['command'], c['params']
                if kind in ('solid.box', 'solid.cylinder', 'solid.cone') and step(p['operation']):
                    getattr(self, kind[6:])(name, p, p['operation'] == 'cut')
        for name, c in self.features.items():
            if c['command'] == 'solid.thread':
                self.thread(name, c['params'])

    def at(self, v):
        return value(v, self.names)

    def grow(self, low, high):
        self.low, self.high = [min(a, b) for a, b in zip(self.low, low)], [max(a, b) for a, b in zip(self.high, high)]

    def plane(self, axis, sign, place):
        self.faces.append({'surface_type': 'plane', 'plane_normal': [sign * (i == axis) for i in range(3)],
                           'centroid': [place * (i == axis) for i in range(3)]})

    def round(self, axis, center, radius):
        self.faces.append({'surface_type': 'cylinder', 'cylinder': {'radius': radius, 'origin': list(center), 'axis': [float(i == axis) for i in range(3)]}})

    def ring(self, radius, z):
        self.edges.append({'start': [radius, 0, z], 'mid': [-radius, 0, z], 'end': [radius, 0, z]})

    def inside(self, axis, place):
        return self.low[axis] + 1e-9 < place < self.high[axis] - 1e-9

    def box(self, name, p, cut):
        low = [self.at(v) for v in p['corner']]
        high = [a + self.at(p[k]) for a, k in zip(low, ('length', 'width', 'height'))]
        if not cut:
            self.grow(low, high)
        for axis in range(3):
            for sign, place in ((-1, low[axis]), (1, high[axis])):
                if not cut:
                    self.plane(axis, sign, place)
                elif self.inside(axis, place):
                    self.plane(axis, -sign, place)

    def cylinder(self, name, p, cut):
        base, axis, radius = [self.at(v) for v in p['base']], 'XYZ'.index(p['axis']), self.at(p['diameter']) / 2
        ends = base[axis], base[axis] + self.at(p['height'])
        self.round(axis, base, radius)
        if not cut:
            self.grow([ends[0] if i == axis else base[i] - radius for i in range(3)], [ends[1] if i == axis else base[i] + radius for i in range(3)])
            for sign, place in zip((-1, 1), ends):
                self.plane(axis, sign, place)
                if axis == 2:
                    self.ring(radius, place)
        elif name == 'ClampSeat':
            self.plane(axis, 1, ends[0])
        elif name == 'Bore':
            for z in (self.low[2], self.high[2]):
                self.ring(radius, z)

    def cone(self, name, p, cut):
        z, high = self.at(p['base'][2]), self.at(p['height'])
        low_r, top_r = self.at(p['diameter']) / 2, self.at(p['top_diameter']) / 2
        if not cut:
            self.grow([-max(low_r, top_r)] * 2 + [z], [max(low_r, top_r)] * 2 + [z + high])
        for end in (z, z + high):
            place = min(max(end, self.low[2]), self.high[2])
            self.ring(low_r + (top_r - low_r) * (place - z) / high, place)

    def outline(self):
        """The bent plate of DSB from its two sketches."""
        if self.design != 'sbrk-flag-bracket':
            return
        side = [tuple((u, -v) for u, v in part) for part in profile(self.commands, 'LProfile', self.at)]
        deep, wide = self.names['deep'], self.names['wide']
        points = [part[0] for part in side]
        turn = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))
        for part in side:
            if len(part) == 3:
                center, radius = circle_of(*part)
                self.round(1, [center[0], 0, center[1]], radius)
                continue
            dx, dz = part[1][0] - part[0][0], part[1][1] - part[0][1]
            axis = 2 if abs(dz) < 1e-9 else 0
            normal = (dz if axis == 0 else -dx) * (1 if turn > 0 else -1)
            self.plane(axis, 1 if normal > 0 else -1, part[0][0] if axis == 0 else part[0][1])
        cut = profile(self.commands, 'SideCut', self.at)
        for y, z in cut[0]:
            for x in (deep - self.names['plate'], deep):
                self.edges += [{'start': [x, k * y, z], 'end': [x, k * y, z + 1]} for k in (-1, 1)]
        center, radius = circle_of(*next(part for part in cut if len(part) == 3))
        self.round(0, [0, center[0], center[1]], radius)
        xs, zs = [p[0] for part in side for p in part], [p[1] for part in side for p in part]
        self.grow([min(xs), -wide / 2, min(zs)], [max(xs), wide / 2, max(zs)])
        self.plane(1, -1, -wide / 2)
        self.plane(1, 1, wide / 2)

    def thread(self, name, p):
        c = self.features[host(self.design, name)]['params']
        base, axis = [self.at(v) for v in c['base']], 'XYZ'.index(c['axis'])
        ends = [max(base[axis], self.low[axis]), min(base[axis] + self.at(c['height']), self.high[axis])]
        if p['extent'] == 'length':
            ends[0] = ends[1] - self.at(p['length'])
        if name == 'SetTapUp':
            ends = [self.names['bore_d'] / 2, self.names['body_d'] / 2]
        elif name == 'SetTapDown':
            ends = [-self.names['body_d'] / 2, -self.names['bore_d'] / 2]
        elif name.startswith('ClampTap'):
            ends = [-math.sqrt((self.names['outer_d'] / 2) ** 2 - self.names['clamp_a'] ** 2), -self.names['slit_w'] / 2]
        elif host(self.design, name) == 'FlagBore':
            ends = [self.names['deep'] - self.names['plate'], self.names['deep']]
        self.threads.append({'designation': p['designation'], 'axis_point': [0 if i == axis else base[i] for i in range(3)],
                             'axis': [float(i == axis) for i in range(3)], 'start': ends[0], 'end': ends[1]})

    def parts(self):
        return {'bodies': [{'closed': True, 'bbox': {'min': self.low, 'max': self.high}}]}, self.faces, self.edges, self.threads


def built(code):
    return Model(code).parts()


def results(code, parts=None):
    rows = checker.evaluate(GEN.parse(code), *(parts or built(code)))
    return {r[1]: label(r[0]) for r in rows.rows}


def failed(found):
    return {name for name, state in found.items() if state not in ('PASS', 'GAP')}


def mirrored(parts, axis, about=0.0):
    """The same model mirrored in the plane `axis` = `about`."""
    flip = lambda p: [2 * about - v if i == axis else v for i, v in enumerate(p)]
    turn = lambda n: [-v if i == axis else v for i, v in enumerate(n)]
    measurement, faces, edges, threads = parts
    box = measurement['bodies'][0]['bbox']
    a, b = flip(box['min']), flip(box['max'])
    out = []
    for f in faces:
        g = dict(f)
        if 'cylinder' in f:
            g['cylinder'] = dict(f['cylinder'], origin=flip(f['cylinder']['origin']))
        else:
            g['plane_normal'], g['centroid'] = turn(f['plane_normal']), flip(f['centroid'])
        out.append(g)
    return ({'bodies': [{'closed': True, 'bbox': {'min': list(map(min, a, b)), 'max': list(map(max, a, b))}}]}, out,
            [{k: flip(v) for k, v in e.items()} for e in edges],
            [dict(t, axis_point=flip(t['axis_point']), axis=turn(t['axis'])) for t in threads])


VALID = [line.code for line in GEN.codes() if line.valid]


class Printed(unittest.TestCase):
    def test_brackets(self):
        self.assertEqual({k: r['thread'] for k, r in cat.BRACKETS.items()},
                         {'SBRK4-8': 'M8x1', 'SBRK4-12': 'M12x1', 'DSB10': 'M10', 'DSB12': 'M12', 'DSB16': 'M16'})
        for key, printed in (('sbrk_width', 48), ('sbrk_block', 32), ('sbrk_height', 25), ('sbrk_axis', 14), ('sbrk_foot', 5), ('sbrk_pitch', 40),
                             ('sbrk_hole', 4.5), ('sbrk_depth', 8), ('dsb_width', 50), ('dsb_pitch', 30), ('dsb_hole', 9), ('dsb_height', 75),
                             ('dsb_axis', 60), ('dsb_side', 10), ('dsb_plate', 6), ('dsb_depth', 35), ('dsb_hole_from_end', 10), ('dsb_bend', 3)):
            self.assertEqual(cat.DRAWING[key], printed, key)

    def test_rods(self):
        row = lambda key: tuple(cat.RODS[key][k] for k in ('L_min', 'L_max', 'D', 'W', 'tail'))
        for key, printed in (('DGSF10', (50, 500, 10, 8, 45)), ('DGSF12', (50, 500, 12, 10, 45)), ('DGSF16', (50, 600, 16, 12, 45)),
                             ('DGM10', (50, 400, None, None, 0)), ('DGM12', (50, 400, None, None, 0)), ('DGM16', (50, 400, None, None, 0)),
                             ('DGMS10', (50, 400, None, 8, 0)), ('DGMS12', (50, 400, None, 10, 0)), ('DGMS16', (50, 400, None, 14, 0))):
            self.assertEqual(row(key), printed, key)

    def test_discs(self):
        self.assertEqual(set(cat.DISCS), {'DSS25-8', 'DSS30-10', 'DSS40-12', 'DSS40-16', 'DSS50-12', 'DSS50-16', 'DMG25-8', 'DMG30-8', 'DMG30-10',
                                          'DMG40-12', 'DMG40-16', 'DMG50-12', 'DMG50-16', 'DMGFS40-12', 'DMGFS50-12', 'DMGFS50-16'})
        row = lambda key: tuple(cat.SLITS[key][k] for k in ('M1', 'A', 'X', 'Y'))
        for typ in ('DSG', 'DMS'):
            for size, printed in (('30-10', (5, 9, 6, 6)), ('40-12', (5, 14, 7, 8)), ('40-16', (5, 14, 7, 8)), ('50-12', (6, 16.5, 10, 10)),
                                  ('50-16', (6, 16.5, 10, 10))):
                self.assertEqual(row(typ + size), printed, typ + size)
        for size in ('50-12', '50-16'):
            self.assertEqual(row('DMSL' + size), (6, 15.5, 10, 6))

    def test_scaled_sizes_are_rounded_down(self):
        for key, row in cat.SCALED.items():
            if row['seat_d'] is None:
                self.assertLess(row['pass_pt'] / row['scale_pt'], cat.SLITS[key]['M1'], key)       # smaller than the clamp screw: refused
                continue
            for size in ('seat', 'pass'):
                self.assertEqual(row[size + '_d'], math.floor(row[size + '_pt'] / row['scale_pt'] * 10 + 1e-9) / 10, (key, size))


class Codes(unittest.TestCase):
    REFUSED = {
        'SBRK4-10': 'offered: SBRK4-8, SBRK4-12', 'SBRK48': 'offered: SBRK4-8, SBRK4-12', 'DSB8': 'offered: DSB10, DSB12, DSB16',
        'DGSF8-150': 'M8 is not offered for DGSF', 'DGSF10-505': 'printed for M10: 50 to 500 mm in 5 mm steps', 'DGSF16-605': '50 to 600 mm',
        'DGSF10-45': 'L 45 is not offered', 'DGSF10-152': 'L 152 is not offered', 'DGSF10-150-20': 'write DGSF<M>-<L> in whole mm',
        'DGM10-405': '50 to 400 mm', 'KDGM12-200-10': 'write KDGM<M>-<L> in whole mm', 'DGMS16-300': 'write DGMS<M>-<L>-<S> in whole mm',
        'DGMS16-300-291': 'printed: 0 to L - 10, here 290 mm', 'DGMS10-100-2.5': 'in whole mm', 'DGMS10-100-05': 'in whole mm',
        'DSS25-10': 'offered: DSS25-8, DSS30-10', 'DSS30-8': 'offered: DSS25-8, DSS30-10', 'DMG25-10': 'offered: DMG25-8, DMG30-8',
        'DMGFS40-16': 'offered: DMGFS40-12, DMGFS50-12, DMGFS50-16', 'DMGFS30-10': 'not in the table of DMGFS',
        'DSG30-10': 'made: DSG40-12, DSG40-16', 'DMS30-10': 'made: DMS40-12, DMS40-16, DMS50-16', 'DMS50-12': 'smaller than its clamp screw', 'DMSL50-12': 'made: DMSL50-16', 'DSG40-10': 'offered: DSG40-12', 'DMSL40-12': 'offered: DMSL50-16',
    }

    def test_refusals_say_why_in_both_readers(self):
        for code, words in self.REFUSED.items():
            number, message = python(code)
            self.assertIsNone(number, code)
            self.assertIn(words, message, code)
            self.assertEqual(solidcraft(code), (None, message), code)

    def test_every_refused_code_of_codes_txt(self):
        for line in GEN.codes():
            if not line.valid:
                number, message = python(line.code)
                self.assertIsNone(number, line.code)
                self.assertEqual(solidcraft(line.code), (None, message), line.code)

    def test_both_readers_agree(self):
        sizes = [f'{d}-{m}' for d in (25, 30, 40, 50, 60) for m in (8, 10, 12, 16)] + ['4-8', '4-12', '10', '12', '16', '10-50', '16-600', '12-400-390', '12-55-7']
        for typ in cat.TYPES:
            for size in sizes:
                self.assertEqual(solidcraft(typ + size), python(typ + size), typ + size)

    def test_spelling(self):
        for code, number in (('dgsf10-150', 'DGSF10-150'), ('DGMS16-300-100', 'DGMS16-300-100'), ('DMSL 50-16', 'DMSL50-16'), ('KDGMS-10-50-0', 'KDGMS10-50-0')):
            self.assertEqual(python(code), (number, None), code)
            self.assertEqual(solidcraft(code), (number, None), code)
        for code in ('DGSF10--150', 'DGSF10-150-', 'DGSF', 'XDSB12'):
            self.assertIsNone(python(code)[0], code)
            self.assertIsNone(solidcraft(code)[0], code)

    def test_the_offered_codes(self):
        finite = {k for k, r in cat.FINITE.items() if cat.made(r)}
        self.assertLessEqual(finite, set(VALID))
        self.assertEqual({GEN.parse(c).part_type for c in VALID}, set(cat.TYPES))
        self.assertEqual({k for k in cat.FINITE if k not in finite}, {'DSG30-10', 'DMS30-10', 'DMS50-12', 'DMSL50-12'})


class EditedParts(unittest.TestCase):
    def test_every_code_reads_back_as_itself(self):
        """Editing a part starts from fields(): the code must be the one it was inserted with, black oxide K included."""
        for line in GEN.codes():
            if not line.valid:
                continue
            with self.subTest(code=line.code):
                design, message = rhai_reader.read(GEN.dir, line.code)
                self.assertIsNotNone(design, message)
                reply = READERS[design].parse(line.code)[0]
                back = READERS[design].function('fields', [reply['configuration'], reply['parameters']])
                self.assertEqual(back['part_type'] + back['rest'], line.code)


class Recipes(unittest.TestCase):
    def test_static(self):
        for design in DESIGNS:
            folder = GEN.dir / 'parametric' / design
            self.assertEqual(rhai_static.check((folder / 'generator.rhai').read_text()), [], design)
            self.assertEqual(recipe_static.check(folder), [], design)

    def test_every_thread_is_picked_on_the_wall_of_its_own_row(self):
        """At each solid.thread step the point lies on the wall of its cylinder, and the sizes are those of a row that uses the thread."""
        for design, commands in RECIPES.items():
            rows = [c['params']['values'] for c in commands if c['command'] == 'config.row']
            raw, cylinders, seen = {}, {}, 0
            for c in commands:
                p = c['params']
                if c['command'] == 'parameters.add' and p.get('unit') != 'text':
                    raw[p['name']] = p['expression']
                elif c['command'] == 'parameters.change':
                    raw.update(p['changes'])
                elif c['command'] == 'solid.cylinder':
                    cylinders[p['name']] = p
                elif c['command'] == 'solid.thread':
                    now = {}
                    for name, expression in raw.items():
                        now[name] = value(expression, now)
                    wall = cylinders[host(design, p['name'])]
                    axis = 'XYZ'.index(wall['axis'])
                    base, point = [value(v, now) for v in wall['base']], p['faces'][0]['point']
                    away = math.hypot(*[a - b for i, (a, b) in enumerate(zip(point, base)) if i != axis])
                    self.assertAlmostEqual(away, value(wall['diameter'], now) / 2, places=3, msg=(design, p['name']))
                    self.assertTrue(base[axis] < point[axis] < base[axis] + value(wall['height'], now), (design, p['name']))
                    across = [i for i in range(3) if p['from'][i] != point[i]]
                    self.assertEqual(across, [axis], (design, p['name']))
                    if f"suppress:{p['name']}" in rows[0]:
                        same = [r for r in rows if not r[f"suppress:{p['name']}"]
                                and all(abs(value(v, {}) - now[k[6:]]) < 1e-9 for k, v in r.items() if k.startswith('param:'))]
                        self.assertTrue(same, (design, p['name']))
                    seen += 1
            self.assertEqual(seen, {'sbrk-bracket': 2, 'sbrk-flag-bracket': 3, 'sbrk-flag-rod': 3, 'sbrk-set-disc': 6, 'sbrk-slit-disc': 4}[design])

    def test_no_wall_vanishes(self):
        for key, row in cat.SLITS.items():
            if cat.made(row):
                drawn = cat.SCALED[row['key']]
                self.assertGreater(row['A'] - drawn['seat_d'] / 2, row['size'] / 2, key)           # the counterbore misses the bore
                self.assertLess(row['A'] + drawn['pass_d'] / 2, row['D'] / 2, key)                 # the passage stays inside D
                self.assertLess(row['size'] / 2 + .1 + row['X'], row['D'] / 2, key)                # the slit does not cut the disc in two
        for key, row in cat.DISCS.items():
            self.assertLess(row['size'] / 2 + 1, row['D'] / 2 - row['step'] - 1, key)

    def test_every_code_of_codes_txt_passes(self):
        for code in VALID:
            self.assertEqual(failed(results(code)), set(), code)


class Sides(unittest.TestCase):
    def fails(self, code, parts, *names):
        found = failed(results(code, parts))
        for name in names:
            self.assertIn(name, found, code)

    def test_mirror_images_fail(self):
        self.fails('SBRK4-8', mirrored(built('SBRK4-8'), 2, 12.5), 'foot 5 high, its top looks up')
        self.fails('DSB12', mirrored(built('DSB12'), 0, 17.5), 'free end of the foot at x = 0, the upright at the other end')
        self.fails('DSB12', mirrored(built('DSB12'), 2, 37.5), 'thread through the upright, 60 above the underside, M12')
        self.fails('DGSF10-150', mirrored(built('DGSF10-150'), 0, 97.5), '45 of thread beyond L M10', 'wrench flats 10 long, ending 5 before the thread')
        self.fails('DGMS16-300-100', mirrored(built('DGMS16-300-100'), 0, 150), 'wrench flats 10 long, S from the end x = 0')
        self.fails('DMGFS50-12', mirrored(built('DMGFS50-12'), 2, 7), 'flange 1.5 thick at z = 0')
        self.fails('DMS40-12', mirrored(built('DMS40-12'), 0), 'clamp screw thread on -X, up to the slit, M5',
                   'Y from the axis to the floor of the counterbore, head on +X')
        self.fails('DMS40-12', mirrored(built('DMS40-12'), 1), 'slit opens to -Y and ends beyond the bore', 'A from the axis to the clamp screw, toward the opening')

    def test_wrong_sizes_fail(self):
        for code, other, name in (
                ('SBRK4-8', 'SBRK4-12', 'sensor thread through the block, axis 14 above the underside, M8x1'),
                ('DSB10', 'DSB16', 'thread through the upright, 60 above the underside, M10'),
                ('DGSF10-150', 'DGSF10-155', 'L + 45 of thread, high X side'), ('DGSF12-150', 'DGSF10-150', 'W across the wrench flats'),
                ('DGMS16-300-100', 'DGMS16-300-90', 'wrench flats 10 long, S from the end x = 0'), ('DGM10-100', 'DGMS10-100-20', 'no wrench flats'),
                ('DSS30-10', 'DMG30-10', 'd bore'), ('DMG30-10', 'DSS30-10', 'bore thread through the whole width M10'),
                ('DMG40-12', 'DMGFS40-12', 'bore and outside cylinders'), ('DMGFS50-12', 'DMG50-12', 'flange 1.5 thick at z = 0'),
                ('DMS50-16', 'DMSL50-16', 'A from the axis to the clamp screw, toward the opening'),
                ('DMSL50-16', 'DMS50-16', 'Y from the axis to the floor of the counterbore, head on +X'),
                ('DSG40-12', 'DSG50-12', 'X from the bore wall to the closed end of the slit')):
            self.fails(code, built(other), name)


if __name__ == '__main__':
    unittest.main()

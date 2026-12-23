"""MISUMI compact shaft supports: the printed values, the check, the recipe rows and the three code readers."""
import json
import math
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from tests import rhai_reader

ID = 'misumi.shmtb.compact-shaft-support'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
DESIGNS = ('set-screw', 'side-slit', 'split')
READERS = rhai_reader.readers(GEN.dir)
RECIPES = {d: json.loads((GEN.dir / f'parametric/{d}/{d}.recipe.json').read_text())['commands'] for d in DESIGNS}

# 2019 US pp.310-311, typed from the page a second time, column by column.
D = '6 8 10 12 15 16 20 25 30 35 40'.split()
WD = D[1:]


def column(text):
    return text.split()


def rows(sizes, heights, **columns):
    split = {k: column(v) for k, v in columns.items()}
    assert all(len(v) == len(sizes) for v in split.values()), columns
    listed = [h.split() for h in heights.split(',')]
    assert len(listed) == len(sizes)
    return {d: {'heights': listed[i]} | {k: (None if v[i] == '-' else float(v[i])) for k, v in split.items()} for i, d in enumerate(sizes)}


LOW = '5 10 15, 10 15 20, 10 15 20, 10 15 20, 15 20 25, 15 20 25, 15 20 25, 20 25 30, 20 25 30, 25 30 35, 25 30 35'
FLANGE = dict(L='24 26 32 32 34 34 50 50 70 70 76', T='10 12 12 12 12 12 16 16 22 22 22',
              d='4.5 4.5 4.5 4.5 4.5 4.5 6.6 6.6 9 9 9', d1='8 8 8 8 8 8 11 11 14 14 14', l='4.5 4.5 4.5 4.5 4.5 4.5 6.5 6.5 9 9 9')
SET = rows(D, LOW, H1_less_H='8 9 10 11 15 15 18 20 23 25 30', L1='14 16 20 20 23 23 34 36 48 48 58', M='4 4 4 4 4 4 6 6 6 6 6', **FLANGE)
SLIT = rows(D, LOW, H1_less_H='7 7 9 10 11.5 11.5 17 19.5 23 25 30', L1='15 17 22 22 24 24 34 36 48 48 58', C='2 2 2 2 2 2 3 3 3 3 3', **FLANGE)
SET_WIDE = rows(WD, '10 15 20, 10 15 20 25, 10 15 20 25, 15 20 25, 15 20 25, 15 20 25 30, 20 25 30, 20 25 30 35, 25 30 35, 25 30 35',
                L='34 36 38 42 42 54 60 74 78 80', H1_less_H='9 10 11 15 15 18 20 23 26 30', T='15 15 18 20 20 25 30 35 35 40',
                L1='20 22 24 28 28 36 42 52 56 58', d='6.6 6.6 6.6 6.6 6.6 9 9 11 11 11', d1='11 11 11 11 11 14 14 17.5 17.5 17.5',
                l='6.5 6.5 6.5 6.5 6.5 9 9 11 11 11', M='6 6 6 6 6 8 8 10 10 10')
SPLIT = rows(D, '10 15 20 25, (10) 15 20 25, (10) 15 20 25, (10) 15 20 25, (15) 20 25, (15) 20 25, (15) 20 25 30, (20) 25 30, '
                '(20) 25 30 35, (25) 30 35, (25) 30 35',
             H1_less_H='7 10 10 10 12 12 15 20 20 25 25', L1='14 16 20 20 23 23 34 36 48 48 56',
             Q='- 3 3 3 3 3 4 4 5 5 5', P='5 5 8 8 9 9 16 20 28 28 34', l1='- 5 5 5 5 5 7 7 8 8 8', C='2 2 2 2 2 2 2 2 3 3 3', **FLANGE)
SPLIT_WIDE = rows(WD, '10 15 20 25, 10 15 20 25, 10 15 20 25, 15 20 25, 15 20 25, 15 20 25 30, 20 25 30, 20 25 30 35, 25 30 35, 25 30 35',
                  L='34 36 38 42 42 54 60 74 78 80', H1_less_H='10 10 10 12 12 15 20 20 25 25', T='15 15 18 20 20 25 30 35 35 40',
                  L1='20 22 24 28 28 36 42 52 56 58', d='6.6 6.6 6.6 6.6 6.6 9 9 11 11 11', d1='11 11 11 11 11 14 14 17.5 17.5 17.5',
                  l='6.5 6.5 6.5 6.5 6.5 9 9 11 11 11', C='2 2 2 2 2 2 2 3 3 3')
TYPED = {'SHMT{}': SET, 'SHMT{}N': SET_WIDE, 'SHMW{}': SLIT, 'SHMP{}': SPLIT, 'SHMP{}K': SPLIT, 'SHMP{}N': SPLIT_WIDE}
TYPES = {pattern.format(x): pattern for pattern in TYPED for x in 'BMS'}
PILOT = {4: 3.3, 6: 5.0, 8: 6.8, 10: 8.5}


def offered(typ, d):
    """The listed H of a code, from the second typing."""
    table = TYPED[TYPES[typ]]
    dowel = TYPES[typ] == 'SHMP{}K'
    if d not in table or (dowel and table[d]['Q'] is None):
        return []
    words = table[d]['heights']
    return [w for w in words if '(' not in w] if dowel else [w.strip('()') for w in words]


def design_of(part):
    return {'slit': 'side-slit'}.get(part.shape, part.shape)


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


def named(design, command):
    return [c['params'] for c in RECIPES[design] if c['command'] == command]


def defaults(design):
    return {p['name']: float(p['expression']) for p in named(design, 'parameters.add') if p['unit'] != 'text'}


def config(design):
    return {p['name']: p['values'] for p in named(design, 'config.row')}


def parameters(code):
    """-> (design, parameter values, suppressed features) of the inserted part, as the reader and the row give them."""
    design = design_of(GEN.parse(code))
    reply = READERS[design].parse(code)[0]
    row = config(design)[reply['configuration']]
    values = defaults(design) | {k[6:]: float(v) for k, v in row.items() if k.startswith('param:')}
    values |= {k: float(v) for k, v in reply['parameters'].items() if k in values}
    return design, values, {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}


def evaluated(values, v):
    return float(v) if not isinstance(v, str) else eval(v, {'__builtins__': {}}, values)


def disk_part(radius, low, high, steps=20000):
    """Area of a circle of this radius, centered at the origin, between the heights low and high (midpoint sum)."""
    low, high = max(low, -radius), min(high, radius)
    if high <= low:
        return 0.0
    # in the angle z = r sin(a), so that the ends of the circle are smooth
    a, b = math.asin(low / radius), math.asin(high / radius)
    step = (b - a) / steps
    return sum(2 * (radius * math.cos(a + (i + .5) * step)) ** 2 for i in range(steps)) * step


def saddle(r, big, steps=600):
    """Integral of the bore wall's height over the drill's circle, in polar coordinates."""
    total = 0.0
    for i in range(steps):
        rho = r * (i + .5) / steps
        for j in range(steps // 4):
            angle = 2 * math.pi * (j + .5) / (steps // 4)
            total += math.sqrt(big * big - (rho * math.sin(angle)) ** 2) * rho
    return total * (r / steps) * (2 * math.pi / (steps // 4))


SADDLES = {}


def built(design, values, off):
    """CALCULATED replies of inspect.measure, model.faces and model.threads for the recipe's boxes and cylinders. SolidCraft did not make them."""
    at = lambda v: evaluated(values, v)
    bodies, slit, bore, holes, threads = {}, None, None, [], []
    for command in RECIPES[design]:
        kind, p = command['command'], command['params']
        if p.get('name') in off:
            continue
        if kind == 'solid.box':
            corner, size = [at(v) for v in p['corner']], [at(p[k]) for k in ('length', 'width', 'height')]
            box = corner, [c + s for c, s in zip(corner, size)]
            if p['operation'] == 'new':
                bodies[p['body_name']] = box
            else:
                slit = box
        elif kind == 'solid.cylinder':
            base, r = [at(v) for v in p['base']], at(p['diameter']) / 2
            if p['axis'] == 'X':
                bore = base[1], base[2], r
            else:
                holes.append((p['name'], base[0], base[1], base[2], base[2] + at(p['height']), r, p['targets']))
        elif kind == 'solid.thread':
            drill = next(h for h in holes if h[0] == p['name'].replace('Thread', 'Bore'))
            top = max(b[1][2] for b in bodies.values())
            r = drill[5]
            low = bore[1] + math.sqrt(bore[2] ** 2 - r * r)
            threads.append({'designation': p['designation'], 'axis': [0, 0, 1], 'axis_point': [drill[1], drill[2], -1], 'start': low + 1, 'end': top + 1})
    by, bz, br = bore
    measured, faces = [], {}
    for name, ((x0, y0, z0), (x1, y1, z1)) in bodies.items():
        out = faces[name] = []
        flat = lambda x, y, z, normal, area: out.append({'plane_normal': normal, 'centroid': [x, y, z], 'area': area})
        thick = x1 - x0
        volume = thick * (y1 - y0) * (z1 - z0) - thick * disk_part(br, z0 - bz, z1 - bz)
        out.append({'cylinder': {'origin': [-1, by, bz], 'axis': [1, 0, 0], 'radius': br}})
        mine = [h for h in holes if name in h[6]]
        for n, x, y, a, b, r, _ in mine:
            out.append({'cylinder': {'origin': [x, y, a], 'axis': [0, 0, 1], 'radius': r}})
        drills = {(x, y): r for n, x, y, a, b, r, _ in mine if n.startswith('MountHole')}
        sinks = {(x, y): (a, r) for n, x, y, a, b, r, _ in mine if n.startswith('Counterbore')}
        for (x, y), r in drills.items():
            floor, big = sinks.get((x, y), (z1, r))
            floor = min(floor, z1)
            volume -= math.pi * r * r * (floor - z0) + math.pi * big * big * (z1 - floor)
            if (x, y) in sinks:
                flat(x, y, floor, [0, 0, 1], math.pi * (big * big - r * r))
        dowels = [h for h in mine if h[0].startswith('DowelHole')]
        for n, x, y, a, b, r, _ in dowels:
            volume -= math.pi * r * r * (b - z0)
            flat(x, y, b, [0, 0, -1], math.pi * r * r)
        tops = sum(math.pi * s[1] ** 2 for s in sinks.values()) if sinks else 0
        for n, x, y, a, b, r, _ in mine:
            if n.startswith('TopBore'):
                SADDLES.setdefault((r, br), saddle(r, br))
                volume -= math.pi * r * r * (z1 - bz) - SADDLES[r, br]
                tops += math.pi * r * r
        under = thick * (y1 - y0) - sum(math.pi * r * r for r in drills.values()) - sum(math.pi * h[5] ** 2 for h in dowels)
        if slit:
            (_, sy0, sz0), (_, sy1, sz1) = slit
            chord = lambda z: math.sqrt(br * br - (z - bz) ** 2) if abs(z - bz) < br else 0
            for sign in (-1, 1):
                edge = sy1 if sign > 0 else sy0
                if edge * sign <= chord(sz0):
                    continue
                for z, normal in ((sz0, 1), (sz1, -1)):
                    cut = sum(math.pi * r * r for (x, y), r in drills.items() if y * sign > 0)
                    flat(thick / 2, sign * (y1 + chord(z)) / 2, z, [0, 0, normal], thick * (y1 - chord(z)) - cut)
                volume -= thick * ((y1) * (sz1 - sz0) - disk_part(br, sz0 - bz, sz1 - bz) / 2)
                volume += sum(math.pi * r * r * (sz1 - sz0) for (x, y), r in drills.items() if y * sign > 0)
        if z0 == 0:
            flat(thick / 2, (y0 + y1) / 2, z0, [0, 0, -1], under)
        if len(bodies) == 1 or z0 > 0:
            flat(thick / 2, (y0 + y1) / 2, z1, [0, 0, 1], thick * (y1 - y0) - tops)
        if len(bodies) == 2:                            # the slit faces of the two halves
            z, normal = (z1, 1) if z0 == 0 else (z0, -1)
            half = math.sqrt(br * br - (z - bz) ** 2)
            for sign in (-1, 1):
                cut = sum(math.pi * r * r for (x, y), r in drills.items() if y * sign > 0)
                flat(thick / 2, sign * (y1 + half) / 2, z, [0, 0, normal], thick * (y1 - half) - cut)
        measured.append({'name': name, 'closed': True, 'volume_mm3': volume, 'bbox': {'min': [x0, y0, z0], 'max': [x1, y1, z1]}})
    return {'bodies': measured}, faces, threads


def failed(code, replies):
    return [r[1] for r in checker.evaluate(GEN.parse(code), *replies).rows if not r[0]]


def turned(replies, axis, about):
    """The part mirrored: upside down (axis 2, about half its height) or left for right (axis 1, about 0)."""
    measured, faces, threads = json.loads(json.dumps(replies))
    turn = lambda p: [2 * about - v if i == axis else v for i, v in enumerate(p)]
    flip = lambda n: [-v if i == axis else v for i, v in enumerate(n)]
    for body in measured['bodies']:
        a, b = turn(body['bbox']['min']), turn(body['bbox']['max'])
        body['bbox'] = {'min': [min(p) for p in zip(a, b)], 'max': [max(p) for p in zip(a, b)]}
    for body in faces.values():
        for face in body:
            if 'cylinder' in face:
                face['cylinder']['origin'] = turn(face['cylinder']['origin'])
            else:
                face['centroid'], face['plane_normal'] = turn(face['centroid']), flip(face['plane_normal'])
    for thread in threads:
        thread['axis_point'], thread['axis'] = turn(thread['axis_point']), flip(thread['axis'])
    return measured, faces, threads


SAMPLES = ('SHMTB6-5', 'SHMTM20-15', 'SHMTSN12-20', 'SHMTBN40-35', 'SHMWB6-5', 'SHMWS40-30', 'SHMPB6-10', 'SHMPM20-15',
           'SHMPSK8-15', 'SHMPBK40-35', 'SHMPBN8-10', 'SHMPSN40-25')


class Printed(unittest.TestCase):
    def test_every_table_as_typed_a_second_time(self):
        for pattern, typed in TYPED.items():
            typ = pattern.format('B')
            table = cat.table(typ)
            self.assertEqual(list(table), list(typed), typ)
            for d, row in typed.items():
                got = table[d]
                self.assertEqual(cat.printed(got['heights']), [w.strip('()') for w in row['heights']], f'{typ}{d}')
                if 'heights_no_dowel' in got:
                    self.assertEqual(cat.printed(got['heights_no_dowel']), [w.strip('()') for w in row['heights'] if '(' in w], d)
                for name, value in row.items():
                    if name != 'heights':
                        self.assertEqual(got[name], value, f'{typ}{d} {name}')

    def test_types(self):
        self.assertEqual(sorted(cat.TYPES), sorted(TYPES))
        for typ, kind in cat.TYPES.items():
            x = typ[4]
            material = '304 stainless steel' if x == 'S' else '1045 carbon steel or equivalent'
            surface = {'B': 'black oxide', 'M': 'electroless nickel plating', 'S': 'none printed'}[x]
            self.assertEqual((kind['material'], kind['surface']), (material, surface), typ)

    def test_tap_drill_is_the_size_less_the_coarse_pitch(self):
        for size, row in cat.THREADS.items():
            self.assertLess(abs(float(size) - row['pitch'] - row['pilot']), .051)


    def test_every_row_cites_the_page_that_prints_it(self):
        for (shape, series), table in cat.TABLES.items():
            for d, row in table.items():
                self.assertEqual(row['page'], 311 if shape == 'split' else 310, f'{shape} {series} {d}')
        for key, row in {**cat.TYPES, **cat.NOT_PRINTED}.items():
            self.assertEqual(row['page'], 311 if row['shape'] == 'split' else 310, key)


class Shape(unittest.TestCase):
    def test_the_tap_drill_size_is_never_verified(self):
        for code in ('SHMTB6-5', 'SHMTBN40-35'):
            rows_ = checker.evaluate(GEN.parse(code), *built(*parameters(code))).rows
            self.assertEqual([r[0] for r in rows_ if 'tap drill' in r[1]], [checker.GAP], code)
            self.assertEqual([r[1] for r in rows_ if r[0] != checker.GAP and 'tap drill' in ' '.join(map(str, r[1:]))], [], code)

    def test_rows(self):
        self.assertEqual(list(config('set-screw')), [*D, *('W' + d for d in WD)])
        self.assertEqual(list(config('side-slit')), D)
        self.assertEqual(list(config('split')), [*D, *('K' + d for d in WD), *('W' + d for d in WD)])
        for name, row in config('set-screw').items():
            m = int((SET_WIDE[name[1:]] if name.startswith('W') else SET[name])['M'])
            self.assertEqual({k[9:] for k, v in row.items() if k.startswith('suppress:') and not v}, {f'TopBore{m}', f'TopThread{m}'}, name)
        for name, row in config('split').items():
            made = {k[9:] for k, v in row.items() if k.startswith('suppress:') and not v}
            self.assertEqual(made, {'DowelHoleLeft', 'DowelHoleRight'} if name.startswith('K') else set(), name)

    def test_threads_are_picked_on_the_wall_of_a_hole_that_exists(self):
        values = defaults('set-screw')
        made = {}
        count = 0
        for command in RECIPES['set-screw']:
            p = command['params']
            if command['command'] == 'solid.cylinder':
                made[p['name']] = p
            elif command['command'] == 'timeline.suppress':
                made.pop(p['feature'], None)
            elif command['command'] == 'solid.thread':
                count += 1
                drill = made[p['name'].replace('Thread', 'Bore')]
                self.assertEqual([n for n in made if n.startswith('TopBore')], [drill['name']])
                x, y, z = p['faces'][0]['point']
                r = drill['diameter'] / 2
                self.assertEqual(2 * r, PILOT[int(p['designation'][1:])])
                self.assertAlmostEqual(math.hypot(x - evaluated(values, drill['base'][0]), y), r)
                self.assertTrue(values['height'] + values['shaft_d'] / 2 < z < values['height'] + values['top_h'])
                self.assertGreater(p['from'][2], 35 + 40)
        self.assertEqual(count, 4)

    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code, built(*parameters(line.code))), [])

    def test_swapped_letters_fail(self):
        swaps = ['block_l hole_pitch', 'thickness shaft_d', 'height top_h', 'mount_d cbore_d', 'mount_d cbore_depth', 'thickness top_h',
                 'slit_c dowel_d', 'dowel_d dowel_depth', 'dowel_pitch hole_pitch', 'cbore_depth slit_c']
        for code in SAMPLES:
            design, values, off = parameters(code)
            for swap in swaps:
                a, b = swap.split()
                if a not in values or b not in values or values[a] == values[b]:
                    continue
                if 'dowel' in swap and not GEN.parse(code).dowel:
                    continue
                with self.subTest(code=code, swap=swap):
                    try:
                        replies = built(design, values | {a: values[b], b: values[a]}, off)
                    except ValueError:                  # no such solid
                        continue
                    self.assertNotEqual(failed(code, replies), [])

    def test_a_small_change_of_each_dimension_fails(self):
        row_of = dict(shaft_d='D shaft bore', height='H datum A', block_l='L left', top_h='H1 datum', thickness='T front', hole_pitch='L1 / 2',
                      mount_d='mounting hole: d', cbore_d='d1 counterbore', cbore_depth='counterbore depth', slit_c='C / 2 below',
                      dowel_pitch='P dowel', dowel_d='dowel hole: Q', dowel_depth='l1 depth')
        for code in SAMPLES:
            design, values, off = parameters(code)
            for name, row in row_of.items():
                if name not in values or (name.startswith('dowel') and not GEN.parse(code).dowel):
                    continue
                with self.subTest(code=code, parameter=name):
                    self.assertIn(row, ' '.join(failed(code, built(design, values | {name: values[name] + .1}, off))))

    def test_upside_down_fails(self):
        for code in SAMPLES:
            part = GEN.parse(code)
            top = part.height + part.spec['H1_less_H']
            wrong = ' '.join(failed(code, turned(built(*parameters(code)), 2, top / 2)))
            self.assertNotEqual(wrong, '', code)
            self.assertIn('counterbore', wrong, code)

    def test_the_side_slit_on_the_left_fails(self):
        for code in ('SHMWB6-5', 'SHMWS40-30'):
            wrong = failed(code, turned(built(*parameters(code)), 1, 0))
            self.assertIn('left side: no slit', wrong)
            self.assertIn('right slit: lower face, C / 2 below the bore axis', wrong)

    def test_missing_or_extra_features_fail(self):
        for code in ('SHMTB6-5', 'SHMTBN40-35'):
            design, values, off = parameters(code)
            measured, faces, threads = built(design, values, off)
            self.assertIn('threads in all', failed(code, (measured, faces, [])))
            self.assertIn('set screw: M', failed(code, (measured, faces, [dict(threads[0], designation='M5')])))
        for code, other in (('SHMPSK8-15', {'DowelHoleLeft', 'DowelHoleRight'}), ('SHMPB8-10', set())):
            design, values, off = parameters(code)
            self.assertIn('dowel holes', failed(code, built(design, values, off ^ {'DowelHoleLeft', 'DowelHoleRight'})))

    def test_the_dowel_place_along_t_is_a_gap_and_never_a_pass(self):
        rows_ = checker.evaluate(GEN.parse('SHMPSK8-15'), *built(*parameters('SHMPSK8-15'))).rows
        self.assertEqual([r[0] for r in rows_ if 'place along T' in r[1]], [checker.GAP] * 2)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        for code in ('SHMPB8-10', 'SHMPSN40-30', 'SHMTB10-10'):
            self.assertEqual(self.same(code), (code, None))

    def test_exactly_the_printed_heights_are_accepted(self):
        for typ in TYPES:
            for n in range(5, 42):
                for h in range(5, 45, 5):
                    want = str(h) in offered(typ, str(n))
                    self.assertEqual(self.same(f'{typ}{n}-{h}')[1] is None, want, f'{typ}{n}-{h}')

    def test_refusals_name_the_right_code(self):
        for code, right in (('SHMTB10-10.0', 'SHMTB10-10'), ('SHMPBK8-10', 'SHMPB8-10'), ('SHMPBK8-10.0', 'SHMPB8-10'),
                            ('SHMPBK6-15', 'SHMPB6-15'), ('SHMPSK8-15.0', 'SHMPSK8-15')):
            self.assertTrue(self.same(code)[1].endswith(f'order {right}'), code)
            self.assertIsNone(self.same(right)[1])
        for code in ('SHMTB10-12.5', 'SHMPBN8-30', 'SHMPBK6-30'):
            self.assertNotIn('order', self.same(code)[1])
        for typ, row in cat.NOT_PRINTED.items():
            self.assertIn(f"nearest: {row['nearest']} ", self.same(f'{typ}10-15')[1])
            self.assertIn(row['nearest'], cat.TYPES)
        for code in ('SHMTA10-10', 'SHMWA10-10', 'SHMPA10-10'):     # no aluminum type: neither reader knows the letters
            self.assertIsNotNone(python(code)[1], code)
            self.assertEqual(solidcraft(code), (None, 'no template'), code)

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 20)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_every_size_row_has_a_sample(self):
        got = {(design_of(p), p.row) for p in (GEN.parse(l.code) for l in GEN.codes() if l.valid)}
        self.assertEqual(got, {(d, row) for d in DESIGNS for row in config(d)})

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(310)
        kinds = [*cat.TYPES, *cat.NOT_PRINTED, 'shmpbk', 'SHM', 'SHMTX']
        for _ in range(1500):
            code = (rng.choice(kinds) + rng.choice(['', '', '', '-', ' ', '.', '--']) + rng.choice(['6', '8', '10', '16', '20', '40', '7', '010', '400', ''])
                    + rng.choice(['-', '-', '-', '', '--', '.']) + rng.choice(['5', '10', '15', '25', '30', '12.5', '25.0', '40', '040', '.5', '5.', '0', '']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-KN0.7') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template') or 'ordering code' in str(theirs[1]):      # not a code to either reader, whatever it quotes
                self.assertIsNotNone(ours[1], code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_codes_belong_to_this_generator_alone(self):
        for code in ('SHMTB10-10', 'SHMTSN40-35', 'SHMWM6-5', 'SHMPBK8-15'):
            self.assertEqual(registry.find(code).id, ID)
        for code in ('SHSTB8-25', 'SHWTB8-25', 'SHTB8-25', 'SHPTB8-10'):
            self.assertEqual(GEN.matches(code), [])


if __name__ == '__main__':
    unittest.main()

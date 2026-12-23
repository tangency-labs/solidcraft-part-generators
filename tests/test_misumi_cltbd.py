"""MISUMI side mounting brackets for stand posts: the printed values, the check, the recipe rows and the two code readers."""
import csv
import json
import math
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry, rhai_static
from tests import rhai_reader

ID = 'misumi.cltbd.stand-bracket'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
CAST, DOWEL, SLOTTED, COMPACT, BLOCK = cat.DESIGNS

# 2019 US pp.2250 and 2251, typed from the page a second time.
CASTING = 'D A B L T F G K J h H E d d1 Z MA W P'
PRINTED = {
    CAST: (CASTING, '''20 65 45 45 12 50 25 6.6 13 22 15 30 6.6 11 6.5 6 2 6
                       25 80 60 53 12 60 36 9 18 27 18 35 6.6 11 6.5 6 2 8
                       30 90 60 60 15 70 36 9 18 30 21 45 9 14 9 8 2 8
                       35 105 80 68 15 80 40 11 20 35 24 50 9 14 9 8 3 10
                       40 115 80 76 15 90 40 11 20 38 27 60 11 17.5 11 10 3 10
                       50 135 100 87 18 105 50 14 24 43 33 70 11 17.5 11 10 3 10'''),
    SLOTTED: ('D A B L T G F J K h H E d d1 Z MA W', '''20 65 45 45 12 25 47.5 5.5 6.6 22 15 30 6.6 11 6.5 6 2
                       25 80 60 53 12 36 57.5 7.5 9 27 18 35 6.6 11 6.5 6 2
                       30 90 60 60 15 36 67.5 7.5 9 30 21 45 9 14 9 8 2
                       35 105 80 68 15 40 77.5 9.5 11 35 24 50 9 14 9 8 3
                       40 115 80 76 15 40 87.5 9.5 11 38 27 60 11 17.5 11 10 3
                       50 135 100 87 18 50 102.5 12.5 14 43 33 70 11 17.5 11 10 3'''),
    COMPACT: ('D A B L T F G K h H E d d1 Z MA W', '''20 60 30 45 12 45 18 6.6 22 15 30 6.6 11 6.5 6 2
                       25 73 45 53 12 54 30 9 27 18 35 6.6 11 6.5 6 2
                       30 83 45 60 15 64 30 9 30 21 45 9 14 9 8 2
                       35 94 60 68 15 72 35 11 35 24 50 9 14 9 8 2
                       40 104 60 76 15 82 35 11 38 27 60 11 17.5 11 10 3
                       50 118 75 87 18 94 45 14 43 33 70 11 17.5 11 10 3'''),
    BLOCK: ('D A B M S1 S2 h H E d d1 Z MA W', '''10 35 35 4 10 18 18 10.5 16 5 8 4.5 4 2
                       12 38 35 5 12 18 20 11.5 19 5.5 9.5 5.5 5 2
                       15 45 40 6 13 20 25 12.5 23 6.6 11 6.5 6 2
                       20 53 45 6 18 25 30 15 30 6.6 11 6.5 6 2
                       25 59 60 8 17 36 33 18 35 6.6 11 6.5 6 2
                       30 67 60 8 29 36 37 21 45 9 14 9 8 2''')}
PRINTED = {d: {row.split()[0]: {k: float(v) for k, v in zip(head.split(), row.split()) if v != '-'} for row in rows.splitlines()}
           for d, (head, rows) in PRINTED.items()}
PRINTED[DOWEL] = {k: r for k, r in PRINTED[CAST].items() if float(k) <= 30}     # P is printed up to D 50, the types are offered up to D 30
ALL, SMALL = '20 25 30 35 40 50', '10 12 15'
OFFERED = {'CLTBD': ALL, 'CLTMD': ALL, 'CLPBD': '20 25 30', 'CLPMD': '20 25 30', 'CLNB': '20 25 30 40', 'CLNM': ALL, 'CLNA': '20 25 50', 'CLNS': '20 25',
           'CLCB': ALL, 'CLCNM': ALL, 'CLCBM': ALL, 'CLCAM': ALL, 'CLCS': '20 25 30', 'CLHB': SMALL, 'CLHNM': SMALL,
           'CLHBM': SMALL + ' 20 25 30', 'CLHAM': SMALL + ' 20 25 30', 'CLHS': SMALL + ' 20 25 30'}
DESIGN = {'CLT': CAST, 'CLP': DOWEL, 'CLN': SLOTTED, 'CLC': COMPACT, 'CLH': BLOCK}
SAMPLES = {CAST: ('CLTBD20', 'CLTMD35', 'CLTBD50'), DOWEL: ('CLPBD20', 'CLPMD30'), SLOTTED: ('CLNB20', 'CLNM35', 'CLNA50'),
           COMPACT: ('CLCB20', 'CLCNM35', 'CLCAM50'), BLOCK: ('CLHB10', 'CLHBM25', 'CLHS30')}
LETTERS = dict(post_d='D', width_b='B', reach_l='L', bore_h='h', screw_h='H', body_e='E', clear_d='d', cbore_d='d1', cbore_z='Z', slit_w='W', flange_a='A',
               flange_t='T', hole_f='F', hole_g='G', hole_k='K', head_j='J', slot_j='J', dowel_p='P', mount_s1='S1', mount_s2='S2')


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


def recipe(design):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


def named(design, command):
    return [c['params'] for c in recipe(design) if c['command'] == command]


def defaults(design):
    return {p['name']: float(p['expression']) for p in named(design, 'parameters.add') if p['unit'] != 'text'}


def row_of(design, name):
    return next(p['values'] for p in named(design, 'config.row') if p['name'] == name)


def parameters(code):
    """-> (design, parameter values, suppressed features) of the inserted part, as the reader and the row give them."""
    design = GEN.parse(code).design
    reply = READERS[design].parse(code)[0]
    row = row_of(design, reply['configuration'])
    values = defaults(design) | {k[6:]: float(v) for k, v in row.items() if k.startswith('param:')}
    return design, values, {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}


def value(expression, values):
    return float(expression) if not isinstance(expression, str) else float(eval(expression, {'__builtins__': {}}, values))


def integral(function, low, high, steps=2000):
    """Midpoints in the angle, so that the square root at the ends of a chord does no harm."""
    half, middle = (high - low) / 2, (high + low) / 2
    return sum(function(middle - half * math.cos(math.pi * (i + .5) / steps)) * half * math.sin(math.pi * (i + .5) / steps) * math.pi / steps
               for i in range(steps))


def built(design, values, off):
    """CALCULATED replies of inspect.measure, model.faces and model.threads for the recipe's features. SolidCraft did not make them."""
    at = lambda e: value(e, values)
    faces, threads, tools, sketches, sketch = [], [], [], {}, None
    flat = lambda centroid, normal, area: faces.append({'surface_type': 'plane', 'plane_normal': normal, 'centroid': centroid, 'area': area})
    cuts, blank = [], {}
    for command in recipe(design):
        kind, p = command['command'], command['params']
        if p.get('name') in off:
            continue
        if kind == 'sketch.create':
            sketch = sketches[p['name']] = []
        elif kind == 'sketch.line':
            sketch.append([[at(v) for v in q] for q in p['points'] if not isinstance(q, str)])
        elif kind == 'sketch.arc.three_point':
            sketch.append([[at(v) for v in p['through']]])
        elif p.get('operation') == 'new':
            if kind == 'solid.box':
                assert [at(v) for v in p['corner']] == [-at(p['length']) / 2, -at(p['width']) / 2, 0]
                y, z = at(p['width']) / 2, at(p['height'])
                blank.update(width=at(p['length']), points=[[-y, 0], [y, 0], [y, z], [-y, z]])
            else:
                blank.update(width=at(p['distance']), points=sketches[p['sketch']][0])
        elif p.get('operation') == 'cut':
            cuts.append((kind, p))
        elif kind == 'solid.thread':
            threads.append(p)
    points, wide = blank['points'], blank['width']
    volume = 0
    for (y0, z0), (y1, z1) in zip(points, points[1:] + points[:1]):
        volume += (y0 * z1 - y1 * z0) / 2 * wide
        if length := math.hypot(y1 - y0, z1 - z0):
            flat([0, (y0 + y1) / 2, (z0 + z1) / 2], [0, (z1 - z0) / length, (y0 - y1) / length], length * wide)
    across, reach = max(q[0] for q in points), max(q[1] for q in points)
    arm = max(q[0] for q in points if q[1] == reach)
    thick = min(q[1] for q in points if q[1] > 0 and q[0] == across)
    post = next(p for k, p in cuts if p['name'] == 'PostBore')
    by, bz, br = at(post['base'][1]), at(post['base'][2]), at(post['diameter']) / 2
    faces.append({'cylinder': {'origin': [-1, by, bz], 'axis': [1, 0, 0], 'radius': br}})
    volume -= math.pi * br * br * wide
    slit = next(p for k, p in cuts if p['name'] == 'Slit')
    low, z0 = at(slit['corner'][1]), at(slit['corner'][2])
    high, z1 = low + at(slit['width']), min(z0 + at(slit['height']), reach)
    volume -= wide * integral(lambda y: z1 - max(z0, bz + math.sqrt(br * br - y * y)), low, high)
    flat([0, low, (z0 + z1) / 2 + br / 2], [0, 1, 0], 1)
    flat([0, high, (z0 + z1) / 2 + br / 2], [0, -1, 0], 1)
    places = {}
    for kind, p in cuts:
        name = p['name']
        if name.startswith('CornerCut'):
            (x0, y0), (x1, y1), _ = sketches[p['sketch']][0]
            c = wide / 2 + across - abs(x0) - abs(y0)
            a, b = math.copysign(1, x0 + x1), math.copysign(1, y0 + y1)
            flat([a * (wide - c) / 2, b * (across - c / 2), thick / 2], [a * math.sqrt(.5), b * math.sqrt(.5), 0], c * math.sqrt(2) * thick)
            volume -= c * c / 2 * thick
        elif name.startswith('Slot'):
            (start, end), _, (right, _), _ = sketches[p['sketch']] if len(sketches[p['sketch']][2]) == 2 else (
                sketches[p['sketch']][0], 0, (sketches[p['sketch']][2][0], 0), 0)
            r, x = (right[0] - start[0]) / 2, (right[0] + start[0]) / 2
            for y in (start[1], end[1]):
                faces.append({'cylinder': {'origin': [x, y, -1], 'axis': [0, 0, 1], 'radius': r}})
            volume -= (math.pi * r * r + 2 * r * (end[1] - start[1])) * thick
        elif kind == 'solid.cylinder' and name != 'PostBore':
            axis = 'XYZ'.index(p['axis'])
            base, r = [at(v) for v in p['base']], at(p['diameter']) / 2
            others = tuple(round(v, 6) for i, v in enumerate(base) if i != axis)
            places.setdefault((axis, others), []).append((base[axis], base[axis] + at(p['height']), r))
            faces.append({'cylinder': {'origin': base, 'axis': [float(i == axis) for i in range(3)], 'radius': r}})
    bores = {}
    for (axis, others), holes in places.items():
        solid = [(-arm, low), (high, arm)] if axis == 1 else [(0, thick if thick < reach else bz)]
        inside = lambda v: any(a < v < b for a, b in solid)
        width = lambda v: max([r for a, b, r in holes if a < v < b], default=0) if inside(v) else math.inf
        stops = sorted({v for a, b, _ in holes for v in (a, b)} | {v for s in solid for v in s})
        for v in stops:
            before, after = width(v - 1e-6), width(v + 1e-6)
            if before != after and math.inf not in (before, after):
                normal = [0, 0, 0]
                normal[axis] = 1 if after > before else -1
                flat([others[0], v, others[1]] if axis == 1 else [*others, v], normal, math.pi * abs(after ** 2 - before ** 2))
        for a, b in zip(stops, stops[1:]):
            r = width((a + b) / 2)
            volume -= 0 if r == math.inf else math.pi * r * r * (b - a)
        bores[axis, others] = [(max(a, c), min(b, d), r) for a, b, r in holes for c, d in solid if max(a, c) < min(b, d)]
    replies = []
    for p in threads:
        # SolidCraft takes the bore end nearest to `from` and runs from there into the bore. The tap drill is the smallest bore on the line.
        axis = 1 if p['name'].startswith('Clamp') else 2
        way = -1 if p['name'].count('Back') else 1 if p['name'].count('Front') else 0
        key = min((k for k in bores if k[0] == axis), key=lambda k: abs(k[1][0] - way * 1000) + (0 if axis == 1 else abs(
            k[1][1] - (1000 if 'Upper' in p['name'] else -1000))))
        a, b, _ = min(bores[key], key=lambda h: h[2])
        start, length = (a if abs(p['from'][axis] - a) < abs(p['from'][axis] - b) else b), at(p['length'])
        a, b = (start, start + length) if start == a else (start - length, start)
        point = [key[1][0], -1, key[1][1]] if axis == 1 else [*key[1], -1]
        replies.append({'designation': p['designation'], 'axis': [float(i == axis) for i in range(3)], 'axis_point': point, 'start': a + 1, 'end': b + 1})
    box = {'min': [-wide / 2, -across, min(q[1] for q in points)], 'max': [wide / 2, across, reach]}
    return {'bodies': [{'name': 'Bracket', 'closed': True, 'volume_mm3': volume, 'bbox': box}]}, faces, replies


def failed(code, replies):
    return [r[1] for r in checker.evaluate(GEN.parse(code), *replies).rows if not r[0]]


def flipped(replies, axis, about=0.0):
    """The mirror image of the part, in the plane where this coordinate is `about`."""
    measured, faces, threads = json.loads(json.dumps(replies))
    turn = lambda p: [2 * about - v if i == axis else v for i, v in enumerate(p)]
    sign = lambda n: [-v if i == axis else v for i, v in enumerate(n)]
    box = measured['bodies'][0]['bbox']
    a, b = turn(box['min']), turn(box['max'])
    box.update(min=[min(p) for p in zip(a, b)], max=[max(p) for p in zip(a, b)])
    for face in faces:
        if 'cylinder' in face:
            face['cylinder']['origin'] = turn(face['cylinder']['origin'])
        else:
            face['centroid'], face['plane_normal'] = turn(face['centroid']), sign(face['plane_normal'])
    for thread in threads:
        thread['axis_point'], thread['axis'] = turn(thread['axis_point']), sign(thread['axis'])
    return measured, faces, threads


class Printed(unittest.TestCase):
    def test_every_cell_of_the_size_tables(self):
        for design, sizes in PRINTED.items():
            table = {k: r for k, r in cat.SIZES[design].items() if design != DOWEL or k in sizes}
            self.assertEqual(list(table), list(sizes))
            for d, want in sizes.items():
                got = {k: v for k, v in table[d].items() if k not in ('D_upper', 'P_upper', 'screws', 'source', 'page', 'status') and v not in ('', None)}
                self.assertEqual(got, want, (design, d))
                self.assertEqual(table[d]['page'], 2251 if design in (COMPACT, BLOCK) else 2250)

    def test_types_and_the_sizes_they_are_offered_in(self):
        self.assertEqual({k: ' '.join(cat.offered(k)) for k in cat.TYPES}, OFFERED)
        iron, steel, stainless, aluminum = '65-45-12 S.G. cast iron', '1018 carbon steel or equivalent', '304 stainless steel', 'aluminum alloy'
        nickel, black = 'electroless nickel plating', 'black oxide'
        finish = {'BD': (iron, 'black oxide or phosphate conversion coating'), 'MD': (iron, nickel), 'B': (steel, black), 'M': (steel, nickel), 'NM': (steel, nickel),
                  'A': (aluminum, 'clear anodize'), 'AM': (aluminum, 'clear anodize'), 'BM': (aluminum, 'black anodize'), 'S': (stainless, 'none printed')}
        for typ, kind in cat.TYPES.items():
            self.assertEqual((kind['material'], kind['surface'], kind['design']), (*finish[typ[3:]], DESIGN[typ[:3]]), typ)
            self.assertEqual('stainless' in kind['accessories'], 'black' not in kind['surface'], typ)
            self.assertEqual('dowel pins' in kind['accessories'], typ.startswith('CLP'), typ)

    def test_the_number_of_codes_the_readme_states(self):
        counts = {d: sum(len(cat.offered(k)) for k, t in cat.TYPES.items() if t['design'] == d) for d in cat.DESIGNS}
        self.assertEqual(list(counts.values()), [12, 6, 15, 27, 24])
        text = (GEN.dir / 'README.md').read_text()
        for n in counts.values():
            self.assertIn(f'| {n} |', text)
        self.assertIn(f'{sum(counts.values())} codes', text)

    def test_tap_drill_is_the_size_less_the_coarse_pitch(self):
        for size, row in cat.THREADS.items():
            self.assertLess(abs(float(size) - row['pitch'] - row['pilot']), .051)

    def test_scaled_sizes_follow_the_drawing(self):
        """Each is the smallest result of all printed lengths of the figure, rounded down to 0.1 mm."""
        targets = {CAST: ('cast', ('recess_mouth', 'recess_floor')), DOWEL: ('dowel', ('recess_mouth', 'recess_floor')), BLOCK: ('block', ('thread_depth', 'drill_depth'))}
        for design, (figure, names) in targets.items():
            self.assertEqual(list(cat.SCALED[design]), list(PRINTED[design]))
            for d, row in cat.SCALED[design].items():
                for name in names:
                    drawn = cat.DRAWN[figure]
                    results = [drawn[name] / drawn[k] * v for k, v in PRINTED[design][d].items() if k in drawn]
                    self.assertGreaterEqual(len(results), 7)
                    self.assertTrue(0 <= min(results) - row[name] < .1, (design, d, name))
                    self.assertEqual((row[name], row[name + '_from']), cat.scale(figure, name, cat.SIZES[design][d]))

    def test_printed_bore_tolerances_and_included_parts(self):
        h7 = {6: .012, 8: .015, 10: .015, 12: .018, 15: .018, 20: .021, 25: .021, 30: .021, 35: .025, 40: .025, 50: .025}
        for sizes in cat.SIZES.values():
            for row in sizes.values():
                self.assertEqual(row['D_upper'], h7[row['D']])
                if 'P' in row:
                    self.assertEqual(row['P_upper'], h7[row['P']])
        self.assertEqual(cat.PINS, {'20': 'MSTM6-20', '25': 'MSTM8-20', '30': 'MSTM8-20'})
        screws = lambda design: [r['screws'].replace(' pcs.', '').replace(' pc.', '') for r in cat.SIZES[design].values()]
        two = ['M6-20, 2', 'M6-25, 2', 'M8-35, 2', 'M8-40, 2', 'M10-45, 2', 'M10-50, 2']
        self.assertEqual((screws(CAST), screws(SLOTTED), screws(BLOCK)), (two, two, two))
        self.assertEqual(screws(COMPACT), ['M6-12, 1', 'M6-25, 1', 'M8-35, 1', 'M8-40, 1', 'M10-45, 1', 'M10-50, 1'])

    def test_casting_tolerance(self):
        for size, want in ((9, None), (10, 2.2), (15, 2.2), (17, 2.3), (25, 2.3), (30, 2.5), (45, 2.8), (65, 3), (100, 3), (135, 3.5)):
            self.assertEqual(cat.casting_tolerance(size), want)


class Shape(unittest.TestCase):
    def test_recipe_rows_hold_the_printed_numbers(self):
        for design, sizes in PRINTED.items():
            self.assertEqual([p['name'] for p in named(design, 'config.row')], list(sizes))
            for d, printed in sizes.items():
                row = row_of(design, d)
                for key, got in row.items():
                    kind, name = key.split(':')
                    with self.subTest(design=design, row=d, name=name):
                        if kind == 'suppress':
                            which, size = re.fullmatch(r'(Clamp|Mount)Thread\w*?M(\d+)', name).groups()
                            self.assertEqual(got, int(size) != printed['MA' if which == 'Clamp' else 'M'])
                        elif name in ('tap_d', 'mount_d'):
                            self.assertEqual(float(got), cat.THREADS[f"{printed['MA' if name == 'tap_d' else 'M']:g}"]['pilot'])
                        elif name in ('relief_mouth', 'relief_floor', 'mount_thread', 'mount_drill'):
                            column = name.replace('relief', 'recess').replace('mount_t', 't').replace('mount_drill', 'drill_depth').replace('thread', 'thread_depth')
                            self.assertEqual(float(got), cat.SCALED[design][d][column])
                        else:
                            self.assertEqual(float(got), printed['A' if design == BLOCK and name == 'reach_l' else LETTERS[name]])
            fixed = {k: v for k, v in defaults(design).items() if f'param:{k}' not in row_of(design, next(iter(sizes)))}
            want = {CAST: dict(relief_depth=2, head_depth=2), DOWEL: dict(relief_depth=2, head_depth=2), BLOCK: {}}.get(design, dict(corner_c=1))
            self.assertEqual(fixed, want)

    def test_threads_are_picked_on_their_bore_at_that_step(self):
        """Every size of the thread's own row is set first, so that the bore, the slit and the arm belong together; then all is set back."""
        longest = max(max(r.values()) for sizes in PRINTED.values() for r in sizes.values())
        for design, sizes in PRINTED.items():
            values = start = defaults(design)
            made, count = {}, 0
            for command in recipe(design):
                p = command['params']
                if command['command'] == 'solid.cylinder':
                    made[p['name']] = p
                elif command['command'] == 'parameters.change':
                    values = values | {k: float(v) for k, v in p['changes'].items()}
                elif command['command'] == 'config.row':
                    self.assertEqual(values, start, 'the first values are back before the rows are made')
                elif command['command'] == 'solid.thread':
                    count += 1
                    with self.subTest(design=design, thread=p['name']):
                        row = {k[6:]: float(v) for k, v in row_of(design, f"{values['post_d']:g}").items() if k.startswith('param:')}
                        self.assertEqual({k: values[k] for k in row}, row)
                        clamp, size = p['name'].startswith('Clamp'), p['designation'][1:]
                        self.assertEqual(float(size), sizes[f"{values['post_d']:g}"]['MA' if clamp else 'M'])
                        bore = made[p['name'].removesuffix(p['designation']).replace('Thread', 'TapBore')]
                        base, axis = [value(v, values) for v in bore['base']], 'XYZ'.index(bore['axis'])
                        point, far = p['faces'][0]['point'], p['from']
                        self.assertTrue(all(isinstance(v, (int, float)) for v in point))
                        off = [a - b for i, (a, b) in enumerate(zip(point, base)) if i != axis]
                        self.assertAlmostEqual(math.hypot(*off), value(bore['diameter'], values) / 2, places=3)
                        self.assertAlmostEqual(value(bore['diameter'], values), cat.THREADS[size]['pilot'])
                        low, high = (values['slit_w'] / 2, values['body_e'] / 2) if clamp else (0, values['mount_drill'])
                        self.assertTrue(low < point[axis] < high)
                        self.assertEqual([v for i, v in enumerate(far) if i != axis], [v for i, v in enumerate(point) if i != axis])
                        self.assertLess(far[axis], -2 * longest)
                        self.assertAlmostEqual(value(p['length'], values), high - low if clamp else values['mount_thread'])
            self.assertEqual(count, len([k for k in row_of(design, next(iter(sizes))) if k.startswith('suppress:')]))

    def test_every_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code, built(*parameters(line.code))), [])

    def test_swapped_letters_fail(self):
        shared = ['clear_d cbore_d', 'bore_h screw_h', 'cbore_z slit_w', 'post_d body_e', 'width_b reach_l', 'clear_d tap_d']
        flange = shared + ['flange_a width_b', 'hole_f hole_g', 'flange_a hole_f', 'width_b hole_g']
        pairs = {CAST: flange + ['hole_k head_j'], DOWEL: flange + ['hole_k head_j', 'hole_k dowel_p'], SLOTTED: flange + ['hole_k slot_j'],
                 COMPACT: flange, BLOCK: shared + ['mount_s1 mount_s2', 'reach_l body_e', 'width_b mount_s2']}
        for design, swaps in pairs.items():
            for code in SAMPLES[design]:
                _, values, off = parameters(code)
                for swap in swaps:
                    a, b = swap.split()
                    if values[a] != values[b]:
                        with self.subTest(code=code, swap=swap):
                            self.assertNotEqual(failed(code, built(design, values | {a: values[b], b: values[a]}, off)), [])

    def test_a_small_change_of_each_dimension_names_its_row(self):
        rows = dict(post_d='D post bore', width_b='B back and front side', bore_h='h mounting face', screw_h='H from the bore', body_e='E outer face',
                    clear_d='d clearance', cbore_d='d1 counterbore', cbore_z='Z counterbore', slit_w='W slit wall', flange_a='A lower and upper', flange_t='T mounting face',
                    hole_f='F / 2 from', hole_g='G / 2 from', hole_k=': K', head_j='J counterbore', slot_j='J between', dowel_p=': P', relief_depth='depth 2',
                    head_depth='counterbore depth (2)', corner_c='C1 along B', mount_s1='S1 / 2', mount_s2='S2 / 2')
        never = {'tap_d', 'mount_d', 'relief_mouth', 'relief_floor', 'mount_thread', 'mount_drill'}       # scaled or derived: shown, never compared
        for design, codes in SAMPLES.items():
            for code in codes:
                _, values, off = parameters(code)
                for name in values:
                    for by in (-.1, .1):
                        with self.subTest(code=code, parameter=name, by=by):
                            got = ' '.join(failed(code, built(design, values | {name: values[name] + by}, off)))
                            want = {'reach_l': f"{'A' if design == BLOCK else 'L'} mounting face to the free end"} | rows
                            if name in never:
                                self.assertEqual(got, '')
                            else:
                                self.assertIn(want[name], got)

    def test_scaled_and_derived_sizes_are_never_called_a_pass(self):
        for codes in SAMPLES.values():
            for code in codes:
                rows = checker.evaluate(GEN.parse(code), *built(*parameters(code))).rows
                for status, name, *_ in rows:
                    if re.search(r'width|tap drill|depth of|tolerance|material|surface|accessories|radii', name):
                        self.assertEqual(status, 'GAP', name)

    def test_mirror_images_fail(self):
        for codes in SAMPLES.values():
            for code in codes:
                part, replies = GEN.parse(code), built(*parameters(code))
                upside = ' '.join(failed(code, flipped(replies, 1)))           # the thread and the counterbores change arms
                self.assertIn('Z counterbore depth from the lower side of E', upside)
                self.assertIn('MA from the slit', upside)
                reach = part.spec['L' if part.flanged else 'A']
                self.assertIn('free side of the bore', ' '.join(failed(code, flipped(replies, 2, reach / 2))))
                self.assertEqual(failed(code, flipped(replies, 0)), [], 'the part is the same seen from both ends of the post')

    def test_a_counterbore_on_the_wrong_face_of_the_flange_fails(self):
        design, values, off = parameters('CLTBD20')
        measured, faces, threads = built(design, values, off)
        for face in faces:
            if face.get('centroid', [0, 0, 0])[2] == values['flange_t'] - 2:
                face['centroid'][2], face['plane_normal'] = 2, [0, 0, -1]
        self.assertEqual(len([r for r in failed('CLTBD20', (measured, faces, threads)) if 'J counterbore depth' in r]), 4)

    def test_threads_of_the_wrong_size_place_or_missing_fail(self):
        for codes in SAMPLES.values():
            for code in codes:
                measured, faces, threads = built(*parameters(code))
                self.assertIn('threads in all', failed(code, (measured, faces, threads[:-1])))
                other = [dict(t, designation='M3') for t in threads]
                self.assertEqual(len(failed(code, (measured, faces, other))), len(threads))
                moved = [dict(t, start=t['start'] + 1, end=t['end'] + 1) for t in threads]
                self.assertGreaterEqual(len(failed(code, (measured, faces, moved))), len(threads))

    def test_a_second_or_open_body_and_a_missing_feature_fail(self):
        for codes in SAMPLES.values():
            for code in codes:
                measured, faces, threads = built(*parameters(code))
                body = measured['bodies'][0]
                self.assertIn('closed bodies', failed(code, ({'bodies': [body, dict(body, name='Other')]}, faces, threads)))
                self.assertIn('closed bodies', failed(code, ({'bodies': [dict(body, closed=False)]}, faces, threads)))
                self.assertIn('volume', failed(code, ({'bodies': [dict(body, volume_mm3=body['volume_mm3'] * 1.0001)]}, faces, threads)))
                holes = [f for f in faces if 'cylinder' in f]
                for hole in holes:
                    rest = [f for f in faces if f is not hole]
                    self.assertNotEqual(failed(code, (measured, rest, threads)), [], hole)

    def test_the_holes_leave_material_around_them(self):
        """A printed set of sizes in which two features ran into each other would have been read wrong."""
        for design, sizes in PRINTED.items():
            for d, s in sizes.items():
                with self.subTest(design=design, d=d):
                    reach = s['A'] if design == BLOCK else s['L']
                    x = 0 if design == COMPACT else s.get('G', s.get('S2')) / 2
                    self.assertGreater(math.hypot(s['H'] - s['d1'] / 2, s['E'] / 2 - s['Z']), s['D'] / 2)     # the counterbore stays off the bore
                    self.assertGreater(s['H'] - s['MA'] / 2, s['D'] / 2)
                    self.assertGreater(s['H'] - s['d'] / 2, s['D'] / 2)
                    self.assertGreater(reach, s['h'] + s['H'] + s['d1'] / 2)
                    self.assertGreater(s['B'] / 2, x + s['d1'] / 2)
                    self.assertGreater((s['E'] - s['W']) / 2, s['Z'])
                    if design == BLOCK:
                        self.assertGreater(s['h'] - s['D'] / 2, cat.SCALED[BLOCK][d]['drill_depth'])
                    else:
                        head = s['J'] if design in (CAST, DOWEL) else s['K']
                        slot = s['J'] if design == SLOTTED else 0
                        self.assertGreaterEqual((s['F'] - slot - head) / 2, s['E'] / 2)
                        self.assertGreater(s['A'], s['F'] + slot + head)
                        self.assertGreater(s['h'] - s['D'] / 2, 2)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        for code in ('CLTBD20', 'CLPMD30', 'CLNB25', 'CLNA20'):
            self.assertEqual(self.same(code), (code, None))

    def test_exactly_the_offered_codes_are_accepted(self):
        for typ, sizes in OFFERED.items():
            for d in range(5, 66):
                self.assertEqual(self.same(f'{typ}{d}')[1] is None, str(d) in sizes.split(), f'{typ}{d}')

    def test_the_contradicting_example_is_refused(self):
        code, message = self.same('CLHB20')
        self.assertIsNone(code)
        self.assertIn('contradicts itself', message)
        self.assertTrue(message.endswith('; offered in D 20: CLHBM, CLHAM, CLHS'))

    def test_one_spelling_per_part(self):
        for code in ('cltbd20', 'CLTBD-20', 'CLTBD 20', ' cltbd20 '):
            self.assertEqual(self.same(code), ('CLTBD20', None))

    def test_a_refusal_names_types_that_have_the_size(self):
        for code in ('CLPBD35', 'CLNB50', 'CLNA40', 'CLNS50', 'CLCS40', 'CLHNM25'):
            size = code[-2:]
            others = self.same(code)[1].split(f'offered in D {size}: ')[1].split(', ')
            self.assertGreater(len(others), 0)
            for other in others:
                self.assertEqual(self.same(other + size), (other + size, None))
        for typ, row in cat.NOT_PRINTED.items():
            self.assertIn(f"nearest: {row['nearest']} ", self.same(f'{typ}20')[1])
            self.assertIn(row['nearest'], cat.TYPES)

    def test_no_order_options(self):
        with self.assertRaisesRegex(ValueError, 'no order options'):
            GEN.parse('CLTBD20', length=5)

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 20)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_every_offered_code_has_a_sample(self):
        self.assertEqual({l.code for l in GEN.codes() if l.valid}, {t + d for t, sizes in OFFERED.items() for d in sizes.split()})

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2250)
        kinds = [*cat.TYPES, *cat.NOT_PRINTED, 'clcbm', 'CLN', 'CLT', 'CLHX', 'CLTD', 'CLPB']
        for _ in range(1500):
            code = rng.choice(kinds) + rng.choice(['', '', '', '-', ' ', '.', '--', 'N', 'M']) + rng.choice(
                ['10', '20', '25', '30', '35', '50', '9', '020', '200', 'M20', '20-', '20.', '20.0', '20A', '']) + rng.choice(['', '', '', '-30', ' ', '.5', 'L'])
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-BMN0.7') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_codes_belong_to_this_generator_alone(self):
        for code in ('CLTBD20', 'CLNM50', 'CLHAM10'):
            self.assertEqual(registry.find(code).id, ID)
        for code in ('CLBU8-12-5', 'CLBPA10-16-5', 'CLA20', 'CLTB20', 'CL20'):
            self.assertIsNone(python(code)[0])
            self.assertEqual(solidcraft(code), (None, 'no template'))


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in PRINTED:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, (design, name))

    def test_recipes_and_readers_are_sound(self):
        sources = set()
        for design in PRINTED:
            folder = GEN.dir / 'parametric' / design
            self.assertTrue(design.startswith('cltbd-'))
            self.assertEqual(recipe_static.check(folder), [])
            self.assertNotIn('g', [p['name'] for p in named(design, 'parameters.add')])
            self.assertEqual(named(design, 'config.activate'), [{'row': next(iter(PRINTED[design]))}])
            sources.add((folder / 'generator.rhai').read_text())
        self.assertEqual(len(sources), 1, 'the five designs share one reader')
        self.assertEqual(rhai_static.check(sources.pop()), [])

    def test_a_design_reads_back_as_its_code(self):
        for codes in SAMPLES.values():
            for code in codes:
                values = READERS[GEN.parse(code).design].parse(code)[0]['parameters']
                self.assertEqual(values['part_type'] + values['d_code'], code)

    def test_the_properties_state_what_comes_with_the_part(self):
        said = lambda code: READERS[GEN.parse(code).design].parse(code)[0]['properties']['accessories']
        self.assertEqual(said('CLPMD25'), 'hex socket head cap screws (stainless steel) and dowel pins, M6-25, 2 pcs.; pins MSTM8-20, not modeled')
        self.assertEqual(said('CLCB40'), 'hex socket head cap screws, M10-45, 1 pc., not modeled')
        self.assertEqual(said('CLHB10'), 'hex socket head cap screws, 2 pcs., not modeled')     # the printed M6 does not fit the thread M4

    def test_the_proof_measures_the_whole_part(self):
        for codes in SAMPLES.values():
            for code in codes:
                build = {'properties': built(*parameters(code))[0]}
                for row in GEN.module('proof').dimensions(code, None, None, build):
                    self.assertAlmostEqual(row['ours'], row['printed'], msg=f"{code} {row['item']}")


if __name__ == '__main__':
    unittest.main()

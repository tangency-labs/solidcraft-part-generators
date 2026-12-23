"""MISUMI side mount shaft supports: the printed values, the check, the recipe rows and the two code readers."""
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

ID = 'misumi.shqb.side-mount-support'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)

# 2019 US pp.322 and 323, typed from the page a second time, by column as the cells are merged.
SIZES = (8, 10, 12, 13, 15, 16, 18, 20, 25, 30, 35, 40)
EACH = lambda *values: dict(zip(SIZES, values))
SHARED = {'H2': {8: 5, 18: 7, 30: 10}, 'd': {8: 4.5, 18: 6.6, 30: 9}}
SCREW = {'M': {8: 4, 18: 6, 30: 8}, 'M_depth': {8: 8, 18: 12, 30: 16}, 'd2': {8: 4.5, 18: 6.6, 30: 9}, 'd1': {8: 8, 18: 11, 30: 14},
         'l': {8: 4.5, 18: 6.5, 30: 9}, 'C': {8: 2, 30: 3}, 'T': {8: 12, 18: 16, 30: 22}, 'T_aluminum': {8: 12, 18: 15, 30: 20}}
NARROW = {8: 22, 12: 25, 15: 28, 18: 32, 25: 38, 30: 50}
NARROW_L1 = {8: 10, 12: 14, 15: 16, 18: 18, 25: 24, 30: 32}
WIDE_L = {8: 26, 10: 32, 15: 34, 18: 44, 20: 50, 30: 70, 40: 76}
WIDE_L1 = {8: 16, 10: 20, 13: 21, 15: 23, 18: 28, 20: 34, 25: 36, 30: 48, 40: 56}
LATE = {8: '25|30', 15: '25|30|40', 18: '30|40|50', 30: '40|50|60'}
PRINTED = {
    'standard': {**SHARED, 'heights': {8: '25|30', 15: '25|30|40', 18: '25|30|40|50', 25: '30|40|50', 30: '30|40|50|60', 35: '40|50|60'},
                 'L': NARROW, 'L1': NARROW_L1, 'T': {8: 12, 18: 16, 30: 22}, 'M': {8: 4, 18: 6},
                 'H1_less_H': EACH(9, 10, 11, 12, 15, 15, 18, 18, 20, 23, 25, 30)},
    'slit': {**SHARED, **SCREW, 'heights': {8: '20|25|30', 15: '25|30|40', 18: '25|30|40|50', 25: '30|40|50', 30: '30|40|50|60', 35: '40|50|60'},
             'L': NARROW, 'L1': NARROW_L1, 'H1_less_H': EACH(16, 16, 18, 18, 20, 20, 26, 26, 28, 33, 36, 38),
             'E': EACH(11, 11, 13, 13, 15, 15, 18, 18, 21, 24, 27, 29)},
    'side-slit': {**SHARED, **SCREW, 'heights': LATE, 'L': WIDE_L, 'L1': WIDE_L1, 'H1_less_H': EACH(7, 9, 10, 11, 12, 12, 15, 15, 18, 21, 24, 27),
                  'E': EACH(8, 10, 10, 10.5, 11.5, 11.5, 14, 17, 18, 24, 24, 28)},
    'split': {**SHARED, **SCREW, 'heights': LATE, 'L': WIDE_L, 'L1': WIDE_L1, 'H1_less_H': {8: 10, 15: 12, 18: 17, 25: 20, 30: 30}},
}
PREFIX = {'standard': 'SHQ', 'slit': 'SHY', 'side-slit': 'SHU', 'split': 'SHZ'}
LETTERS = dict(shaft_d='D', thickness='T', block_l='L', top_h='H1_less_H', low_h='H2', hole_pitch='L1', mount_d='d', screw_e='E',
               clearance_d='d2', counterbore_d='d1', counterbore_h='l', slit_c='C', screw_depth='M_depth')


def printed(design, column, size):
    if column == 'D':
        return size
    merged = PRINTED[design][column]
    return merged[max(start for start in merged if start <= size)]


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


def evaluate(expression, values):
    return float(expression) if not isinstance(expression, str) else eval(expression, {'__builtins__': {}}, values)


def row_of(design, name):
    return next(p['values'] for p in named(design, 'config.row') if p['name'] == name)


def parameters(code):
    """-> (design, parameter values, suppressed features) of the inserted part, as the reader and the row give them."""
    design = GEN.parse(code).design
    reply = READERS[design].parse(code)[0]
    row = row_of(design, reply['configuration'])
    values = defaults(design) | {k[6:]: float(v) for k, v in row.items() if k.startswith('param:')}
    values |= {k: float(v) for k, v in reply['parameters'].items() if k in values}
    return design, values, {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}


def integral(function, stops, steps=600):
    """Midpoints in the angle between each two stops, so that the square root at the end of a chord does no harm."""
    total = 0
    for low, high in zip(stops, stops[1:]):
        half, middle = (high - low) / 2, (high + low) / 2
        total += sum(function(middle - half * math.cos(math.pi * (i + .5) / steps)) * half * math.sin(math.pi * (i + .5) / steps)
                     for i in range(steps)) * math.pi / steps
    return total


def built(design, values, off):
    """CALCULATED replies of inspect.measure, model.faces and model.threads for the recipe's boxes and cylinders. SolidCraft did not make them."""
    at = lambda v: evaluate(v, values)
    bodies, slit, drills, threads = {}, None, {}, []
    for command in recipe(design):
        kind, p = command['command'], command['params']
        if p.get('name') in off:
            continue
        if kind == 'solid.box':
            corner, size = [at(v) for v in p['corner']], [at(p[k]) for k in ('length', 'width', 'height')]
            box = corner, [c + s for c, s in zip(corner, size)]
            if p['operation'] == 'new':
                bodies[p['body_name']] = dict(box=box, through=[], drills=[])
            else:
                slit = box
        elif kind == 'solid.cylinder':
            base, r, body = [at(v) for v in p['base']], at(p['diameter']) / 2, bodies[p['targets'][0]]
            if p['axis'] == 'X':
                body['through'].append((base[1], base[2], r))
            else:
                axis = 'XYZ'.index(p['axis'])
                drill = (axis, base, base[axis], base[axis] + at(p['height']), r)
                body['drills'].append(drill)
                drills[p['name']] = drill
        elif kind == 'solid.thread':
            axis, base, low, high, r = drills[p['name'].replace('Thread', 'Bore')]
            if design == 'standard':
                bore = values['shaft_d'] / 2
                low, high = values['height'] + math.sqrt(bore * bore - r * r), values['height'] + values['top_h']
            else:
                high = slit[0][axis] if slit else values['height'] - values['slit_c'] / 2
            # SolidCraft takes the bore end nearest to `from` and runs from there into the bore.
            length = at(p['length'])
            span = (high - length, high) if abs(p['from'][axis] - high) < abs(p['from'][axis] - low) else (low, low + length)
            point = list(base)
            point[axis] = -1
            threads.append({'designation': p['designation'], 'axis': [int(i == axis) for i in range(3)], 'axis_point': point,
                            'start': span[0] + 1, 'end': span[1] + 1})
    measured, faces = [], {}
    for name, body in bodies.items():
        (x0, y0, z0), (x1, y1, z1) = body['box']
        found, thick = [], x1 - x0

        def flat(point, axis, sign, area):
            found.append({'surface_type': 'plane', 'plane_normal': [sign * (i == axis) for i in range(3)], 'centroid': point, 'area': area})

        through = [c for c in body['through'] if z0 < c[1] + c[2] and c[1] - c[2] < z1]
        for y, z, r in through:
            found.append({'surface_type': 'cylinder', 'cylinder': {'origin': [-1, y, z], 'axis': [1, 0, 0], 'radius': r}})

        def width(z):
            gone = [(y - math.sqrt(r * r - (z - c) ** 2), y + math.sqrt(r * r - (z - c) ** 2)) for y, c, r in through if abs(z - c) < r]
            if slit and slit[0][2] < z < slit[1][2]:
                gone.append((slit[0][1], slit[1][1]))
            left, total = y0, 0
            for a, b in sorted(gone):
                total += max(min(a, y1) - left, 0)
                left = max(left, b)
            return total + max(y1 - left, 0)

        stops = {z0, z1} | {z for _, c, r in through for z in (c - r, c, c + r)} | ({slit[0][2], slit[1][2]} if slit else set())
        volume = thick * integral(width, sorted(z for z in stops if z0 <= z <= z1))
        x = (x0 + x1) / 2
        for sign, z in ((-1, z0), (1, z1)):
            flat([x, 0, z], 2, sign, thick * (y1 - y0))
        for sign, y in ((-1, y0), (1, y1)):
            flat([x, y, (z0 + z1) / 2], 1, sign, thick * (z1 - z0))
        if design == 'slit':
            for sign, y in ((1, slit[0][1]), (-1, slit[1][1])):
                flat([x, y, (values['height'] + z1) / 2 + 1], 1, sign, thick * values['top_h'])
        if design == 'side-slit':
            for sign, z in ((1, slit[0][2]), (-1, slit[1][2])):
                flat([x, (values['shaft_d'] / 2 + y1) / 2, z], 2, sign, thick * 5)
        if design == 'split':
            sign, z = (1, z1) if z0 < values['height'] - values['shaft_d'] / 2 else (-1, z0)
            flat([x, (values['shaft_d'] / 2 + y1) / 2, z], 2, sign, thick * 5)
        lines = {}
        for axis, base, low, high, r in body['drills']:
            found.append({'surface_type': 'cylinder', 'cylinder': {'origin': list(base), 'axis': [int(i == axis) for i in range(3)], 'radius': r}})
            lines.setdefault((axis, tuple(round(v, 6) for i, v in enumerate(base) if i != axis)), []).append((base, low, high, r))
        for (axis, _), cuts in lines.items():
            base = cuts[0][0]
            place = lambda t: [t if i == axis else base[i] for i in range(3)]
            if design == 'standard':
                bore, r = values['shaft_d'] / 2, cuts[0][3]
                crown = sum(math.sqrt(bore * bore - (rho * math.cos(a)) ** 2) * rho
                            for rho, a in ((r * (i + .5) / 200, 2 * math.pi * (j + .5) / 200) for i in range(200) for j in range(200)))
                volume -= math.pi * r * r * values['top_h'] - crown * (r / 200) * (2 * math.pi / 200)
                continue
            ends = body['box'][0][axis], body['box'][1][axis]
            gap = (slit[0][axis], slit[1][axis]) if slit else (math.inf, math.inf)
            solid = lambda t: ends[0] < t < ends[1] and not gap[0] < t < gap[1]
            wide = lambda t: max([r for _, a, b, r in cuts if a < t < b], default=0) if solid(t) else 0
            stops = sorted(t for t in {t for _, a, b, _ in cuts for t in (a, b)} | {*ends, *gap} if math.isfinite(t))
            for t in stops:
                below, above = wide(t - 1e-6), wide(t + 1e-6)
                if below != above and solid(t) and t not in (*ends, *gap):
                    flat(place(t), axis, 1 if above > below else -1, math.pi * abs(above ** 2 - below ** 2))
            for a, b in zip(stops, stops[1:]):
                volume -= math.pi * wide((a + b) / 2) ** 2 * (b - a)
        faces[name] = found
        measured.append({'name': name, 'closed': True, 'volume_mm3': volume, 'bbox': {'min': [x0, y0, z0], 'max': [x1, y1, z1]}})
    return {'bodies': measured}, faces, threads


def failed(code, replies):
    return [r[1] for r in checker.evaluate(GEN.parse(code), *replies).rows if not r[0]]


def flipped(replies, axis, about=0.0):
    """The mirror image of the part, in the plane where this coordinate is `about`."""
    measured, faces, threads = json.loads(json.dumps(replies))
    turn = lambda p: [2 * about - v if i == axis else v for i, v in enumerate(p)]
    sign = lambda n: [-v if i == axis else v for i, v in enumerate(n)]
    for body in measured['bodies']:
        a, b = turn(body['bbox']['min']), turn(body['bbox']['max'])
        body['bbox'] = {'min': [min(p) for p in zip(a, b)], 'max': [max(p) for p in zip(a, b)]}
    for found in faces.values():
        for face in found:
            if 'cylinder' in face:
                face['cylinder']['origin'] = turn(face['cylinder']['origin'])
            else:
                face['centroid'], face['plane_normal'] = turn(face['centroid']), sign(face['plane_normal'])
    for thread in threads:
        thread['axis_point'], thread['axis'] = turn(thread['axis_point']), sign(thread['axis'])
    return measured, faces, threads


SAMPLES = {'standard': ('SHQB8-25', 'SHQM25-HC32.5', 'SHQB40-60'), 'slit': ('SHYB8-20', 'SHYA25-HC32.5', 'SHYS40-60'),
           'side-slit': ('SHUB8-30', 'SHUA20-HC41.5', 'SHUS40-60'), 'split': ('SHZB8-25', 'SHZA25-HC32.5', 'SHZS40-60')}


class Printed(unittest.TestCase):
    def test_every_cell_of_the_size_tables(self):
        for design, columns in PRINTED.items():
            self.assertEqual(list(cat.SIZES[design]), [str(d) for d in SIZES])
            for d in SIZES:
                row = cat.SIZES[design][str(d)]
                self.assertEqual({k: v for k, v in row.items() if k not in ('D', 'tap_over', 'source', 'page', 'status')},
                                 {c: printed(design, c, d) for c in columns}, (design, d))
                self.assertEqual(row['page'], 322 if design in ('standard', 'slit') else 323)

    def test_types(self):
        self.assertEqual(sorted(cat.TYPES), sorted(['SHQB', 'SHQM'] + [p + c for p in ('SHY', 'SHU', 'SHZ') for c in 'BMSA']))
        for typ, kind in cat.TYPES.items():
            self.assertEqual(kind['design'], next(d for d, p in PREFIX.items() if typ.startswith(p)))
            self.assertEqual(kind['thickness_column'], 'T_aluminum' if typ.endswith('A') else 'T')
            screws = '1 hex socket set screw' if typ.startswith('SHQ') else '2 hex socket head cap screws' if typ.startswith('SHZ') else '1 hex socket head cap screw'
            self.assertEqual(kind['accessories'], screws + ('' if typ.endswith('B') else ' (stainless steel)'), typ)
        self.assertEqual([cat.TYPES[t]['material'] for t in ('SHYA', 'SHUA', 'SHZA')],
                         ['6063 aluminum alloy or equivalent', 'aluminum alloy 6000 series', 'aluminum alloy 6000 series'])

    def test_the_number_of_codes_the_readme_states(self):
        text = (GEN.dir / 'README.md').read_text()
        for design, prefix in PREFIX.items():
            count = sum(len(printed(design, 'heights', d).split('|')) for d in SIZES) * sum(t.startswith(prefix) for t in cat.TYPES)
            self.assertIn(f'| {count} |', text, design)

    def test_tap_drill_is_the_size_less_the_coarse_pitch(self):
        for size, row in cat.THREADS.items():
            self.assertLess(abs(float(size) - row['pitch'] - row['pilot']), .051)

    def test_tap_over_is_the_smallest_scaling_rounded_down(self):
        """Lengths of each front view in PDF points, read off its vectors: the drill past the thread, and each printed length in that direction."""
        for d in SIZES:
            get = lambda design, column: printed(design, column, d)
            low = int(get('side-slit', 'heights').split('|')[0])
            want = {'slit': min(2.12 / points * get('slit', c) for c, points in (('C', 3.18), ('L1', 29.06), ('L', 46.5)))}
            for design, lengths in (('side-slit', (43.27, 13.23, 64.37, 2.69)), ('split', (43.09, 13.17, 64.11, 2.65))):
                values = (low, get(design, 'H2'), low + get(design, 'H1_less_H'), get(design, 'C'))
                want[design] = min(1.84 / points * v for v, points in zip(values, lengths))
            for design, value in want.items():
                self.assertEqual(cat.SIZES[design][str(d)]['tap_over'], math.floor(10 * value) / 10, (design, d))


class Shape(unittest.TestCase):
    def test_recipe_rows_hold_the_printed_numbers(self):
        for design in PRINTED:
            self.assertEqual([p['name'] for p in named(design, 'config.row')], [str(d) for d in SIZES])
            for d in SIZES:
                for key, value in row_of(design, str(d)).items():
                    kind, name = key.split(':')
                    with self.subTest(design=design, row=d, name=name):
                        if kind == 'suppress':
                            size = re.fullmatch(r'Screw(?:Bore|Thread)\w*M(\d)', name)[1]
                            self.assertEqual(value, int(size) != printed(design, 'M', d))
                        elif name == 'tap_over':
                            self.assertEqual(float(value), cat.SIZES[design][str(d)]['tap_over'])
                        else:
                            self.assertEqual(float(value), printed(design, LETTERS[name], d))

    def test_threads_are_picked_on_their_bore_and_start_at_the_open_end(self):
        """When a thread is made the parameters have their first values: the picked point must lie on the wall of a bore that exists then."""
        for design in PRINTED:
            values, made = defaults(design), {}
            for command in recipe(design):
                p = command['params']
                if command['command'] == 'solid.cylinder':
                    made[p['name']] = p
                elif command['command'] == 'timeline.suppress':
                    made.pop(p['feature'], None)
                elif command['command'] == 'solid.thread':
                    with self.subTest(design=design, thread=p['name']):
                        bore = made[p['name'].replace('Thread', 'Bore')]
                        axis = 'XYZ'.index(bore['axis'])
                        base, size = [evaluate(v, values) for v in bore['base']], int(p['designation'][1:])
                        point = p['faces'][0]['point']
                        self.assertEqual(p['faces'][0]['body'], bore['targets'][0])
                        self.assertAlmostEqual(math.dist(*([v for i, v in enumerate(q) if i != axis] for q in (point, base))),
                                               evaluate(bore['diameter'], values) / 2)
                        self.assertEqual(bore['diameter'], cat.THREADS[str(size)]['pilot'])
                        end = base[axis] + evaluate(bore['height'], values)
                        self.assertTrue(base[axis] < point[axis] < end, point)
                        self.assertGreater(p['from'][axis], 500)
                        if design != 'standard':
                            self.assertLess(point[axis], -values['slit_c'] / 2 if axis == 1 else values['height'] - values['slit_c'] / 2)
                            self.assertEqual(p['length'], 2 * size)

    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code, built(*parameters(line.code))), [])

    def test_swapped_letters_fail(self):
        common = ['block_l hole_pitch', 'mount_d low_h', 'height top_h', 'thickness shaft_d']
        screw = ['clearance_d counterbore_d', 'counterbore_h slit_c', 'screw_depth thickness']
        swaps = {'standard': common, 'slit': common + screw + ['screw_e top_h'], 'side-slit': common + screw + ['screw_e hole_pitch'],
                 'split': common + screw}
        for design, codes in SAMPLES.items():
            for code in codes:
                _, values, off = parameters(code)
                for swap in swaps[design]:
                    a, b = swap.split()
                    if values[a] != values[b]:
                        with self.subTest(code=code, swap=swap):
                            try:
                                replies = built(design, values | {a: values[b], b: values[a]}, off)
                            except ValueError:          # the swapped numbers make no solid at all
                                continue
                            self.assertNotEqual(failed(code, replies), [])

    def test_a_small_change_of_each_dimension_names_its_row(self):
        rows = dict(shaft_d='D shaft bore', height='H bottom face', block_l='L left side', top_h='H1 bottom', thickness='T front face',
                    low_h='H2 above', hole_pitch='L1 / 2', mount_d=': d', screw_e='E ', clearance_d='d2 clearance', counterbore_d='d1 counterbore',
                    counterbore_h='l counterbore', slit_c='C ', screw_depth='thread M')
        for design, codes in SAMPLES.items():
            for code in codes:
                _, values, off = parameters(code)
                for name in values:
                    if name == 'tap_over':
                        continue                        # appearance: never checked
                    with self.subTest(code=code, parameter=name):
                        by = -.1 if name == 'screw_depth' else .1
                        extra = {'tap_over': values['tap_over'] - .0} if 'tap_over' in values else {}
                        if name == 'screw_depth':       # a shorter drill than the printed thread
                            extra = {'tap_over': -.2}
                            by = 0
                        self.assertIn(rows[name], ' '.join(failed(code, built(design, values | {name: values[name] + by} | extra, off))))

    def test_mirror_images_fail(self):
        for design, words in (('slit', 'clamp thread M, left'), ('side-slit', 'slit on the right side only')):
            for code in SAMPLES[design]:
                self.assertIn(words, ' '.join(failed(code, flipped(built(*parameters(code)), 1))), code)
        for codes in SAMPLES.values():
            for code in codes:                                  # upside down
                self.assertNotEqual(failed(code, flipped(built(*parameters(code)), 2, GEN.parse(code).top / 2)), [])

    def test_threads_of_the_wrong_size_or_missing_fail(self):
        for codes in SAMPLES.values():
            for code in codes:
                measured, faces, threads = built(*parameters(code))
                self.assertIn('threads in all', failed(code, (measured, faces, threads[:-1])))
                other = [dict(t, designation='M5') for t in threads]
                self.assertEqual(len(failed(code, (measured, faces, other))), len(threads))
                moved = [dict(t, start=t['start'] - 1, end=t['end'] - 1) for t in threads]
                self.assertNotEqual(failed(code, (measured, faces, moved)), [])

    def test_aluminum_is_thinner(self):
        for code, t in (('SHYB20-30', 16), ('SHYA20-30', 15), ('SHUA40-60', 20), ('SHZA16-25', 12), ('SHZA30-40', 20), ('SHZS30-40', 22)):
            self.assertEqual((GEN.parse(code).thickness, parameters(code)[1]['thickness']), (t, t), code)

    def test_altered_height_moves_the_top(self):
        _, values, _ = parameters('SHZB25-HC31.5')
        self.assertEqual((values['height'], values['height'] + values['top_h']), (31.5, 51.5))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        for code in ('SHQM16-25', 'SHYS12-30', 'SHQM16-HC35.6', 'SHYS40-HC50.5', 'SHUA10-25', 'SHZM16-30', 'SHUS25-HC31.5', 'SHZM16-HC35.6'):
            self.assertEqual(self.same(code), (code, None))

    def test_exactly_the_printed_heights_are_accepted(self):
        for typ, kind in cat.TYPES.items():
            for d in range(7, 42):
                offered = printed(kind['design'], 'heights', d).split('|') if d in SIZES else []
                for h in ('15', '20', '25', '30', '40', '50', '60', '70'):
                    self.assertEqual(self.same(f'{typ}{d}-{h}')[1] is None, h in offered, f'{typ}{d}-{h}')

    def test_altered_heights_lie_inside_the_printed_ones(self):
        for typ, kind in cat.TYPES.items():
            for d in SIZES:
                listed = [int(h) for h in printed(kind['design'], 'heights', d).split('|')]
                low, high = listed[0], listed[-1]
                for h, ok in ((f'{low}', 0), (f'{low}.0', 0), (f'{low}.1', 1), (f'{high - 1}.9', 1), (f'{high}', 0), (f'{high}.1', 0)):
                    self.assertEqual(self.same(f'{typ}{d}-HC{h}')[1] is None, bool(ok), f'{typ}{d}-HC{h}')

    def test_one_spelling_per_part(self):
        for code in ('shzb25-hc31.0', 'SHZB-25-HC31', 'SHZB 25-HC31'):
            self.assertEqual(self.same(code), ('SHZB25-HC31', None))

    def test_a_refusal_names_the_right_code(self):
        for code, right in (('SHQB10-27', 'SHQB10-HC27'), ('SHQB10-25.0', 'SHQB10-25'), ('SHQB10-HC30', 'SHQB10-30'), ('SHUB20-41.5', 'SHUB20-HC41.5')):
            self.assertTrue(self.same(code)[1].endswith(f'; order {right}'), code)
            self.assertIsNone(self.same(right)[1])
        for code in ('SHQB10-40', 'SHQB10-HC40', 'SHQB10-27.55'):
            self.assertNotIn('order', self.same(code)[1])
        for typ, row in cat.NOT_PRINTED.items():
            self.assertIn(f"nearest: {row['nearest']} ", self.same(f'{typ}10-25')[1])
            self.assertIn(row['nearest'], cat.TYPES)

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 12)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_every_size_row_has_a_sample(self):
        got = {(p.design, p.size) for p in (GEN.parse(l.code) for l in GEN.codes() if l.valid)}
        self.assertEqual(got, {(d, str(size)) for d in PRINTED for size in SIZES})

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(322)
        kinds = [*cat.TYPES, *cat.NOT_PRINTED, 'shzb', 'SHQ', 'SHYX']
        for _ in range(900):
            code = (rng.choice(kinds) + rng.choice(['', '', '', '-', ' ', '.', '--']) + rng.choice(['8', '10', '16', '20', '40', '9', '010', '400', 'N10'])
                    + rng.choice(['-', '-', '-', '', '--', '.']) + rng.choice(['', '', 'HC', 'H', 'C']) + rng.choice(['25', '30', '27.5', '25.0', '31.55', '40', '040', '.5', '5.', '0', '']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-BN0.7') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)


if __name__ == '__main__':
    unittest.main()

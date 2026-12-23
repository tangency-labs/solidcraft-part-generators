"""MISUMI bottom mount shaft supports: the printed values, the check, the recipe rows and the two code readers."""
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

ID = 'misumi.shsp.bottom-mount-support'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
STANDARD, WIDE, SIDE = 'split-standard', 'split-wide', 'side-slit'

# 2019 US pp.320 and 321, typed from the page a second time, by column as the cells are merged.
SIZES = (8, 10, 12, 13, 15, 16, 18, 20, 25, 30, 35, 40)
LISTED = {8: '25|30', 15: '25|30|40', 18: '30|40|50', 30: '40|50|60'}                                # from this D on
SHARED = {'T': {8: 12, 18: 16, 30: 22}, 'T_aluminum': {8: 12, 18: 15, 30: 20}, 'L': {8: 26, 10: 32, 15: 34, 18: 44, 20: 50, 30: 70, 40: 76},
          'L1': {8: 16, 10: 20, 13: 21, 15: 23, 18: 28, 20: 34, 25: 36, 30: 48, 40: 56}, 'M': {8: 4, 18: 6, 30: 8}, 'M_depth': {8: 8, 18: 12, 30: 16},
          'M1': {8: 4, 18: 6, 30: 8}, 'd': {8: 4.5, 18: 6.6, 30: 9}, 'd1': {8: 8, 18: 11, 30: 14}, 'l': {8: 4.5, 18: 6.5, 30: 9}, 'C': {8: 2, 30: 3},
          'heights': LISTED}
PRINTED = {
    STANDARD: (SIZES, {**SHARED, 'H1_less_H': {8: 10, 15: 12, 18: 17, 25: 20, 30: 30}}),
    SIDE: (SIZES, {**SHARED, 'H1_less_H': {8: 7, 10: 9, 12: 10, 13: 11, 15: 12, 18: 15, 25: 18, 30: 21, 35: 24, 40: 27},
                   'E': {8: 8, 10: 10, 13: 10.5, 15: 11.5, 18: 14, 20: 17, 25: 18, 30: 24, 40: 28}}),
    WIDE: ((10, 12, 15, 16, 20, 25, 30, 35, 40), {
        'heights': {10: '25|30', 15: '25|30|40', 20: '30|40|50', 30: '40|50|60'}, 'L': dict(zip((10, 12, 15, 16, 20, 25, 30, 35, 40), (37, 39, 46, 48, 52, 56, 62, 66, 72))),
        'H1_less_H': {10: 11, 12: 12, 15: 14, 20: 18, 30: 30}, 'T': {10: 24, 15: 26, 20: 30, 30: 35, 40: 40}, 'T1': {10: 16, 15: 18, 20: 20, 30: 25, 40: 24},
        'L1': dict(zip((10, 12, 15, 16, 20, 25, 30, 35, 40), (22, 24, 28, 30, 34, 38, 44, 48, 54))), 'M': {10: 6, 15: 8}, 'M_depth': {10: 12, 15: 16},
        'M1': {10: 4, 20: 6}, 'd': {10: 6.6, 15: 9}, 'd1': {10: 11, 15: 14}, 'l': {10: 6.5, 15: 9}, 'C': {10: 2, 30: 3}})}


def printed(design, column, size):
    steps = PRINTED[design][1][column]
    return steps[max(k for k in steps if k <= size)]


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
    values |= {k: float(v) for k, v in reply['parameters'].items() if k in values}
    return design, values, {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}


def integral(function, low, high, steps=2000):
    """Midpoints in the angle, so that the square root at the ends of a chord does no harm."""
    half, middle = (high - low) / 2, (high + low) / 2
    return sum(function(middle - half * math.cos(math.pi * (i + .5) / steps)) * half * math.sin(math.pi * (i + .5) / steps) * math.pi / steps
               for i in range(steps))


def built(design, values, off):
    """CALCULATED replies of inspect.measure, model.faces and model.threads for the recipe's boxes and cylinders. SolidCraft did not make them."""
    at = lambda v: float(v) if not isinstance(v, str) else eval(v, {'__builtins__': {}}, values)
    bodies, holes, threads, slit = {}, {}, [], None
    for command in recipe(design):
        kind, p = command['command'], command['params']
        if p.get('name') in off:
            continue
        if kind == 'solid.box':
            corner, size = [at(v) for v in p['corner']], [at(p[k]) for k in ('length', 'width', 'height')]
            box = corner, [c + s for c, s in zip(corner, size)]
            if p['operation'] == 'new':
                bodies[p['body_name']] = dict(box=box, bores=[], holes=[])
            else:
                slit = box
        elif kind == 'solid.cylinder':
            base, r, body = [at(v) for v in p['base']], at(p['diameter']) / 2, bodies[p['targets'][0]]
            if p['axis'] == 'X':
                body['bores'].append((base[1], base[2], r))
            else:
                hole = (base[0], base[1], base[2], base[2] + at(p['height']), r)
                body['holes'].append(hole)
                holes[p['name']] = hole, body
        elif kind == 'solid.thread':
            (x, y, low, high, _), body = holes[p['name'].replace('Thread', 'Bore')]
            low, high = max(low, body['box'][0][2]), min(high, body['box'][1][2] if slit is None else slit[0][2])
            # SolidCraft takes the bore end nearest to `from` and runs from there into the bore.
            start = high if abs(p['from'][2] - high) < abs(p['from'][2] - low) else low
            ends = (start - p['length'], start) if start == high else (start, start + p['length'])
            threads.append({'designation': p['designation'], 'axis': [0, 0, 1], 'axis_point': [x, y, -1], 'start': ends[0] + 1, 'end': ends[1] + 1})
    measured, faces = [], {}
    for name, body in bodies.items():
        (x0, y0, z0), (x1, y1, z1) = body['box']
        found, thick = [], x1 - x0
        flat = lambda x, y, z, up, area: found.append({'plane_normal': [0, 0, 1 if up else -1], 'centroid': [x, y, z], 'area': area})
        (by, bz, br), = body['bores']
        chord = lambda z: math.sqrt(max(br * br - (z - bz) ** 2, 0))
        found.append({'cylinder': {'origin': [-1, by, bz], 'axis': [1, 0, 0], 'radius': br}})
        for z, up in ((z0, False), (z1, True)):
            if abs(z - bz) < br:                       # the bore cuts this face in two
                for side in (-1, 1):
                    flat((x0 + x1) / 2, side * (chord(z) + y1) / 2, z, up, thick * (y1 - chord(z)))
            else:
                flat((x0 + x1) / 2, (y0 + y1) / 2, z, up, thick * (y1 - y0))
        volume = thick * (y1 - y0) * (z1 - z0) - thick * integral(lambda z: 2 * chord(z), max(z0, bz - br), min(z1, bz + br))
        gap = (slit[0][2], slit[1][2]) if slit else (math.inf, math.inf)
        if slit:
            low, high = max(slit[0][1], y0), min(slit[1][1], y1)
            right = high >= y1
            for z, up in ((gap[0], True), (gap[1], False)):
                inner = chord(z) * (1 if right else -1)
                flat((x0 + x1) / 2, (inner + (high if right else low)) / 2, z, up, thick * 5)
            volume -= thick * integral(lambda z: (high if right else -low) - chord(z), *gap)
        places = {}
        for x, y, a, b, r in body['holes']:
            found.append({'cylinder': {'origin': [x, y, a], 'axis': [0, 0, 1], 'radius': r}})
            places.setdefault((round(x, 6), round(y, 6)), []).append((a, b, r))
        for (x, y), cuts in places.items():
            open_ = lambda z: z <= z0 or z >= z1 or gap[0] < z < gap[1]
            width = lambda z: math.inf if open_(z) else max([r for a, b, r in cuts if a < z < b], default=0)
            stops = sorted({z for a, b, _ in cuts for z in (a, b)} | {z0, z1} | ({*gap} if slit else set()))
            for z in stops:
                below, above = width(z - 1e-6), width(z + 1e-6)
                if below != above and math.inf not in (below, above):
                    flat(x, y, z, above > below, math.pi * abs(above ** 2 - below ** 2))
            for a, b in zip(stops, stops[1:]):
                r = width((a + b) / 2)
                volume -= 0 if r == math.inf else math.pi * r * r * (b - a)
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


SAMPLES = {STANDARD: ('SHSPB8-25', 'SHSPA25-HC31.5', 'SHSPB40-60'), WIDE: ('SHSPBN10-25', 'SHSPSN40-60'), SIDE: ('SHSWB8-30', 'SHSWA20-HC41.5', 'SHSWB40-60')}


class Printed(unittest.TestCase):
    def test_every_cell_of_the_size_tables(self):
        for design, (sizes, columns) in PRINTED.items():
            self.assertEqual(list(cat.SIZES[design]), [str(d) for d in sizes])
            for d in sizes:
                row = cat.SIZES[design][str(d)]
                self.assertEqual({k: v for k, v in row.items() if k not in ('D', 'source', 'page', 'status')},
                                 {c: printed(design, c, d) for c in columns}, (design, d))
                self.assertEqual(row['page'], 321 if design == SIDE else 320)

    def test_types(self):
        carbon, stainless, aluminum = '1045 carbon steel or equivalent', '304 stainless steel', 'aluminum alloy 6000 series'
        want = {'B': (carbon, 'black oxide', ''), 'M': (carbon, 'electroless nickel plating', ' (stainless steel)'), 'S': (stainless, 'none printed', ' (stainless steel)'),
                'A': (aluminum, 'clear anodize', ' (stainless steel)'), 'K': (aluminum, 'black anodize', '')}
        self.assertEqual(sorted(cat.TYPES), sorted(['SHSP' + c for c in 'BMSAK'] + ['SHSP' + c + 'N' for c in 'BMS'] + ['SHSW' + c for c in 'BMSA']))
        for typ, kind in cat.TYPES.items():
            screws = '1 hex socket head cap screw' if typ.startswith('SHSW') else '2 hex socket head cap screws'
            material, surface, steel = want[typ[4]]
            self.assertEqual((kind['material'], kind['surface'], kind['accessories']), (material, surface, screws + steel), typ)
            self.assertEqual(kind['design'], SIDE if typ.startswith('SHSW') else WIDE if typ.endswith('N') else STANDARD)
            self.assertEqual((kind['thickness_column'], kind['hc']), ('T_aluminum' if typ[4] in 'AK' else 'T', 'no' if typ.endswith('N') else 'yes'), typ)

    def test_the_number_of_codes_the_readme_states(self):
        counts = {d: sum(len(str(r['heights']).split('|')) for r in cat.SIZES[d].values()) * sum(t['design'] == d for t in cat.TYPES.values()) for d in cat.DESIGNS}
        self.assertEqual(counts, {STANDARD: 160, WIDE: 75, SIDE: 128})
        text = (GEN.dir / 'README.md').read_text()
        for n in counts.values():
            self.assertIn(f'| {n} |', text)

    def test_tap_drill_is_the_size_less_the_coarse_pitch(self):
        for size, row in cat.THREADS.items():
            self.assertLess(abs(float(size) - row['pitch'] - row['pilot']), .051)


class Shape(unittest.TestCase):
    def test_recipe_rows_hold_the_printed_numbers(self):
        names = dict(shaft_d='D', thickness='T', block_l='L', top_h='H1_less_H', hole_pitch='L1', base_pitch='L1', base_pitch_x='T1', screw_e='E',
                     clearance_d='d', counterbore_d='d1', counterbore_h='l', slit_c='C', screw_depth='M_depth')
        for design, (sizes, _) in PRINTED.items():
            self.assertEqual([p['name'] for p in named(design, 'config.row')], [str(d) for d in sizes])
            for d in sizes:
                for key, value in row_of(design, str(d)).items():
                    kind, name = key.split(':')
                    with self.subTest(design=design, row=d, name=name):
                        if kind == 'suppress':
                            letter, size = re.fullmatch(r'(Screw|Base)(?:Bore|Thread)\w*M(\d)', name).groups()
                            self.assertEqual(value, int(size) != printed(design, 'M' if letter == 'Screw' else 'M1', d))
                        elif name == 'base_depth':
                            self.assertEqual(float(value), 1.5 * printed(design, 'M1', d))
                        else:
                            self.assertEqual(float(value), d if name == 'shaft_d' else printed(design, names[name], d))

    def test_threads_are_picked_on_their_bore_and_start_at_the_open_end(self):
        """When a thread is made the parameters have their first values: the picked point must lie on the wall of a bore that exists then."""
        for design in PRINTED:
            values = defaults(design)
            at = lambda v: float(v) if not isinstance(v, str) else eval(v, {'__builtins__': {}}, values)
            made, longest = {}, 60 + 30
            for command in recipe(design):
                p = command['params']
                if command['command'] == 'solid.cylinder':
                    made[p['name']] = p
                elif command['command'] == 'timeline.suppress':
                    made.pop(p['feature'], None)
                elif command['command'] == 'solid.thread':
                    with self.subTest(design=design, thread=p['name']):
                        bore = made[p['name'].replace('Thread', 'Bore')]
                        base, size = [at(v) for v in bore['base']], int(p['designation'][1:])
                        x, y, z = p['faces'][0]['point']
                        self.assertEqual(p['faces'][0]['body'], bore['targets'][0])
                        self.assertAlmostEqual(math.hypot(x - base[0], y - base[1]), at(bore['diameter']) / 2)
                        self.assertEqual(bore['diameter'], cat.THREADS[str(size)]['pilot'])
                        self.assertTrue(max(base[2], 0) < z < min(base[2] + at(bore['height']), values['height'] - values['slit_c'] / 2))
                        screw = p['name'].startswith('Screw')
                        self.assertEqual(p['length'], size * (2 if screw else 1.5))
                        self.assertGreater(p['from'][2] if screw else -p['from'][2], longest)

    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code, built(*parameters(line.code))), [])

    def test_swapped_letters_fail(self):
        pairs = {STANDARD: ['block_l hole_pitch', 'clearance_d counterbore_d', 'counterbore_h slit_c', 'screw_depth base_depth', 'height top_h', 'thickness shaft_d'],
                 WIDE: ['block_l hole_pitch', 'thickness base_pitch_x', 'hole_pitch base_pitch_x', 'clearance_d counterbore_d', 'counterbore_h slit_c'],
                 SIDE: ['block_l base_pitch', 'screw_e base_pitch', 'clearance_d counterbore_d', 'counterbore_h slit_c', 'screw_depth base_depth', 'height top_h']}
        for design, swaps in pairs.items():
            for code in SAMPLES[design]:
                _, values, off = parameters(code)
                for swap in swaps:
                    a, b = swap.split()
                    if values[a] != values[b]:
                        with self.subTest(code=code, swap=swap):
                            self.assertNotEqual(failed(code, built(design, values | {a: values[b], b: values[a]}, off)), [])

    def test_a_small_change_of_each_dimension_names_its_row(self):
        rows = dict(shaft_d='D shaft bore', height='H mounting face', block_l='L left side', top_h='H1 mounting', thickness='T front face', slit_c='C height', hole_pitch='L1 / 2',
                    base_pitch='L1 / 2', base_pitch_x='T1 / 2', screw_e='E from', clearance_d='d clearance', counterbore_d='d1 counterbore',
                    counterbore_h='l counterbore', screw_depth='M: bore reaches', base_depth='M1: bore reaches')
        for design, codes in SAMPLES.items():
            for code in codes:
                _, values, off = parameters(code)
                for name in values:
                    with self.subTest(code=code, parameter=name):
                        # a bore may be deeper than its printed thread (the floor is not printed), never shallower: .2 x M below it as drawn
                        by = -(.2 * GEN.parse(code).spec['M' if name == 'screw_depth' else 'M1'] + .1) if name in ('screw_depth', 'base_depth') else .1
                        self.assertIn(rows[name], ' '.join(failed(code, built(design, values | {name: values[name] + by}, off))))

    def test_mirror_images_fail(self):
        for code in SAMPLES[SIDE]:
            wrong = ' '.join(failed(code, flipped(built(*parameters(code)), 1)))
            self.assertIn('slit on the right side only', wrong)
            self.assertIn('right clamp screw: E', wrong)
        for codes in SAMPLES.values():
            for code in codes:                       # upside down: the counterbores at the mounting face, the base threads in the top face
                part = GEN.parse(code)
                top = part.height + part.spec['H1_less_H']
                self.assertNotEqual(failed(code, flipped(built(*parameters(code)), 2, top / 2)), [])

    def test_threads_of_the_wrong_size_or_missing_fail(self):
        for codes in SAMPLES.values():
            for code in codes:
                measured, faces, threads = built(*parameters(code))
                self.assertIn('threads in all', failed(code, (measured, faces, threads[:-1])))
                other = [dict(t, designation='M5') for t in threads]
                self.assertEqual(len(failed(code, (measured, faces, other))), len(threads))

    def test_a_thread_from_the_wrong_end_fails(self):
        measured, faces, threads = built(*parameters('SHSPB40-60'))
        moved = [dict(t, start=t['start'] + 1, end=t['end'] + 1) for t in threads]
        self.assertNotEqual(failed('SHSPB40-60', (measured, faces, moved)), [])

    def test_aluminum_is_thinner(self):
        for code, t in (('SHSPB20-30', 16), ('SHSPA20-30', 15), ('SHSPK40-60', 20), ('SHSWA16-25', 12), ('SHSWA30-40', 20), ('SHSWS30-40', 22)):
            self.assertEqual((GEN.parse(code).thickness, parameters(code)[1]['thickness']), (t, t), code)

    def test_altered_height_moves_the_top(self):
        _, values, _ = parameters('SHSPB25-HC31.5')
        self.assertEqual((values['height'], values['height'] + values['top_h']), (31.5, 51.5))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        for code in ('SHSPB10-25', 'SHSPBN16-30', 'SHSPB25-HC31.5', 'SHSPS16-HC35.6', 'SHSWB8-30', 'SHSWB20-HC41.5'):
            self.assertEqual(self.same(code), (code, None))

    def test_exactly_the_printed_heights_are_accepted(self):
        for typ, kind in cat.TYPES.items():
            for d in range(7, 42):
                offered = printed(kind['design'], 'heights', d).split('|') if d in PRINTED[kind['design']][0] else []
                for h in ('20', '25', '30', '40', '50', '60', '70'):
                    self.assertEqual(self.same(f'{typ}{d}-{h}')[1] is None, h in offered, f'{typ}{d}-{h}')

    def test_altered_heights_lie_inside_the_printed_ones(self):
        for typ, kind in cat.TYPES.items():
            for d in PRINTED[kind['design']][0]:
                listed = [int(h) for h in printed(kind['design'], 'heights', d).split('|')]
                low, high = listed[0], listed[-1]
                for h, ok in ((f'{low}', 0), (f'{low}.0', 0), (f'{low}.1', 1), (f'{high - 1}.9', 1), (f'{high}', 0), (f'{high}.1', 0)):
                    self.assertEqual(self.same(f'{typ}{d}-HC{h}')[1] is None, bool(ok) and not typ.endswith('N'), f'{typ}{d}-HC{h}')

    def test_one_spelling_per_part(self):
        for code in ('shspb25-hc31.0', 'SHSPB-25-HC31', 'SHSPB 25-HC31'):
            self.assertEqual(self.same(code), ('SHSPB25-HC31', None))

    def test_a_refusal_names_the_right_code(self):
        for code, right in (('SHSPB10-27', 'SHSPB10-HC27'), ('SHSPB10-25.0', 'SHSPB10-25'), ('SHSPB10-HC30', 'SHSPB10-30'), ('SHSWB20-41.5', 'SHSWB20-HC41.5')):
            self.assertTrue(self.same(code)[1].endswith(f'; order {right}'), code)
            self.assertIsNone(self.same(right)[1])
        for code in ('SHSPBN10-27', 'SHSPB10-40', 'SHSPB10-HC40', 'SHSPB10-27.55'):
            self.assertNotIn('order', self.same(code)[1])
        for typ, row in cat.NOT_PRINTED.items():
            self.assertIn(f"nearest: {row['nearest']} ", self.same(f'{typ}10-25')[1])
            self.assertIn(row['nearest'], cat.TYPES)

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 20)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_every_size_row_has_a_sample(self):
        got = {(p.design, p.size) for p in (GEN.parse(l.code) for l in GEN.codes() if l.valid)}
        self.assertEqual(got, {(d, str(size)) for d, (sizes, _) in PRINTED.items() for size in sizes})

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(320)
        kinds = [*cat.TYPES, *cat.NOT_PRINTED, 'shspbn', 'SHSP', 'SHSPX']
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

    def test_the_codes_belong_to_this_generator_alone(self):
        for code in ('SHSPBNN10-40', 'SHSPB-N10-40', 'SHSPBN-N10-40', 'SHSPBN N10-40'):     # neither the wide type nor a type with a separator
            self.assertEqual(self.same(code), (None, f'`SHSPBN` with this text after it is not a {cat.NAME} ordering code'))
        for code in ('SHSPB10-25', 'SHSPSN40-60', 'SHSWA20-HC41.5'):
            self.assertEqual(registry.find(code).id, ID)
        for code in ('SHSTB10-25', 'SHWTB10-25', 'STHSB12'):     # misumi.shf.shaft-holder and misumi.sth.flanged-shaft-support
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
            self.assertEqual(recipe_static.check(folder), [])
            self.assertNotIn('g', [p['name'] for p in named(design, 'parameters.add')])
            sources.add((folder / 'generator.rhai').read_text())
        self.assertEqual(len(sources), 1, 'the three designs share one reader')
        self.assertEqual(rhai_static.check(sources.pop()), [])

    def test_a_design_reads_back_as_its_code(self):
        for codes in SAMPLES.values():
            for code in codes:
                values = READERS[GEN.parse(code).design].parse(code)[0]['parameters']
                self.assertEqual(values['part_type'] + values['d_code'] + '-' + values['h_code'], code)

    def test_the_proof_measures_the_whole_part(self):
        for codes in SAMPLES.values():
            for code in codes:
                build = {'properties': built(*parameters(code))[0]}
                for row in GEN.module('proof').dimensions(code, None, None, build):
                    self.assertAlmostEqual(row['ours'], row['printed'], msg=f"{code} {row['item']}")


if __name__ == '__main__':
    unittest.main()

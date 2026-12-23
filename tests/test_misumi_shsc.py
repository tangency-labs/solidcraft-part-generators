"""MISUMI bottom mount shaft supports: the printed values, the check, the recipe rows and the two code readers."""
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

ID = 'misumi.shsc.shaft-support'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
DESIGNS = ('set-screw', 'slit')
READERS = rhai_reader.readers(GEN.dir)
RECIPES = {d: json.loads((GEN.dir / f'parametric/{d}/{d}.recipe.json').read_text())['commands'] for d in DESIGNS}

# 2019 US pp.318-319, typed from the page a second time, column by column.
D = '8 10 12 13 15 16 18 20 25 30 35 40'.split()
WD = '10 12 16 20 25 30 35 40'.split()
HEIGHTS = ('15 20 25 30, 20 25 30, 20 25 30, 20 25 30, 25 30 40, 25 30 40, 25 30 40 50, 25 30 40 50, 30 40 50, 30 40 50 60, '
           '40 50 60, 40 50 60')
WIDE_HEIGHTS = '20 25 30, 20 25 30, 25 30 40, 25 30 40 50, 30 40 50, 30 40 50 60, 40 50 60, 40 50 60'


def rows(sizes, heights, **columns):
    split = {k: v.split() for k, v in columns.items()}
    assert all(len(v) == len(sizes) for v in split.values()), columns
    listed = [h.split() for h in heights.split(',')]
    assert len(listed) == len(sizes)
    return {d: {'heights': listed[i]} | {k: (None if v[i] == '-' else float(v[i])) for k, v in split.items()} for i, d in enumerate(sizes)}


STD = dict(L='16 16 22 22 25 25 32 32 38 50 50 50', T='12 12 12 12 12 12 16 16 16 22 22 22', T_al='12 12 12 12 12 12 15 15 15 20 20 20',
           L1='10 10 14 14 16 16 18 18 24 32 32 32', M1='4 4 4 4 4 4 6 6 6 8 8 8')
SET = rows(D, HEIGHTS, H1_less_H='9 10 11 12 15 15 18 18 20 23 25 30', M='4 4 4 4 4 4 6 6 6 6 6 6', **STD)
SLIT = rows(D, HEIGHTS, H1_less_H='16 16 18 18 20 20 26 26 28 33 36 38', E='11 11 13 13 15 15 18 18 21 24 27 29',
            M='4 4 4 4 4 4 6 6 6 8 8 8', M_depth='8 8 8 8 8 8 12 12 12 16 16 16', d='4.5 4.5 4.5 4.5 4.5 4.5 6.6 6.6 6.6 9 9 9',
            d1='8 8 8 8 8 8 11 11 11 14 14 14', l='4.5 4.5 4.5 4.5 4.5 4.5 6.5 6.5 6.5 9 9 9', C='2 2 2 2 2 2 2 2 2 3 3 3', **STD)
SET_WIDE = rows(WD, WIDE_HEIGHTS, L='22 22 25 32 38 50 50 50', H1_less_H='10 11 15 18 20 23 25 30', T='18 18 20 25 30 35 35 40',
                L1='12 12 14 18 24 32 32 32', M='6 6 6 8 8 8 8 8', M1='6 6 6 8 8 8 8 8')
SLIT_WIDE = rows(WD, WIDE_HEIGHTS, L='22 22 25 32 38 50 50 50', H1_less_H='19 18 20 26 28 33 36 38', T='18 18 20 25 30 35 35 40',
                 L1='12 12 14 18 24 32 32 32', E='11 11 13 17 19 24 27 29', M='6 6 6 8 8 8 8 8', M_depth='- - - 16 16 16 16 16',
                 M1='6 6 6 8 8 8 8 8', d='6.6 6.6 6.6 9 9 9 9 9', d1='11 11 11 14 14 14 14 14', l='6.5 6.5 6.5 9 9 9 9 9',
                 C='2 2 2 3 3 3 3 3')
TYPED = {'SHSC': SET, 'SHBM': SET, 'SHSB': SET, 'SHSA': SET, 'SHSCN': SET_WIDE, 'SHBMN': SET_WIDE, 'SHSBB': SLIT, 'SHSBM': SLIT,
         'SHSBS': SLIT, 'SHSBA': SLIT, 'SHSBK': SLIT, 'SHSBBN': SLIT_WIDE, 'SHSBMN': SLIT_WIDE, 'SHSBSN': SLIT_WIDE}
WIDE = {'SHSCN', 'SHBMN', 'SHSBBN', 'SHSBMN', 'SHSBSN'}
ALUMINUM = {'SHSA', 'SHSBA', 'SHSBK'}


def catalogue_accessories(code):
    return cat.accessories(GEN.parse(code))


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


def defaults(design):
    return {c['params']['name']: float(c['params']['expression']) for c in RECIPES[design]
            if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}


def config(design):
    return {c['params']['name']: c['params']['values'] for c in RECIPES[design] if c['command'] == 'config.row'}


def parameters(code):
    """-> (design, parameter values, suppressed features) of the inserted part, as the reader and the row give them."""
    design = GEN.parse(code).shape
    reply = READERS[design].parse(code)[0]
    row = config(design)[reply['configuration']]
    values = defaults(design) | {k[6:]: float(v) for k, v in row.items() if k.startswith('param:')}
    values |= {k: float(v) for k, v in reply['parameters'].items() if k in values}
    return design, values, {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}


def evaluated(values, v):
    return float(v) if not isinstance(v, str) else eval(v, {'__builtins__': {}}, values)


def half_disk(radius, half, steps=4000):
    """Area of the bore circle above its axis within +-half of the middle (midpoint sum in the angle)."""
    a = math.asin(half / radius)
    step = 2 * a / steps
    return sum((radius * math.cos(-a + (i + .5) * step)) ** 2 for i in range(steps)) * step


def saddle(r, big, steps=400):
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
    boxes, cylinders, threads = {}, {}, []
    for command in RECIPES[design]:
        kind, p = command['command'], command['params']
        if p.get('name') in off:
            continue
        if kind == 'solid.box':
            corner = [at(v) for v in p['corner']]
            boxes[p['name']] = corner, [c + at(p[k]) for c, k in zip(corner, ('length', 'width', 'height'))]
        elif kind == 'solid.cylinder':
            axis = 'XYZ'.index(p['axis'])
            base = [at(v) for v in p['base']]
            cylinders[p['name']] = axis, base, at(p['diameter']) / 2, base[axis], base[axis] + at(p['height'])
    (x0, y0, z0), (x1, y1, z1) = boxes['SupportBlock']
    T, faces = x1 - x0, []
    flat = lambda centroid, normal, area: faces.append({'centroid': centroid, 'plane_normal': normal, 'area': area, 'surface_type': 'plane'})
    for name, (axis, base, r, _, _) in cylinders.items():
        origin = list(base)
        origin[axis] = 0.0
        unit = [0.0] * 3
        unit[axis] = 1.0
        faces.append({'cylinder': {'origin': origin, 'axis': unit, 'radius': r}})
    _, bore_at, br, _, _ = cylinders['ShaftBore']
    H = bore_at[2]
    volume = T * (y1 - y0) * (z1 - z0) - math.pi * br * br * T
    under, top, left, right = T * (y1 - y0), [], T * z1, T * z1
    for name, (axis, base, r, a, b) in cylinders.items():
        if not name.startswith('MountBore'):
            continue
        depth = b - z0
        volume -= math.pi * r * r * depth
        under -= math.pi * r * r
        flat([base[0], base[1], depth], [0, 0, -1], math.pi * r * r)
        thread = name.replace('Bore', 'Thread')
        if thread not in off:
            m = int(re.match(r'MountThread(\d)', thread)[1])
            threads.append({'designation': f'M{m}', 'axis': [0, 0, 1], 'axis_point': [base[0], base[1], -1], 'start': 1, 'end': depth + 1})
    flat([T / 2, 0, z0], [0, 0, -1], under)
    if design == 'set-screw':
        top_area = T * (y1 - y0)
        for name, (axis, base, r, _, _) in cylinders.items():
            if not name.startswith('ScrewBore'):
                continue
            SADDLES.setdefault((r, br), saddle(r, br))
            volume -= math.pi * r * r * (z1 - H) - SADDLES[r, br]
            top_area -= math.pi * r * r
            low = H + math.sqrt(br * br - r * r)
            threads.append({'designation': f'M{name[9]}', 'axis': [0, 0, -1], 'axis_point': [base[0], base[1], z1], 'start': 0, 'end': z1 - low})
        flat([T / 2, 0, z1], [0, 0, 1], top_area)
    else:
        (_, s0, sz0), (_, s1, _) = boxes['Slit']
        volume -= T * ((s1 - s0) * (z1 - sz0) - half_disk(br, s1))
        wall = T * (z1 - (H + math.sqrt(br * br - s1 * s1)))
        left_face, right_face = wall, wall
        for sign in (-1, 1):
            edge = y0 if sign < 0 else y1
            flat([T / 2, sign * (abs(edge) + s1) / 2, z1], [0, 0, 1], T * (abs(edge) - s1))
        for name, (axis, base, r, a, b) in cylinders.items():
            if name.startswith('TapBore'):
                leg = s0 - y0
                length = min(s0 - a, leg)
                volume -= math.pi * r * r * length
                left_face -= math.pi * r * r
                if s0 - a >= leg:
                    left -= math.pi * r * r
                else:
                    flat([base[0], a, base[2]], [0, 1, 0], math.pi * r * r)
                threads.append({'designation': f'M{name[7]}', 'axis': [0, -1, 0], 'axis_point': [base[0], 0, base[2]], 'start': -s0,
                                'end': -s0 + length})
            if name.startswith('Clearance'):
                sink = cylinders[name.replace('Clearance', 'Counterbore')]
                big, floor = sink[2], sink[3]
                volume -= math.pi * r * r * (floor - s1) + math.pi * big * big * (y1 - floor)
                right_face -= math.pi * r * r
                right -= math.pi * big * big
                flat([base[0], floor, base[2]], [0, 1, 0], math.pi * (big * big - r * r))
        flat([T / 2, s0, z1 - 1], [0, 1, 0], left_face)
        flat([T / 2, s1, z1 - 1], [0, -1, 0], right_face)
    flat([T / 2, y0, z1 / 2], [0, -1, 0], left)
    flat([T / 2, y1, z1 / 2], [0, 1, 0], right)
    measured = {'bodies': [{'name': 'Shaft support', 'closed': True, 'volume_mm3': volume, 'bbox': {'min': [x0, y0, z0], 'max': [x1, y1, z1]}}]}
    return measured, faces, threads


def failed(code, replies):
    replies = json.loads(json.dumps(replies))
    return [r[1] for r in checker.evaluate(GEN.parse(code), *replies).rows if not r[0]]


def turned(replies, axis, about):
    """The part mirrored along one axis about that coordinate."""
    measured, faces, threads = json.loads(json.dumps(replies))
    turn = lambda p: [2 * about - v if i == axis else v for i, v in enumerate(p)]
    flip = lambda n: [-v if i == axis else v for i, v in enumerate(n)]
    for body in measured['bodies']:
        a, b = turn(body['bbox']['min']), turn(body['bbox']['max'])
        body['bbox'] = {'min': [min(p) for p in zip(a, b)], 'max': [max(p) for p in zip(a, b)]}
    for face in faces:
        if 'cylinder' in face:
            face['cylinder']['origin'] = turn(face['cylinder']['origin'])
            face['cylinder']['origin'][[abs(v) for v in face['cylinder']['axis']].index(1)] = 0.0
        else:
            face['centroid'], face['plane_normal'] = turn(face['centroid']), flip(face['plane_normal'])
    for thread in threads:
        thread['axis_point'], thread['axis'] = turn(thread['axis_point']), flip(thread['axis'])
    return measured, faces, threads


SAMPLES = ('SHSC8-15', 'SHBM20-HC41.5', 'SHSA30-40', 'SHSCN12-25', 'SHBMN40-50', 'SHSBB8-20', 'SHSBS20-30', 'SHSBK35-HC44.4',
           'SHSBBN10-20', 'SHSBMN20-25', 'SHSBSN40-50')


class Printed(unittest.TestCase):
    def test_every_table_as_typed_a_second_time(self):
        for typ, typed in TYPED.items():
            table = cat.table(typ)
            self.assertEqual(list(table), list(typed), typ)
            for d, row in typed.items():
                self.assertEqual(cat.heights(typ, d), row['heights'], f'{typ}{d}')
                for name, value in row.items():
                    if name != 'heights':
                        self.assertEqual(table[d][name], value, f'{typ}{d} {name}')

    def test_types(self):
        self.assertEqual(sorted(cat.TYPES), sorted(TYPED))
        for typ, kind in cat.TYPES.items():
            self.assertEqual(kind['series'], 'wide' if typ in WIDE else 'standard', typ)
            self.assertEqual(kind['aluminum'], 'yes' if typ in ALUMINUM else 'no', typ)
        self.assertEqual({t: k['surface'] for t, k in cat.TYPES.items() if k['material'] == 'aluminum alloy 6000 series'},
                         {'SHSA': 'clear anodize', 'SHSBA': 'clear anodize', 'SHSBK': 'black anodize'})

    def test_parentheses_are_the_aluminum_thickness(self):
        self.assertEqual([GEN.parse(c).thickness for c in ('SHSC20-30', 'SHSA20-30', 'SHSA16-30', 'SHSBK40-50', 'SHSBB40-50')],
                         [16, 15, 12, 20, 22])


class Shape(unittest.TestCase):
    def test_rows_and_what_each_row_makes(self):
        for design, standard, wide in (('set-screw', SET, SET_WIDE), ('slit', SLIT, SLIT_WIDE)):
            names = [*D, *('A' + d for d in D if int(d) >= 18), *('W' + d for d in WD)]
            self.assertEqual(list(config(design)), names)
            for name, row in config(design).items():
                d = name.lstrip('AW')
                spec = (wide if name.startswith('W') else standard)[d]
                two = name.startswith('W') and int(d) >= 30
                made = {k[9:] for k, v in row.items() if k.startswith('suppress:') and not v}
                screw = 'Screw' if design == 'set-screw' else 'Tap'
                self.assertEqual({n for n in made if n.startswith(screw + 'Bore')},
                                 {f'{screw}Bore{int(spec["M"])}{tag}' for tag in (['', 'B'] if two else [''])}, name)
                self.assertEqual(len([n for n in made if n.startswith(f'MountBore{int(spec["M1"])}')]), 4 if two else 2, name)
                self.assertEqual(len([n for n in made if n.startswith('MountBore')]), 4 if two else 2, name)
                self.assertEqual({n.replace('Thread', 'Bore') for n in made if 'Thread' in n}, {n for n in made if n.startswith((screw + 'Bore', 'MountBore'))})

    def test_places_along_t_and_the_tap_length(self):
        for design, standard, wide in (('set-screw', SET, SET_WIDE), ('slit', SLIT, SLIT_WIDE)):
            for name, row in config(design).items():
                d = name.lstrip('AW')
                spec = (wide if name.startswith('W') else standard)[d]
                T = float(row['param:thickness'])
                self.assertEqual(T, spec['T_al' if name.startswith('A') else 'T'], name)
                two = name.startswith('W') and int(d) >= 30
                for key in ('bot_a', 'screw_a'):
                    self.assertEqual(float(row[f'param:{key}']), T / 4 if two else T / 2, (name, key))
                for key in ('bot_b', 'screw_b'):
                    self.assertEqual(float(row[f'param:{key}']), 3 * T / 4, (name, key))
                if design == 'slit':
                    self.assertEqual(float(row['param:tap_len']), spec['M_depth'] or spec['L'] / 2, name)

    def test_threads_are_picked_on_the_wall_of_a_hole_that_exists(self):
        for design in DESIGNS:
            values = defaults(design)
            made, count = {}, 0
            for command in RECIPES[design]:
                p = command['params']
                if command['command'] == 'solid.cylinder':
                    made[p['name']] = p
                elif command['command'] == 'timeline.suppress':
                    made.pop(p['feature'], None)
                elif command['command'] == 'solid.thread':
                    count += 1
                    drill = made[p['name'].replace('Thread', 'Bore')]
                    point, axis = p['faces'][0]['point'], 'XYZ'.index(drill['axis'])
                    base = [evaluated(values, v) for v in drill['base']]
                    off = [point[i] - base[i] for i in range(3) if i != axis]
                    self.assertAlmostEqual(math.hypot(*off), drill['diameter'] / 2, msg=p['name'])
                    self.assertTrue(base[axis] < point[axis] < base[axis] + evaluated(values, drill['height']), p['name'])
                    self.assertEqual(sum(isinstance(v, (int, float)) for v in point), 3)
                    self.assertGreater(abs(p['from'][axis]), 500)
            self.assertEqual(count, 3 + 1 + 8 if design == 'set-screw' else 3 + 1 + 8)

    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code, built(*parameters(line.code))), [])

    def test_the_checker_asks_for_the_body_the_recipe_names(self):
        # tools/check inserts the part and its body keeps the model's own name, not the code.
        for design in DESIGNS:
            self.assertEqual([c['params']['body_name'] for c in RECIPES[design] if 'body_name' in c['params']], [checker.BODY])
        part = GEN.parse('SHSC8-15')
        replies = built(*parameters(part.code))
        self.assertEqual(replies[0]['bodies'][0]['name'], checker.BODY)
        self.assertEqual([r[1] for r in checker.evaluate(part, *replies).rows if not r[0]], [])
        asked = []

        def measured(design, commands, out, name):
            asked.extend(c['params']['body'] for c in commands if 'body' in c['params'])
            return [replies[0], {'faces': replies[1]}, {'threads': replies[2]}]

        original, checker.run_measure = checker.run_measure, measured
        try:
            checker.check(part, 'part.sc', 'out')
        finally:
            checker.run_measure = original
        self.assertEqual(asked, [checker.BODY])

    def test_only_plane_faces_count_as_flats(self):
        face = {'centroid': [0, 0, 0], 'plane_normal': [0, 0, -1], 'area': 1}
        self.assertEqual(checker.flats([dict(face, surface_type='cone'), face], 2, -1, 0), [])
        self.assertEqual(len(checker.flats([dict(face, surface_type='plane')], 2, -1, 0)), 1)

    def test_swapped_letters_fail(self):
        swaps = ['block_l hole_pitch', 'thickness shaft_d', 'height top_h', 'clear_d cbore_d', 'clear_d cbore_depth', 'thickness top_h',
                 'slit_c cbore_depth', 'screw_e top_h', 'tap_len screw_e', 'hole_pitch shaft_d']
        for code in SAMPLES:
            design, values, off = parameters(code)
            for swap in swaps:
                a, b = swap.split()
                if a not in values or b not in values or values[a] == values[b]:
                    continue
                with self.subTest(code=code, swap=swap):
                    try:
                        replies = built(design, values | {a: values[b], b: values[a]}, off)
                    except ValueError:                  # no such solid
                        continue
                    self.assertNotEqual(failed(code, replies), [])

    def test_a_small_change_of_each_dimension_fails(self):
        row_of = dict(shaft_d='D shaft bore', height='H datum A', block_l='L left', top_h='H1 datum', thickness='T front',
                      hole_pitch='T and L1 place', bot_a='T and L1 place', screw_a='slit screw', screw_e='slit screw', clear_d='clearance',
                      cbore_d='d1 counterbore', cbore_depth='l counterbore', slit_c='slit face')
        for code in SAMPLES:
            design, values, off = parameters(code)
            for name, row in row_of.items():
                if name not in values or (design == 'set-screw' and name == 'screw_a'):
                    continue
                with self.subTest(code=code, parameter=name):
                    self.assertIn(row, ' '.join(failed(code, built(design, values | {name: values[name] + .1}, off))))

    def test_a_wrong_thread_depth_fails(self):
        for code in ('SHSBB8-20', 'SHSBS20-30', 'SHSBBN10-20', 'SHSBSN40-50'):
            design, values, off = parameters(code)
            part = GEN.parse(code)
            wrong = failed(code, built(design, values | {'tap_len': values['tap_len'] - 2}, off))
            self.assertTrue(any('thread depth from the slit face' in n for n in wrong), (code, part.spec['M_depth'], wrong))

    def test_upside_down_fails(self):
        for code in SAMPLES:
            part = GEN.parse(code)
            top = part.height + part.spec['H1_less_H']
            wrong = failed(code, turned(built(*parameters(code)), 2, top / 2))
            self.assertTrue(any('datum A' in n for n in wrong), code)

    def test_the_mirrored_slit_screw_fails(self):
        for code in ('SHSBB8-20', 'SHSBS20-30', 'SHSBSN40-50'):
            wrong = failed(code, turned(built(*parameters(code)), 1, 0))
            for row in ('C left slit face', 'C right slit face', 'right side face area', 'l counterbore', 'thread starts at the left slit face'):
                self.assertTrue(any(row in n for n in wrong), (code, row, wrong))

    def test_missing_or_extra_features_fail(self):
        for code in ('SHSC8-15', 'SHSCN30-40', 'SHSBB8-20', 'SHSBSN40-50'):
            design, values, off = parameters(code)
            measured, faces, threads = built(design, values, off)
            self.assertIn('threads in all', failed(code, (measured, faces, threads[1:])))
            self.assertNotEqual(failed(code, (measured, faces, [dict(threads[0], designation='M5'), *threads[1:]])), [])

    def test_tap_drills_are_gaps_and_never_a_pass(self):
        rows_ = checker.evaluate(GEN.parse('SHSBB8-20'), *built(*parameters('SHSBB8-20'))).rows
        self.assertEqual([r[0] for r in rows_ if 'tap drill' in r[1] or 'drill beyond' in r[1]], [checker.GAP] * 3)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        for code in ('SHBM16-25', 'SHSCN20-30', 'SHBM16-HC35.6', 'SHSB20-HC41.5', 'SHSBS20-30', 'SHSBMN30-30', 'SHSBS20-HC41.5'):
            self.assertEqual(self.same(code), (code, None))

    def test_the_wide_d30_to_40_come_with_two_screws(self):
        for code, text in (('SHSCN25-40', '1 hex socket head cap screw'), ('SHSCN30-40', '2 hex socket set screws'),
                           ('SHBMN40-50', '2 stainless hex socket set screws'), ('SHSBBN35-40', '2 hex socket head cap screws'),
                           ('SHSBSN30-40', '2 stainless hex socket head cap screws'), ('SHSC30-40', '1 hex socket set screw'),
                           ('SHSBB40-50', '1 hex socket head cap screw')):
            design, _ = rhai_reader.read(GEN.dir, code)
            made = READERS[design].parse(code)[0]['properties']['accessories']
            self.assertEqual((made, catalogue_accessories(code)), (text + ', not modeled', text), code)

    def test_exactly_the_printed_heights_are_accepted(self):
        for typ, typed in TYPED.items():
            for n in range(7, 42):
                for h in range(5, 66, 5):
                    want = str(n) in typed and str(h) in typed[str(n)]['heights']
                    self.assertEqual(self.same(f'{typ}{n}-{h}')[1] is None, want, f'{typ}{n}-{h}')

    def test_hc_is_strictly_inside_the_listed_heights(self):
        for typ, typed in TYPED.items():
            for d, row in typed.items():
                low, high = float(row['heights'][0]), float(row['heights'][-1])
                for value in (low - .1, low, low + .1, (low + high) / 2, high - .1, high, high + .1):
                    text = f'{value:.1f}'.removesuffix('.0')
                    want = typ not in WIDE and low < float(text) < high
                    with self.subTest(code=f'{typ}{d}-HC{text}'):
                        self.assertEqual(self.same(f'{typ}{d}-HC{text}')[1] is None, want)

    def test_hc_steps(self):
        self.assertIn('0.1 mm steps', self.same('SHSC8-HC22.55')[1])
        self.assertTrue(self.same('SHSC8-HC22.0')[1].endswith('order SHSC8-HC22'))

    def test_refusals_name_the_right_code(self):
        for code, right in (('SHSC8-15.0', 'SHSC8-15'), ('SHSC8-22', 'SHSC8-HC22'), ('SHSC8-HC30', 'SHSC8-30'), ('SHSCN20-HC30', 'SHSCN20-30'),
                            ('SHSBS20-30-HC41.5', 'SHSBS20-HC41.5')):
            self.assertTrue(self.same(code)[1].endswith(right), (code, self.same(code)[1]))
            self.assertIsNone(self.same(right)[1])
        for typ, row in cat.NOT_PRINTED.items():
            self.assertIn(f"nearest: {row['nearest']} ", self.same(f'{typ}20-30')[1])

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 40)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_every_size_row_has_a_sample(self):
        parts = [GEN.parse(l.code) for l in GEN.codes() if l.valid]
        self.assertEqual({(p.shape, p.row) for p in parts}, {(d, row) for d in DESIGNS for row in config(d)})

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(318)
        kinds = [*cat.TYPES, *cat.NOT_PRINTED, 'shsbs', 'SHS', 'SHSBX']
        for _ in range(2500):
            code = (rng.choice(kinds) + rng.choice(['', '', '', '-', ' ', '.', '--']) + rng.choice(['8', '10', '16', '20', '40', '9', '010', '400', ''])
                    + rng.choice(['-', '-', '-', '', '--', '.'])
                    + rng.choice(['15', '20', '30', '50', '25.0', 'HC35.6', 'HC20', 'HC', 'HC.5', '30-HC35', '040', '.5', '5.', '0', '', 'hc22.50']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-KNH0.7') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template') or 'ordering code' in str(theirs[1]):      # not a code to either reader, whatever it quotes
                self.assertIsNotNone(ours[1], code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_codes_belong_to_this_generator_alone(self):
        for code in ('SHBM16-25', 'SHSB20-HC41.5', 'SHSBSN40-50', 'SHSA18-30'):
            self.assertEqual(registry.find(code).id, ID)
        for code in ('SHSTB8-25', 'SHWTB8-25', 'SHTB8-25', 'SHPTB8-10'):
            self.assertEqual(GEN.matches(code), [])


if __name__ == '__main__':
    unittest.main()

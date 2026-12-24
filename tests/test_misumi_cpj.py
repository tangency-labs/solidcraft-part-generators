"""MISUMI jaw couplings CPJ and CPJK: the printed values, the two code readers, the recipe and the check."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from tests import rhai_reader

ID = 'misumi.cpj.jaw-coupling'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/cpj-jaw-coupling'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['cpj-jaw-coupling']
RECIPE = json.loads((PKG / 'cpj-jaw-coupling.recipe.json').read_text())['commands']

# 2019 US p.1116, typed from the page: D, L, l, B, C, F, M, bores.
PRINTED = {
    'CPJ14': (14, 22, 7, 6, 1, 3.5, 'M3', '3 4 5 6'),
    'CPJ20': (20, 30, 10, 8, 1, 5, 'M3', '5 6 6.35 7 8 9.525'),
    'CPJ30': (30, 35, 11, 10, 1.5, 5.5, 'M4', '7 8 9.525 10 11 12 14'),
    'CPJ40': (40, 66, 25, 12, 2, 12.5, 'M5', '10 11 12 14 15 16'),
    'CPJK30': (30, 35, 11, 10, 1.5, 5.5, 'M4', '10 11 12 14'),
    'CPJK40': (40, 66, 25, 12, 2, 12.5, 'M5', '10 11 12 14 15 16'),
}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READER.parse(code)[0]['properties']['part_number'], None


def number(expression, values):
    if not isinstance(expression, str):
        return float(expression)
    return float(eval(expression, {'__builtins__': {}}, values))


def state(code):
    """Parameter values and suppressed features of the configuration the reader picks."""
    reply = READER.parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in RECIPE if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items() if k.startswith('param:')})
    values.update(reply['parameters'])
    off = {k.removeprefix('suppress:') for k, v in row['values'].items() if k.startswith('suppress:') and v}
    numbers = {}
    for key, value in values.items():
        try:
            numbers[key] = float(value)
        except (TypeError, ValueError):
            pass
    return numbers, off


def model(code):
    """What inspect.measure, model.faces and model.threads would report for the recipe's own features (no geometry kernel)."""
    values, off = state(code)
    spans, faces, holes, threads = {}, {}, {}, []

    def grow(body, x0, x1, radius):
        low, high = spans.setdefault(body, ([x0, -radius, -radius], [x1, radius, radius]))
        low[0], high[0] = min(low[0], x0), max(high[0], x1)

    def plane(body, axis, at, centroid=None):
        i = 'XYZ'.index(axis)
        point = list(centroid or [0, 0, 0])
        point[i] = at
        faces.setdefault(body, []).append({'surface_type': 'plane', 'centroid': point,
                                           'plane_normal': [1 if k == i else 0 for k in range(3)]})

    def cylinder(body, radius):
        faces.setdefault(body, []).append({'surface_type': 'cylinder',
                                           'cylinder': {'radius': radius, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}})

    sketches = {}
    for command in RECIPE:
        kind, p = command['command'], command['params']
        if kind == 'config.configure':
            break
        if kind == 'sketch.create':
            sketches[p['name']] = number(p['offset'], values)
        elif kind == 'solid.cylinder' and p['axis'] == 'X':
            x0 = number(p['base'][0], values)
            x1, radius = x0 + number(p['height'], values), number(p['diameter'], values) / 2
            if p['operation'] == 'new':
                grow(p['body_name'], x0, x1, radius)
                plane(p['body_name'], 'X', x0), plane(p['body_name'], 'X', x1), cylinder(p['body_name'], radius)
            else:
                cylinder(p['targets'][0], radius)
        elif kind == 'solid.cylinder':
            holes[p['name']] = p
        elif kind == 'solid.extrude' and p['operation'] == 'join':
            x0 = sketches[p['sketch']]
            x1 = x0 + number(p['distance'], values)
            grow(p['targets'][0], x0, x1, 0)
            plane(p['targets'][0], 'X', x1), cylinder(p['targets'][0], .325 * values['D'])
        elif kind == 'solid.box' and p['name'] not in off:
            low = [number(v, values) for v in p['corner']]
            size = [number(p[k], values) for k in ('length', 'width', 'height')]
            body, high = p['targets'][0], [a + b for a, b in zip(low, size)]
            top = p['name'].endswith('Top')
            axis, across = (2, 1) if top else (1, 2)
            floor = high[axis] if top else low[axis]
            plane(body, 'XYZ'[axis], floor)
            plane(body, 'XYZ'[across], low[across]), plane(body, 'XYZ'[across], high[across])
        elif kind == 'solid.thread' and p['name'] not in off:
            hole = holes['Screw' + p['name'].split('_')[1]]
            assert hole['name'] not in off, (code, p['name'])
            i = 'XYZ'.index(hole['axis'])
            base = [number(v, values) for v in hole['base']]
            outward = 1 if base[i] + number(hole['height'], values) / 2 > 0 else -1
            bore = values['d1' if hole['targets'] == ['Hub1'] else 'd2'] / 2
            point = [base[0], 0, 0]
            point[i] = outward * values['D'] / 2
            threads.append({'designation': p['designation'], 'axis_point': point,
                            'axis': [-outward if k == i else 0 for k in range(3)], 'start': 0, 'end': values['D'] / 2 - bore})
    bodies = [{'name': n, 'closed': True, 'volume_mm3': 1.0, 'bbox': {'min': low, 'max': high}} for n, (low, high) in spans.items()]
    return {'bodies': bodies}, faces, threads


def failures(code, built=None, part=None):
    rows = checker.evaluate(part or GEN.parse(code), *(built or model(code)))
    return [r[1] for r in rows.rows if r[0] is False]


def codes():
    lines = (GEN.dir / 'codes.txt').read_text().splitlines()
    good = [line.strip() for line in lines if line.strip() and line[0] not in '#!']
    bad = [line[1:].split('  # ', 1) for line in lines if line.startswith('!')]
    return good, bad


class Printed(unittest.TestCase):
    def test_sizes(self):
        got = {k: (*(float(r[c]) for c in ('D', 'L', 'l', 'B', 'C', 'F')), r['M'], r['bores'].replace('|', ' ')) for k, r in cat.SIZES.items()}
        self.assertEqual(got, PRINTED)
        for _, (D, length, hub, spider, gap, f, *_) in PRINTED.items():
            self.assertAlmostEqual(2 * hub + spider + 2 * gap, length)

    def test_alterations_keyway_spacers_and_views(self):
        self.assertEqual({k: (int(r['min']), int(r['max'])) for k, r in cat.LDC.items()}, {'14': (3, 6), '20': (5, 9), '30': (7, 14), '40': (10, 16)})
        self.assertEqual(cat.SPECIALS, ['3.175', '4.5', '9', '12.7', '15.875'])
        self.assertEqual([tuple(float(r[c]) for c in ('low', 'high', 'b', 't')) for r in cat.KEYWAYS.values()], [(10, 12, 4, 1.8), (13, 17, 5, 2.3)])
        self.assertEqual({k: r['hardness'] for k, r in cat.SPACERS.items()}, {'BL': '80 JIS A', 'WH': '92 JIS A', 'RD': '98 JIS A'})
        views = {k: (r['screws1'], r['screws2'], r['keyway1'] or '', r['keyway2'] or '') for k, r in cat.VIEWS.items()}
        low, mixed = '-Y|-Z', '-Y|+Z'
        self.assertEqual(views, {'CPJ14': (low, low, '', ''), 'CPJ20': (low, low, '', ''), 'CPJ30': (low, low, '', ''),
                                 'CPJ40': (low, mixed, '', ''), 'CPJK30': (mixed, mixed, '+Z', '-Y'),
                                 'CPJK40': (low, mixed, '-Y', '-Y')})


class Readers(unittest.TestCase):
    def test_codes_txt(self):
        good, bad = codes()
        for code in good:
            self.assertEqual(python(code), (code, None))
            self.assertEqual(solidcraft(code), (code, None))
        for code, message in bad:
            self.assertEqual(python(code), (None, message))
            self.assertEqual(solidcraft(code), (None, message))

    def test_every_listed_bore_pair(self):
        for key, row in PRINTED.items():
            typ, bores = key[:-2], row[-1].split()
            for i, first in enumerate(bores):
                for second in bores[i:]:
                    code = f'{typ}{row[0]}-WH-{first}-{second}'
                    self.assertEqual(python(code), (code, None))
                    self.assertEqual(solidcraft(code), (code, None))

    def test_refusals_read_the_same(self):
        wrong = ['CPJ30-8-10', 'CPJ30-WH-8', 'CPJ30', 'CPJ48-WH-8-10', 'CPJK20-WH-10-11', 'CPJK14-WH-10-11', 'CPJ65-RD-20-22',
                 'CPJK104-GR-20-22', 'CPJ30-XX-8-10', 'CPJK40-GR-10-11', 'CPJ30-WH-8.0-10', 'CPJ30-WH-6-10', 'CPJ20-WH-5-12',
                 'CPJ14-WH-RDC4-5', 'CPJ14-WH-4-LDC5', 'CPJ14-WH-LDC2-5', 'CPJ14-WH-LDC7-RDC7', 'CPJ40-WH-LDC10.5-12',
                 'CPJ20-WH-LDC6.35-8', 'CPJ30-WH-LDCX-8', 'CPJ14-WH-5-RDC5.5', 'CPJK40-WH-10-RDC12', 'CPJ40-WH-LDC15.875-RDC13',
                 'CPJ30-WH-14-7']
        for code in wrong:
            accepted, message = python(code)
            self.assertIsNone(accepted, code)
            self.assertEqual(solidcraft(code), (None, message), code)

    def test_right_code_is_named(self):
        self.assertIn('it is ordered as LDC4', python('CPJ20-WH-4-8')[1] + python('CPJ30-WH-13-14')[1].replace('LDC13', 'LDC4'))
        self.assertIn('write d1 as 6.35', python('CPJ20-WH-LDC6.35-8')[1])
        self.assertIn('did you mean CPJ40-WH-LDC13-RDC15.875?', python('CPJ40-WH-LDC15.875-RDC13')[1])

    def test_two_set_screws_only_when_both_bores_are_small(self):
        for code, row, screws in (('CPJ14-WH-3-4', 'CPJ14x2', 1), ('CPJ14-WH-4-4', 'CPJ14x2', 1), ('CPJ14-WH-4-5', 'CPJ14', 2),
                                  ('CPJ14-WH-LDC3.175-RDC4', 'CPJ14x2', 1), ('CPJ14-WH-LDC4-RDC4.5', 'CPJ14', 2)):
            self.assertEqual(READER.parse(code)[0]['configuration'], row, code)
            self.assertEqual([len(s) for s in GEN.parse(code).screws], [screws, screws], code)
            self.assertEqual(len(model(code)[2]), 2 * screws, code)


class Recipe(unittest.TestCase):
    def test_every_code_builds_what_the_check_wants(self):
        for code in codes()[0]:
            self.assertEqual(failures(code), [], code)

    def test_the_spider_has_no_center_opening(self):
        # p.1116 shows the spider only from the side: no bore and no hidden line of one.
        cylinders = [c['params'] for c in RECIPE if c['command'] == 'solid.cylinder' and c['params'].get('targets') == ['Spider']]
        self.assertEqual([p['name'] for p in cylinders], [])

    def test_threads_are_picked_on_an_existing_wall_and_defaults_return(self):
        values, off, holes, defaults = {}, set(), {}, {}
        for command in RECIPE:
            kind, p = command['command'], command['params']
            if kind == 'parameters.add' and p['unit'] == 'mm':
                values[p['name']] = defaults[p['name']] = float(p['expression'])
            elif kind == 'parameters.change':
                values[p['name']] = float(p['expression'])
            elif kind == 'timeline.suppress':
                (off.add if p['suppressed'] else off.discard)(p['feature'])
            elif kind == 'solid.cylinder' and p['name'].startswith('Screw'):
                holes[p['name']] = p
            elif kind == 'solid.thread':
                D = float(p['name'][len('Thread'):].split('_')[0])
                row = next(r for r in PRINTED.values() if r[0] == D)
                self.assertEqual([values[k] for k in ('D', 'L', 'hub_len', 'spider', 'gap', 'F')], list(row[:6]), p['name'])
                self.assertEqual(p['designation'], row[6])
                hole = holes['Screw' + p['name'].split('_')[1]]
                self.assertNotIn(hole['name'], off)
                i = 'XYZ'.index(hole['axis'])
                base = [number(v, values) for v in hole['base']]
                point = p['faces'][0]['point']
                self.assertAlmostEqual(math.dist([point[k] for k in range(3) if k != i], [base[k] for k in range(3) if k != i]),
                                       values['tap'] / 2, places=3)
                self.assertTrue(base[i] < point[i] < base[i] + number(hole['height'], values))
                self.assertGreater(abs(point[i]), float(row[7].split()[-1]) / 2 + 2.3 if D > 20 else float(row[7].split()[-1]) / 2)
                self.assertLess(abs(point[i]), D / 2)
                self.assertGreater(abs(p['from'][i]), D)
                for other, q in holes.items():        # no second hole on the same axis while a thread is made
                    if other != hole['name'] and q['axis'] == hole['axis'] and q['base'][0] == hole['base'][0]:
                        self.assertIn(other, off, p['name'])
        self.assertEqual(values, defaults)

    def test_the_state_left_is_the_default_row(self):
        off = set()
        for command in RECIPE:
            if command['command'] == 'config.configure':
                break
            if command['command'] == 'solid.thread':
                off.discard(command['params']['name'])
            if command['command'] == 'timeline.suppress':
                (off.add if command['params']['suppressed'] else off.discard)(command['params']['feature'])
        row = next(c['params'] for c in RECIPE if c['command'] == 'config.row' and c['params']['name'] == 'CPJ30')
        self.assertEqual(off, {k.removeprefix('suppress:') for k, v in row['values'].items() if k.startswith('suppress:') and v})


class Check(unittest.TestCase):
    def mirrored(self, code, axis):
        measurement, faces, threads = model(code)
        flip = lambda v: [-x if k == axis else x for k, x in enumerate(v)]
        faces = {body: [dict(f, centroid=flip(f['centroid'])) if 'centroid' in f else f for f in own] for body, own in faces.items()}
        threads = [dict(t, axis=flip(t['axis']), axis_point=flip(t['axis_point'])) for t in threads]
        return measurement, faces, threads

    def test_mirror_images_fail(self):
        for code in ('CPJ14-RD-5-6', 'CPJ30-WH-8-10', 'CPJ40-BL-10-16', 'CPJK30-BL-10-12', 'CPJK40-WH-12-15'):
            for axis in (1, 2):
                if axis == 2 and code.startswith(('CPJ14', 'CPJ30')):
                    continue        # bottom or top: the page's two views disagree
                self.assertTrue(failures(code, self.mirrored(code, axis)), (code, axis))

    def rows(self, code, built=None):
        return checker.evaluate(GEN.parse(code), *(built or model(code))).rows

    def test_c_is_verified_only_where_the_view_draws_it_on_the_gap(self):
        for code, drawn in (('CPJ14-RD-5-6', False), ('CPJ20-WH-5-8', False), ('CPJ30-WH-8-10', False), ('CPJK30-BL-10-12', False),
                            ('CPJ40-BL-10-16', True), ('CPJK40-WH-12-15', True)):
            found = [r for r in self.rows(code) if r[1].startswith('C ')]
            self.assertEqual([r[0] is checker.GAP for r in found], [False, False] if drawn else [True], code)

    def test_screw_senses_the_page_does_not_fix_are_not_verified(self):
        self.assertEqual(failures('CPJ30-WH-8-10', self.mirrored('CPJ30-WH-8-10', 2)), [])
        self.assertIn('second screw of each hub, bottom or top', [r[1] for r in self.rows('CPJ30-WH-8-10') if r[0] is checker.GAP])
        self.assertEqual(failures('CPJ14-WH-3-4', self.mirrored('CPJ14-WH-3-4', 1)), [])
        self.assertIn('which way the one screw of each hub points', [r[1] for r in self.rows('CPJ14-WH-3-4') if r[0] is checker.GAP])
        self.assertTrue(failures('CPJ14-WH-3-4', model('CPJ14-WH-4-5')))

    def test_swapped_bores_and_keyways_fail(self):
        for code, other in (('CPJ30-WH-8-10', 'CPJ30-WH-10-10'), ('CPJ30-WH-8-10', 'CPJ30-WH-8-8'),
                            ('CPJK40-WH-12-15', 'CPJK40-WH-12-12'), ('CPJK30-BL-10-12', 'CPJK30-BL-12-12')):
            self.assertTrue(failures(code, model(other)), (code, other))
        swapped = GEN.parse('CPJK40-WH-12-15')
        swapped.keyways = tuple((side, t, b) for side, b, t in swapped.keyways)
        self.assertTrue(failures('CPJK40-WH-12-15', part=swapped))

    def test_swapped_letters_fail(self):
        for first, second in (('l', 'F'), ('B', 'C'), ('D', 'L'), ('C', 'F')):
            part = GEN.parse('CPJ30-WH-8-10')
            a, b = getattr(part, first), getattr(part, second)
            setattr(part, first, b), setattr(part, second, a)
            self.assertTrue(failures('CPJ30-WH-8-10', part=part), (first, second))

    def test_round_bore_with_a_keyway_fails(self):
        self.assertTrue(failures('CPJ30-WH-10-12', model('CPJK30-WH-10-12')))


if __name__ == '__main__':
    unittest.main()

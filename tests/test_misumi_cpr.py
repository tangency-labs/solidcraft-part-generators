"""MISUMI rigid couplings CPR, CPRS, CPRC, CPRSC: the printed values, the two code readers and the check on what the recipes draw."""
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from tests import rhai_reader

ID = 'misumi.cpr.rigid-coupling'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
PAGE = '(2019 US catalog p.1125)'

# 2019 US p.1125, typed from the page: D -> bores, L, M, F and, on the clamping types, A and t.
SET = {
    '16': ('3 4 5 6', 24, 'M3', 6), '20': ('5 6 8 10', 30, 'M3', 7), '25': ('8 10 11 12', 36, 'M4', 9),
    '32': ('12 14 15 16', 41, 'M4', 10), '40': ('15 16 18 20', 44, 'M5', 10.5),
}
CLAMP = {
    '16': ('5 6', 16, 'M2.5', 5, 1, 3.75), '20': ('6 8', 20, 'M2.5', 6.5, 1, 4.75), '25': ('8 10', 25, 'M3', 9, 1, 6),
    '32': ('10 12 14', 32, 'M4', 11, 1, 7.75), '40': ('14 15 16 18', 44, 'M5', 13, 1.5, 10.5),
    '50': ('18 20 24', 55, 'M6', 16, 2, 13),
}
OFFERED = {'CPR': (SET, '16 20 25 32 40'), 'CPRS': (SET, '16 20 25 32'),
           'CPRC': (CLAMP, '16 20 25 32 40 50'), 'CPRSC': (CLAMP, '16 20 25 32')}


def every_code():
    for typ, (table, sizes) in OFFERED.items():
        for size in sizes.split():
            bores = table[size][0].split()
            for i, first in enumerate(bores):
                for second in bores[i:]:
                    yield f'{typ}{size}-{first}-{second}'


def recipe(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def value(expression, names):
    if not isinstance(expression, str):
        return float(expression)
    return float(eval(expression, {'__builtins__': {}, 'sqrt': math.sqrt}, names))


def parameters(code):
    part = GEN.parse(code)
    reply = READERS[part.design].parse(code)[0]
    commands = recipe(part.design)
    names = {c['params']['name']: c['params']['expression'] for c in commands
             if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    row = next(c['params'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    names.update({k.removeprefix('param:'): v for k, v in row['values'].items()})
    names.update({k: v for k, v in reply['parameters'].items() if k in names})
    return {k: float(v) for k, v in names.items()}


def holds(condition, names):
    if condition['type'] == 'not':
        return not holds(condition['condition'], names)
    if condition['type'] == 'all':
        return all(holds(c, names) for c in condition['conditions'])
    assert condition['operator'] == 'ge'
    return names[condition['parameter']] >= float(condition['expression'])


def suppressed(design, names):
    off = set()
    for command in recipe(design):
        if command['command'] == 'config.rule':
            off |= {r['effect']['feature'] for r in command['params']['rules']
                    if r['effect']['value'] and holds(r['condition'], names)}
    return off


def plane(axis, centroid):
    return {'plane_normal': [float(i == axis) for i in range(3)], 'centroid': list(centroid)}


def round_face(diameter, origin, axis, centroid):
    return {'cylinder': {'radius': diameter / 2, 'origin': list(origin), 'axis': [float(i == axis) for i in range(3)]},
            'centroid': list(centroid)}


def built(code):
    """What SolidCraft would measure on the features of the recipe, as far as the check reads it."""
    part = GEN.parse(code)
    n = parameters(code)
    off = suppressed(part.design, n)
    R, L = n['D'] / 2, n['L']
    stepped = 'BoreD2' not in off
    faces = [round_face(n['D'], [0, 0, 0], 0, [L / 2, 0, 0]),
             round_face(n['d1'], [0, 0, 0], 0, [L / 4 if stepped else L / 2, 0, 0])]
    low_y = -R
    threads = []
    if stepped:
        faces += [round_face(n['d2'], [0, 0, 0], 0, [3 * L / 4, 0, 0]), plane(0, [L / 2, 0, -n['d2'] / 4 - n['d1'] / 4])]
    for command in recipe(part.design):
        kind, p = command['command'], command['params']
        if p.get('name') in off:
            continue
        if kind == 'solid.box' and p['name'] == 'Slit':
            (_, y0, z0), width, height = [value(v, n) for v in p['corner']], value(p['width'], n), value(p['height'], n)
            low_y = -math.sqrt(R * R - z0 * z0)
            top = y0 + width
            for z in (z0, z0 + height):
                faces += [plane(2, [L / 2, -R / 2 - n['d1'] / 4, z]), plane(2, [L / 2, (top + n['d1'] / 2) / 2, z])]
            faces.append(plane(1, [L / 2, top, 0]))
        elif kind == 'solid.box' and p['name'] == 'MiddleCut':
            x = value(p['corner'][0], n)
            for at in (x, x + value(p['length'], n)):
                faces.append(plane(0, [at, 0, value(p['height'], n) / 4]))
        elif kind == 'solid.cylinder' and p['axis'] in 'YZ':
            axis = 'XYZ'.index(p['axis'])
            base = [value(v, n) for v in p['base']]
            end = base[axis] + value(p['height'], n)
            centroid = list(base)
            centroid[axis] = (max(base[axis], -R) + min(end, R)) / 2
            faces.append(round_face(value(p['diameter'], n), base, axis, centroid))
        elif kind == 'solid.thread':
            x = value(p['from'][0], n)
            if part.design == 'clamp':
                x = n['F'] if p['name'].endswith('_1') else L - n['F']
                axis, point = 2, [x, -n['A'], 0]
                ends = (-math.sqrt(R * R - n['A'] ** 2), -n['slit'] / 2)
            else:
                end2 = p['name'].split('_')[1][0] == '2'
                x = L - n['F'] if end2 else n['F']
                d = n['d2'] if end2 else n['d1']
                axis, point = (2, [x, 0, 0]) if p['name'].endswith('Up') else (1, [x, 0, 0])
                ends = (R, d / 2) if axis == 2 else (-R, -d / 2)
            direction = [float(i == axis) for i in range(3)]
            threads.append({'designation': p['designation'], 'axis': direction, 'axis_point': point,
                            'start': ends[0], 'end': ends[1]})
    box = {'min': [0, low_y, -R], 'max': [L, R, R]}
    return {'bodies': [{'name': 'Coupling', 'closed': True, 'bbox': box}]}, faces, threads


def failed(code, change=None, part=None):
    measured = built(code)
    if change:
        change(*measured)
    rows = checker.evaluate(part or GEN.parse(code), *measured)
    return [r[1] for r in rows.rows if r[0] is False]


class Printed(unittest.TestCase):
    def test_every_size_row(self):
        for size, (bores, L, M, F) in SET.items():
            row = cat.SIZES['set-screw'][size]
            self.assertEqual((cat.bores('set-screw', size), float(row['L']), row['M'], float(row['F'])), (bores.split(), L, M, F), size)
        for size, (bores, L, M, A, t, F) in CLAMP.items():
            row = cat.SIZES['clamp'][size]
            self.assertEqual(cat.bores('clamp', size), bores.split(), size)
            self.assertEqual((float(row['L']), row['M'], float(row['A']), float(row['t']), float(row['F'])), (L, M, A, t, F), size)
        self.assertEqual({k: ' '.join(cat.sizes_of(k)) for k in cat.TYPES}, {k: v[1] for k, v in OFFERED.items()})

    def test_materials_and_tap_drills(self):
        self.assertEqual({k: (r['design'], r['material'], r['finish']) for k, r in cat.TYPES.items()}, {
            'CPR': ('set-screw', 'aluminum alloy', 'clear anodized'), 'CPRS': ('set-screw', 'stainless steel', 'none stated'),
            'CPRC': ('clamp', 'aluminum alloy', 'clear anodized'), 'CPRSC': ('clamp', 'stainless steel', 'none stated')})
        drills = {r['M']: float(r['pilot']) for r in cat.read_csv(cat.DATA / 'tapdrill.csv')}
        self.assertEqual(drills, {'M2.5': 2.05, 'M3': 2.5, 'M4': 3.3, 'M5': 4.2, 'M6': 5.0})

    def test_scaled_values_are_the_smallest_scaling(self):
        f = cat.FIGURE

        def down(*values):
            return math.floor(10 * min(values) + 1e-9) / 10
        for size, (_, L, _, F) in SET.items():
            self.assertEqual(float(cat.SCALED['set-screw'][size]['chamfer']),
                             down(f['set_chamfer'] * L / f['set_L'], f['set_chamfer'] * F / f['set_F']), size)
        for size, (_, L, _, A, t, F) in CLAMP.items():
            row, D = cat.SCALED['clamp'][size], int(size)
            printed = {'t': t, 'F': F, 'L': L}
            self.assertEqual(float(row['chamfer']), down(*(f['clamp_chamfer'] * printed[k] / f['clamp_' + k] for k in 'LFt')), size)
            self.assertEqual(float(row['slit']), down(f['clamp_slit'] * D / f['clamp_D']), size)
            self.assertEqual(float(row['relief']), down(f['clamp_relief'] * D / f['clamp_D'], f['clamp_relief'] * A / f['clamp_A']), size)


class Readers(unittest.TestCase):
    def accepted(self, code, number=None):
        number = number or code
        part = GEN.parse(code)
        self.assertEqual(part.code, number)
        self.assertEqual(rhai_reader.read(GEN.dir, code), (part.design, None), code)
        self.assertEqual(READERS[part.design].parse(code)[0]['properties']['part_number'], number)

    def refused(self, code, message):
        with self.assertRaises(ValueError) as caught:
            GEN.parse(code)
        self.assertEqual(str(caught.exception), message)
        self.assertEqual(rhai_reader.read(GEN.dir, code), (None, message))

    def test_every_offered_code(self):
        for code in every_code():
            self.accepted(code)
        self.accepted('cprc 25-8-10', 'CPRC25-8-10')

    def test_bores_of_another_row(self):
        self.refused('CPR16-3-8', f'CPR16-3-8: bore d2 8 mm is not listed for CPR16; listed: 3, 4, 5, 6 {PAGE}')
        self.refused('CPRC16-3-5', f'CPRC16-3-5: bore d1 3 mm is not listed for CPRC16; listed: 5, 6 {PAGE}')
        self.refused('CPRC32-11-12', f'CPRC32-11-12: bore d1 11 mm is not listed for CPRC32; listed: 10, 12, 14 {PAGE}')
        self.refused('CPR25-8-10.0', f'CPR25-8-10.0: write d2 as 10, as printed {PAGE}')
        self.refused('CPRC25-08-10', f'CPRC25-08-10: write d1 as 8, as printed {PAGE}')

    def test_order_of_the_bores(self):
        self.refused('CPR16-6-5', 'CPR16-6-5: the smaller bore comes first (d1 ≤ d2): did you mean CPR16-5-6?')
        self.refused('CPRC50-24-20', 'CPRC50-24-20: the smaller bore comes first (d1 ≤ d2): did you mean CPRC50-20-24?')

    def test_sizes_the_page_does_not_offer(self):
        self.refused('CPR50-18-20', f'CPR50-18-20: D 50 is not listed for CPR; listed: 16, 20, 25, 32, 40 {PAGE}')
        self.refused('CPRS40-15-16', f'CPRS40-15-16: CPRS is not available for D 40 {PAGE}; listed: 16, 20, 25, 32; '
                                     'CPR40-15-16 is offered in aluminum alloy')
        self.refused('CPRSC50-18-24', f'CPRSC50-18-24: CPRSC is not available for D 50 {PAGE}; listed: 16, 20, 25, 32; '
                                      'CPRC50-18-24 is offered in aluminum alloy')
        self.refused('CPRSC40-3-4', f'CPRSC40-3-4: CPRSC is not available for D 40 {PAGE}; listed: 16, 20, 25, 32')

    def test_missing_hyphen_and_other_text(self):
        self.refused('CPRC25-810', 'CPRC25-810: did you mean CPRC25-8-10?')
        for code, typ in (('CPR201010', 'CPR'), ('CPRC25-8-10-LKC', 'CPRC')):
            self.refused(code, f'`{code}` is not a MISUMI rigid coupling ordering code; write {typ}<D>-<d1>-<d2>, such as {typ}25-8-10')


class Recipe(unittest.TestCase):
    CODES = [line.strip() for line in (GEN.dir / 'codes.txt').read_text().split('\n') if line.startswith('CPR')]

    def test_what_the_recipes_draw_passes_the_check(self):
        for code in every_code():
            self.assertEqual(failed(code), [], code)

    def test_codes_txt_builds_every_row_of_every_type(self):
        wanted = {(typ, size) for typ, (_, sizes) in OFFERED.items() for size in sizes.split()}
        self.assertEqual({(GEN.parse(c).type, GEN.parse(c).size) for c in self.CODES}, wanted)

    def test_one_thread_for_each_hole(self):
        for code in self.CODES:
            part = GEN.parse(code)
            threads = built(code)[2]
            self.assertEqual([t['designation'] for t in threads], [part.M] * (4 if part.design == 'set-screw' else 2), code)

    def test_each_thread_picks_the_wall_of_its_hole_as_it_stands(self):
        for design in ('set-screw', 'clamp'):
            names = {}
            for command in recipe(design):
                kind, p = command['command'], command['params']
                if kind == 'parameters.add' and p['unit'] != 'text':
                    names[p['name']] = float(p['expression'])
                elif kind == 'parameters.change':
                    names.update({k: float(v) for k, v in p['changes'].items()})
                elif kind == 'solid.thread':
                    hole = p['name'].split('_')[1]
                    hole = ('Screw' if design == 'set-screw' else 'Tap') + hole
                    drill = next(c['params'] for c in recipe(design) if c['params'].get('name') == hole)
                    axis = 'XYZ'.index(drill['axis'])
                    base = [value(v, names) for v in drill['base']]
                    point = p['face']
                    self.assertTrue(all(isinstance(v, (int, float)) for v in point + p['from']), p['name'])
                    across = [point[i] - base[i] for i in range(3) if i != axis]
                    self.assertAlmostEqual(math.hypot(*across), names['pilot'] / 2, 6, p['name'])
                    R = names['D'] / 2
                    self.assertLess(math.hypot(point[1], point[2]), R, p['name'])
                    self.assertGreater(math.hypot(point[1], point[2]), max(names['d1'], names['d2']) / 2, p['name'])
                    if design == 'clamp':
                        self.assertLess(point[2], -names['slit'] / 2, p['name'])
                        # from the slit end: the far end lands on the surface at the axis, not at the lip of the opening
                        self.assertGreater(p['from'][2], 0, p['name'])

    def test_every_row_builds_on_its_own_values(self):
        # config.rule rebuilds each row before a code's values arrive: a bore left from another size removes the body
        for design, sizes in (('set-screw', SET), ('clamp', CLAMP)):
            commands = recipe(design)
            defaults = {c['params']['name']: c['params']['expression'] for c in commands
                        if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
            rows = [c['params'] for c in commands if c['command'] == 'config.row']
            self.assertEqual(sorted(r['name'] for r in rows), sorted(sizes))
            for row in rows:
                n = {k: float(v) for k, v in defaults.items()}
                n.update({k.removeprefix('param:'): float(v) for k, v in row['values'].items() if not k.endswith('_code')})
                bores = [float(b) for b in sizes[row['name']][0].split()]
                for key in ('d1', 'd2'):
                    self.assertIn(n[key], bores, (design, row['name'], key))
                    self.assertEqual(row['values'][f'param:{key}_code'], row['values'][f'param:{key}'])
                self.assertLessEqual(n['d1'], n['d2'], (design, row['name']))
                self.assertEqual(n['stepped'], n['d2'] > n['d1'], (design, row['name']))
                if design == 'clamp':
                    self.assertGreater(n['A'] - n['screw_m'] / 2, max(bores) / 2, row['name'])
                else:
                    self.assertGreater(n['D'], max(bores), row['name'])

    def test_no_counterbore_and_the_screw_holes_open_to_the_outside(self):
        # p.1125 sizes no counterbore, and every scaling of the drawn one is narrower than the screw head or breaks the body
        for code in every_code():
            if not code.startswith('CPRC'):
                continue
            n = parameters(code)
            upright = {c['params']['name']: c['params'] for c in recipe('clamp')
                       if c['command'] == 'solid.cylinder' and c['params']['axis'] == 'Z'}
            self.assertEqual(sorted(upright), ['Clear1', 'Clear2', 'Tap1', 'Tap2'])
            for name in ('Clear1', 'Clear2'):
                hole = upright[name]
                self.assertEqual(value(hole['diameter'], n), n['screw_m'], code)
                near_edge = n['A'] - n['screw_m'] / 2
                top = value(hole['base'][2], n) + value(hole['height'], n)
                self.assertGreaterEqual(top, math.sqrt((n['D'] / 2) ** 2 - near_edge ** 2), (code, name))

    def test_swapped_letters_fail(self):
        for code, pairs in (('CPR32-12-16', (('d1', 'd2'), ('L', 'D'), ('F', 'd1'))),
                            ('CPRC32-10-14', (('d1', 'd2'), ('A', 'F'), ('t', 'F'), ('L', 'A')))):
            part = GEN.parse(code)
            for a, b in pairs:
                wrong = GEN.parse(code)
                setattr(wrong, a, getattr(part, b))
                setattr(wrong, b, getattr(part, a))
                self.assertNotEqual(failed(code, part=wrong), [], (code, a, b))

    def test_mirrored_parts_fail(self):
        for code in ('CPR32-12-16', 'CPR32-12-12', 'CPRC32-10-14', 'CPRC32-12-12', 'CPRC16-5-5'):
            L = GEN.parse(code).L
            for axis in range(3):
                if axis == 0 and GEN.parse(code).d1 == GEN.parse(code).d2:
                    continue        # the same part both ways

                def mirror(measurement, faces, threads, axis=axis, L=L):
                    def flip(x):
                        return L - x if axis == 0 else -x
                    box = measurement['bodies'][0]['bbox']
                    box['min'][axis], box['max'][axis] = flip(box['max'][axis]), flip(box['min'][axis])
                    for face in faces:
                        face['centroid'][axis] = flip(face['centroid'][axis])
                        if 'cylinder' in face:
                            face['cylinder']['origin'][axis] = flip(face['cylinder']['origin'][axis])
                    for thread in threads:
                        thread['axis_point'][axis] = flip(thread['axis_point'][axis])
                        thread['axis'][axis] = -thread['axis'][axis]
                self.assertNotEqual(failed(code, mirror), [], (code, 'XYZ'[axis]))

    def test_what_is_scaled_is_not_counted(self):
        rows = checker.evaluate(GEN.parse('CPRC25-8-10'), *built('CPRC25-8-10'))
        gaps = ' '.join(r[1] for r in rows.rows if r[0] == 'GAP')
        for word in ('chamfers', 'bores meet', 'slit width', 'counterbore', 'hole above'):
            self.assertIn(word, gaps)


if __name__ == '__main__':
    unittest.main()

"""MISUMI sleeved set screw couplings CPF: the printed values, the two code readers and the check on what the recipe draws."""
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from tests import rhai_reader

ID = 'misumi.cpf.set-screw-coupling'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/set-screw-coupling'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['set-screw-coupling']
PAGE = '(2019 US catalog p.1120)'

# 2019 US p.1120, typed from the page: D -> bores, then L, B, l, t, F, C, K, H, M.
PRINTED = {
    '16': ('3 4 5 6 6.35 8', 27, 12, 8, 3, 4, 11, 14, '6/6', 'M3'),
    '20': ('5 6 6.35 8 10', 34, 15, 10, 4, 5, 14, 18, '8/8', 'M3'),
    '25': ('6 6.35 8 10 12', 41, 18, 12, 5, 6, 17, 22, '10/10', 'M4'),
    '32': ('8 10 12 14', 48, 21, 14, 6, 7, 20, 29, '12/14', 'M4'),
}
RANGES = {'16': (3, 8), '20': (5, 10), '25': (6, 12), '32': (8, 14)}


def recipe():
    return json.loads((PKG / 'set-screw-coupling.recipe.json').read_text())['commands']


def value(expression, names):
    if not isinstance(expression, str):
        return float(expression)
    return float(eval(expression.replace(' mm', ''), {'__builtins__': {}}, names))


def parameters(code):
    """The parameters of the recipe after the reader's row and values for `code`."""
    reply = READER.parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in recipe()
              if c['command'] == 'parameters.add' and c['params']['unit'] == 'mm'}
    row = next(c['params'] for c in recipe() if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items()})
    values.update({k: v for k, v in reply['parameters'].items() if k in values})
    return {k: float(v) for k, v in values.items()}


def suppressed(names):
    off = set()
    for command in recipe():
        if command['command'] != 'config.rule':
            continue
        for rule in command['params']['rules']:
            condition, negate = rule['condition'], False
            if condition['type'] == 'not':
                condition, negate = condition['condition'], True
            holds = names[condition['parameter']] > value(condition['expression'], names)
            if holds != negate and rule['effect']['value']:
                off.add(rule['effect']['feature'])
    return off


def built(code, change=None):
    """What SolidCraft measures on the recipe's cylinders and extrusions, as far as the check reads it."""
    names = parameters(code)
    off = suppressed(names)
    bodies, faces, sketches, offset = {}, {}, {}, None
    for command in recipe():
        kind, p = command['command'], command['params']
        if p.get('name') in off:
            continue
        if kind == 'sketch.create':
            sketch, offset = p['name'], value(p['offset'], names)
        elif kind == 'sketch.line':
            sketches[sketch] = (offset, [[value(v, names) for v in point] for point in p['points']])
        elif kind == 'solid.extrude':
            start, points = sketches[p['sketch']]
            end = start + value(p['distance'], names)
            if p['operation'] == 'new':
                body = p['body_name']
                bodies[body] = [[start, min(u for u, v in points), min(v for u, v in points)],
                                [end, max(u for u, v in points), max(v for u, v in points)]]
                faces[body] = []
            else:
                body = p['targets'][0]
                (lo, hi), = [bodies[body]]
                for x in (start, end):
                    if lo[0] + 1e-9 < x < hi[0] - 1e-9:
                        faces[body].append({'plane_normal': [1, 0, 0], 'centroid': [x, 0, 0]})
        elif kind == 'solid.cylinder':
            diameter, height = value(p['diameter'], names), value(p['height'], names)
            base = [value(v, names) for v in p['base']]
            axis = 'XYZ'.index(p['axis'])
            if p['operation'] == 'new':
                body = p['body_name']
                r = diameter / 2
                bodies[body] = [[base[0], -r, -r], [base[0] + height, r, r]]
                faces[body] = [{'cylinder': {'radius': r, 'origin': base, 'axis': [1, 0, 0]},
                                'centroid': [base[0] + height / 2, 0, 0]}]
                continue
            body = p['targets'][0]
            lo, hi = bodies[body]
            if axis == 0:
                a, b = max(base[0], lo[0]), min(base[0] + height, hi[0])
                faces[body].append({'cylinder': {'radius': diameter / 2, 'origin': base, 'axis': [1, 0, 0]},
                                    'centroid': [(a + b) / 2, 0, 0]})
                for x in (base[0], base[0] + height):
                    if lo[0] + 1e-9 < x < hi[0] - 1e-9:
                        faces[body].append({'plane_normal': [1, 0, 0], 'centroid': [x, 0, 0]})
            else:
                direction = [float(i == axis) for i in range(3)]
                reach = (base[axis], base[axis] + height)
                for sense in (1, -1):
                    if max(sense * reach[0], sense * reach[1]) > 1e-9:
                        centroid = [base[0], 0, 0]
                        centroid[axis] = sense * hi[1] * .75
                        faces[body].append({'cylinder': {'radius': diameter / 2, 'origin': base, 'axis': direction},
                                            'centroid': centroid})
    measurement = {'bodies': [{'name': n, 'closed': True, 'bbox': {'min': b[0], 'max': b[1]}} for n, b in bodies.items()]}
    if change:
        change(measurement, faces)
    return measurement, faces


def failed(code, change=None, part=None):
    rows = checker.evaluate(part or GEN.parse(code), *built(code, change))
    return [r[1] for r in rows.rows if r[0] is False]


class Printed(unittest.TestCase):
    def test_every_size_row(self):
        for size, (bores, *numbers, bore, thread) in PRINTED.items():
            row = cat.SIZES[size]
            self.assertEqual(cat.bores(size), bores.split(), size)
            self.assertEqual([float(row[k]) for k in ('L', 'B', 'l', 't', 'F', 'C', 'K')], numbers, size)
            self.assertEqual((f"{row['Hs']}/{row['Hl']}", row['M']), (bore, thread), size)
        self.assertEqual(list(cat.SIZES), list(PRINTED))
        self.assertEqual({k: (int(r['min']), int(r['max'])) for k, r in cat.LDC.items()}, RANGES)

    def test_the_lengths_add_up(self):
        for size, row in cat.SIZES.items():
            L, B, l, t, C = (float(row[k]) for k in ('L', 'B', 'l', 't', 'C'))
            self.assertEqual((2 * B + t, L - 2 * l), (L, C), size)

    def test_scaled_values(self):
        for size, row in cat.SCALED.items():
            self.assertEqual(float(row['root']), math.floor(7.51 * float(cat.SIZES[size]['K'])) / 10, size)
        self.assertEqual(float(cat.SCALED['32']['hs']), math.floor(10 * 20 * 24.44 / 48.18) / 10)
        for size in ('16', '20', '25'):
            self.assertEqual(2 * float(cat.SCALED[size]['hs']), float(cat.SIZES[size]['C']), size)


class Readers(unittest.TestCase):
    def accepted(self, code, number=None):
        number = number or code
        self.assertEqual(GEN.parse(code).code, number)
        design, message = rhai_reader.read(GEN.dir, code)
        self.assertIsNone(message)
        self.assertEqual(READER.parse(code)[0]['properties']['part_number'], number)

    def refused(self, code, message):
        with self.assertRaises(ValueError) as caught:
            GEN.parse(code)
        self.assertEqual(str(caught.exception), message)
        self.assertEqual(rhai_reader.read(GEN.dir, code), (None, message))

    def test_every_listed_pair(self):
        for size, (bores, *_) in PRINTED.items():
            listed = bores.split()
            for i, first in enumerate(listed):
                for second in listed[i:]:
                    self.accepted(f'CPF{size}-{first}-{second}')

    def test_alterations_at_the_range_ends(self):
        for size, (low, high) in RANGES.items():
            self.accepted(f'CPF{size}-LDC{low}-RDC{high}')
            self.accepted(f'CPF{size}-LDC{low + .1:g}-RDC{high - .1:g}')
            for field, code in ((f'LDC{low - .1:g}', f'CPF{size}-LDC{low - .1:g}-RDC{high}'),
                                (f'RDC{high + .1:g}', f'CPF{size}-{low}-RDC{high + .1:g}')):
                self.refused(code, f'{code}: {field} is not in the printed range {low} to {high} mm for D {size}, in 0.1 mm steps {PAGE}')
        self.accepted('cpf25-ldc7.0-10', 'CPF25-LDC7-10')

    def test_unlisted(self):
        self.refused('CPF18-8-8', f'CPF18-8-8: D 18 is not listed for CPF; listed: 16, 20, 25, 32 {PAGE}')
        self.refused('CPF16-10-10', f'CPF16-10-10: bore d1 10 mm is not listed for CPF16; listed: 3, 4, 5, 6, 6.35, 8 {PAGE}')
        self.refused('CPF25-7.6-10', f'CPF25-7.6-10: bore d1 7.6 mm is not listed for CPF25; listed: 6, 6.35, 8, 10, 12 {PAGE}'
                                     '; another size in 0.1 mm steps is ordered as LDC7.6')
        self.refused('CPF20-8-10.0', f'CPF20-8-10.0: write d2 as 10, as printed {PAGE}')
        self.refused('CPF25-RDC7.6-9', f'CPF25-RDC7.6-9: LDC belongs to the first bore and RDC to the second {PAGE}')

    def test_order_of_the_bores(self):
        self.refused('CPF20-10-8', 'CPF20-10-8: the smaller bore comes first (d1 ≤ d2): did you mean CPF20-8-10?')
        self.refused('CPF25-LDC9.1-RDC7.6',
                     'CPF25-LDC9.1-RDC7.6: the smaller bore comes first (d1 ≤ d2): did you mean CPF25-LDC7.6-RDC9.1?')

    def test_missing_hyphen_and_other_text(self):
        self.refused('CPF20-1010', 'CPF20-1010: did you mean CPF20-10-10?')
        self.refused('CPF201010', '`CPF201010` is not a MISUMI sleeved set screw coupling ordering code; write CPF<D>-<d1>-<d2>, such as CPF20-10-10')
        self.refused('CPF20-10-10-LKC', '`CPF20-10-10-LKC` is not a MISUMI sleeved set screw coupling ordering code; '
                                        'write CPF<D>-<d1>-<d2>, such as CPF20-10-10')

    def test_the_jaw_coupling_is_not_modeled(self):
        self.refused('CPJLW50-10-12', 'CPJLW50-10-12: the jaw and spider set screw coupling CPJLW is not modeled: '
                                      'p.1121 prints no dimensions for the jaws or the spider')


class Recipe(unittest.TestCase):
    CODES = ('CPF16-3-4', 'CPF16-3-8', 'CPF16-4-6', 'CPF16-5-8', 'CPF20-6.35-8', 'CPF25-LDC7.6-RDC9.1', 'CPF32-8-8', 'CPF32-12-14')

    def test_what_the_recipe_draws_passes_the_check(self):
        for code in self.CODES:
            self.assertEqual(failed(code), [], code)

    def test_one_set_screw_at_4_mm_or_less(self):
        self.assertEqual(GEN.parse('CPF16-3-8').screws, (1, 2))
        self.assertEqual(suppressed(parameters('CPF16-3-4')), {'Screw1Front', 'Screw2Front'})
        self.assertEqual(suppressed(parameters('CPF16-LDC4-5')), {'Screw1Front'})
        self.assertEqual(suppressed(parameters('CPF16-LDC4.1-5')), set())
        two = built('CPF16-5-8')
        rows = checker.evaluate(GEN.parse('CPF16-3-4'), *two)
        self.assertIn('Casing1: one M3 set screw hole at F, up or toward the viewer', [r[1] for r in rows.rows if r[0] is False])

    def test_which_screw_of_a_small_bore_stays_is_not_checked(self):
        def turn(measurement, faces):                       # keep the hole toward the viewer instead of the upper one
            for face in faces['Casing1']:
                cylinder = face.get('cylinder')
                if cylinder and cylinder['axis'][2] == 1:
                    cylinder['axis'], face['centroid'] = [0, 1, 0], [face['centroid'][0], -face['centroid'][2], 0]
        self.assertEqual(failed('CPF16-3-8', turn), [])

    def test_the_step_of_the_d32_sleeve_is_not_checked(self):
        for name, value_ in (('hs', 5.0), ('root', 18.0)):
            part = GEN.parse('CPF32-8-12')
            setattr(part, name, value_)
            self.assertEqual(failed('CPF32-8-12', part=part), [], name)

        def turned(measurement, faces):                     # the sleeve the other way round
            for face in faces['Sleeve']:
                if face.get('cylinder'):
                    face['centroid'][0] = 48 - face['centroid'][0]
        self.assertEqual(failed('CPF32-8-12', turned), [])
        for name in ('Hs', 'Hl'):
            part = GEN.parse('CPF32-8-12')
            setattr(part, name, 13.0)
            self.assertNotEqual(failed('CPF32-8-12', part=part), [], name)

    def test_swapped_letters_fail(self):
        part = GEN.parse('CPF32-8-12')
        for a, b in (('d1', 'd2'), ('B', 'l'), ('l', 'F'), ('C', 'K')):
            wrong = GEN.parse('CPF32-8-12')
            setattr(wrong, a, getattr(part, b))
            setattr(wrong, b, getattr(part, a))
            self.assertNotEqual(failed('CPF32-8-12', part=wrong), [], (a, b))

    def test_mirrored_parts_fail(self):
        for axis in range(3):
            def mirror(measurement, faces, axis=axis):
                L = 48
                flip = lambda x: L - x if axis == 0 else -x
                for body in measurement['bodies']:
                    box = body['bbox']
                    box['min'][axis], box['max'][axis] = flip(box['max'][axis]), flip(box['min'][axis])
                for body in faces.values():
                    for face in body:
                        face['centroid'][axis] = flip(face['centroid'][axis])
                        if 'cylinder' in face:
                            face['cylinder']['origin'][axis] = flip(face['cylinder']['origin'][axis])
            self.assertNotEqual(failed('CPF32-8-12', mirror), [], 'XYZ'[axis])
            self.assertNotEqual(failed('CPF32-8-8', mirror), [], 'XYZ'[axis])


if __name__ == '__main__':
    unittest.main()

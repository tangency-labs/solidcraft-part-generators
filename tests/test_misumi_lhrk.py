"""MISUMI compact and double flanged linear bushings (2019 US pp.380-381): the printed values, the two code readers and the check.

`built` follows the recipe commands of a design with the row and the parameters its reader gives for a code, and returns what
model.faces and model.edges would list of the cylinders, the recess outlines and the flange rim."""
import json
import math
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import fieldtemplate, registry
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.lhrk.flanged-bushing')
cat, checker = GEN.module('catalogue'), GEN.module('check')


def recipe(design):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


def values(design, code):
    reply = rhai_reader.readers(GEN.dir)[design].parse(code)[0]
    cmds = recipe(design)
    out = {c['params']['name']: c['params']['expression'] for c in cmds if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in cmds if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    out.update({k.removeprefix('param:'): v for k, v in row['values'].items()})
    out.update(reply['parameters'])
    numbers = {}
    for name, value in out.items():
        if name not in ('part_type', 'size', 'grease'):
            numbers[name] = float(value)
    return numbers


def built(code, design=None, edit=None, cmds=None):
    design = design or GEN.parse(code).design_name
    numbers = values(design, code)
    if edit:
        edit(numbers)

    def at(v):
        return float(eval(v, {'__builtins__': {}, 'sqrt': math.sqrt}, numbers)) if isinstance(v, str) else float(v)
    faces, edges, profile = [], [], []
    thick, flange = numbers['flange_t'], numbers['flange_h'] / 2
    cuts = {}

    def face(radius, y, z):
        faces.append({'cylinder': {'radius': radius, 'origin': [0, y, z], 'axis': [1, 0, 0]}})

    def circle(x, y, z, radius):
        edges.append({'start': [x, y + radius, z], 'mid': [x, y - radius, z], 'end': [x, y + radius, z]})

    def arc(x, a, b, c):
        edges.append({'start': [x, *a], 'mid': [x, *b], 'end': [x, *c]})

    offset = 0
    for command in cmds or recipe(design):
        kind, p = command['command'], command.get('params', {})
        if kind == 'solid.cylinder':
            base = [at(v) for v in p.get('base', [0, 0, 0])]
            radius, x0, x1 = at(p['diameter']) / 2, base[0], base[0] + at(p['height'])
            face(radius, base[1], base[2])
            name = p['name']
            if name.startswith(('MountingHole', 'Counterbore')):
                cuts.setdefault((base[1], base[2]), {})[name[0]] = (radius, max(x0, 0), min(x1, thick))
        elif kind == 'sketch.create':
            offset, profile = at(p['offset']), []
        elif kind == 'sketch.line':
            points = [[at(v) for v in q] for q in p['points']]
            profile += [('line', a, b) for a, b in zip(points, points[1:])]
        elif kind == 'sketch.arc.three_point':
            profile.append(('arc', *[[at(v) for v in p[k]] for k in ('start', 'through', 'end')]))
        elif kind == 'solid.extrude':
            floor = offset + at(p['distance'])
            for item in profile:
                if item[0] == 'arc':
                    for x in (0, floor):
                        arc(x, *item[1:])
                    radius = checker.circle({'start': [0, *item[1]], 'mid': [0, *item[2]], 'end': [0, *item[3]]})
                    face(radius[2], *radius[1])
                    cuts.setdefault(tuple(radius[1]), {})['floor'] = floor
                elif max(math.hypot(*item[1]), math.hypot(*item[2])) <= 2 * flange + 1e-9 or min(map(abs, item[1] + item[2])) >= 0:
                    a, b = item[1], item[2]
                    mid = [(i + j) / 2 for i, j in zip(a, b)]
                    edges.append({'start': [floor, *a], 'mid': [floor, *mid], 'end': [floor, *b]})
    for (y, z), found in cuts.items():
        d = next((v for k, v in found.items() if k == 'M'), None)
        if d is None:
            continue
        bore = found.get('C')
        if bore:
            radius, x0, x1 = bore
            for x in (x0, x1):
                circle(x, y, z, radius)
            ends = [x1, thick] if x0 < 1e-9 else [0, x0]
        else:
            floor = next((v['floor'] for k, v in cuts.items() if math.dist(k, (y, z)) < 1e-6 and 'floor' in v), 0)
            ends = [floor, thick]
        for x in ends:
            circle(x, y, z, d[0])
    for x in (0, thick):
        circle(x, 0, 0, flange)
    length = numbers['length']
    if GEN.parse(code).shape == 'round':
        span = (flange, flange)
    elif GEN.parse(code).shape == 'square':
        span = (numbers['square_w'] / 2,) * 2
    else:
        span = ((numbers['outer_d'] + 6) / 2, flange)
    body = {'closed': True, 'bbox': {'min': [0, -span[0], -span[1]], 'max': [length, span[0], span[1]]}}
    return {'bodies': [body]}, faces, edges


def failed(code, **kw):
    rows = checker.evaluate(GEN.parse(code), *built(code, **kw))
    return [r[1] for r in rows.rows if r[0] is False]


def codes():
    lines = (GEN.dir / 'codes.txt').read_text().splitlines()
    return [c for c in lines if c and c[0] not in '#!'], [c[1:] for c in lines if c.startswith('!')]


class Printed(unittest.TestCase):
    def test_table_rows_typed_from_the_page(self):
        row = cat.SINGLE['16']
        self.assertEqual([row[k] for k in ('outer_d', 'length', 'flange_h', 'flange_t', 'mounting_d', 'counterbore_d', 'counterbore_depth',
                                           'counterbore_r', 'pitch_d', 'square_w', 'compact_f', 'compact_a')],
                         ['26', '37', '44', '6', '4.5', '7.5', '4.1', '3.75', '36', '34', '24', '27'])
        row = cat.DOUBLE['50']
        self.assertEqual([row[k] for k in ('outer_d', 'length', 'flange_h', 'flange_t', 'mounting_d', 'counterbore_d', 'counterbore_depth',
                                           'pitch_d', 'square_w', 'compact_f', 'compact_a')],
                         ['80', '192', '116', '13', '9', '14', '8.1', '98', '92', '56', '80'])

    def test_the_limits_table_check_leaves_out(self):
        for table, column, printed in (
                (cat.SINGLE, 'shaft_d_minus', {'0.009': '6 8 10 12 16'}),
                (cat.SINGLE, 'outer_d_minus', {'0.011': '6', '0.013': '8 10', '0.016': '12 16'}),
                (cat.SINGLE, 'outer_d_minus_treated', {'0.015': '6', '0.018': '8 10', '0.021': '12 16'}),
                (cat.DOUBLE, 'shaft_d_minus', {'0.010': '3 4 5 6 8 10 12 13 16', '0.012': '20 25 30', '0.015': '35 40 50'}),
                (cat.DOUBLE, 'outer_d_minus', {'0.011': '3 4 5', '0.013': '6 8', '0.016': '10 12 13 16', '0.019': '20 25 30',
                                               '0.022': '35 40 50'}),
                (cat.DOUBLE, 'outer_d_minus_treated', {'0.015': '3 4 5', '0.018': '6 8', '0.021': '10 12 13 16', '0.025': '20 25 30',
                                                       '0.030': '35 40 50'})):
            expected = {size: float(value) for value, sizes in printed.items() for size in sizes.split()}
            with self.subTest(column=column):
                self.assertEqual({k: float(r[column]) for k, r in table.items()}, expected)
        for table in (cat.SINGLE, cat.DOUBLE):
            self.assertEqual({r['length_tolerance'] for r in table.values()}, {'0.3'})

    def test_type_table(self):
        for key, expected in (('LHRK', ('52100 Bearing Steel Equivalent', 'None', 'Nitrile Rubber', '80')),
                              ('LHRKM', ('52100 Bearing Steel Equivalent', 'Electroless Nickel Plating', 'Nitrile Rubber', '80')),
                              ('LHFSW-N', ('52100 Bearing Steel', 'None', 'None', '80')),
                              ('LHFCWF', ('52100 Bearing Steel', 'None', 'Nitrile Rubber', '110')),
                              ('LHFRWMF', ('52100 Bearing Steel', 'Electroless Nickel Plating', 'Nitrile Rubber', '110')),
                              ('SLHFSWS', ('440C Stainless Steel Equivalent', 'None', 'Nitrile Rubber', '120'))):
            row = cat.TYPES[key]
            with self.subTest(key=key):
                self.assertEqual((row['material'], row['surface'], row['seal'], row['ambient_max_c']), expected)

    def test_single_types_keep_the_word_equivalent_of_p380(self):
        for code in ('LHRK12', 'LHSKM8', 'LHCK16'):
            with self.subTest(code=code):
                design = GEN.parse(code).design_name
                reply = rhai_reader.readers(GEN.dir)[design].parse(code)[0]
                self.assertEqual(reply['properties']['material'], '52100 Bearing Steel Equivalent')
        for key in ('LHRK', 'LHSK', 'LHCK'):
            self.assertEqual(cat.TYPES[key]['balls'], '52100 Bearing Steel Equivalent')
        self.assertEqual(cat.TYPES['LHFRW']['material'], '52100 Bearing Steel')

    def test_recess_radius_is_half_of_d1(self):
        for row in cat.SINGLE.values():
            self.assertEqual(2 * float(row['counterbore_r']), float(row['counterbore_d']))

    def test_types_and_sizes(self):
        self.assertEqual(len(cat.TYPES), 33)
        self.assertEqual(cat.TYPES['LHFSWR']['sizes'], '6|8|10|12|13|16|20|25|30')
        self.assertEqual(cat.TYPES['LHZCW']['style'], 'opposite')
        for size, holes in (('12', 2), ('16', 4)):
            self.assertEqual(GEN.parse('LHCK' + size).holes, holes)
        for size, holes in (('13', 2), ('16', 4)):
            self.assertEqual(GEN.parse('LHFCW' + size).holes, holes)


class Readers(unittest.TestCase):
    def test_both_readers_accept_the_same_codes(self):
        valid, invalid = codes()
        for code in valid:
            with self.subTest(code=code):
                design, message = rhai_reader.read(GEN.dir, code)
                self.assertEqual((design, message), (GEN.parse(code).design_name, None))
                self.assertEqual(rhai_reader.readers(GEN.dir)[design].parse(code)[0]['properties']['part_number'], code)
        for code in invalid:
            with self.subTest(code=code):
                with self.assertRaises(ValueError) as caught:
                    GEN.parse(code)
                self.assertEqual(rhai_reader.read(GEN.dir, code), (None, str(caught.exception)))

    def test_refusals_give_the_reason(self):
        for code, words in (('LHRK13', 'LHRK13: LHRK is printed for dr 6, 8, 10, 12 and 16 mm (2019 US catalog p.380)'),
                            ('LHFRWR5', '(2019 US catalog p.381; black chrome sizes p.374)'),
                            ('LHCK06', 'write the shaft size without a leading zero: LHCK6'),
                            ('LHFSW12-M4', 'at most one grease letter')):
            with self.subTest(code=code):
                with self.assertRaisesRegex(ValueError, words.replace('(', r'\(').replace(')', r'\)')):
                    GEN.parse(code)
                self.assertIn(words, rhai_reader.read(GEN.dir, code)[1])

    def test_spellings_solidcraft_takes(self):
        for code in ('lhrk12l', 'LHRK 12', 'LHRK-12', 'LHFRW-N16 G'):
            with self.subTest(code=code):
                design = GEN.parse(code).design_name
                self.assertEqual(rhai_reader.read(GEN.dir, code), (design, None))

    def test_only_the_opposite_types_turn_the_counterbores(self):
        for code, back in (('LHZRW12', 1), ('LHFRW12', 0), ('LHZCW16', 1), ('SLHFSWS20', 0)):
            self.assertEqual(values(GEN.parse(code).design_name, code)['cb_back'], back)


class Ownership(unittest.TestCase):
    """These types were on misumi.lb.linear-bushing's "valid type, not modeled" list, so it never built one and no saved part holds one."""
    def test_every_code_has_one_owner(self):
        designs = [(g.id, fieldtemplate.load(m.parent)) for g in registry.generators() if g.id.split('.')[1] in ('lb', 'lhrk', 'lhbb', 'lmu')
                   for m in sorted(g.dir.glob('parametric/*/generator.toml'))]
        self.assertGreater(len({owner for owner, _ in designs}), 3)
        for code in [e.code for e in GEN.codes() if e.valid] + [t + '12' for t in cat.TYPES]:
            with self.subTest(code=code):
                self.assertEqual({owner for owner, template in designs if template.match(code) is not None}, {GEN.id})

    def test_the_other_flanged_types_stay_with_the_linear_bushing(self):
        lb = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        self.assertFalse(set(cat.TYPES) & lb.module('bushing').UNMODELLED)
        for code in ('LHICD12', 'LHFC12', 'LHRKW12'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, '^valid type, not modeled$'):
                lb.module('bushing').parse(code)


class Check(unittest.TestCase):
    def test_every_code_passes_on_its_own_recipe(self):
        for code in codes()[0]:
            with self.subTest(code=code):
                self.assertEqual(failed(code), [])

    def test_swapped_letters_fail(self):
        def swap(a, b):
            def edit(n):
                n[a], n[b] = n[b], n[a]
            return edit
        for code, a, b in (('LHFRW12', 'mounting_d', 'counterbore_d'), ('LHFRW12', 'flange_t', 'counterbore_depth'),
                           ('LHFRW12', 'length', 'flange_h'), ('LHFSW16', 'square_w', 'pitch_d'), ('LHFCW20', 'compact_f', 'compact_a'),
                           ('LHCK16', 'compact_f', 'compact_a'), ('LHSK12', 'square_w', 'pitch_d'), ('LHRK12', 'flange_h', 'pitch_d')):
            with self.subTest(code=code, a=a, b=b):
                self.assertTrue(failed(code, edit=swap(a, b)))

    def test_counterbores_on_the_wrong_face_fail(self):
        for code in ('LHZRW12', 'LHFRW12', 'LHZSW20', 'LHFCW16', 'LHZCW8'):
            with self.subTest(code=code):
                def mirror(n):
                    n['cb_back'] = 1 - n['cb_back']
                self.assertTrue(any('opens to' in name for name in failed(code, edit=mirror)))

    def test_a_recess_open_the_wrong_way_fails(self):
        for code in ('LHRK12', 'LHSK12', 'LHCK12', 'LHCK16'):
            with self.subTest(code=code):
                cmds = recipe(GEN.parse(code).design_name)
                holes = {c['params']['name'][-1]: c['params']['base'][1:] for c in cmds
                         if c['params'].get('name', '').startswith('MountingHole')}
                number = None
                for c in cmds:                          # turn every recess half a turn about its own hole, so that it opens inward
                    p = c.get('params', {})
                    if c['command'] == 'sketch.create':
                        number = p['name'][-1]
                    turn = lambda q: [f'2*({holes[number][i]})-({q[i]})' for i in (0, 1)]
                    if c['command'] == 'sketch.line':
                        p['points'] = [turn(q) for q in p['points']]
                    if c['command'] == 'sketch.arc.three_point':
                        for k in ('start', 'through', 'end'):
                            p[k] = turn(p[k])
                self.assertTrue(failed(code, cmds=cmds))

    def test_a_plain_round_counterbore_fails_on_a_single_type(self):
        for code in ('LHRK12', 'LHSK12', 'LHCK12', 'LHCK16'):
            with self.subTest(code=code):
                measurement, faces, edges = built(code)
                straight = [e for e in edges if checker.segment(e) is None]
                rows = checker.evaluate(GEN.parse(code), measurement, faces, straight)
                self.assertTrue(any(r[0] is False and 'straight side' in r[1] for r in rows.rows))


if __name__ == '__main__':
    unittest.main()

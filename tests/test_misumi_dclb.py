"""MISUMI DCL, MCL and DWSS spacers: the printed values, the check, the recipe rows and the two code readers."""
import csv
import json
import random
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from runtime.check import GAP
from tests import rhai_reader

ID = 'misumi.dclb.stepped-spacer'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
DESIGNS = ('stepped-spacer', 'grinding-spacer')
READERS = rhai_reader.readers(GEN.dir)


def design(part):
    return 'stepped-spacer' if part.family == 'stepped' else 'grinding-spacer'


def recipe(name):
    return json.loads((GEN.dir / f'parametric/{name}/{name}.recipe.json').read_text())['commands']


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    found, message = rhai_reader.read(GEN.dir, code)
    if found is None:
        return None, message
    return READERS[found].parse(code)[0]['properties']['part_number'], None


def cylinders(code):
    """(add, cut) intervals (x0, x1, radius) of the recipe's cylinders, with the row and the parameters the reader gives."""
    part = GEN.parse(code)
    name = design(part)
    reply = READERS[name].parse(code)[0]
    commands = recipe(name)
    values = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items()})
    values.update(reply['parameters'])
    numbers = {}
    for key, value in values.items():
        try:
            numbers[key] = float(value)
        except ValueError:
            pass
    at = lambda v: float(v) if not isinstance(v, str) else eval(v, {'__builtins__': {}}, numbers)
    off = set()
    for c in commands:
        for rule in c['params'].get('rules', []) if c['command'] == 'config.rule' else []:
            flag, effect = rule['condition'], rule['effect']
            if 'parameter' in flag and effect['value'] is False and not numbers[flag['parameter']] > 0:
                off.add(effect['feature'])
    add, cut = [], []
    for c in commands:
        p = c['params']
        if c['command'] == 'solid.cylinder' and p['name'] not in off:
            x0 = at(p['base'][0])
            (cut if p['operation'] == 'cut' else add).append((x0, x0 + at(p['height']), at(p['diameter']) / 2))
    return add, cut


def measured(add, cut):
    """inspect.measure, model.faces and model.edges of that solid of revolution about X."""
    start, end = min(a[0] for a in add), max(a[1] for a in add)
    marks = sorted({start, end} | {round(x, 9) for c in add + cut for x in c[:2] if start < x < end})
    cells = []
    for x0, x1 in zip(marks, marks[1:]):
        mid = (x0 + x1) / 2
        outer = max(r for a, b, r in add if a < mid < b)
        inner = max([r for a, b, r in cut if a < mid < b], default=0)
        cells.append((inner, outer))
    rings = set()
    for i, x in enumerate(marks):
        left = cells[i - 1] if i else (None, None)
        right = cells[i] if i < len(cells) else (None, None)
        for a, b in zip(left, right):
            if a != b:
                rings |= {(r, x) for r in (a, b) if r}
    outer = max(o for _, o in cells)
    body = {'closed': True, 'bbox': {'min': [start, -outer, -outer], 'max': [end, outer, outer]}}
    faces = [{'cylinder': {'radius': r, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}} for r in {r for c in cells for r in c if r}]
    edges = [{'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]} for r, x in rings]
    return {'bodies': [body]}, faces, edges


def failed(code, add=None, cut=None):
    good = cylinders(code)
    rows = checker.evaluate(GEN.parse(code), *measured(good[0] if add is None else add, good[1] if cut is None else cut))
    return {r[1] for r in rows.rows if not r[0]}


class Printed(unittest.TestCase):
    """Typed from 2019 US p.2322 and p.2323."""

    def test_stepped_table(self):
        got = [tuple(float(r[c]) for c in ('d_min', 'd_max', 'v_min', 'v_max', 'v_gap', 'h_min', 'h_max', 'h_add_min', 'h_add_max',
                                            't_min', 't_max', 'l_min', 'l_max')) for r in cat.STEPPED.values()]
        self.assertEqual(got, [(5, 10, 2, 8, 2, 7, 16, 2, 6, 1, 20, 1, 50), (10.5, 20, 2, 18, 2, 12.5, 26, 2, 6, 1, 20, 1, 50),
                               (20.5, 30, 2, 28, 2, 22.5, 40, 2, 10, 1, 20, 1, 50), (30.5, 40, 6, 36, 4, 32.5, 50, 2, 10, 1, 20, 1, 50),
                               (40.5, 50, 10, 44, 6, 42.5, 60, 2, 10, 1, 20, 1, 50)])

    def test_grinding_table(self):
        got = [(float(r['d_min']), float(r['d_max']), float(r['v_max']), float(r['l_max']), str(r['tier_l']), str(r['tier_gap']),
                r['max_qty'], r['tool_steel']) for r in cat.GRINDING.values()]
        self.assertEqual(got, [(4, 10, 8, 50, '40|50', '2|4', 100, 'yes'), (10.5, 15.5, 13.5, 100, '40|80|100', '2|4|6', 100, 'yes'),
                               (16, 20, 18, 100, '40|80|100', '2|4|6', 50, 'yes'), (20.5, 30, 28, 100, '50|100', '2|6', 50, 'yes'),
                               (30.5, 39.5, 37.5, 100, '50|100', '2|6', 20, 'no'), (40, 50, 48, 100, '50|100', '2|6', 20, 'no')])

    def test_types_and_drawing_labels(self):
        self.assertEqual({k: (t['l_upper'], t['l_lower']) for k, t in cat.TYPES.items() if t['family'] == 'stepped'},
                         {**{k: (0, -.1) for k in ('DCLB', 'DCLM', 'DCLS')}, **{k: (.1, 0) for k in ('MCLB', 'MCLM', 'MCLS')}})
        self.assertEqual([k for k, t in cat.TYPES.items() if t['hardness'] == '55 HRC min'], ['DWSSKB', 'DWSSKM'])
        self.assertEqual(cat.DRAWING, {'grind_V_upper': .3, 'grind_V_lower': .1, 'grind_D_upper': 0, 'grind_D_lower': -.2,
                                       'step_H_upper': 0, 'step_H_lower': -.2, 'step_T_tol': .05, 'relief_upper': .5,
                                       'relief_lower': .1, 'relief_land': 2, 'relief_v_min': 8, 'relief_ratio': 4,
                                       'length_ratio': 8, 'stainless_l_min': 2})

    def test_the_part_number_examples(self):
        for code in ('DCLS-D25.5-V12.5-H33.5-T10.7-L40.2', 'DWSSS-D35.5-V12.5-L58.4'):
            self.assertEqual(python(code), (code, None))


class Shape(unittest.TestCase):
    CODE = 'DCLS-D25.5-V12.5-H33.5-T10.7-L40.2'            # L + T = 50.9, over V x 4 = 50: a relief of 0.9

    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code), set())

    def test_the_relief(self):
        part = GEN.parse(self.CODE)
        self.assertTrue(part.relief)
        self.assertAlmostEqual(sorted(cylinders(self.CODE)[1], key=lambda c: c[2])[-1][0], 25)
        self.assertFalse(GEN.parse('DCLS-D20-V8-H26-T10-L22').relief)       # L + T = V x 4: no length left
        self.assertTrue(GEN.parse('DCLS-D20-V8-H26-T10-L22.1').relief)
        self.assertFalse(GEN.parse('DCLS-D20-V7.5-H26-T10-L40').relief)     # V under 8
        add, cut = cylinders(self.CODE)
        self.assertIn('coaxial cylinder diameters', failed(self.CODE, cut=cut[:1]))
        wide = [(a, b, r + .2 if i else r) for i, (a, b, r) in enumerate(cut)]
        self.assertIn('central relief diameter', failed(self.CODE, cut=wide))

    def test_the_mirror_image_fails(self):
        for code in (self.CODE, 'MCLB-D20-V2-H26-T1-L15'):
            part = GEN.parse(code)
            add, cut = cylinders(code)
            flip = lambda cs: [(part.total - b, part.total - a, r) for a, b, r in cs]
            bad = failed(code, flip(add), flip(cut))
            self.assertIn('flange (H), T from the first end: begins at x', bad, code)
            self.assertIn('spigot (D), L after the flange: begins at x', bad, code)

    def test_swapped_letters_fail(self):
        part = GEN.parse(self.CODE)
        d, v, h, t, long = part.d / 2, part.v / 2, part.h / 2, part.t, part.length
        solid = lambda flange, spigot, ft, sl: [(0, ft, flange), (ft, ft + sl, spigot)]
        bore = lambda r: [(-1, t + long + 1, r)]
        for name, add, cut in (('T and L', solid(h, d, long, t), bore(v)), ('D and H', solid(d, h, t, long), bore(v)),
                               ('L as the overall length', solid(h, d, t, long - t), bore(v)), ('D and V', solid(h, v, t, long), bore(d))):
            with self.subTest(name):
                self.assertTrue(failed(self.CODE, add, cut))

    def test_grinding_bore(self):
        self.assertEqual(failed('DWSSB-D30-V0-L100'), set())
        add, cut = cylinders('DWSSB-D10-V8-L40')
        self.assertAlmostEqual(cut[0][2], 4.1)
        self.assertIn('V bore diameter', failed('DWSSB-D10-V8-L40', cut=[(-1, 41, 4)]))     # nominal V is outside +0.1/+0.3
        self.assertIn('coaxial cylinder diameters', failed('DWSSB-D30-V0-L100', cut=[(-1, 101, 5)]))

    def test_chamfers_and_tolerances_are_never_counted(self):
        rows = checker.evaluate(GEN.parse(self.CODE), *measured(*cylinders(self.CODE))).rows
        self.assertEqual({r[1] for r in rows if r[0] == GAP}, {'edge chamfers', 'surface roughness', 'tolerances and fit classes'})


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 30)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_the_code_named_for_a_tool_steel_size_is_offered(self):
        got = self.same('DWSSKB-D40-V10-L20')[1]
        self.assertIn('DWSSB-D40-V10-L20 is the 1045', got)
        self.assertEqual(python('DWSSB-D40-V10-L20'), ('DWSSB-D40-V10-L20', None))
        # V not listed, L over 100, D - V too small, L over V x 8: the refusal says that, and names no DWSS code.
        for code in ('DWSSKB-D40-V1-L20', 'DWSSKB-D40-V10-L200', 'DWSSKM-D40-V39-L20', 'DWSSKM-D40-V3-L50'):
            got = self.same(code)[1]
            self.assertNotIn('1045', got, code)
            self.assertEqual(got.split(': ', 1)[1], python(code.replace('DWSSK', 'DWSS'))[1].split(': ', 1)[1], code)

    def test_one_spelling_per_part(self):
        self.assertEqual(self.same('dwssm-d20.0-v2.0-l10.0'), ('DWSSM-D20-V2-L10', None))

    def test_a_missing_hyphen_names_the_code(self):
        for code in ('DWSSBD20-V8-L30', 'DWSSB D20-V8-L30', 'DWSSB-D20V8-L30'):
            got = self.same(code)
            self.assertIsNone(got[0])
            self.assertTrue(got[1].endswith('did you mean DWSSB-D20-V8-L30?'), got[1])

    def test_a_leading_dot_is_never_read_as_a_whole_number(self):
        self.assertIsNone(self.same('DCLB-D20-V8-H26-T5-L.5')[0])

    def test_both_readers_agree_on_random_codes(self):
        rng = random.Random(2322)
        d = ['3.5', '4', '5', '10', '10.5', '16', '20', '20.5', '30', '30.5', '39.5', '40', '40.5', '50', '50.5', '05', '12.25']
        v = ['0', '1', '2', '2.5', '2.6', '3', '6', '7.5', '8', '10', '12.5', '18', '28', '36', '44', '48', '48.5']
        h = ['7', '12', '16', '22.5', '26', '32.5', '40', '50', '52', '60', '60.5']
        t = ['0.9', '1', '10', '20', '20.1']
        long = ['0.9', '1', '2', '24', '40', '40.1', '50', '50.1', '80', '80.1', '100', '100.1', '5.', '.5']
        accepted = 0
        for _ in range(1500):
            typ = rng.choice(list(cat.TYPES))
            letters = cat.LETTERS[cat.TYPES[typ]['family']]
            code = typ + ''.join(f'-{x}{rng.choice({"D": d, "V": v, "H": h, "T": t, "L": long}[x])}' for x in letters)
            if rng.random() < .1:
                at = rng.randrange(len(code))
                code = rng.choice([code[:at] + code[at + 1:], code[:at] + rng.choice('-DV0.7') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            accepted += ours[1] is None
            if theirs == (None, 'no template'):
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)
        self.assertGreater(accepted, 50)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name in DESIGNS:
            for table, rows in GEN.module('tables').tables(name).items():
                with (GEN.dir / f'parametric/{name}/tables/{table}').open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, table)

    def test_recipes_and_readers_are_sound(self):
        for name in DESIGNS:
            self.assertEqual(recipe_static.check(GEN.dir / f'parametric/{name}'), [], name)

    def test_a_design_reads_back_as_its_code(self):
        for code in ('DCLS-D25.5-V12.5-H33.5-T10.7-L40.2', 'DWSSKB-D10.5-V2.6-L20.8'):
            part = GEN.parse(code)
            values = READERS[design(part)].parse(code)[0]['parameters']
            again = values['part_type'] + ''.join(f"-{x}{values[x.lower() + '_code']}" for x in cat.LETTERS[part.family])
            self.assertEqual(again, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('DCLB-D10-V4-H14-T5-L20', 'DWSSS-D35.5-V12.5-L58.4'):
            self.assertEqual(registry.find(code).id, ID)


if __name__ == '__main__':
    unittest.main()

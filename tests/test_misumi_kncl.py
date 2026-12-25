"""MISUMI metal collars: the printed values, the check, the recipe rows and the two code readers."""
import csv
import json
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import fieldtemplate, recipe_static, registry, rhai_static
from tests import rhai_reader

ID = 'misumi.kncl.metal-collar'
DESIGN = 'kncl-metal-collar'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric' / DESIGN
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)[DESIGN]
RECIPE = json.loads((PKG / f'{DESIGN}.recipe.json').read_text())['commands']

# 2019 US pp.2324-2325, typed from the page: V -> D values.
SELECTABLE = {3: [5, 6, 8, 10, 12], 4: [6, 8, 10, 12, 13, 14, 15, 16, 20], 5: [8, 10, 12, 13, 14, 15, 16, 20],
              6: [8, 10, 12, 13, 14, 15, 16, 20, 25], 8: [10, 12, 13, 14, 15, 16, 20, 25, 30], 10: [12, 13, 14, 15, 16, 20, 25, 30],
              12: [15, 16, 20, 25, 30], 15: [20, 25, 30], 16: [20, 25, 30], 20: [25, 30], 25: [30]}
# The table cells of p.2325 as (V values, D values), then what its notes take away.
CELLS = [([2], [4, 5, 6, 8, 10]), ([3], [5, 6, 8, 10, 12]), ([4, 5, 6], [6, 8, 10, 12, 13, 14, 15, 16]), ([4, 5, 6], [20, 25]),
         ([8, 10, 12], [10, 12, 13, 14, 15, 16]), ([8, 10, 12, 15, 16, 20], [20, 25]), ([8, 10, 12, 15, 16, 20, 25], [30, 35]),
         ([10, 12, 15, 16, 20, 25, 30], [40, 50, 60])]
NOT_FOR = {(5, 6), (6, 6), (10, 10), (12, 10), (12, 12), (12, 13), (12, 14), (20, 20)}
PAIRS = {(v, d) for vs, ds in CELLS for v in vs for d in ds} - NOT_FOR
PLAIN = ('KNCLB KNCLM KNCLSS', 'NCLC NCLB NCLM NCLA NCLSS ACSC ABSC AMSC AASC SASC')
HARDENED = ('NCLCH NCLBH NCLMH NCLSSH ASH ASC PASC SASCH', 'FNCLCH FNCLBH FNCLMH FNCSK FNCSKB FNCSKM FNCLSH FAS FASC FPASC FASK FASKB FASKM FSASCH')
PRECISION = set('ACSC ABSC AMSC AASC SASC ASH ASC PASC SASCH FAS FASC FPASC FASK FASKB FASKM FSASCH'.split())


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


def built(code):
    """The recipe's own profile with the row and the parameters the reader gives for `code`: [(x, radius)]."""
    reply = READER.parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in RECIPE if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items()})
    values.update(reply['parameters'])
    numbers = {k: float(values[k]) for k in ('inner_d', 'outer_d', 'length', 'chamfer')}
    points = next(c['params'] for c in RECIPE if c['command'] == 'sketch.line')['points']
    at = lambda v: float(v) if not isinstance(v, str) else eval(v, {'__builtins__': {}}, numbers)
    return [(at(x), at(r)) for x, r in points]


def measured(profile):
    """inspect.measure, model.faces and model.edges of the closed profile revolved about X."""
    xs, outer = [p[0] for p in profile], max(p[1] for p in profile)
    body = {'closed': True, 'bbox': {'min': [min(xs), -outer, -outer], 'max': [max(xs), outer, outer]}}
    faces = [{'cylinder': {'radius': a[1], 'origin': [a[0], 0, 0], 'axis': [1, 0, 0]}}
             for a, b in zip(profile, profile[1:] + profile[:1]) if a[1] == b[1]]
    edges = [{'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]} for x, r in profile]
    return {'bodies': [body]}, faces, edges


def results(code, profile=None):
    rows = checker.evaluate(GEN.parse(code), *measured(profile or built(code)))
    return {r[1]: r[0] for r in rows.rows}


def sleeve(bore, outside, length, chamfer):
    """The profile of a collar with these diameters."""
    r, R, c = bore / 2, outside / 2, chamfer
    return [(0, r), (0, R - c), (c, R), (length - c, R), (length, R - c), (length, r)]


class Printed(unittest.TestCase):
    def test_the_pairs_of_the_configurable_tables(self):
        self.assertEqual({(r['V'], r['D']) for r in cat.SIZES.values()}, PAIRS)
        self.assertEqual(len(cat.SIZES), 97)
        for row in cat.SIZES.values():
            self.assertEqual((row['l_min'], row['l_max']), (10, 16 if row['V'] == 2 else 50 if row['V'] <= 6 else 100), row['key'])

    def test_the_pairs_and_lengths_of_the_selectable_table(self):
        self.assertEqual({(r['V'], r['D']) for r in cat.SIZES.values() if r['selectable'] == 'yes'},
                         {(v, d) for v, ds in SELECTABLE.items() for d in ds})
        self.assertEqual(cat.LENGTHS, ['10', '12', '15', '20', '25', '30', '35'])

    def test_types_tables_and_tolerances(self):
        for form, table, types in (('plain', 'selectable', PLAIN[0]), ('plain', 'configurable', PLAIN[1]),
                                   ('lettered', 'configurable', HARDENED[0]), ('lettered', 'free', HARDENED[1])):
            self.assertEqual({k for k, r in cat.TYPES.items() if (r['form'], r['table']) == (form, table)}, set(types.split()))
        for key, row in cat.TYPES.items():
            self.assertEqual((row['l_upper'], row['l_lower']), (.01, -.01) if key in PRECISION else (0, -.1), key)
            self.assertEqual(row['grade'], 'precision' if key in PRECISION else 'standard', key)
        self.assertEqual(cat.DRAWING, {'V_upper': .3, 'V_lower': .1, 'D_upper': 0, 'D_lower': -.2})

    def test_the_printed_materials(self):
        want = {'KNCLSS': '304', 'NCLC': '304', 'ACSC': '304', 'NCLA': '2017', 'AASC': '2017', 'NCLSS': '420', 'SASC': '420', 'NCLSSH': '440C or 420',
                'SASCH': '440C or 420', 'FNCLSH': '440C or 420', 'FSASCH': '440C or 420', **{t: 'O1' for t in 'FNCSK FNCSKB FNCSKM FASK FASKB FASKM'.split()}}
        for key, row in cat.TYPES.items():
            self.assertTrue(row['material'].startswith(want.get(key, '1045') + ' '), key)
            self.assertEqual(row['wall'], 'o1' if want.get(key) == 'O1' else 'none', key)


class Shape(unittest.TestCase):
    def test_recipe_rows_are_the_largest_printed_chamfers(self):
        rows = {c['params']['name']: c['params']['values'] for c in RECIPE if c['command'] == 'config.row'}
        self.assertEqual(rows, {'to-16': {'param:chamfer': '0.2'}, 'over-16': {'param:chamfer': '0.5'}})

    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual([name for name, ok in results(line.code).items() if not ok], [])

    def test_the_chamfer_changes_above_d_16(self):
        for d, row, printed in (('16', 'to-16', (.1, .2)), ('16.5', 'over-16', (0, .5)), ('20', 'over-16', (0, .5))):
            code = f'FNCLCH-V10-D{d}-L20'
            self.assertEqual(READER.parse(code)[0]['configuration'], row)
            self.assertEqual(GEN.parse(code).chamfer, printed)

    def test_the_values_the_reader_sends(self):
        sent = READER.parse('FNCLCH-V10.5-D19.5-L50.5')[0]['parameters']
        self.assertEqual([sent[k] for k in ('inner_d', 'outer_d', 'length')], [10.7, 19.5, 50.5])
        self.assertEqual(READER.parse('FNCLBH-V10.5-D30-L30.5-VKC')[0]['parameters']['inner_d'], 10.5)

    def test_swapped_v_and_d_fail(self):
        for code in ('NCLB3-5-10.5', 'NCLCH-V6-D12-L25.5', 'FNCLCH-V89-D91-L50'):
            part = GEN.parse(code)
            verdict = results(code, sleeve(part.d + .2, part.v, part.length, .1))
            self.assertFalse(verdict['V bore'], code)
            self.assertFalse(verdict['D outer diameter'], code)

    def test_a_wrong_dimension_fails(self):
        code = 'NCLCH-V6-D12-L25.5'
        good = (6.2, 12, 25.5, .2)
        self.assertTrue(all(results(code, sleeve(*good)).values()))
        for change, name in (((6, 12, 25.5, .2), 'V bore'), ((6.35, 12, 25.5, .2), 'V bore'), ((6.2, 12.05, 25.5, .2), 'D outer diameter'),
                             ((6.2, 11.7, 25.5, .2), 'D outer diameter'), ((6.2, 12, 25.6, .2), 'L length'), ((6.2, 12, 25.3, .2), 'L length')):
            self.assertFalse(results(code, sleeve(*change))[name], change)

    def test_the_length_limits_follow_the_grade(self):
        self.assertTrue(results('NCLB3-5-20', sleeve(3.2, 5, 19.95, .2))['L length'])
        self.assertFalse(results('ABSC3-5-20', sleeve(3.2, 5, 19.95, .2))['L length'])
        self.assertTrue(results('ABSC3-5-20', sleeve(3.2, 5, 20.005, .2))['L length'])
        self.assertFalse(results('NCLB3-5-20', sleeve(3.2, 5, 20.005, .2))['L length'])

    def test_a_chamfer_outside_its_printed_range_fails(self):
        for code, chamfer, passes in (('NCLB3-5-20', .1, True), ('NCLB3-5-20', .2, True), ('NCLB3-5-20', .05, False), ('NCLB3-5-20', .25, False),
                                      ('NCLB8-20-20', .1, True), ('NCLB8-20-20', .5, True), ('NCLB8-20-20', .6, False), ('NCLB8-20-20', 0, False)):
            part = GEN.parse(code)
            verdict = results(code, sleeve(part.v + .2, part.d, part.length, chamfer))
            self.assertEqual(all(verdict.values()), passes, (code, chamfer))

    def test_a_chamfer_at_one_end_only_fails(self):
        profile = [p for i, p in enumerate(sleeve(3.2, 5, 20, .2)) if i != 3]
        profile[3] = (20, 2.5)
        verdict = results('NCLB3-5-20', profile)
        self.assertFalse(verdict['C chamfer of the outer edge, far end, axial leg'])
        self.assertTrue(verdict['C chamfer of the outer edge, start end, axial leg'])

    def test_a_chamfered_bore_fails(self):
        profile = sleeve(8.2, 20, 20, .5)
        profile = [(0, 4.4)] + profile[1:] + [(.3, 4.1)]
        self.assertFalse(results('NCLB8-20-20', profile)['bore edge on the start end face'])

    def test_vkc_asks_for_the_nominal_bore(self):
        self.assertTrue(results('NCLCH-V6-D12-L18-VKC')['V bore with VKC, drawn at V'])
        self.assertFalse(results('NCLCH-V6-D12-L18-VKC', sleeve(6.2, 12, 18, .2))['V bore with VKC, drawn at V'])
        self.assertFalse(results('NCLCH-V6-D12-L18', sleeve(6, 12, 18, .2))['V bore'])


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def refused(self, code, message):
        self.assertEqual(self.same(code), (None, message))

    def offered(self, code):
        return self.same(code) == (code, None)

    def test_printed_examples(self):
        for code in ('KNCLB3-5-10', 'NCLB3-5-10.5', 'NCLCH-V6-D12-L25.5', 'FNCLCH-V10.5-D19.5-L50.5', 'FNCLBH-V10.5-D30-L30.5-VKC'):
            self.assertTrue(self.offered(code), code)

    def test_one_spelling_per_part(self):
        for code in ('NCLB3-5-20.0', 'nclb3-5-20', 'NCLB-3-5-20', 'NCLB 3-5-20', 'NCLB3.0-5-20'):
            self.assertEqual(self.same(code), ('NCLB3-5-20', None))
        self.assertEqual(self.same('nclch-v6-d12.0-l25.50'), ('NCLCH-V6-D12-L25.5', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 30)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.refused(code, message)

    def test_every_listed_pair_and_no_other(self):
        """Every V and D of the tables with each other, in both readers, for a type of each table."""
        bores, outers = sorted({v for v, _ in PAIRS}) + [7], sorted({d for _, d in PAIRS}) + [18]
        for v in bores:
            for d in outers:
                self.assertEqual(self.offered(f'NCLA{v}-{d}-12'), (v, d) in PAIRS, (v, d))
                self.assertEqual(self.offered(f'SASCH-V{v}-D{d}-L12'), (v, d) in PAIRS, (v, d))
                self.assertEqual(self.offered(f'KNCLM{v}-{d}-12'), d in SELECTABLE.get(v, []), (v, d))

    def test_the_lengths_end_where_the_page_ends_them(self):
        for v, d, top in ((2, 4, 16), (3, 12, 50), (6, 25, 50), (8, 10, 100), (30, 60, 100)):
            for length, ok in (('10', True), ('9.9', False), (f'{top}', True), (f'{top}.1', False)):
                self.assertEqual(self.offered(f'ABSC{v}-{d}-{length}'), ok, (v, d, length))
                self.assertEqual(self.offered(f'NCLBH-V{v}-D{d}-L{length}'), ok, (v, d, length))

    def test_the_steps_of_the_free_sizes(self):
        for v, d, ok in (('2', '10', True), ('2.6', '10', True), ('2.5', '10', False), ('3', '10', True), ('3.5', '10', True), ('3.2', '10', False),
                         ('1.5', '10', False), ('90', '100', True), ('90.5', '100', False), ('3', '3.5', False), ('2', '4', True), ('5', '20', True),
                         ('5', '20.5', False), ('5', '21', True), ('5', '21.5', False), ('5', '101', False), ('5', '12.3', False)):
            self.assertEqual(self.offered(f'FNCLCH-V{v}-D{d}-L20'), ok, (v, d))

    def test_the_largest_d_of_each_free_type(self):
        for typ in HARDENED[1].split():
            most = 50 if typ in PRECISION else 75 if typ.startswith('FNCSK') else 100
            self.assertTrue(self.offered(f'{typ}-V5-D{most}-L20'), typ)
            for d in {51, 61, 76} if most == 50 else {76, 100} if most == 75 else set():
                self.refused(f'{typ}-V5-D{d}-L20', f'{typ}-V5-D{d}-L20: {typ} is offered only up to D {most} mm (2019 US catalog p.2325)')

    def test_the_wall_limits(self):
        for d, gap in ((10, 2), (10.5, 4), (30, 4), (31, 6), (60, 6), (61, 8), (75, 8)):                      # O1 tool steel
            for extra, ok in ((0, True), (.5, False)):
                self.assertEqual(self.offered(f'FNCSK-V{d - gap + extra:g}-D{d:g}-L20'), ok, (d, gap, extra))
        for typ in ('FNCLCH', 'FNCSK'):
            for v, length, ok in ((8, 50, typ == 'FNCLCH'), (8, 50.1, False), (4, 50.5, True), (4.5, 50.5, False), (4, 100, True)):
                self.assertEqual(self.offered(f'{typ}-V{v:g}-D{10 if v != 8 else 10.5:g}-L{length:g}'), ok, (typ, v, length))
        self.assertTrue(self.offered('NCLCH-V8-D10-L100'))                        # the table of listed sizes prints no wall limit

    def test_the_conditions_of_vkc(self):
        for sizes, ok in (('V3-D6-L12', True), ('V3-D6-L12.1', False), ('V3-D5.5-L10', False), ('V2.6-D6-L10', False), ('V4.5-D10-L18', True),
                          ('V4.5-D10-L18.1', False), ('V5-D10-L15', True), ('V5-D10-L15.1', False), ('V20-D40-L40', True), ('V20-D41-L40', False),
                          ('V20-D40-L40.1', False), ('V12-D15-L20', True), ('V12.5-D15-L20', False), ('V11.5-D15.5-L20', True),
                          ('V12-D15.5-L20', False), ('V14-D18-L20', True), ('V14.5-D18-L20', False), ('V13.5-D18.5-L20', True),
                          ('V14-D18.5-L20', False), ('V15-D21-L20', True), ('V15.5-D21-L20', False)):
            self.assertEqual(self.offered(f'FNCLCH-{sizes}-VKC'), ok, sizes)
        for typ in PLAIN[1].split():
            self.refused(f'{typ}6-12-15-VKC', f'{typ}6-12-15-VKC: VKC is printed for the hardened types only (2019 US catalog p.2325)')

    def test_the_other_pages_spelling_is_answered(self):
        self.refused('NCLBV3-D5-L10', 'NCLBV3-D5-L10: did you mean NCLB3-5-10?')
        self.refused('NCLCHV6-D12-L25.5', 'NCLCHV6-D12-L25.5: did you mean NCLCH-V6-D12-L25.5?')
        self.refused('NCLCH-V6D12-L25.5', 'NCLCHV6D12-L25.5: did you mean NCLCH-V6-D12-L25.5?')
        self.refused('NCLCH5-6-20', 'NCLCH-V5-D6-L20: D 6 mm is not listed for V 5 mm (2019 US catalog p.2325); listed: 8, 10, 12, 13, 14, 15, 16, 20, 25')

    def test_a_leading_zero_is_not_a_size(self):
        for code in ('NCLB03-5-10', 'NCLB3-05-10', 'NCLCH-V06-D12-L20', 'NCLB3-5-010'):
            self.assertIsNone(self.same(code)[0], code)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2324)
        types = list(cat.TYPES)
        lengths = ['10', '10.0', '9.9', '12.55', '25.5', '35', '50', '50.1', '50.5', '100', '100.1', '010', '5.', '1234567']
        for _ in range(900):
            v, d = rng.choice(sorted(PAIRS)) if rng.random() < .7 else (rng.choice(['2.6', '3.5', '88', '0']), rng.choice(['4', '10.5', '61', '90']))
            letters = rng.random() < .5
            code = (rng.choice(types) + (f'-V{v}-D{d}-L' if letters else f'{v}-{d}-') + rng.choice(lengths)
                    + rng.choice(['', '', '', '-VKC', 'VKC', '-LKC', '-']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-CH0.7V') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertIsNone(ours[0], code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for line in GEN.codes():
            if line.valid:
                self.assertEqual(registry.find(line.code).id, ID)

    def test_the_other_spacers_are_left_to_their_generators(self):
        for code in ('CLBU10-17-33.5', 'FWS-D10-V5-T2', 'FWASC-D10-V8-T1', 'CLBS19-25.4'):
            self.assertEqual(rhai_reader.read(GEN.dir, code), (None, 'no template'))


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        made = GEN.module('tables').tables(DESIGN)
        self.assertEqual({p.name for p in (PKG / 'tables').glob('*.csv')}, set(made))
        for name, rows in made.items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        self.assertEqual(rhai_static.check((PKG / 'generator.rhai').read_text()), [])
        self.assertNotIn('g', [c['params']['name'] for c in RECIPE if c['command'] == 'parameters.add'])

    def test_a_design_reads_back_as_its_code(self):
        """fields() names the values resolve() stored for the type's own template, so an edited part keeps its code."""
        templates = fieldtemplate.load(PKG)
        for code in ('NCLB3-5-10.5', 'KNCLSS16-20-30', 'NCLCH-V6-D12-L25.5', 'FNCLBH-V10.5-D30-L30.5-VKC'):
            reply = READER.parse(code)[0]
            values = {k: v for k, v in READER.call('fields', reply['configuration'], reply['parameters']).items() if v is not None}
            self.assertEqual(templates.print(values), code)


if __name__ == '__main__':
    unittest.main()

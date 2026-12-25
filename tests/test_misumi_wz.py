"""MISUMI counterbored metal washers: the printed values, the two code readers, the recipe rows and the check."""
import copy
import csv
from pathlib import Path
import random
import re
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry, rhai_static
from tests import recipe_replies, rhai_reader

ID = 'misumi.wz.counterbored-washer'
DESIGN = 'wz-counterbored-washer'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric' / DESIGN
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)[DESIGN]
COMMANDS = recipe_replies.load(PKG)

# 2019 US p.2316, typed from the page: D -> H and T of the fixed types, V, P.
PRINTED = {'10': (4, '6 8 10', 6, 3.5), '12': (5, '8 10', 8, 4.5), '14': (6, '8 10', 10, 5.5), '15': (8, '10 12', 11, 6.5), '20': (8, '10 12 15', 11, 6.5),
           '30': (10, '12 15', 14, 9), '40': (12, '15 20', 18, 11), '50': (12, '15 20', 18, 11), '60': (12, '15 20', 18, 11)}
FIXED, T_CONFIGURABLE = 'WZAB WZAM WZAS WZABH WZAMH WZASH'.split(), 'TWZAB TWZAM TWZAS TWZSB TWZSM TWZSS'.split()
STANDARD = 'FWZASS FWZAC FWZAB FWZAM FWZAA FWZAAB FWZAS FWZACH FWZABH FWZAMH FWZASK FWZASKB FWZASKM FWZASH'.split()
PRECISION = 'FWZSC FWZSB FWZSM FWZSS'.split()


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    return (None, message) if design is None else (READER.parse(code)[0]['properties']['part_number'], None)


def built(code):
    return recipe_replies.Part(COMMANDS, READER.parse(code)[0])


def replies(part):
    """(bodies, faces, edges, threads) of a round part along Z with bores along Z."""
    body = part.solids['Washer']
    low, high, r = body['low'], body['high'], body['r']
    faces, edges = recipe_replies.coaxial(2, [0.0, 0.0], [(low, high, r)], low, high, hole=False)
    bores = {}
    for name, s in part.solids.items():
        if name != 'Washer' and 'r' in s:
            bores.setdefault(tuple(round(v, 6) for v in s['at']), []).append((s['low'], s['high'], s['r']))
    for at, cuts in bores.items():
        more = recipe_replies.coaxial(2, list(at), cuts, low, high, hole=True)
        faces += more[0]
        edges += more[1]
    return [{'name': 'Main', 'closed': True, 'bbox': {'min': [-r, -r, low], 'max': [r, r, high]}}], faces, edges, part.thread_replies()


def failed(expected, shape):
    expected = GEN.parse(expected) if isinstance(expected, str) else expected
    return {row[1] for row in checker.evaluate(expected, *shape).rows if not row[0]}


def turned_over(shape, height):
    """The part with its upper face down (a half turn about X)."""
    bodies, faces, edges, threads = copy.deepcopy(shape)
    for edge in edges:
        for point in edge.values():
            point[1], point[2] = -point[1], height - point[2]
    for face in faces:
        for point in [face['centroid'], *([face['cylinder']['origin']] if 'cylinder' in face else [])]:
            point[1], point[2] = -point[1], height - point[2]
        if face.get('plane_normal'):
            face['plane_normal'] = [face['plane_normal'][0], -face['plane_normal'][1], -face['plane_normal'][2]]
    for thread in threads:
        thread['axis_point'][1], thread['axis_point'][2] = -thread['axis_point'][1], height - thread['axis_point'][2]
        thread['axis'][1], thread['axis'][2] = -thread['axis'][1], -thread['axis'][2]
    return bodies, faces, edges, threads


def lines(valid):
    return [line for line in GEN.codes() if line.valid == valid]


class Readers(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def offered(self, code, wanted):
        self.assertEqual(self.same(code)[1] is None, wanted, code)

    def test_codes_txt(self):
        for line in lines(True):
            self.assertEqual(self.same(line.code), (line.code, None))
        for text in (GEN.dir / 'codes.txt').read_text().splitlines():
            if text.startswith('!'):
                code, message = re.fullmatch(r'!(\S+)  # (.*)', text).groups()
                self.assertEqual(self.same(code), (None, message))

    def test_damaged_codes(self):
        rng = random.Random(2316)
        for line in lines(True):
            for _ in range(6):
                at = rng.randrange(1, len(line.code))
                code = line.code[:at] + rng.choice(['', '-', '0', '1', '.', 'X', '9.5', '99999999999999999999']) + line.code[at + rng.choice([0, 1]):]
                theirs, ours = solidcraft(code), python(code)
                if theirs == (None, 'no template'):          # SolidCraft's own words: no design reads the code
                    self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code', code)
                else:
                    self.assertEqual(theirs, ours, code)

    def test_the_part_reads_back_as_its_code(self):
        for line in lines(True):
            values = READER.parse(line.code)[0]['parameters']
            self.assertEqual(values['part_type'] + values['rest'], line.code)

    def test_the_declared_patterns(self):
        for match in tomllib.loads((GEN.dir / 'generator.toml').read_text())['declares']['matches']:
            pattern = re.compile(match['pattern'], re.I)
            for code in [*match['examples'], *(line.code for line in lines(True))]:
                self.assertRegex(code, pattern)
            for code in match['negative_examples']:
                self.assertNotRegex(code, pattern)

    def test_every_printed_size(self):
        self.assertEqual({d: (float(r['h']), r['t'].replace('|', ' '), float(r['v']), float(r['p'])) for d, r in cat.SIZES.items()}, PRINTED)
        self.assertEqual(list(cat.TYPES), FIXED + T_CONFIGURABLE + STANDARD + PRECISION)

    def test_the_stainless_steels_of_the_newest_edition(self):
        for code, material in (('WZASH15-10', '440C or 420 stainless steel'), ('FWZASH-D15-V10.5-P6.5-H12.5-T18.5', '440C or 420 stainless steel'), ('WZAS15-10', '304 stainless steel')):
            self.assertEqual(GEN.parse(code).material, material)
            self.assertEqual(READER.parse(code)[0]['properties']['material'], material)

    def test_fixed_thickness(self):
        for typ in FIXED:
            for d in ('8', *PRINTED, '61'):
                for t in (5, 6, 8, 10, 12, 15, 20, 25):
                    self.offered(f'{typ}{d}-{t}', d in PRINTED and str(t) in PRINTED[d][1].split())

    def test_configurable_thickness(self):
        for d, (_, _, _, p) in PRINTED.items():
            for h in (.5, 1, 3.5, 3.7, 10, 18, 18.5):
                for t in (2.5, 3, 5.5, 12, 20, 20.5):
                    fits = int(d) <= 30 and 1 <= h <= 18 and h != 3.7 and 3 <= t <= 20 and h + 2 <= t <= 8 * p
                    self.offered(f'TWZSM{d}-{h:g}-{t:g}', fits)

    def test_wall_conditions(self):
        for typ, limits in (('FWZAC', ((10, 2, 2), (60, 2, 2), (61, 4, 4), (100, 10, 4))),
                            ('FWZASK', ((10, 2, 2), (10.5, 4, 2), (30, 4, 2), (31, 6, 2), (60, 6, 2), (61, 8, 4), (80, 8, 4), (81, 10, 4), (100, 10, 4)))):
            for d, v_gap, p_gap in limits:               # V 90 is the end of its range at D 100
                v = d - v_gap
                self.offered(f'{typ}-D{d:g}-V{v:g}-P3-H2-T4', True)
                self.offered(f'{typ}-D{d:g}-V{v + .5:g}-P3-H2-T4', False)
                self.offered(f'{typ}-D{d:g}-V{v:g}-P{v - p_gap:g}-H2-T4', True)
                self.offered(f'{typ}-D{d:g}-V{v:g}-P{v - p_gap + .5:g}-H2-T4', False)

    def test_floor_under_the_counterbore(self):
        for h, t, fits in ((2, 3.5, False), (2, 4, True), (2, 26, True), (2, 26.5, False)):
            self.offered(f'FWZAC-D20-V10-P3-H{h}-T{t:g}', fits)

    def test_precision_grade_and_tkc(self):
        for typ in STANDARD + PRECISION:
            for d in (60, 61, 100):
                code = f'{typ}-D{d}-V30-P10-H5-T10'
                self.offered(code, d == 60 or typ in STANDARD)
                self.offered(code + '-TKC', typ in STANDARD and typ != 'FWZAAB' and (d == 60 or typ not in ('FWZAA', 'FWZAS', 'FWZASH')))

    def test_other_spellings(self):
        for code, want in (('FWZASS-D25-V12.0-P6.0-H5.5-T10.5', 'FWZASS-D25-V12-P6-H5.5-T10.5'), ('twzab10-3.5-10.0', 'TWZAB10-3.5-10'), ('WZAS 15-10', 'WZAS15-10')):
            self.assertEqual(self.same(code), (want, None))

    def test_the_letters_of_the_code_are_needed(self):
        self.assertIn('written as in FWZAC-D25-V12-P6-H5.5-T10.5', self.same('FWZAC-20-10-5-5-10')[1])
        self.assertIn('did you mean FWZAC-D20-V10-P5-H5-T10?', self.same('FWZAC-D20-V10P5-H5-T10')[1])


class Shape(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for line in lines(True):
            self.assertEqual(failed(line.code, replies(built(line.code))), set(), line.code)

    def test_the_counterbore_opens_on_the_upper_face(self):
        for code in ('WZAS15-10', 'TWZAB10-3.5-10', 'FWZASS-D25-V12-P6-H5.5-T10.5'):
            wrong = failed(code, turned_over(replies(built(code)), GEN.parse(code).t))
            self.assertEqual(wrong, {'edges of the counterbore V at z', 'edges of the hole P at z'}, code)

    def test_another_washer_fails(self):
        code = 'FWZAC-D20-V10-P5-H5-T10'
        for other in ('FWZAC-D21-V10-P5-H5-T10', 'FWZAC-D20-V10.5-P5-H5-T10', 'FWZAC-D20-V10-P5.5-H5-T10', 'FWZAC-D20-V10-P5-H5.5-T10', 'FWZAC-D20-V10-P5-H5-T10.5'):
            self.assertTrue(failed(code, replies(built(other))), other)
            self.assertTrue(failed(other, replies(built(code))), other)

    def test_swapped_letters_fail(self):
        for one, two in (('d', 'v'), ('v', 'p'), ('d', 'p'), ('h', 't'), ('h', 'p'), ('t', 'd')):
            part = GEN.parse('FWZASS-D25-V12-P6-H5.5-T10.5')
            first, second = getattr(part, one), getattr(part, two)
            setattr(part, one, second)
            setattr(part, two, first)
            self.assertTrue(failed(part, replies(built(part.code))), (one, two))

    def test_h_is_measured_from_the_face_not_from_the_floor(self):
        part = built('WZAS15-10')                                # H 8 read as the thickness under the counterbore
        part.solids['Counterbore']['low'] = 8
        self.assertIn('edges of the counterbore V at z', failed('WZAS15-10', replies(part)))

    def test_the_tolerance_of_t(self):
        for code, tolerance in (('WZAS15-10', .1), ('TWZSB10-3.5-10', .01), ('FWZAC-D20-V10-P5-H5-T10', .1), ('FWZAC-D20-V10-P5-H5-T10-TKC', .01), ('FWZSC-D20-V10-P5-H5-T10', .01)):
            self.assertEqual(GEN.parse(code).t_tolerance, tolerance)
            self.assertEqual(READER.parse(code)[0]['properties']['t_tolerance'], f'+-{tolerance}')


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables(DESIGN).items():
            with (PKG / 'tables' / name).open(newline='') as stream:
                self.assertEqual(list(csv.reader(stream)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        self.assertEqual(rhai_static.check((PKG / 'generator.rhai').read_text()), [])

    def test_every_row_is_built_by_a_sample_code(self):
        rows = {c['params']['name'] for c in COMMANDS if c['command'] == 'config.row'}
        self.assertEqual({READER.parse(line.code)[0]['configuration'] for line in lines(True)}, rows)


if __name__ == '__main__':
    unittest.main()

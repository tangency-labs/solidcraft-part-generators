"""MISUMI metal washers with configurable tolerances: the printed values, the two code readers, the recipe row and the check."""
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

ID = 'misumi.sws.metal-washer'
DESIGN = 'sws-metal-washer'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric' / DESIGN
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)[DESIGN]
COMMANDS = recipe_replies.load(PKG)

STANDARD, PRECISION = 'SWSC SWSB SWSM SWSS'.split(), 'SWMC SWMB SWMM SWMS'.split()


def code(typ, selection, v, d, l, tail=''):
    return f'{typ}-{selection}-D{d:g}-V{v:g}-T{l:g}{tail}'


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
        rng = random.Random(2312)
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

    def test_every_type(self):
        self.assertEqual(list(cat.TYPES), STANDARD + PRECISION)

    def test_tolerance_letters(self):
        for outside in 'GHNXKA':
            for bore in 'HNXGA':
                for typ in ('SWSC', 'SWMS'):
                    self.offered(code(typ, outside + bore, 10, 25, 5), outside in 'GHNX' and bore in 'HNX')

    def test_steps_and_ends_of_v_and_d(self):
        for v, d, fits in ((3, 5, True), (3, 4.5, False), (2.5, 5, False), (3.5, 5.5, True), (3.2, 6, False), (18, 20, True), (18, 20.5, False), (19, 21, True), (10, 21.5, False), (58, 60, True), (58.5, 61, False), (18.5, 20, False)):
            self.offered(code('SWSC', 'NN', v, d, 5), fits)

    def test_the_fits_need_nine_and_a_thicker_wall(self):
        # 2019 US p.2312, typed from the page: D 9 to 30: D - V >= 6; D 31 to 60: D - V >= 12
        for d, gap in ((9, 6), (10, 6), (10.5, 6), (30, 6), (31, 12), (60, 12)):
            for selection in ('GH', 'HH', 'NH', 'XH', 'GN', 'HX'):
                self.offered(code('SWSC', selection, d - gap, d, 5), True)
                self.offered(code('SWSC', selection, d - gap + .5, d, 5), False)
            self.offered(code('SWSC', 'NX', d - 2, d, 5), True)
        for selection in ('GN', 'HN', 'NH', 'XH', 'GH'):
            self.offered(code('SWSC', selection, 3, 8.5, 5), False)

    def test_thickness(self):
        for typ in STANDARD + PRECISION:
            least = 3 if typ in ('SWSS', 'SWMS') else 1
            for t in (.9, 1, 1.9, 2, 2.9, 3, 9.9, 10, 10.1, 5.05):
                fits = least <= t <= 10 and t != 5.05
                self.offered(code(typ, 'NN', 10, 40, t), fits)
                self.offered(code(typ, 'GH', 10, 30, t), fits)
                self.offered(code(typ, 'GH', 10, 31, t), fits and t >= 2)

    def test_alterations_of_each_grade(self):
        for typ in STANDARD + PRECISION:
            for lead, types in (('TC', STANDARD), ('TS', PRECISION)):
                for last in 'ABCDEF':
                    self.offered(code(typ, 'NN', 10, 25, 5, f'-{lead}{last}'), typ in types and last in 'BCDE')
        self.offered(code('SWSC', 'NN', 10, 25, 5, '-TCB-TCC'), False)

    def test_other_spellings(self):
        want = code('SWSC', 'GH', 10, 25, 5)
        for text in (want.lower(), want.replace('-GH', 'GH'), want.replace('D25', 'D25.0')):
            self.assertEqual(self.same(text), (want, None))


class Shape(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for line in lines(True):
            self.assertEqual(failed(line.code, replies(built(line.code))), set(), line.code)

    def test_another_part_fails(self):
        want = code('SWSC', 'NN', 10, 25, 5)
        for v, d, l in ((10.5, 25, 5), (10, 26, 5), (10, 25, 5.5)):
            other = code('SWSC', 'NN', v, d, l)
            self.assertTrue(failed(want, replies(built(other))), other)
            self.assertTrue(failed(other, replies(built(want))), other)

    def test_letters_change_no_geometry(self):
        for text in (code('SWSC', 'GH', 10, 25, 5), code('SWSS', 'XN', 10, 25, 5, '-TCB'), code('SWMC', 'HX', 10, 25, 5, '-TSE')):
            self.assertEqual(failed(code('SWSC', 'NN', 10, 25, 5), replies(built(text))), set(), text)

    def test_swapped_letters_fail(self):
        for one, two in (('v', 'd'), ('d', 't'), ('v', 't')):
            part = GEN.parse(code('SWSC', 'NN', 10, 25, 5))
            first, second = getattr(part, one), getattr(part, two)
            setattr(part, one, second)
            setattr(part, two, first)
            self.assertTrue(failed(part, replies(built(part.code))), (one, two))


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

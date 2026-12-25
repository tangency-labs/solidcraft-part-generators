"""MISUMI metal washers with screw holes: the printed values, the two code readers, the recipe rows and the check."""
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

ID = 'misumi.wba.screw-hole-washer'
DESIGN = 'wba-screw-hole-washer'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric' / DESIGN
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)[DESIGN]
COMMANDS = recipe_replies.load(PKG)

# 2019 US p.2319, typed from the page: D -> V from and to, Q from and to, d, screw.
PRINTED = {20: (3, 5, 10.5, 13.5, 3.5, 'M3'), 25: (3, 9.5, 10.5, 17, 3.5, 'M3'), 30: (3, 10, 12, 20, 4.5, 'M4'), 35: (3, 16, 12, 25, 4.5, 'M4'),
           40: (3, 20, 12, 30, 4.5, 'M4'), 50: (3, 22, 14, 35, 5.5, 'M5'), 60: (3, 28, 14, 40, 5.5, 'M5')}
ALL = 'WBAC WBAB WBAM WBAA WBAS'.split()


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
        rng = random.Random(23190)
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
        self.assertEqual({int(d): (*map(float, r['v'].split(':')[:2]), *map(float, r['q'].split(':')[:2]), float(r['hole']), r['screw']) for d, r in cat.SIZES.items()}, PRINTED)
        self.assertEqual(list(cat.TYPES), ALL)

    def test_the_ranges_and_the_gap_between_the_holes(self):
        for d in (15, *PRINTED, 70):
            v0, v1, q0, q1, hole, _ = PRINTED.get(d, PRINTED[60])
            for v in (v0 - .5, v0, v1, v1 + .5):
                for q in (q0 - .5, q0, q1, q1 + .5, v + hole + 4, v + hole + 3.5):
                    fits = d in PRINTED and v0 <= v <= v1 and q0 <= q <= q1 and q >= v + hole + 4
                    self.offered(f'WBAC{d}-V{v:g}-Q{q:g}-T3', fits)

    def test_thickness(self):
        for typ in ALL:
            for t in ('0', '1', '1.5', '2', '10', '11'):
                self.offered(f'{typ}30-V8-Q18-T{t}', t in ('2', '10') or (t == '1' and typ != 'WBAA'))

    def test_blind_hole(self):
        for v, t, fc, fits in ((10, 10, 1, False), (10, 10, 2, True), (10, 10, 8, True), (10, 10, 9, False), (9.5, 10, 3, False), (10, 4, 2, True), (10, 3, 2, False), (10, 10, 2.5, False)):
            self.offered(f'WBAS40-V{v}-Q25-T{t}-FC{fc}', fits)

    def test_other_spellings(self):
        for code, want in (('wbab30-v8.0-q18-t3', 'WBAB30-V8-Q18-T3'), ('WBAS 40-V10-Q25-T10-FC3.0', 'WBAS40-V10-Q25-T10-FC3')):
            self.assertEqual(self.same(code), (want, None))


class Shape(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for line in lines(True):
            self.assertEqual(failed(line.code, replies(built(line.code))), set(), line.code)

    def test_the_blind_hole_opens_on_the_upper_face(self):
        code = 'WBAS40-V10-Q25-T10-FC3'
        self.assertEqual(failed(code, turned_over(replies(built(code)), 10)), {'edges of the center hole V at z'})
        rows = checker.evaluate(GEN.parse(code), *replies(built(code))).rows
        self.assertIn('R0.5 in the corner of the blind hole', {r[1] for r in rows if r[0] == 'GAP'})

    def test_the_holes_stand_on_the_diagonals(self):
        for (x, y), signs in zip(GEN.parse('WBAB30-V8-Q18-T3').centers, ((1, 1), (-1, 1), (-1, -1), (1, -1))):
            self.assertAlmostEqual(x, signs[0] * 9 / 2 ** .5)
            self.assertAlmostEqual(y, signs[1] * 9 / 2 ** .5)

    def test_another_washer_fails(self):
        code = 'WBAB40-V12-Q25-T8'
        for other in ('WBAB35-V12-Q25-T8', 'WBAB40-V12.5-Q25-T8', 'WBAB40-V12-Q25.5-T8', 'WBAB40-V12-Q25-T9', 'WBAB40-V12-Q25-T8-FC6', 'WBAB50-V12-Q25-T8'):
            self.assertTrue(failed(code, replies(built(other))), other)
            self.assertTrue(failed(other, replies(built(code))), other)

    def test_swapped_letters_fail(self):
        for one, two in (('d', 'v'), ('v', 'hole'), ('t', 'fc'), ('d', 't')):
            part = GEN.parse('WBAS40-V10-Q25-T10-FC3')
            first, second = getattr(part, one), getattr(part, two)
            setattr(part, one, second)
            setattr(part, two, first)
            self.assertTrue(failed(part, replies(built(part.code))), (one, two))

    def test_a_moved_or_a_missing_hole_fails(self):
        code = 'WBAB30-V8-Q18-T3'
        row = 'screw hole 1 at x 6.364, y 6.364: edges of d at z'
        self.assertIn(row, {r[1] for r in checker.evaluate(GEN.parse(code), *replies(built(code))).rows})
        part = built(code)
        part.solids['ScrewHole1']['at'][0] += .1
        self.assertIn(row, failed(code, replies(part)))
        part = built(code)
        del part.solids['ScrewHole1']
        self.assertEqual(failed(code, replies(part)), {row, 'cylinder faces (x, y: radius)'})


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

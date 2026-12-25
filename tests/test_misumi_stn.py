"""MISUMI posts for stands, solid and hollow: the printed values, the two code readers, the recipe rows and the check."""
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

ID = 'misumi.stn.stand-post'
DESIGN = 'stn-stand-post'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric' / DESIGN
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)[DESIGN]
COMMANDS = recipe_replies.load(PKG)

# 2019 US p.2230, typed from the page: D -> lower limit of g6, L from and to, (D1), l, h, (d), M of MTC.
PRINTED = {6: (-.012, 30, 150, 4.5, 12, 4, None, ''), 8: (-.014, 30, 200, 6.5, 15, 4, None, '3'), 10: (-.014, 35, 250, 8.5, 18, 4, 6, '3 4'),
           12: (-.017, 35, 300, 10, 18, 4, 6, '4 5'), 15: (-.017, 40, 350, 13, 20, 5, 10, '4 5 6'), 20: (-.02, 45, 400, 17, 25, 5, 11.7, '5 6 8'),
           25: (-.02, 50, 450, 22, 30, 6, 15.2, '6 8 10'), 30: (-.02, 60, 450, 27, 30, 6, 16, '8 10 12'), 35: (-.025, 70, 500, 32, 40, 8, 20.1, '10 12 16'),
           40: (-.025, 80, 500, 37, 40, 8, 22.7, '10 12 16'), 50: (-.025, 100, 600, 46, 50, 10, 30.8, '10 12 16')}
SOLID, HOLLOW = 'STN STNM MSTNM GSTNM STNUG'.split(), 'STA STAM MSTAM GSTAM SMSTAM'.split()


def offered(typ, d):
    return d >= 10 or (typ in SOLID and (d == 8 or typ in ('STNM', 'MSTNM', 'STNUG')))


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
    """(bodies, faces, edges, threads) of the post: a cylinder along X, a groove turned into it and coaxial bores."""
    post, groove = part.solids['Post'], part.solids.get('Groove')
    low, high, r = post['low'], post['high'], post['r']
    outside = [(low, high, r)]
    edges = []
    if groove:
        sides = recipe_replies.crossings(groove['points'], r)
        bottom = min(p[1] for p in groove['points'])
        neck = sorted(p[0] for p in groove['points'] if p[1] == bottom)
        outside = [(low, sides[0], r), (neck[0], neck[1], bottom), (sides[1], high, r)]
    faces = []
    for a, b, radius in outside:
        more = recipe_replies.coaxial(0, [0.0, 0.0], [(a, b, radius)], a, b, hole=False)
        faces += more[0]
        edges += more[1]
    cuts = [(s['low'], s['high'], s['r']) for s in part.solids.values() if s['operation'] == 'cut' and 'r' in s]
    more = recipe_replies.coaxial(0, [0.0, 0.0], cuts, low, high, hole=True)
    faces += more[0]
    edges += more[1]
    return [{'name': 'Main', 'closed': True, 'bbox': {'min': [low, -r, -r], 'max': [high, r, r]}}], faces, edges, part.thread_replies()


def mirrored(shape, length):
    """The left and the right end exchanged."""
    bodies, faces, edges, threads = copy.deepcopy(shape)
    for edge in edges:
        for key in edge:
            edge[key][0] = length - edge[key][0]
    for thread in threads:
        thread['axis_point'][0] = length - thread['axis_point'][0]
        thread['axis'][0] = -thread['axis'][0]
    return bodies, faces, edges, threads


def failed(expected, shape):
    expected = GEN.parse(expected) if isinstance(expected, str) else expected
    return {row[1] for row in checker.evaluate(expected, *shape).rows if not row[0]}


def lines(valid):
    return [line for line in GEN.codes() if line.valid == valid]


class Printed(unittest.TestCase):
    def test_every_size(self):
        got = {int(d): (float(r['d_lower']), float(r['l_min']), float(r['l_max']), float(r['neck_d']), float(r['groove_at']), float(r['groove_h']),
                        float(r['bore']) if r['bore'] else None, r['taps'].replace('|', ' ')) for d, r in cat.SIZES.items()}
        self.assertEqual(got, PRINTED)

    def test_the_available_types(self):
        self.assertEqual(list(cat.TYPES), SOLID + HOLLOW)
        for d, row in cat.SIZES.items():
            self.assertEqual(row['types'].split('|'), [t for t in cat.TYPES if offered(t, int(d))], d)

    def test_each_type_names_its_counterpart(self):
        for solid, hollow in zip(SOLID, HOLLOW):
            a, b = cat.TYPES[solid], cat.TYPES[hollow]
            self.assertEqual((a['other'], b['other'], a['form'], b['form']), (hollow, solid, 'solid', 'hollow'))
            self.assertEqual((a['material'], a['surface']), (b['material'], b['surface']))


class Readers(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_codes_txt(self):
        for line in lines(True):
            self.assertEqual(self.same(line.code), (line.code, None))
        for text in (GEN.dir / 'codes.txt').read_text().splitlines():
            if text.startswith('!'):
                code, message = re.fullmatch(r'!(\S+)  # (.*)', text).groups()
                self.assertEqual(self.same(code), (None, message))

    def test_every_type_and_size_at_the_ends_of_its_range(self):
        for typ in SOLID + HOLLOW:
            for d, (_, low, high, *_) in PRINTED.items():
                for length in (low - 1, low, high, high + 1):
                    code = f'{typ}{d}-{length}'
                    self.assertEqual(self.same(code)[1] is None, offered(typ, d) and low <= length <= high, code)

    def test_every_tap(self):
        for d, row in PRINTED.items():
            for m in (3, 4, 5, 6, 8, 10, 12, 16, 20):
                self.assertEqual(self.same(f'STNM{d}-{row[1]}-MTC{m}')[1] is None, str(m) in row[7].split(), (d, m))
                self.assertIsNotNone(self.same(f'STAM{d}-{row[1]}-MTC{m}')[1], (d, m))

    def test_other_spellings(self):
        for code, want in (('stnug12-250', 'STNUG12-250'), ('STN 8-100-mn', 'STN8-100-MN'), ('STN8-100.0', 'STN8-100')):
            self.assertEqual(self.same(code), (want, None))

    def test_garbled_codes(self):
        rng = random.Random(2230)
        for _ in range(500):
            code = (rng.choice(SOLID + HOLLOW) + rng.choice(['', '', '-', ' ']) + rng.choice(['6', '8', '10', '12', '20', '9', '012']) + rng.choice(['-', '-', '', '--'])
                    + rng.choice(['30', '100', '150', '250', '99.5', '1.2.3', 'AB', '99999999999999999999'])
                    + rng.choice(['', '', '-MN', '-MTC4', '-MTC', '-MTC08', '-MTCX', 'MN', 'MTC5', '-MN-MTC4', '-XX', '-5']))
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):              # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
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


class Shape(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for line in lines(True):
            self.assertEqual(failed(line.code, replies(built(line.code))), set(), line.code)

    def test_l_ends_at_the_middle_of_the_groove(self):
        for code, sides in (('STNM6-100', (10, 14)), ('STN20-100', (22.5, 27.5)), ('STA50-200', (45, 55))):
            self.assertEqual(GEN.parse(code).groove, sides)
            self.assertEqual(recipe_replies.crossings(built(code).solids['Groove']['points'], GEN.parse(code).d / 2), list(sides))
        self.assertEqual(GEN.parse('STN20-100-MN').groove, ())

    def test_the_mirror_image_fails(self):
        for code in ('STNM20-300', 'STAM20-300', 'STNM20-300-MTC8'):
            wrong = failed(code, mirrored(replies(built(code)), 300))
            self.assertIn('edges of the diameter D at x', wrong, code)
        self.assertIn('edges of the bore for M8 at x', wrong)
        self.assertIn('thread from x', wrong)

    def test_another_post_fails(self):
        for code, other in (('STN20-300', 'STN20-301'), ('STN20-300', 'STN25-300'), ('STN20-300', 'STA20-300'), ('STN20-300', 'STN20-300-MN'),
                            ('STN20-300', 'STN20-300-MTC8'), ('STN20-300-MTC6', 'STN20-300-MTC8'), ('STA20-300', 'STA20-300-MN')):
            self.assertTrue(failed(code, replies(built(other))), (code, other))
            self.assertTrue(failed(other, replies(built(code))), (other, code))

    def test_swapped_letters_fail(self):
        for code, pairs in (('STA20-300', (('d', 'neck_d'), ('d', 'bore'), ('neck_d', 'bore'), ('d', 'length'))),):
            for one, two in pairs:
                part = GEN.parse(code)
                first, second = getattr(part, one), getattr(part, two)
                setattr(part, one, second)
                setattr(part, two, first)
                self.assertTrue(failed(part, replies(built(code))), (code, one, two))
        part = built('STN20-300')                            # l read to the near side of the groove instead of its middle
        for point in part.solids['Groove']['points']:
            point[0] += 2.5
        self.assertIn('edges of the diameter D at x', failed('STN20-300', replies(part)))

    def test_a_wrong_size_fails_its_own_row(self):
        for name, key, by, row in (('Post', 'r', .01, 'D/2 toward +Y'), ('Post', 'high', .01, 'L, the other end'), ('Bore', 'r', .01, 'edges of the bore (d) at x')):
            part = built('STA20-300')
            part.solids[name][key] += by
            self.assertIn(row, failed('STA20-300', replies(part)))

    def test_the_slope_of_the_flanks_is_a_gap(self):
        rows = checker.evaluate(GEN.parse('STN20-300'), *replies(built('STN20-300'))).rows
        self.assertIn('slope of the groove flanks', {r[1] for r in rows if r[0] == 'GAP'})
        points = built('STN20-300').solids['Groove']['points']
        self.assertAlmostEqual(points[1][0] - points[0][0], points[0][1] - points[1][1])


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables(DESIGN).items():
            with (PKG / 'tables' / name).open(newline='') as stream:
                self.assertEqual(list(csv.reader(stream)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        self.assertEqual(rhai_static.check((PKG / 'generator.rhai').read_text()), [])

    def test_every_thread_is_picked_on_the_tap_bore(self):
        found = recipe_replies.picks(COMMANDS)
        self.assertEqual(found, {f'Tap{m}': ('TapBore', True) for m in (3, 4, 5, 6, 8, 10, 12, 16)})

    def test_every_row_is_built_by_a_sample_code(self):
        rows = {c['params']['name'] for c in COMMANDS if c['command'] == 'config.row'}
        self.assertEqual({READER.parse(line.code)[0]['configuration'] for line in lines(True)}, rows)


if __name__ == '__main__':
    unittest.main()

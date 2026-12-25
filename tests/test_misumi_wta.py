"""MISUMI tapped metal washers: the printed values, the two code readers, the recipe rows and the check."""
import copy
import csv
import math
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

ID = 'misumi.wta.tapped-washer'
DESIGN = 'wta-tapped-washer'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric' / DESIGN
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)[DESIGN]
COMMANDS = recipe_replies.load(PKG)

# 2019 US p.2318, typed from the page: D -> M, T of the fixed types; D -> M of the T configurable types; M -> pitch and T of the others.
FIXED = {10: ('2 3 4 5', '3 5 8 10'), 12: ('4 5 6', '5 8 10 15'), 16: ('5 6 8', '5 8 10 15'), 20: ('6 8 10', '8 10 15 20'), 30: ('8 10 12', '10 15 20'),
         40: ('10 12 16', '10 15 20'), 50: ('16 20', '15 20'), 60: ('16 20', '15 20')}
CONFIGURABLE = {6: '2 3 4', 8: '2 3 4', 10: '2 3 4 5', 12: '4 5 6', 16: '5 6 8', 20: '6 8 10', 30: '8 10 12'}
THREADS = {'2': (.4, 3, 10), '2.6': (.45, 3, 13), '3': (.5, 3, 24), '4': (.7, 3, 32), '5': (.8, 3, 40), '6': (1, 3, 48), '8': (1.25, 4, 50), '10': (1.5, 5, 50),
           '12': (1.75, 6, 50), '16': (2, 6, 50), '20': (2.5, 8, 50), '24': (3, 10, 50), '30': (3.5, 12, 50)}
ALL = 'WTAB WTAM WTAS TWTAB TWTAM TWTAS FWTAC FWTAB FWTAM FWTAA FWTAAB FWTAS'.split()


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
    """(bodies, faces, edges, threads) of a round part along Z with a bore; the boxes of WSC leave arcs of its outside edges and flat sides."""
    low, high, r = (part.solids['Washer'][k] for k in ('low', 'high', 'r'))
    bore = part.solids['TapBore']
    faces, edges = recipe_replies.coaxial(2, [0.0, 0.0], [(low, high, r)], low, high, hole=False)
    left = part.solids['FlatLeft']['high'][0] if 'FlatLeft' in part.solids else -r
    right = part.solids['FlatRight']['low'][0] if 'FlatRight' in part.solids else r
    if (left, right) != (-r, r):
        edges = []
        for z in (low, high):
            for side in (1, -1):
                points = [[right, side * math.sqrt(r * r - right * right), z], [0.0, side * r, z], [left, side * math.sqrt(r * r - left * left), z]]
                edges.append(dict(zip(('start', 'mid', 'end'), points)))
    for x, sign in ((left, -1), (right, 1)):
        if abs(x) != r:
            faces.append(recipe_replies.plane(0, sign, [x, 0.0, (low + high) / 2]))
    more = recipe_replies.coaxial(2, [0.0, 0.0], [(bore['low'], bore['high'], bore['r'])], low, high, hole=True)
    box = {'min': [left, -r, low], 'max': [right, r, high]}
    return [{'name': 'Main', 'closed': True, 'bbox': box}], faces + more[0], edges + more[1], part.thread_replies()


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
        rng = random.Random(2318)
        for line in lines(True):
            for _ in range(6):
                at = rng.randrange(1, len(line.code))
                code = line.code[:at] + rng.choice(['', '-', '0', '1', '.', 'X', '9.5', '99999999999999999999']) + line.code[at + rng.choice([0, 1]):]
                theirs, ours = solidcraft(code), python(code)
                if theirs == (None, 'no template'):          # SolidCraft's own words: no design reads the code
                    self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code', code)
                else:
                    self.assertEqual(theirs, ours, code)

    def test_two_separators_after_the_longer_type(self):
        for mark in ('--', '.-', '-.', '//', '-_', '  '):
            code = f'FWTAAB{mark}D12.5-M4-T32'
            self.assertIn('is not a MISUMI tapped washer ordering code', python(code)[1])
            self.assertEqual(solidcraft(code), python(code), code)
        for code in ('FWTAAB', 'FWTAAB-', 'FWTAAB--', 'FWTAAB-B-D12.5-M4-T32', 'FWTAA--D12.5-M4-T32'):
            theirs = solidcraft(code)
            self.assertIsNone(python(code)[0], code)
            if theirs[1] != 'no template':
                self.assertEqual(theirs, python(code), code)
        self.assertEqual(python('FWTAAB.D12.5-M4-T32'), ('FWTAAB-D12.5-M4-T32', None))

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

    def test_every_pitch_and_type(self):
        self.assertEqual({m: float(r['pitch']) for m, r in cat.THREADS.items()}, {m: row[0] for m, row in THREADS.items()})
        self.assertEqual(list(cat.TYPES), ALL)

    def test_fixed_thickness(self):
        for d in (8, *FIXED, 61):
            for m in THREADS:
                for t in ('3', '5', '8', '10', '12', '15', '20'):
                    fits = d in FIXED and m in FIXED[d][0].split() and t in FIXED[d][1].split()
                    self.offered(f'WTAS{d}-{m}-{t}', fits)

    def test_configurable_thickness(self):
        for d in (*CONFIGURABLE, 40):
            for m in THREADS:
                for t in (2.5, 3, 3.5, 10, 10.5, 20, 20.5):
                    fits = d in CONFIGURABLE and m in CONFIGURABLE[d].split() and (3 if d <= 10 else 3.5) <= t <= (10 if m == '2' else 20)
                    self.offered(f'TWTAM{d}-{m}-{t:g}', fits)

    def test_the_range_of_t_of_each_thread(self):
        for m, (_, low, high) in THREADS.items():
            for t in (low - .5, low, high, high + .5):
                self.offered(f'FWTAA-D60-M{m}-T{t:g}', low <= t <= high)

    def test_the_wall_is_two_or_more(self):
        for m in THREADS:
            least = float(m) + 4
            for d in (6, 6.5, 7, 7.5, 8, 9, 10, 12, 14, 16, 20, 24, 28, 33, 34, 100):
                self.offered(f'FWTAC-D{d:g}-M{m}-T12' if m not in ('2',) else f'FWTAC-D{d:g}-M2-T10', d >= least)

    def test_flats(self):
        for d, m, width, fits in ((8, 2, 7, False), (8.5, 2, 6, True), (8.5, 2, 8, True), (8.5, 2, 9, False), (15, 6, 9, False), (15, 6, 10, True), (15, 6, 14, True), (15, 6, 15, False),
                                  (20, 2.6, 6, False), (20, 2.6, 7, True), (34, 30, 34, False), (36, 30, 34, True)):
            self.offered(f'FWTAB-D{d}-M{m}-T12-WSC{width}' if m != 2 else f'FWTAB-D{d}-M2-T5-WSC{width}', fits)
        for code in ('WTAB12-6-5-WSC10', 'TWTAB12-6-5-WSC10'):
            self.offered(code, False)

    def test_other_spellings(self):
        for code, want in (('fwtam-d20-m5-t4.5', 'FWTAM-D20-M5-T4.5'), ('WTAB 12-6-5.0', 'WTAB12-6-5'), ('FWTAS-D15.0-M6.0-T15-WSC10.0', 'FWTAS-D15-M6-T15-WSC10')):
            self.assertEqual(self.same(code), (want, None))


class Shape(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for line in lines(True):
            self.assertEqual(failed(line.code, replies(built(line.code))), set(), line.code)

    def test_the_flats(self):
        good = replies(built('FWTAS-D15-M6-T15-WSC10'))
        self.assertEqual(failed('FWTAS-D15-M6-T15-WSC10', good), set())
        self.assertIn('flats at x', failed('FWTAS-D15-M6-T15-WSC11', good))
        self.assertIn('flats at x', failed('FWTAS-D15-M6-T15', good))
        self.assertIn('flats at x', failed('FWTAS-D15-M6-T15-WSC10', replies(built('FWTAS-D15-M6-T15'))))

    def test_one_flat_is_not_two(self):
        part = built('FWTAS-D15-M6-T15-WSC10')
        del part.solids['FlatLeft']
        self.assertIn('flats at x', failed('FWTAS-D15-M6-T15-WSC10', replies(part)))

    def test_another_washer_fails(self):
        code = 'FWTAC-D20-M6-T10'
        for other in ('FWTAC-D21-M6-T10', 'FWTAC-D20-M5-T10', 'FWTAC-D20-M8-T10', 'FWTAC-D20-M6-T10.5', 'FWTAC-D20-M6-T10-WSC19', 'FWTAC-D20-M2.6-T10'):
            self.assertTrue(failed(code, replies(built(other))), other)
            self.assertTrue(failed(other, replies(built(code))), other)

    def test_swapped_letters_fail(self):
        for one, two in (('d', 't'), ('d', 'wsc'), ('t', 'wsc')):
            part = GEN.parse('FWTAS-D15-M6-T12-WSC10')
            first, second = getattr(part, one), getattr(part, two)
            setattr(part, one, second)
            setattr(part, two, first)
            self.assertTrue(failed(part, replies(built(part.code))), (one, two))

    def test_the_thread_runs_through(self):
        part = built('WTAB12-6-5')
        part.threads[0]['length'] = 4
        self.assertEqual(failed('WTAB12-6-5', replies(part)), {'thread from z'})

    def test_m2_6_has_a_bore_and_a_gap_instead_of_a_thread(self):
        part = built('FWTAC-D20-M2.6-T10')
        self.assertEqual(part.threads, [])
        rows = checker.evaluate(GEN.parse('FWTAC-D20-M2.6-T10'), *replies(part)).rows
        self.assertIn('M2.6 thread', {r[1] for r in rows if r[0] == 'GAP'})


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

    def test_every_thread_is_picked_on_the_tap_bore(self):
        self.assertEqual(recipe_replies.picks(COMMANDS), {f'Tap{m}': ('TapBore', True) for m in THREADS if m != '2.6'})


if __name__ == '__main__':
    unittest.main()

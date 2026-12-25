"""MISUMI spacer blocks BLT, BLH, FLT and FLH: the printed values, the two code readers, the recipe rows and the check."""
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

ID = 'misumi.bltb.spacer-block'
DESIGN = 'bltb-spacer-block'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric' / DESIGN
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)[DESIGN]
COMMANDS = recipe_replies.load(PKG)

# 2019 US p.2228, typed from the page: No. -> M, N, T (steel and stainless steel, aluminum alloy), longest B with through holes, smallest X.
PRINTED = {'4': (4, 4.5, 9, 10, 50, 6), '5': (5, 5.5, 12, 12, 50, 6), '6': (6, 6.5, 16, 15, 60, 7), '8': (8, 9, 22, 20, 80, 8)}
X = {'32': (6, 6, 7, 8), '38': (6.5, 6.5, 8, 9), '60': (10,) * 4, '75': (10,) * 4, '100': (10,) * 4, '125': (12.5,) * 4}
OFFERED = 'BLTB BLTM BLTA BLHB BLHM BLHS FLTB FLTM FLTA FLTS FLHB FLHM FLHA FLHS'.split()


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
    """(bodies, faces, edges, threads) of the block: one box and bores along Z."""
    box = part.solids['Block']
    low, high = box['low'], box['high']
    faces, edges, lines = [], [], {}
    for name, s in part.solids.items():
        if name != 'Block':
            lines.setdefault(tuple(round(v, 6) for v in s['at']), []).append((s['low'], s['high'], s['r']))
    for at, cuts in lines.items():
        more = recipe_replies.coaxial(2, at, cuts, low[2], high[2], hole=True)
        faces += more[0]
        edges += more[1]
    return [{'name': 'Main', 'closed': True, 'bbox': {'min': low, 'max': high}}], faces, edges, part.thread_replies()


def failed(expected, part):
    expected = GEN.parse(expected) if isinstance(expected, str) else expected
    return {row[1] for row in checker.evaluate(expected, *replies(part)).rows if not row[0]}


def lines(valid):
    return [line for line in GEN.codes() if line.valid == valid]


class Printed(unittest.TestCase):
    def test_every_number(self):
        for number, (m, n, steel, aluminum, longest, x_min) in PRINTED.items():
            row = {k: float(v) for k, v in cat.SIZES[number].items() if k not in ('source', 'page', 'status')}
            self.assertEqual((row['m'], row['n'], row['t_steel'], row['t_aluminum'], row['b_max_through'], row['x_min']),
                             (m, n, steel, aluminum, longest, x_min), number)
            self.assertEqual((row['b_min_tapped'], row['b_max_tapped'], row['b_min_through']), (15, 80, 10), number)
        self.assertEqual({a: tuple(float(r[f'x_{n}']) for n in PRINTED) for a, r in cat.POSITIONS.items()}, X)

    def test_the_types(self):
        self.assertEqual(list(cat.TYPES), OFFERED)
        for name, row in cat.TYPES.items():
            self.assertEqual(row['form'], {'B': 'standard', 'F': 'free'}[name[0]])
            self.assertEqual(row['holes'], {'T': 'tapped', 'H': 'through'}[name[2]])
            self.assertEqual(row['t_column'], 't_aluminum' if name[3] == 'A' else 't_steel')
            self.assertEqual(row['material'].split()[0], {'B': '1018', 'M': '1018', 'A': '6063', 'S': '304'}[name[3]])

    def test_the_notes(self):
        self.assertEqual(cat.DRAWING, {'b_tolerance': .05, 'b_step_standard': 5, 'b_step_free': 1, 'a_min': 32, 'a_max': 125, 'x_max': 35,
                                       'span_min': 16, 'tap_factor': 2, 'open_factor': 4, 'pilot_factor': 6})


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

    def test_other_spellings(self):
        for code, want in (('bltb4-38-25', 'BLTB4-38-25'), ('BLTB 4-38-25', 'BLTB4-38-25'), ('BLTB4-38.0-25.0', 'BLTB4-38-25'),
                           ('flta8-120-48-35.0-nc', 'FLTA8-120-48-35-NC')):
            self.assertEqual(self.same(code), (want, None))

    def test_the_ends_of_every_range(self):
        """The first and the last B of each type and number are offered, the next ones are not."""
        for typ, info in cat.TYPES.items():
            for number, row in PRINTED.items():
                step = 5 if info['form'] == 'standard' else 1
                low, high = (15, 80) if info['holes'] == 'tapped' else (10, row[4])
                tail = '' if info['form'] == 'standard' else f'-{row[5]}'
                for b in (low - step, low, high, high + step):
                    code = f'{typ}{number}-60-{b}{tail}'
                    self.assertEqual(self.same(code)[1] is None, low <= b <= high, code)

    def test_refusals_that_the_page_gives(self):
        for code, words in (('FLTB8-60-30-7', 'X must be 8 to 35'), ('FLTB4-126-30-7', 'A must be 32 to 125'), ('FLTB5-40-30-13', 'here it is 14 mm'),
                            ('FLHB5-60-30-10-NC', 'tapped types only'), ('BLTB6-61-30', 'FLTB takes A in 1 mm steps'), ('BLTB7-60-30', 'No. 7 is not listed')):
            self.assertIn(words, self.same(code)[1] or 'accepted', code)

    def test_types_with_a_dash_are_not_read(self):
        """The type table prints a dash for BLTS and for BLHA."""
        for code in ('BLTS4-38-25', 'BLHA4-38-25'):
            self.assertRegex(python(code)[1] or 'accepted', r'^`.*` is not a .* ordering code$')
            self.assertEqual(rhai_reader.read(GEN.dir, code), (None, 'no template'))

    def test_garbled_codes(self):
        rng = random.Random(2228)
        for _ in range(500):
            code = (rng.choice(OFFERED) + rng.choice(['', '', '-', ' ']) + rng.choice(['4', '5', '6', '8', '7', '04']) + rng.choice(['-', '-', '', '--'])
                    + rng.choice(['32', '38', '60', '61', '125', '126']) + rng.choice(['-', '-', ''])
                    + rng.choice(['10', '15', '30', '31', '80', '30.5', '1.2.3', 'AB', '99999999999999999999'])
                    + rng.choice(['', '', '-10', '-8', '-22', '-NC', '-10-NC', 'NC', '-10NC', '-XX']))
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
            self.assertEqual(failed(line.code, built(line.code)), set(), line.code)

    def test_when_taps_and_pilots_go_through(self):
        """B up to M x 4: the taps go through; up to M x 6: the pilots; above: blind. With NC only M x 2 itself can reach the other face."""
        for code, want, depth in (('FLTB4-60-16-10', 'taps', 16), ('FLTB4-60-17-10', 'pilots', 8), ('FLTB4-60-24-10', 'pilots', 8),
                                  ('FLTB4-60-25-10', '', 8), ('FLTB8-60-32-10', 'taps', 32), ('FLTB8-60-48-10', 'pilots', 16), ('FLTB8-60-49-10', '', 16),
                                  ('FLTB8-60-16-10-NC', 'taps', 16), ('FLTB8-60-17-10-NC', '', 16), ('FLTB4-60-16-10-NC', '', 8)):
            part = GEN.parse(code)
            self.assertEqual((part.open, part.thread_depth), (want, depth), code)
            self.assertEqual(failed(code, built(code)), set(), code)

    def test_another_block_fails(self):
        for code, other in (('BLTB4-38-25', 'BLTB4-38-30'), ('BLTB4-38-25', 'BLTB5-38-25'), ('FLTM6-78-35-30', 'FLTM6-78-35-29'), ('BLTB8-60-60', 'BLTA8-60-60'),
                            ('BLTB8-60-60', 'BLHB8-60-60'), ('BLTB8-60-60', 'BLTB8-60-60-NC'), ('BLTB4-38-15', 'BLTB4-38-20')):
            self.assertTrue(failed(code, built(other)), (code, other))
            self.assertTrue(failed(other, built(code)), (other, code))

    def test_swapped_letters_fail(self):
        for code, pairs in (('FLTM6-78-35-30', (('a', 'b'), ('b', 't'), ('a', 't'), ('x', 't'), ('hole', 'thread_depth'))), ('BLHM8-60-30', (('a', 'b'), ('b', 't'), ('x', 'hole')))):
            for one, two in pairs:
                part = copy.copy(GEN.parse(code))
                first, second = getattr(part, one), getattr(part, two)
                setattr(part, one, second)
                setattr(part, two, first)
                self.assertTrue(failed(part, built(code)), (code, one, two))

    def test_the_taps_of_nc_are_on_the_upper_face(self):
        part = built('BLTB8-60-60-NC')
        self.assertEqual({t['upper'] for t in part.threads}, {True})
        for solid in part.solids.values():                  # turned upside down
            if 'r' in solid:
                solid['low'], solid['high'] = 60 - solid['high'], 60 - solid['low']
        for thread in part.threads:
            thread['upper'] = False
        self.assertIn('left hole: edges at z', failed('BLTB8-60-60-NC', part))
        self.assertIn('right hole, upper thread: from z', failed('BLTB8-60-60-NC', part))

    def test_a_moved_or_a_wrong_hole_fails_its_own_row(self):
        for code, name, edit, row in (
                ('BLHB6-60-60', 'BoreOpenRight', lambda s: s['at'].__setitem__(0, s['at'][0] + .1), 'right hole: X 10 mm from the right side face, T/2 from the wide faces'),
                ('BLHB6-60-60', 'BoreOpenLeft', lambda s: s['at'].__setitem__(1, .1), 'left hole: X 10 mm from the left side face, T/2 from the wide faces'),
                ('BLHB6-60-60', 'BoreOpenLeft', lambda s: s.__setitem__('r', 3.3), 'left hole: N'),
                ('BLTB6-60-60', 'BoreLowerLeft', lambda s: s.__setitem__('high', s['high'] + 1), 'left hole: edges at z')):
            part = built(code)
            edit(part.solids[name])
            self.assertIn(row, failed(code, part), code)

    def test_the_drill_is_a_gap(self):
        rows = checker.evaluate(GEN.parse('BLTB4-38-25'), *replies(built('BLTB4-38-25'))).rows
        self.assertEqual({r[1] for r in rows if r[0] == 'GAP'}, {'tap drill diameter', 'drill beyond the thread depth, and its point', 'parallelism of the end faces', 'material'})


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables(DESIGN).items():
            with (PKG / 'tables' / name).open(newline='') as stream:
                self.assertEqual(list(csv.reader(stream)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        self.assertEqual(rhai_static.check((PKG / 'generator.rhai').read_text()), [])

    def test_every_thread_is_picked_on_one_wall_of_its_own_size(self):
        found = recipe_replies.picks(COMMANDS)
        self.assertEqual(len(found), 4 * (4 + 4 + 2))
        for name, (wall, upper) in found.items():
            self.assertEqual(wall.startswith('BoreOpen'), name.startswith(('TapOpen', 'TapFull')), name)
            self.assertEqual(upper, 'Lower' not in name, name)
            self.assertEqual('Left' in wall, 'Left' in name, name)

    def test_every_row_is_built_by_a_sample_code(self):
        rows = {c['params']['name'] for c in COMMANDS if c['command'] == 'config.row'}
        self.assertEqual({READER.parse(line.code)[0]['configuration'] for line in lines(True)}, rows)


if __name__ == '__main__':
    unittest.main()

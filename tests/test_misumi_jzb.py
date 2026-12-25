"""MISUMI oil-free polyacetal bushings: the printed values, the check, the recipe rows and the two code readers."""
import csv
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import recipe_features, rhai_reader
from tests.calculated_replies import Calculated

ID = 'misumi.jzb.resin-bushing'
GEN = next(g for g in registry.generators() if g.id == ID)
DESIGNS = {'JZB': 'jzb-straight', 'JZF': 'jzb-shoulder'}
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
COMMANDS = {typ: recipe_features.load(GEN.dir / 'parametric' / name) for typ, name in DESIGNS.items()}

# 2019 US p.463, typed from the page: d -> limits of d, D, limits of D, F, T, lower limit of T, a, b, c, L.
SMALL, MIDDLE = (.045, .095), (.06, .12)
PRINTED = {3: (.03, .08, 5, .032, .107, 8, 1, -.1, 1, 'C', .3, .3, (3, 4, 5)), 4: (*SMALL, 6, .032, .107, 9, 1, -.1, 1, 'C', .3, .3, (3, 4, 5, 6)),
           5: (*SMALL, 7, .045, .157, 10, 1, -.1, 1, 'C', .3, .3, (3, 4, 5, 6)),
           6: (*SMALL, 8, .045, .157, 12, 1, -.1, 1, 'C', .3, .3, (5, 6, 8, 10)),
           8: (*MIDDLE, 10, .045, .157, 15, 1, -.1, 1, 'C', .3, .3, (5, 6, 8, 10, 12, 15)),
           10: (*MIDDLE, 12, .058, .193, 18, 1, -.1, 1, 'C', .3, .3, (6, 8, 10, 12, 15, 20)),
           12: (*MIDDLE, 14, .058, .193, 20, 1, -.1, 1, 'R', .4, .3, (8, 10, 12, 15, 20)),
           15: (*MIDDLE, 17, .058, .193, 23, 1, -.1, 1, 'R', .4, .3, (10, 12, 15, 20, 25)),
           16: (*MIDDLE, 18, .058, .193, 24, 1, -.1, 1, 'R', .4, .3, (10, 12, 15, 20, 25)),
           18: (*MIDDLE, 20, .071, .221, 26, 1, -.1, 1, 'R', .4, .3, (12, 15, 20, 25, 30)),
           20: (.075, .145, 23, .071, .221, 31, 1.5, -.15, 1, 'R', .4, .3, (15, 20, 25, 30)),
           22: (.075, .145, 25, .081, .231, 33, 1.5, -.15, 1, 'R', .4, .3, (20, 30)),
           25: (.09, .17, 28, .081, .231, 36, 1.5, -.15, 1, 'R', .4, .3, (20, 25, 30)),
           30: (.09, .17, 34, .095, .29, 42, 2, -.15, 1, 'R', .4, .3, (20, 25, 30, 40)),
           35: (.115, .215, 39, .095, .29, 49, 2, -.15, 1, 'R', .4, .3, (25, 30, 40)),
           40: (.115, .215, 44, .115, .34, 54, 2, -.15, 2, 'R', .6, .5, (30, 40, 50)),
           50: (.135, .235, 55, .13, .43, 65, 2.5, -.15, 2, 'R', .8, .5, (30, 40, 50))}
ONLY = {'JZB': {(5, 8), (6, 4)}, 'JZF': {(6, 3), (20, 12)}}                       # marked for one type: the asterisk and the brackets
SHORT_A = {(3, 3), (3, 4), (4, 3), (4, 4), (4, 6), (5, 3), (5, 4), (6, 4), (6, 5)}  # JZB with a = 0.5


def offered(typ):
    return {(d, l) for d, row in PRINTED.items() for l in row[-1]} | ONLY[typ]


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    return (None, message) if design is None else (READERS[design].parse(code)[0]['properties']['part_number'], None)


def built(code):
    """The revolved profile of the recipe, as (x, radius) points."""
    typ = code[:3]
    reply = READERS[DESIGNS[typ]].parse(code)[0]
    return recipe_features.outline(COMMANDS[typ], 'BushingProfile', recipe_features.values(COMMANDS[typ], reply)[0])


def measured(profile):
    """inspect.measure, model.faces and model.edges of a closed profile revolved about X."""
    c = Calculated()
    for (x, r), (x2, r2) in zip(profile, profile[1:] + profile[:1]):
        c.circle(0, (0, 0, 0), r, x)
        if abs(r - r2) < 1e-9:
            c.wall(0, (0, 0, 0), r, min(x, x2), max(x, x2))
    outer, xs = max(r for _, r in profile), [x for x, _ in profile]
    box = {'min': [min(xs), -outer, -outer], 'max': [max(xs), outer, outer]}
    return {'bodies': [{'closed': True, 'bbox': box}]}, c.faces, c.edges


def failed(code, profile=None):
    return {row[1] for row in checker.evaluate(GEN.parse(code), *measured(profile or built(code))).rows if not row[0]}


def shaped(bore, outer, length, mouth, lead, tip, flange=None, thick=0):
    """A bushing with these radii, written without the recipe."""
    first = [(0, flange), (thick, flange), (thick, outer)] if flange else [(0, outer)]
    end = thick + length
    return [(mouth, bore), (0, bore + mouth), *first, (end - lead, outer), (end, outer - tip), (end, bore)]


class Printed(unittest.TestCase):
    def test_every_row(self):
        keys = ('inner_lower', 'inner_upper', 'outer_d', 'outer_lower', 'outer_upper', 'flange_d', 'flange_t', 'flange_t_lower', 'lead', 'mouth_form',
                'mouth', 'tip')
        self.assertEqual({r['key']: tuple(r[k] for k in keys) for r in cat.SIZES.values()}, {d: row[:-1] for d, row in PRINTED.items()})
        for typ in DESIGNS:
            self.assertEqual({(int(d), int(l)) for d in cat.SIZES for l in cat.lengths(typ, d)}, offered(typ))

    def test_the_length_limits(self):
        for code, limits in (('JZB8-10', (9.7, 10)), ('JZB8-12', (11.5, 12)), ('JZF8-10', (9.7, 10)), ('JZF50-50', (49.5, 50))):
            self.assertEqual(GEN.parse(code).length_limits, limits, code)

    def test_the_length_of_the_smaller_end(self):
        for typ in DESIGNS:
            for d, l in offered(typ):
                want = .5 if typ == 'JZB' and (d, l) in SHORT_A else PRINTED[d][8]
                self.assertEqual(GEN.parse(f'{typ}{d}-{l}').lead, want, (typ, d, l))

    def test_codes_txt_holds_every_offered_code(self):
        codes = {f'{typ}{d}-{l}' for typ in DESIGNS for d, l in offered(typ)}
        self.assertEqual({line.code for line in GEN.codes() if line.valid}, codes)
        self.assertIn(f'{len(codes)} codes', (GEN.dir / 'README.md').read_text())


class Shape(unittest.TestCase):
    def test_every_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code), set())

    def test_the_recipe_draws_the_printed_shape(self):
        for typ in DESIGNS:
            for d, l in offered(typ):
                low, high, outer, o_low, o_high, flange, thick, _, a, _, b, c, _ = PRINTED[d]
                straight = typ == 'JZB'
                want = shaped((d + (low + high) / 2) / 2, (outer + (o_low + o_high) / 2) / 2, l, b, .5 if straight and (d, l) in SHORT_A else a,
                              .3 if straight else c, None if straight else flange / 2, 0 if straight else thick)
                for got, point in zip(built(f'{typ}{d}-{l}'), want, strict=True):
                    self.assertAlmostEqual(got[0], point[0], msg=(typ, d, l))
                    self.assertAlmostEqual(got[1], point[1], msg=(typ, d, l))

    def test_the_nominal_diameters_are_outside_their_limits(self):
        bad = failed('JZB12-15', shaped(6, 7, 15, .4, 1, .3))
        self.assertLessEqual({'d bore, limits after press-fit', 'D outside diameter'}, bad)

    def test_a_length_that_includes_the_shoulder_fails(self):
        self.assertIn('L length, without the shoulder', failed('JZF12-15', shaped(6.045, 7.06275, 14, .4, 1, .3, 10, 1)))

    def test_a_turned_bushing_fails(self):
        for code, end, row in (('JZF12-15', 16, 'shoulder at the first end, with sharp edges'), ('JZB12-15', 15, 'b, first end of the bore, radial')):
            self.assertIn(row, failed(code, [(end - x, r) for x, r in built(code)]))

    def test_swapped_shoulder_letters_fail(self):
        bad = failed('JZF12-15', shaped(6.045, 7.06275, 15, .4, 1, .3, 9.5, 2))
        self.assertLessEqual({'F shoulder diameter', 'T thickness of the shoulder'}, bad)

    def test_swapped_a_and_c_fail(self):
        self.assertEqual(failed('JZF12-15', shaped(6.045, 7.06275, 15, .4, .3, 1, 10, 1)),
                         {'a and c, far end outside, radial', 'a and c, far end outside, axial'})

    def test_the_a_of_the_row_fails_on_a_short_bushing(self):
        good = built('JZB3-4')
        self.assertEqual(failed('JZB3-4', shaped(3.055 / 2, 5.0695 / 2, 4, .3, 1, .3)), {'a and 0.3, far end outside, axial'})
        self.assertEqual(failed('JZB3-4', good), set())

    def test_every_edge_has_its_own_rows(self):
        good = built('JZB12-15')                    # bore, first face x2, outside, far face x2
        for index, axis, by, row in ((1, 1, .1, 'b, first end of the bore, radial'), (0, 0, .1, 'b, first end of the bore, axial'),
                                     (3, 0, -.1, 'a and 0.3, far end outside, axial'), (4, 1, -.1, 'a and 0.3, far end outside, radial')):
            profile = [list(p) for p in good]
            profile[index][axis] += by
            with self.subTest(row=row):
                self.assertEqual(failed('JZB12-15', [tuple(p) for p in profile]), {row})

    def test_a_chamfer_on_a_sharp_edge_fails(self):
        good = built('JZB12-15')
        bore, outer = good[0][1], good[2][1]
        self.assertIn('sharp edge, far end of the bore, radial', failed('JZB12-15', [*good[:5], (15, bore + .2), (14.8, bore)]))
        self.assertIn('sharp edge, first end outside, radial', failed('JZB12-15', [*good[:2], (0, outer - .2), (.2, outer), *good[3:]]))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_bore_with_every_printed_length(self):
        for typ in DESIGNS:
            for d in (*PRINTED, 7, 60):
                for length in (2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 35, 40, 50):
                    code = f'{typ}{d}-{length}'
                    self.assertEqual(self.same(code)[1] is None, (d, length) in offered(typ), code)

    def test_the_contradictory_length_is_refused_for_the_straight_type_only(self):
        self.assertIn('the page contradicts itself', self.same('JZB22-25')[1])
        self.assertIn('L 25 mm is not offered for JZF22', self.same('JZF22-25')[1])

    def test_a_length_of_the_other_type_is_named(self):
        for code, other in (('JZF5-8', 'JZB5-8'), ('JZB6-3', 'JZF6-3'), ('JZF6-4', 'JZB6-4'), ('JZB20-12', 'JZF20-12')):
            self.assertTrue(self.same(code)[1].endswith(f'; {other} is listed'), code)

    def test_one_spelling_per_part(self):
        for code in ('jzf12-15', 'JZF-12-15', 'JZF 12-15'):
            self.assertEqual(self.same(code), ('JZF12-15', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 7)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(463)
        for _ in range(500):
            code = (rng.choice(['JZB', 'JZF', 'JZ', 'jzf']) + rng.choice(['', '', '-', ' ', '--']) + rng.choice([*cat.SIZES, '7', '05', '100'])
                    + rng.choice(['-', '-', '', '--']) + rng.choice(['3', '5', '8', '10', '15', '15.0', '08', '30', '', '.5']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-0B.8') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs[1] and theirs[1].startswith('`') or theirs == (None, 'no template'):       # SolidCraft's own words
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('JZB3-3', 'JZF50-50'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in DESIGNS.values():
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipes_and_readers_are_sound(self):
        for design in DESIGNS.values():
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [])


if __name__ == '__main__':
    unittest.main()

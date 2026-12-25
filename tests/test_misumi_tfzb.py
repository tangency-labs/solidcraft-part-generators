"""MISUMI oil-free PTFE bushings: the printed values, the check, the recipe rows and the two code readers."""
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

ID = 'misumi.tfzb.ptfe-bushing'
GEN = next(g for g in registry.generators() if g.id == ID)
DESIGNS = {'TFZB': 'tfzb-straight', 'TFZF': 'tfzb-shoulder'}
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
COMMANDS = {typ: recipe_features.load(GEN.dir / 'parametric' / name) for typ, name in DESIGNS.items()}

# 2019 US p.464, typed from the page: d -> limits of d, D, limits of D, F, T, a, L.
PRINTED = {3: (.129, .179, 6, .04, .09, 9, 1.5, .3, (3, 5)), 4: (.129, .179, 7, .04, .09, 9, 1.5, .3, (3, 5, 8)),
           5: (.129, .179, 8, .04, .09, 11, 1.5, .3, (5, 8, 10)), 6: (.132, .182, 9, .04, .09, 12, 1.5, .3, (5, 8, 10)),
           8: (.147, .197, 12, .05, .1, 16, 2, .5, (8, 10, 12, 15)), 10: (.16, .21, 14, .05, .1, 18, 2, .5, (8, 10, 12, 15)),
           12: (.162, .212, 16, .05, .1, 20, 2, .5, (10, 12, 15, 20)), 16: (.169, .239, 22, .05, .1, 28, 3, .5, (12, 15, 20, 25)),
           20: (.183, .303, 26, .06, .11, 32, 3, .8, (15, 20, 25, 30))}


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
    typ = code[:4]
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


def shaped(bore, outer, length, a, flange=None, thick=0):
    """A bushing with these radii, written without the recipe."""
    first = [(0, flange), (thick, flange), (thick, outer)] if flange else [(0, outer - a), (a, outer)]
    end = thick + length
    return [(a, bore), (0, bore + a), *first, (end - a, outer), (end, outer - a), (end, bore + a), (end - a, bore)]


class Printed(unittest.TestCase):
    def test_every_row(self):
        keys = ('inner_lower', 'inner_upper', 'outer_d', 'outer_lower', 'outer_upper', 'flange_d', 'flange_t', 'chamfer')
        self.assertEqual({r['key']: (*(r[k] for k in keys), tuple(map(int, r['lengths'].split('|')))) for r in cat.SIZES.values()}, PRINTED)

    def test_the_length_limits(self):
        self.assertEqual(GEN.parse('TFZB8-8').length_limits, (7.8, 8))
        self.assertEqual(GEN.parse('TFZB8-10').length_limits, (9.75, 10))
        self.assertEqual(GEN.parse('TFZF8-8').length_limits, (7.8, 8))
        self.assertIsNone(GEN.parse('TFZF8-10').length_limits)              # the note under TFZF stops at L 8

    def test_codes_txt_holds_every_offered_code(self):
        offered = {f'{t}{d}-{l}' for t in DESIGNS for d, row in PRINTED.items() for l in row[-1]}
        self.assertEqual({line.code for line in GEN.codes() if line.valid}, offered)
        self.assertIn(f'{len(offered)} codes', (GEN.dir / 'README.md').read_text())


class Shape(unittest.TestCase):
    def test_every_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code), set())

    def test_the_recipe_draws_the_printed_shape(self):
        for typ in DESIGNS:
            for d, (low, high, outer, o_low, o_high, flange, thick, a, lengths) in PRINTED.items():
                want = shaped((d + (low + high) / 2) / 2, (outer + (o_low + o_high) / 2) / 2, lengths[0], a,
                              flange / 2 if typ == 'TFZF' else None, thick if typ == 'TFZF' else 0)
                for got, point in zip(built(f'{typ}{d}-{lengths[0]}'), want, strict=True):
                    self.assertAlmostEqual(got[0], point[0], msg=(typ, d))
                    self.assertAlmostEqual(got[1], point[1], msg=(typ, d))

    def test_the_nominal_diameters_are_outside_their_limits(self):
        bad = failed('TFZB12-15', shaped(6, 8, 15, .5))
        self.assertLessEqual({'d bore, before press-fit', 'D outside diameter'}, bad)

    def test_a_length_that_includes_the_shoulder_fails(self):
        self.assertIn('L length, without the shoulder', failed('TFZF12-15', shaped(6.0935, 8.0375, 13, .5, 10, 2)))
        self.assertIn('L length, without the shoulder', failed('TFZF8-8', shaped(4.086, 6.0375, 6, .5, 8, 2)))

    def test_a_shoulder_at_the_far_end_fails(self):
        turned = [(17 - x, r) for x, r in built('TFZF12-15')]
        self.assertIn('shoulder at the first end, with sharp edges', failed('TFZF12-15', turned))

    def test_swapped_shoulder_letters_fail(self):
        bad = failed('TFZF12-15', shaped(6.0935, 8.0375, 15, .5, 9, 2.5))
        self.assertLessEqual({'F shoulder diameter', 'T thickness of the shoulder'}, bad)

    def test_every_chamfer_has_its_own_rows(self):
        good = built('TFZB12-15')                    # bore, first face x2, outside x2, far face x2, bore
        for index, axis, by, row in ((1, 1, .1, 'first end, bore, radial'), (0, 0, .1, 'first end, bore, axial'),
                                     (2, 1, -.1, 'first end, outside, radial'), (3, 0, .1, 'first end, outside, axial'),
                                     (4, 0, -.1, 'far end, outside, axial'), (5, 1, -.1, 'far end, outside, radial'),
                                     (6, 1, .1, 'far end, bore, radial'), (7, 0, -.1, 'far end, bore, axial')):
            profile = [list(p) for p in good]
            profile[index][axis] += by
            with self.subTest(row=row):
                self.assertEqual(failed('TFZB12-15', [tuple(p) for p in profile]), {f'a chamfer, {row} leg'})


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_bore_with_every_printed_length(self):
        for typ in DESIGNS:
            for d in (*PRINTED, 7, 25):
                for length in (3, 5, 8, 10, 12, 15, 20, 25, 30, 35):
                    code = f'{typ}{d}-{length}'
                    self.assertEqual(self.same(code)[1] is None, d in PRINTED and length in PRINTED[d][-1], code)

    def test_one_spelling_per_part(self):
        for code in ('tfzf12-15', 'TFZF-12-15', 'TFZF 12-15'):
            self.assertEqual(self.same(code), ('TFZF12-15', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 7)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(464)
        for _ in range(500):
            code = (rng.choice(['TFZB', 'TFZF', 'TFZ', 'tfzf']) + rng.choice(['', '', '-', ' ', '--']) + rng.choice([*cat.SIZES, '7', '05', '100'])
                    + rng.choice(['-', '-', '', '--']) + rng.choice(['3', '5', '8', '10', '15', '15.0', '08', '30', '', '.5']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-0B.8') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs[1] and theirs[1].startswith('`') or theirs == (None, 'no template'):       # SolidCraft's own words
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('TFZB3-3', 'TFZF20-30'):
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

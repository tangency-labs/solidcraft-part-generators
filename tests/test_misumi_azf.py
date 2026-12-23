"""MISUMI counterbored bumpers and their collars: the printed values, the check on the recipe's own profile, and the two code readers."""
import csv
import json
import math
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from calculated_replies import Calculated
from proof_moves import letters, outside
from runtime import recipe_static, registry, rhai_static
from runtime.table import read_csv
from tests import rhai_reader

ID = 'misumi.azf.counterbored-bumper'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
FOOT = 'AZFS-D22-V5-H10-G10-L38-N'

# 2019 US p.2580 and p.2581, typed from the page: D range -> step, V range, smallest H, L range.
BANDS = {(8, 15): (1, (2, 10), 3, (6, 80)), (16, 30): (1, (2, 16), 3, (6, 80)), (31, 45): (1, (5, 25), 5, (10, 150)),
         (46, 60): (1, (5, 30), 5, (25, 150)), (61, 80): (1, (5, 70), 5, (25, 200)), (85, 100): (5, (5, 70), 5, (25, 200))}
TYPES = {'AZFS': 'A95', 'AZFH': 'A90', 'AZFM': 'A70', 'AZFL': 'A50', 'AZFY': 'A30', 'AZFHE': 'A90', 'AZFME': 'A70', 'AZFLE': 'A50',
         'AZFAN': 'A70', 'AZAH': 'A90', 'AZAM': 'A70', 'ZVULFH': 'A92', 'ZVULFM': 'A68', 'AZEFH': 'A90', 'AZEFM': 'A70', 'AZFHH': 'A90'}
COLORED = {'AZFS', 'AZFH', 'AZFM', 'AZFL', 'AZFY', 'AZAH', 'AZAM'}
# No. -> d, D, H, T, L, h
COLLARS = {'3': (3.5, 5.5, 5, 2, 7, 7.5), '4': (4.5, 6.5, 5, 2, 7, 8.5), '4A': (4.5, 6.5, 7, 2, 9, 8.5), '5': (5.5, 8, 7, 2, 9, 10),
           '6': (6.6, 9, 8, 2, 10, 12), '8': (9, 11.5, 8, 2, 10, 14.5), '8A': (9, 11.5, 6, 2, 8, 14.5), '10': (11, 14, 10, 3, 13, 17)}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READERS[design].parse(code)[0]['properties']['part_number'], None


def recipe(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def built(code):
    """The recipe's own closed profile (x, radius), with the row and the parameters the reader gives for `code`."""
    design = rhai_reader.read(GEN.dir, code)[0]
    reply = READERS[design].parse(code)[0]
    adds = [c['params'] for c in recipe(design) if c['command'] == 'parameters.add']
    values = {p['name']: p['expression'] for p in adds}
    row = next(c['params'] for c in recipe(design) if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items()})
    values.update(reply['parameters'])
    numbers = {p['name']: float(values[p['name']]) for p in adds if p['unit'] == 'mm'}
    points = next(c['params'] for c in recipe(design) if c['command'] == 'sketch.line')['points']
    at = lambda v: float(v) if not isinstance(v, str) else eval(v, {'__builtins__': {}}, numbers)
    return [(at(x), at(r)) for x, r in points]


def replies(profile):
    """inspect.measure, model.faces and model.edges of the closed profile revolved about X."""
    solid, volume = Calculated(), 0
    pairs = list(zip(profile, profile[1:] + profile[:1]))
    for (x0, r0), (x1, r1) in pairs:
        volume += math.pi / 3 * (x1 - x0) * (r0 * r0 + r0 * r1 + r1 * r1)
        if r0 == r1:
            solid.wall(0, (0, 0, 0), r0, x0, x1)
        elif x0 == x1:
            solid.plane(0, 1, x0, 0, 0)
        else:
            solid.cone(0, (0, 0, 0), x0, x1)
    for x, r in profile:
        solid.circle(0, (0, 0, 0), r, x)
    xs, outer = [x for x, _ in profile], max(r for _, r in profile)
    body = {'closed': True, 'volume_mm3': abs(volume), 'bbox': {'min': [min(xs), -outer, -outer], 'max': [max(xs), outer, outer]}}
    return {'bodies': [body]}, solid.faces, solid.edges


def failed(code, profile=None):
    return {r[1] for r in checker.evaluate(GEN.parse(code), *replies(profile or built(code))).rows if not r[0]}


def bumper(d, v, h, cb, l):
    return [(0, v / 2), (0, d / 2), (l, d / 2), (l, cb / 2), (h, cb / 2), (h, v / 2)]


def collar(d, D, H, T, L, h):
    return [(0, d / 2), (0, h / 2), (T, h / 2), (T, D / 2), (T + H, D / 2), (T + H, d / 2)]


def mirrored(profile):
    end = max(x for x, _ in profile)
    return [(end - x, r) for x, r in profile]


class Printed(unittest.TestCase):
    def test_ranges(self):
        self.assertEqual({(b['d_min'], b['d_max']): (b['d_step'], (b['v_min'], b['v_max']), b['h_min'], (b['l_min'], b['l_max']))
                          for b in cat.BANDS.values()}, BANDS)
        self.assertEqual(cat.LIMITS, {'g_min': 3, 'g_max': 90, 'shallow_max': 30, 'wall_shallow': 4, 'wall_deep': 6, 'narrow_v': 2, 'narrow_h_max': 50})

    def test_types(self):
        self.assertEqual({k: t['hardness'] for k, t in cat.TYPES.items()}, {k: 'Shore ' + a for k, a in TYPES.items()})
        self.assertEqual({k for k, t in cat.TYPES.items() if t['color_field'] == 'yes'}, COLORED)
        self.assertEqual({k: r['name'] for k, r in cat.COLORS.items()}, {'N': 'natural color', 'B': 'black'})
        for typ, kind in cat.TYPES.items():
            base = kind['material'].split()[0]
            want = {'AZFS': 'ether', 'AZFH': 'ether', 'AZAH': 'ether', 'AZFM': 'ester', 'AZFL': 'ester', 'AZFY': 'ester', 'AZAM': 'ester',
                    'AZFHE': 'antistatic', 'AZFME': 'antistatic', 'AZFLE': 'antistatic', 'AZFAN': 'low', 'ZVULFH': 'super', 'ZVULFM': 'super',
                    'AZEFH': 'abrasion', 'AZEFM': 'abrasion', 'AZFHH': 'heat'}[typ]
            self.assertEqual(base, want, typ)
            self.assertEqual((kind['d_max'], kind['l_max']), (80, 50) if typ.startswith('ZVUL') else (100, 200), typ)
            self.assertEqual(kind['page'], 2581 if typ.startswith(('ZVUL', 'AZE')) or typ == 'AZFHH' else 2580)
            self.assertEqual(kind['grade'], 'resistant' if kind['page'] == 2581 else 'precision' if typ.startswith('AZA') else 'standard')

    def test_tolerances(self):
        standard = {'D': {8: .2, 50: .2, 51: .3, 60: .3, 61: .5, 100: .5}, 'V': {2: .2, 30: .2, 31: .3, 70: .3},
                    'G': {3: .2, 30: .2, 31: .3, 90: .3}, 'H': {3: .2, 30: .2, 31: .5, 90: .5, 91: .5, 199: .5}}
        precision = {'D': {8: .1, 100: .1}, 'V': {2: .15, 50: .15, 51: .15, 70: .15}, 'G': {3: .1, 50: .1, 51: .15, 90: .15},
                     'H': {3: .1, 50: .1, 51: .15, 199: .15}}
        for grade, table in (('standard', standard), ('resistant', standard), ('precision', precision)):
            for letter, values in table.items():
                for value, band in values.items():
                    self.assertEqual(cat.printed_limits(grade, letter, value), (value - band, value + band), (grade, letter, value))
        for grade, value, upper in (('standard', 6, .5), ('resistant', 200, .5), ('precision', 100, .2), ('precision', 101, .3), ('precision', 200, .3)):
            self.assertEqual(cat.printed_limits(grade, 'L', value), (value, value + upper))
        self.assertEqual({k: (r['upper'], r['lower']) for k, r in cat.COLLAR_TOLERANCES.items()}, {'D': (0, -.2), 'H': (.2, 0)})

    def test_collars(self):
        self.assertEqual({k: tuple(r[c] for c in 'dDHTLh') for k, r in cat.COLLARS.items()}, COLLARS)
        for d, D, H, T, L, h in COLLARS.values():
            self.assertEqual(T + H, L)
            self.assertTrue(d < D < h)
        self.assertEqual({k: r['types'] for k, r in cat.COLLARS.items()}, {k: 'AZC' if k == '10' else 'AZC|AZM|AZS' for k in COLLARS})
        self.assertEqual({k: (r['material'], r['surface']) for k, r in cat.COLLAR_TYPES.items()},
                         {'AZC': ('1045 carbon steel or equivalent', 'black oxide'), 'AZS': ('304 stainless steel', 'none printed'),
                          'AZM': ('1045 carbon steel or equivalent', 'electroless nickel plating')})

    def test_every_data_row_is_cited(self):
        for path in (GEN.dir / 'data').glob('*.csv'):
            for row in read_csv(path):
                self.assertTrue(row['source'] == 'S1' and row['page'] and row['status'], (path.name, row))


class Shape(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                self.assertEqual(failed(line.code), set(), line.code)

    def test_the_recipe_draws_the_printed_features(self):
        """H is measured from the V end: the counterbore is L - H = 28 deep, not 10."""
        self.assertEqual(built(FOOT), bumper(22, 5, 10, 10, 38))
        for number, sizes in COLLARS.items():
            self.assertEqual(built('AZC' + number), collar(*sizes), number)

    def test_every_row_is_a_sellable_part(self):
        for c in recipe('bumper'):
            if c['command'] == 'config.row':
                v = {k[6:]: int(x) for k, x in c['params']['values'].items()}
                code = f"AZFS-D{v['outer_d']}-V{v['hole_d']}-H{v['floor_t']}-G{v['counterbore_d']}-L{v['total_l']}-N"
                self.assertEqual(python(code), (code, None))
                self.assertEqual(GEN.parse(code).band, c['params']['name'])

    def test_a_bumper_with_swapped_letters_fails(self):
        for code, sizes in ((FOOT, (22, 5, 10, 10, 38)), ('AZFHE-D100-V6-H199-G7-L200', (100, 6, 199, 7, 200))):
            d, v, h, cb, l = sizes
            self.assertEqual(failed(code, bumper(*sizes)), set())
            depth = failed(code, bumper(d, v, l - h, cb, l))                   # H read as the depth of the counterbore
            self.assertIn('H from the V end to the counterbore floor', depth)
            bores = failed(code, bumper(d, cb, h, v, l))                       # V and G swapped
            self.assertLessEqual({'V hole, open at x = 0', 'G counterbore, open at x = L'}, bores)

    def test_a_mirrored_part_fails(self):
        wrong = failed(FOOT, mirrored(built(FOOT)))
        self.assertLessEqual({'V hole, open at x = 0', 'G counterbore, open at x = L', 'H from the V end to the counterbore floor'}, wrong)
        self.assertNotIn('volume of the nominal shape', wrong)
        middle = 'AZFS-D22-V5-H19-G10-L38-N'                                   # H = L - H: only the ends tell the two apart
        self.assertEqual(failed(middle, mirrored(built(middle))), {'V hole, open at x = 0', 'G counterbore, open at x = L'})
        wrong = failed('AZC4A', mirrored(built('AZC4A')))
        self.assertLessEqual({'h flange diameter, at x = 0', 'D sleeve diameter, at x = L', 'T flange thickness, from x = 0'}, wrong)
        self.assertNotIn('volume of the nominal shape', wrong)

    def test_a_collar_with_swapped_letters_fails(self):
        for number, (d, D, H, T, L, h) in COLLARS.items():
            code = 'AZC' + number
            self.assertIn('h flange diameter, at x = 0', failed(code, collar(d, h, H, T, L, D)))
            self.assertLessEqual({'T flange thickness, from x = 0', 'H sleeve length without the flange'}, failed(code, collar(d, D, T, H, L, h)))
            self.assertIn('L total length', failed(code, collar(d, D, L, T, L, h)))       # L taken as the sleeve
            self.assertIn('d bore, sleeve end', failed(code, collar(D - .1, D, H, T, L, h)))

    def test_every_moved_point_fails(self):
        for code in (FOOT, 'AZC4A', 'AZS8A'):
            good = built(code)
            for at in range(len(good)):
                for axis in (0, 1):
                    for by in (-.05, .05):
                        points = [list(p) for p in good]
                        points[at][axis] += by
                        self.assertTrue(failed(code, [tuple(p) for p in points]), (code, at, axis, by))

    def test_a_broken_edge_or_a_plain_hole_fails(self):
        good = built(FOOT)
        self.assertTrue(failed(FOOT, good[:1] + [(0, 10.5), (.5, 11)] + good[2:]))
        self.assertTrue(failed(FOOT, [(0, 2.5), (0, 11), (38, 11), (38, 2.5)]))
        self.assertTrue(failed(FOOT, [(x + 1, r) for x, r in good]))
        self.assertTrue(checker.evaluate(GEN.parse(FOOT), {'bodies': []}, [], []).rows)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        for code in (FOOT, 'ZVULFH-D22-V5-H10-G10-L38', 'AZC4A'):
            self.assertEqual(self.same(code), (code, None))

    def test_one_spelling_per_part(self):
        self.assertEqual(self.same(FOOT.lower()), (FOOT, None))
        for code in ('azc4a', 'AZC-4A', 'AZC 4A'):
            self.assertEqual(self.same(code), ('AZC4A', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 30)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            self.assertEqual(self.same(code), (None, message))

    def test_every_diameter_with_the_ends_of_its_ranges(self):
        """Offered exactly inside the typed table, in both readers. V 2 and H are kept clear of the other limits."""
        for d in range(5, 106):
            band = next((b for (low, high), b in BANDS.items() if low <= d <= high and (d - low) % b[0] == 0), None)
            _, (v0, v1), h0, (l0, l1) = band or (1, (2, 10), 3, (6, 80))
            wide = min(v1, d - 5)                                              # the widest hole that leaves room for a counterbore
            for v, h, cb, l, ok in ((v0, h0, v0 + 1, l0, True), (v0 - 1, h0, v0 + 1, l0, False), (v0, h0 - 1, v0 + 1, l0, False),
                                    (v0, h0, v0 + 1, l0 - 1, False), (wide, l1 - 1, wide + 1, l1, wide > 2), (wide, l1, wide + 1, l1, False),
                                    (v1 + 1, l1 - 1, v1 + 2, l1, False), (wide, l1 - 1, wide + 1, l1 + 1, False)):
                code = f'AZFME-D{d}-V{v}-H{h}-G{cb}-L{l}'
                got = self.same(code)
                self.assertEqual(got[1] is None, bool(band) and ok, got)

    def test_the_wall_changes_at_30_mm(self):
        for h, widest in ((10, 26), (9, 24)):                                  # L - H is 30, then 31
            for cb in (widest, widest + 1):
                self.assertEqual(self.same(f'AZEFH-D30-V6-H{h}-G{cb}-L40')[1] is None, cb == widest)

    def test_the_narrow_hole_limits_h(self):
        self.assertIsNone(self.same('AZEFH-D20-V2-H50-G5-L60')[1])
        self.assertIsNotNone(self.same('AZEFH-D20-V2-H51-G5-L60')[1])
        self.assertIsNone(self.same('AZEFH-D20-V3-H51-G5-L60')[1])

    def test_vulkollan_ends_at_d_80_and_l_50(self):
        for typ in TYPES:
            tail = '-N' if typ in COLORED else ''
            for size, ok in (('D80-V6-H10-G12-L50', True), ('D85-V6-H10-G12-L50', False), ('D80-V6-H10-G12-L51', False)):
                self.assertEqual(self.same(f'{typ}-{size}{tail}')[1] is None, ok or not typ.startswith('ZVUL'), (typ, size))

    def test_the_color_letter(self):
        size = '-D22-V5-H10-G10-L38'
        for typ in TYPES:
            for tail in ('', '-N', '-B', '-G'):
                got = self.same(typ + size + tail)
                self.assertEqual(got[1] is None, tail in ('-N', '-B') if typ in COLORED else tail == '', got)
                if got[1]:
                    self.assertIn(typ + size + ('-N' if typ in COLORED else ' (2019'), got[1])     # the refusal names the right code

    def test_every_collar_number(self):
        for typ in ('AZC', 'AZM', 'AZS'):
            for number in [str(n) for n in range(0, 21)] + ['3A', '4A', '4B', '5A', '6A', '8A', '10A', '04']:
                code = typ + number
                ok = number in COLLARS and (typ == 'AZC' or number != '10')
                self.assertEqual(self.same(code)[1] is None, ok, code)

    def test_a_missing_hyphen_names_the_code(self):
        for code in (FOOT, 'AZFHE-D30-V16-H5-G26-L6', 'ZVULFH-D22-V5-H10-G10-L38'):
            for at in [i for i, letter in enumerate(code) if letter == '-']:
                loose = code[:at] + code[at + 1:]
                self.assertEqual(self.same(loose), (None, f'{loose}: did you mean {code}?'))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2580)
        valid = [l.code for l in GEN.codes() if l.valid]
        for _ in range(900):
            code = rng.choice(valid)
            for _ in range(rng.randint(1, 2)):
                at = rng.randrange(len(code))
                code = rng.choice([code[:at] + code[at + 1:], code[:at] + rng.choice('-DVHGLNBAE0.72 _') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in (FOOT, 'AZAM-D30-V6-H8-G12-L20-B', 'AZS8A'):
            self.assertEqual(registry.find(code).id, ID)

    def test_the_claimed_patterns_follow_the_types(self):
        matches = {m['id']: m for m in GEN.manifest['declares']['matches']}
        for typ in TYPES:
            size = '-D22-V5-H10-G10-L38'
            self.assertTrue(re.match(matches['bumper']['pattern'], typ + size, re.I) if typ not in COLORED
                            else re.match(matches['bumper-colored']['pattern'], typ + size + '-N', re.I), typ)
        for match in matches.values():
            for code in match['examples']:
                self.assertTrue(re.match(match['pattern'], code, re.I))
                self.assertEqual(self.same(code), (code, None))
            for code in match['negative_examples']:
                self.assertIsNone(re.match(match['pattern'], code, re.I), code)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in READERS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / f'parametric/{design}/tables/{name}').open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipes_and_readers_are_sound(self):
        self.assertEqual(set(READERS), {'bumper', 'collar'})
        for design in READERS:
            folder = GEN.dir / 'parametric' / design
            self.assertEqual(recipe_static.check(folder), [])
            self.assertEqual(rhai_static.check((folder / 'generator.rhai').read_text()), [], design)
            self.assertNotIn('g', [c['params']['name'] for c in recipe(design) if c['command'] == 'parameters.add'])

    def test_the_reader_stays_inside_the_script_limits(self):
        reader = READERS['bumper']
        for code in ('ZVULFH-D100-V70-H100-G90-L130N', FOOT.replace('L38-', 'L38'), 'AZFHE-D100-V70-H100-G90L130'):
            reader.parse(code)
            self.assertLess(reader.operations, 50_000, code)

    def test_a_design_reads_back_as_its_code(self):
        """fields() gives the values resolve() stored, so an edited part keeps its code."""
        for code in (FOOT, 'AZFHE-D30-V16-H5-G26-L6', 'AZC4A'):
            reader = READERS[rhai_reader.read(GEN.dir, code)[0]]
            reply = reader.parse(code)[0]
            again = reader.call('fields', reply['configuration'], reply['parameters'])
            self.assertEqual(reader.templates.print({k: v for k, v in again.items() if v is not None}, 0), code)

    def test_the_proof_has_a_line_for_every_letter(self):
        proof = GEN.module('proof')

        def build(code, profile=None):
            _, faces, edges = replies(profile or built(code))
            return {'faces': {'faces': faces}, 'edges': {'edges': edges}}
        for code, want in ((FOOT, set('DGVHL')), ('ZVULFH-D22-V5-H10-G10-L38', set('DGVHL')), ('AZC4A', set('dDHTLh'))):
            self.assertEqual(letters(proof, code, build(code)), want)
            self.assertEqual(outside(proof, code, build(code)), [])
            self.assertTrue(outside(proof, code, build(code, mirrored(built(code)))))
            self.assertTrue(proof.drawing(code)['schematic'])


if __name__ == '__main__':
    unittest.main()

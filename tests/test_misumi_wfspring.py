"""MISUMI WF, WL, WT and WM round wire springs: the printed values, the two code readers, the recipe rows and the check."""
import json
import math
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.wfspring.round-wire-spring'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
DESIGN = GEN.dir / 'parametric/wfspring-coil'
READER = rhai_reader.readers(GEN.dir)['wfspring-coil']
VALID = [line.code for line in GEN.codes() if line.valid]

# Spring constant in N/mm of each type: up to D 4, D 5 to 16, D 18 and more (p.2530 and p.2532, the same table); WL with D 2 has its own.
CONSTANT = {'WF': (0.5, 0.5, 1.0), 'WL': (1.0, 1.0, 2.9), 'WT': (1.5, 2.0, 3.9), 'WM': (2.0, 2.9, 4.9)}
# Allowable deflection in percent of L, and the lengths in parentheses with their own percentage (footnotes of p.2532 and p.2533).
PERCENT = {'WF': 45, 'WL': 40, 'WT': 40, 'WM': 35}
PAREN = {'WM3-25': 30, 'WM3-30': 30, 'WM4-40': 30, 'WM5-50': 30, 'WM5-55': 30, 'WM5-60': 30, 'WM5-65': 27, 'WM5-70': 28,
         'WM6-60': 30, 'WM6-65': 29, 'WM6-70': 28, 'WM6-80': 28,
         **{f'WT5-{n}': 35 for n in (40, 45, 50, 55, 60, 65, 70)}, **{f'WT6-{n}': 35 for n in (55, 60, 65, 70, 80)}}


def constant(typ, d):
    if (typ, d) == ('WL', 2):
        return 0.5
    return CONSTANT[typ][0 if d <= 4 else 1 if d <= 16 else 2]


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


def built(code, *, turns=None, outer=None, wire=None, length=None, hand=1, swap=False):
    """What SolidCraft reports for an open coil of these values: by default the ones of `code`."""
    p = GEN.parse(code)
    turns, outer, wire, length = turns or p.turns, outer or p.outer_d, wire or p.wire_d, length or p.length
    if swap:
        outer, wire = wire, outer
    mean, angle, area = (outer - wire) / 2, 2 * math.pi * (turns % 1), math.pi * wire ** 2 / 4
    ends = [{'surface_type': 'plane', 'centroid': [mean, 0.0, wire / 2], 'plane_normal': [0.0, -hand, 0.0]},
            {'surface_type': 'plane', 'centroid': [mean * math.cos(angle), hand * mean * math.sin(angle), length - wire / 2],
             'plane_normal': [-math.sin(angle), hand * math.cos(angle), 0.0]}]
    body = {'closed': True, 'volume_mm3': area * 2 * math.pi * abs(mean) * turns,
            'bbox': {'min': [-outer / 2, -outer / 2, 0.0], 'max': [outer / 2, outer / 2, length]}}
    return {'bodies': [body]}, [{'surface_type': 'nurbs', 'plane_normal': None}, *ends]


def rows(code, **changed):
    return checker.evaluate(GEN.parse(code), *built(code, **changed)).rows


def failed(code, **changed):
    return {r[1] for r in rows(code, **changed) if not r[0]}


class Printed(unittest.TestCase):
    def test_every_block_has_its_printed_rows(self):
        blocks = {}
        for r in cat.SIZES.values():
            blocks.setdefault(r['type'], {}).setdefault(r['D'], []).append(r['L'])
        counts = {typ: {d: len(lengths) for d, lengths in block.items()} for typ, block in blocks.items()}
        self.assertEqual(counts, {
            'WF': {3: 8, 4: 14, 5: 14, 6: 15, 8: 14, 10: 14, 12: 14, 13: 15, 14: 14, 16: 14, 18: 12, 20: 12, 22: 12, 27: 10},
            'WL': {2: 6, 3: 8, 4: 12, 5: 14, 6: 15, 8: 14, 10: 14, 12: 14, 13: 15, 14: 14, 16: 14, 18: 14, 20: 14, 22: 14, 27: 12},
            'WT': {3: 5, 4: 8, 5: 14, 6: 15, 8: 14, 10: 14, 13: 13, 16: 13, 18: 12, 22: 12, 27: 10},
            'WM': {3: 6, 4: 8, 5: 14, 6: 15, 8: 14, 10: 14, 12: 14, 13: 15, 14: 14, 16: 14, 18: 14, 20: 14, 22: 14, 27: 12}})
        self.assertTrue(all(lengths == sorted(lengths) for block in blocks.values() for lengths in block.values()))

    def test_every_size_is_possible(self):
        for key, r in cat.SIZES.items():
            with self.subTest(key=key):
                self.assertEqual(key, f"{r['type']}{r['D']}-{r['L']}")
                self.assertLessEqual(r['solid'], r['L'] - r['deflection'])
                self.assertGreater(r['D'], 4 * r['d'])
                turns = GEN.parse(key).turns
                self.assertGreater(turns, 1)
                self.assertGreater((r['L'] - r['d']) / turns, 1.4 * r['d'])          # the drawn coils do not touch

    def test_loads_follow_the_spring_constant_table(self):
        """This also ties the block with the blank D cell (WL, D 5) and every other block to its D group."""
        for key, r in cat.SIZES.items():
            self.assertAlmostEqual(r['load'] / r['deflection'] / constant(r['type'], r['D']), 1, delta=.16, msg=key)

    def test_deflection_follows_the_percentage_of_the_size(self):
        self.assertEqual({k for k, r in cat.SIZES.items() if r['mark'] == 'paren'}, set(PAREN))
        self.assertEqual(cat.SIZES['WM6-70']['deflection'], 20)      # printed so, with 28 % (19.6 mm) in the footnote
        for key, r in cat.SIZES.items():
            if key == 'WM6-70':
                continue
            self.assertAlmostEqual(r['deflection'], r['L'] * PAREN.get(key, PERCENT[r['type']]) / 100, delta=.3, msg=key)

    def test_marks_are_the_printed_cells(self):
        for key, r in cat.SIZES.items():
            want = {'star': f"{r['L']}*", 'paren': f"({r['L']})", 'none': str(r['L'])}[r['mark']]
            self.assertEqual(str(r['L_printed']), want, key)
        self.assertEqual({k for k, r in cat.SIZES.items() if r['mark'] == 'star' and r['L'] > 40}, {'WF4-65', 'WF4-70'})
        self.assertFalse([k for k, r in cat.SIZES.items() if r['mark'] == 'star' and r['D'] > 6])

    def test_pinned_rows(self):
        for key, want in {'WL2-5': (0.2, 1.7, 'star'), 'WL5-5': (0.4, 2.3, 'star'), 'WL5-70': (0.75, 32.3, 'none'),
                          'WL27-100': (2.8, 46.7, 'none'), 'WF3-5': (0.26, 2, 'star'), 'WF13-60': (1.1, 22, 'none'),
                          'WF5-40': (0.55, 20.4, 'none'), 'WM5-50': (0.9, 23.8, 'paren'), 'WM27-100': (3.0, 43.5, 'none'),
                          'WT3-5': (0.3, 1.73, 'star'), 'WT13-60': (1.3, 15.6, 'none'), 'WT6-80': (1, 43, 'paren')}.items():
            r = cat.SIZES[key]
            self.assertEqual((r['d'], r['solid'], r['mark']), want, key)

    def test_printed_tolerances(self):
        self.assertEqual(cat.RULES, {'od_minus_small': 0.5, 'od_minus_large': 0.8, 'od_small_max': 10, 'l_tol_short': 1.5, 'l_short_max': 50})
        self.assertEqual({k: r['l_tol_long'] for k, r in cat.TYPES.items()}, {'WF': 2.5, 'WL': 2.5, 'WT': 2, 'WM': 2})


class Codes(unittest.TestCase):
    def same(self, code):
        a, b = python(code), solidcraft(code)
        self.assertEqual(a, b, code)
        return a

    def test_every_size_reads_the_same(self):
        for key in cat.SIZES:
            self.assertEqual(self.same(key), (key, None))

    def test_refusals_in_codes_txt_state_their_reason(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertGreater(len(lines), 10)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_a_diameter_that_is_not_offered(self):
        for d in (12, 14, 20):                                       # printed below the spring constant table
            message = self.same(f'WT{d}-40')[1]
            self.assertIn(f'D {d} mm is not offered as WT (2019 US catalog p.2533); offered: 3, 4, 5, 6, 8, 10, 13, 16, 18, 22, 27', message)
            self.assertIn(f'this size in other types: WF{d}-40, WL{d}-40, WM{d}-40', message)
        for code in ('WF2-10', 'WT2-10', 'WM2-10'):                  # only WL has D 2
            self.assertIn('this size in other types: WL2-10', self.same(code)[1])
        self.assertNotIn('other types', self.same('WF11-40')[1])

    def test_a_length_that_is_not_listed(self):
        self.assertIn('L 100 mm is not listed for D 16 mm (2019 US catalog p.2530); listed: 15,', self.same('WL16-100')[1])
        self.assertTrue(self.same('WT13-90')[1].endswith('; this size in other types: WF13-90, WL13-90, WM13-90'))
        self.assertNotIn('other types', self.same('WF6-36')[1])
        for code in ('WF13-75', 'WL13-85', 'WM27-25', 'WT27-90'):
            self.assertIn('is not listed for D', self.same(code)[1], code)

    def test_spellings_and_suggestions(self):
        for code in ('wf13-60', 'WF 13-60', 'WF-13-60', 'wf_13-60'):
            self.assertEqual(self.same(code), ('WF13-60', None), code)
        self.assertIn('did you mean WF13-60?', self.same('WF1360')[1])
        self.assertIn('did you mean WL2-10?', self.same('WL210')[1])
        self.assertIn('LKC is not a printed option (2019 US catalog pp.2530 to 2533); without it: WF13-60', self.same('WF13-60-LKC')[1])
        for code in ('WF13-60-', 'WF013-60', 'WF13-060', 'WFX13-60', 'WF13.0-60', 'WF13', 'WF13-60-A-B'):
            self.assertIsNotNone(self.same(code)[1], code)

    def test_marks_are_not_part_of_the_code(self):
        for code in ('WL2-5*', 'WM3-(25)', 'WR13-60', 'WY10-20', 'WH8-20', 'WB8-20'):
            self.assertIsNotNone(python(code)[1], code)
            self.assertIsNotNone(solidcraft(code)[1], code)


class Design(unittest.TestCase):
    def test_recipe_rows_are_the_data(self):
        commands = json.loads((DESIGN / 'wfspring-coil.recipe.json').read_text())['commands']
        recipe = {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}
        self.assertEqual(set(recipe), set(cat.SIZES))
        for key, r in cat.SIZES.items():
            self.assertEqual({k: float(v) for k, v in recipe[key].items()},
                             {'param:outer_d': r['D'], 'param:length': r['L'], 'param:wire': r['d'], 'param:solid': r['solid'],
                              'param:end_wires': r['mark'] == 'star'}, key)
        written = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
        self.assertEqual((written['turns'], written['pitch']), ('solid/wire-end_wires', '(length-wire)/turns'))
        coil = next(c['params'] for c in commands if c['command'] == 'solid.coil')
        self.assertEqual((coil['diameter'], coil['section_size'], coil['section_position'], coil['base'], coil['body_name']),
                         ('outer_d', 'wire', 'inside', [0, 0, 'wire/2'], 'Main'))
        self.assertNotIn('clockwise', coil)

    def test_the_reader_passes_the_row(self):
        for key in VALID:
            result = READER.parse(key)[0]
            p, values = GEN.parse(key), result['parameters']
            self.assertEqual(result['configuration'], key)
            self.assertEqual((values['outer_d'], values['length'], values['wire'], values['solid']), (p.outer_d, p.length, p.wire_d, p.solid), key)
            self.assertAlmostEqual(values['solid'] / values['wire'] - values['end_wires'], p.turns, 9, key)

    def test_the_text_names_the_asterisk(self):
        text = {k: READER.parse(k)[0]['properties']['description'] for k in ('WT3-5', 'WL2-5', 'WF13-60', 'WM5-50')}
        self.assertIn('asterisk: both ends not ground.', text['WT3-5'])
        self.assertIn('asterisk: not explained.', text['WL2-5'])
        self.assertNotIn('asterisk', text['WF13-60'] + text['WM5-50'])

    def test_recipe_is_sound(self):
        self.assertEqual(recipe_static.check(DESIGN), [])


class Check(unittest.TestCase):
    def test_the_printed_values_pass(self):
        for key in cat.SIZES:
            self.assertEqual(failed(key), set(), key)

    def test_the_mirror_image_fails(self):
        for key in VALID:
            self.assertEqual(failed(key, hand=-1), {'hand of the coil'}, key)

    def test_wrong_letters_fail(self):
        for key in VALID:
            p = GEN.parse(key)
            self.assertIn('D outside diameter (X)', failed(key, swap=True), key)                          # D and d swapped
            self.assertIn('D outside diameter (X)', failed(key, outer=p.outer_d + 2 * p.wire_d), key)     # D read as the inside
            self.assertIn('L free length', failed(key, length=p.length - p.deflection), key)              # L read as the compressed length
            self.assertIn('L free length', failed(key, length=p.solid), key)

    def test_the_smallest_step_of_the_wire_fails_at_both_ends(self):
        for key in VALID:
            for off in (-.01, .01):
                self.assertEqual(failed(key, wire=GEN.parse(key).wire_d + off),
                                 {f'd wire diameter, {end} end, {way}' for end in ('lower', 'upper') for way in ('radially', 'axially')}, key)

    def test_appearance_is_never_a_pass(self):
        for key in ('WF13-60', 'WL2-5', 'WT5-40'):
            status = {r[1]: r[0] for r in rows(key)}
            for name in ('turns', 'hand of the coil', 'closed ends', 'spring constant, load, deflection, solid length'):
                self.assertEqual(status[name], 'GAP', name)
        measured, faces = built('WF13-60')
        measured['bodies'][0].pop('volume_mm3')
        self.assertIn('turns', {r[1] for r in checker.evaluate(GEN.parse('WF13-60'), measured, faces).rows if not r[0]})

    def test_a_broken_reply_fails(self):
        part = GEN.parse('WF13-60')
        measured, faces = built('WF13-60')
        bad = [r for r in checker.evaluate(part, {'bodies': []}, []).rows if not r[0]]
        self.assertGreater(len(bad), 8)
        self.assertIn('flat end faces', {r[1] for r in checker.evaluate(part, measured, faces[:-1]).rows if not r[0]})
        measured['bodies'][0]['closed'] = False
        self.assertIn('one closed body', {r[1] for r in checker.evaluate(part, measured, faces).rows if not r[0]})


if __name__ == '__main__':
    unittest.main()

"""MISUMI UL and UTT round wire springs: the printed values, the two code readers, the recipe rows and the check."""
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

ID = 'misumi.ul.round-wire-spring'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
DESIGN = GEN.dir / 'parametric/round-wire-spring'


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return rhai_reader.readers(GEN.dir)[design].parse(code)[0]['properties']['part_number'], None


def built(code, *, turns=None, outer=None, wire=None, length=None, hand=1):
    """What SolidCraft reports for an open coil of these values: by default the ones of `code`."""
    p = GEN.parse(code)
    turns, outer, wire, length = turns or p.turns, outer or p.outer_d, wire or p.wire_d, length or p.length
    mean, angle, area = (outer - wire) / 2, 2 * math.pi * (turns % 1), math.pi * wire ** 2 / 4
    ends = [{'centroid': [mean, 0.0, wire / 2], 'plane_normal': [0.0, -hand, 0.0]},
            {'centroid': [mean * math.cos(angle), hand * mean * math.sin(angle), length - wire / 2],
             'plane_normal': [-math.sin(angle), hand * math.cos(angle), 0.0]}]
    body = {'closed': True, 'volume_mm3': area * 2 * math.pi * mean * turns,
            'bbox': {'min': [-outer / 2, -outer / 2, 0.0], 'max': [outer / 2, outer / 2, length]}}
    return {'bodies': [body]}, [{'plane_normal': None}, *ends]


def failed(code, **changed):
    return {r[1] for r in checker.evaluate(GEN.parse(code), *built(code, **changed)).rows if not r[0]}


class Printed(unittest.TestCase):
    def test_every_size_is_possible(self):
        self.assertEqual({t: sum(r['type'] == t for r in cat.SIZES.values()) for t in ('UL', 'UTT')}, {'UL': 115, 'UTT': 85})
        for key, r in cat.SIZES.items():
            with self.subTest(key=key):
                self.assertLessEqual(r['solid'], r['L'] - r['deflection'])
                part = GEN.parse(key)
                self.assertGreater(part.turns, 1)
                self.assertGreater(part.pitch, part.wire_d)

    def test_loads_follow_the_printed_spring_constants(self):
        """p.2541 prints one constant for each D group; the load column is that constant times F, rounded."""
        for key, r in cat.SIZES.items():
            d = r['D']
            k = (0.5 if d == 2 else 2.9 if d == 20 else 0.98) if r['type'] == 'UL' else (1.5 if d <= 5 else 3.9 if d == 20 else 2.0)
            self.assertAlmostEqual(r['load'] / r['deflection'], k, delta=.06, msg=key)

    def test_the_turns_follow_the_kind_of_end(self):
        for key, turns in {'UL4-40': 19.8 / 0.6, 'UL16-80': 18.0, 'UL4-35': 12.7 / 0.55 - 1, 'UL2-5': 7.25}.items():
            self.assertAlmostEqual(GEN.parse(key).turns, turns, 9, key)
        for key, r in cat.SIZES.items():
            self.assertAlmostEqual(GEN.parse(key).turns, r['solid'] / r['d'] - (0 if r['ground'] == 'yes' else 1), 9, key)

    def test_one_turn_more_or_less_fails_every_size(self):
        for key in cat.SIZES:
            for off in (-1, 1):
                self.assertTrue(failed(key, turns=GEN.parse(key).turns + off), (key, off))

    def test_pinned_rows(self):
        for key, want in {'UL2-5': (0.2, 1.65, 'no'), 'UL4-35': (0.55, 12.7, 'no'), 'UL4-40': (0.6, 19.8, 'yes'),
                          'UL16-80': (1.5, 27, 'yes'), 'UTT6-20': (0.7, 7.4, 'yes'), 'UTT20-80': (2.4, 40.8, 'yes')}.items():
            r = cat.SIZES[key]
            self.assertEqual((r['d'], r['solid'], r['ground']), want, key)


class Codes(unittest.TestCase):
    def same(self, code):
        a, b = python(code), solidcraft(code)
        self.assertEqual(a, b, code)
        return a

    def test_every_size_reads_the_same(self):
        for key in cat.SIZES:
            self.assertEqual(self.same(key), (key, None))

    def test_sample_refusals_state_their_reason(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertEqual(len(lines), 16)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_spellings_and_suggestions(self):
        self.assertEqual(self.same('ul16-80'), ('UL16-80', None))
        self.assertIn('did you mean UL16-80?', self.same('UL1680')[1])
        self.assertIn('UL12-20 is offered', self.same('UTT12-20')[1])
        for code in ('UL 16-80', 'UL-16-80', 'ul_16-80'):
            self.assertEqual(self.same(code), ('UL16-80', None), code)
        self.assertIn('p.2541', self.same('UTT16-80-LKC')[1])
        self.assertIn('p.2540', self.same('UL16-80-LKC')[1])
        for code in ('UTT16-80-', 'UL16-80-LKC-X', 'UL1-605', 'UTTX16-80'):
            self.assertIsNotNone(self.same(code)[1], code)


class Design(unittest.TestCase):
    def test_the_reader_passes_the_kind_of_end(self):
        for key, want in {'UL16-80': 0.0, 'UL4-35': 1.0}.items():
            params = rhai_reader.readers(GEN.dir)['round-wire-spring'].parse(key)[0]['parameters']
            self.assertEqual(params['end_wires'], want, key)

    def test_recipe_rows_are_the_data(self):
        commands = json.loads((DESIGN / 'round-wire-spring.recipe.json').read_text())['commands']
        rows = {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}
        self.assertEqual(set(rows), set(cat.SIZES))
        for key, r in cat.SIZES.items():
            self.assertEqual({k: float(v) for k, v in rows[key].items()},
                             {'param:outer_d': r['D'], 'param:length': r['L'], 'param:wire': r['d'], 'param:solid': r['solid'],
                              'param:end_wires': 0 if r['ground'] == 'yes' else 1}, key)
        written = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
        self.assertEqual((written['turns'], written['pitch']), ('solid/wire-end_wires', '(length-wire)/turns'))
        coil = next(c['params'] for c in commands if c['command'] == 'solid.coil')
        self.assertEqual((coil['diameter'], coil['section_position'], coil['base']), ('outer_d', 'inside', [0, 0, 'wire/2']))
        self.assertNotIn('clockwise', coil)

    def test_recipe_is_sound(self):
        self.assertEqual(recipe_static.check(DESIGN), [])


class Check(unittest.TestCase):
    CODES = ('UL2-5', 'UL16-80', 'UTT6-20', 'UTT20-20', 'UL8-10')

    def test_the_printed_values_pass(self):
        for line in GEN.codes():
            if line.valid:
                self.assertEqual(failed(line.code), set(), line.code)

    def test_the_mirror_image_fails(self):
        for line in GEN.codes():
            if line.valid:
                self.assertIn('lower end faces along the wire (right-hand)', failed(line.code, hand=-1), line.code)

    def test_wrong_letters_fail(self):
        for code in self.CODES:
            p = GEN.parse(code)
            self.assertIn('D outside diameter (X)', failed(code, outer=p.outer_d + p.wire_d), code)     # D read as the inside
            self.assertIn('volume of the wire (d and the derived turns)', failed(code, wire=p.wire_d * 1.05), code)
            self.assertIn('L free length', failed(code, length=p.solid), code)
            self.assertIn('volume of the wire (d and the derived turns)', failed(code, turns=p.turns + 1), code)


if __name__ == '__main__':
    unittest.main()

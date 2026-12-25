"""MISUMI countersunk metal washers: the printed values, the two code readers, the recipe rows and the check."""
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

ID = 'misumi.wsr.countersunk-washer'
DESIGN = 'wsr-countersunk-washer'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric' / DESIGN
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)[DESIGN]
COMMANDS = recipe_replies.load(PKG)

# 2019 US p.2319, typed from the page: D -> T, E, V of the fixed types.
PRINTED = {14: ('2.5 4 5', 2.5, 4.5), 16: ('3 4 5', 3, 5.5), 20: ('3.5 4 5', 3.5, 6.6), 25: ('5 6', 5, 9), 30: ('6 8', 6, 11)}
FIXED, CONFIGURABLE = 'WSRB WSRM WSRS'.split(), 'FWSRC FWSRB FWSRM FWSRA FWSRS'.split()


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
    """(bodies, faces, edges, threads) of the washer: a cylinder, a straight hole unless it is switched off, and a cone from its end to the upper face."""
    low, high, r = (part.solids['Washer'][k] for k in ('low', 'high', 'r'))
    cone, hole = part.solids['Countersink'], part.solids.get('Hole')
    at = [0.0, 0.0]
    faces, edges = recipe_replies.coaxial(2, at, [(low, high, r)], low, high, hole=False)
    if hole:
        faces += recipe_replies.coaxial(2, at, [(low, cone['low'], hole['r'])], low, high, hole=True)[0]
        edges.append(recipe_replies.ring(2, at, hole['r'], low))
    edges += [recipe_replies.ring(2, at, cone['r'], cone['low']), recipe_replies.ring(2, at, cone['top'], cone['high'])]
    faces.append({'surface_type': 'cone', 'plane_normal': None, 'centroid': [0.0, 0.0, (cone['low'] + cone['high']) / 2]})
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
        rng = random.Random(2319)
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
        self.assertEqual({int(d): (r['t'].replace('|', ' '), float(r['e']), float(r['v'])) for d, r in cat.SIZES.items()}, PRINTED)
        self.assertEqual(list(cat.TYPES), FIXED + CONFIGURABLE)

    def test_fixed_thickness(self):
        for typ in FIXED:
            for d in (12, *PRINTED, 40):
                for t in ('2', '2.5', '3', '3.5', '4', '5', '6', '8'):
                    self.offered(f'{typ}{d}-{t}', d in PRINTED and t in PRINTED[d][0].split())
            self.offered(f'{typ}14-4-TKC', False)

    def test_configurable_sizes(self):
        for d in (9.5, 10, 14.5, 15, 20, 20.5, 21, 60, 61):
            for v in (1.5, 2, 2.5, 2.6, 3, 5, 30, 30.5):
                for e, t in ((1.5, 5), (2, 5), (3, 3), (3, 2.5), (3, 10), (10, 10), (10.5, 10.5)):
                    fits = 10 <= d <= 60 and d != 20.5 and v in (2, 2.6, 3, 5, 30) and 2 <= e <= t <= 10 and (d - v) / 2 - e >= 2
                    self.offered(f'FWSRA-D{d:g}-V{v:g}-E{e:g}-T{t:g}', fits)

    def test_every_configurable_type_takes_tkc(self):
        for typ in CONFIGURABLE:
            code = typ + '-D20-V5-E3-T5-TKC'
            self.assertEqual(self.same(code), (code, None))
            self.assertEqual((GEN.parse(code).t_tolerance, READER.parse(code)[0]['properties']['t_tolerance']), (.01, '+-0.01'))

    def test_other_spellings(self):
        for code, want in (('FWSRB-D17.5-V5-E3-T3.0-TKC', 'FWSRB-D17.5-V5-E3-T3-TKC'), ('wsrm14-2.5', 'WSRM14-2.5'), ('WSRM 14-4.0', 'WSRM14-4')):
            self.assertEqual(self.same(code), (want, None))


class Shape(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for line in lines(True):
            self.assertEqual(failed(line.code, replies(built(line.code))), set(), line.code)

    def test_the_countersink_opens_on_the_upper_face(self):
        for code in ('WSRM14-4', 'WSRM14-2.5', 'FWSRS-D17.5-V6.5-E3-T7.5'):
            wrong = failed(code, turned_over(replies(built(code)), GEN.parse(code).t))
            self.assertEqual(wrong, {'edges of the hole V at z', 'edge of the countersink, V + 2 x E wide, at z'}, code)

    def test_e_equal_to_t_has_no_straight_hole(self):
        for code in ('WSRM14-2.5', 'WSRS30-6', 'FWSRC-D20-V5-E3-T3'):
            part = built(code)
            self.assertNotIn('Hole', part.solids)
            self.assertTrue(READER.parse(code)[0]['configuration'].endswith('-sharp'))
            self.assertEqual(part.solids['Countersink']['low'], 0)
            self.assertEqual(failed(code, replies(part)), set())

    def test_another_washer_fails(self):
        code = 'FWSRC-D20-V5-E3-T5'
        for other in ('FWSRC-D21-V5-E3-T5', 'FWSRC-D20-V5.5-E3-T5', 'FWSRC-D20-V5-E3.5-T5', 'FWSRC-D20-V5-E3-T5.5', 'FWSRC-D20-V5-E3-T3'):
            self.assertTrue(failed(code, replies(built(other))), other)
            self.assertTrue(failed(other, replies(built(code))), other)

    def test_swapped_letters_fail(self):
        for one, two in (('d', 'v'), ('v', 'e'), ('e', 't'), ('v', 't'), ('d', 't'), ('v', 'mouth')):
            part = GEN.parse('FWSRS-D17.5-V6.5-E3-T7.5')
            first, second = getattr(part, one), getattr(part, two)
            setattr(part, one, second)
            setattr(part, two, first)
            self.assertTrue(failed(part, replies(built(part.code))), (one, two))

    def test_another_angle_fails(self):
        part = built('WSRS20-5')
        part.solids['Countersink']['top'] = 3.3 + 3.5 * .8391       # 80 degrees
        self.assertIn('edge of the countersink, V + 2 x E wide, at z', failed('WSRS20-5', replies(part)))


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

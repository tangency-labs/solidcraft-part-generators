"""MISUMI metal collars with configurable dimensions: the printed values, the two code readers, the recipe rows and the check."""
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

ID = 'misumi.fncl.metal-collar'
DESIGN = 'fncl-metal-collar'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric' / DESIGN
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)[DESIGN]
COMMANDS = recipe_replies.load(PKG)

STANDARD = 'FNCL FNCLC FNCLB FNCLM FNCLR FNCLBB FNCA FNCLA FNCLAB FNCLSS FNCLSSR'.split()
PRECISION = 'FAC FACS FABSC FAMSC FARSC FNCAA FAASC FSASC FSASCR'.split()
# 2019 US p.2326 and p.2327, typed from the page: D from, to -> least D - V of aluminum alloy and brass, least D - V of VKC, DKC and HKC.
GAPS = {(4, 10): (2, 2), (10.5, 20): (4, 3), (21, 30): (4, 6), (31, 40): (6, 8), (41, 50): (6, 10), (51, 60): (6, 12), (61, 70): (8, 14), (71, 80): (8, 16), (81, 90): (10, 18), (91, 100): (10, 20)}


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
    """(bodies, faces, edges, threads) of the collar: the straight outside, the bore and its relief, the cones at the ends of either."""
    middle, upper, lower, bore, wide, wide_low = (part.solids.get(name) for name in ('Outside', 'UpperEnd', 'LowerEnd', 'Bore', 'BoreUpper', 'BoreLower'))
    at, r = [0.0, 0.0], middle['r']
    low, high = lower['low'] if lower else middle['low'], upper['high'] if upper else middle['high']
    faces, edges = recipe_replies.coaxial(2, at, [(middle['low'], middle['high'], r)], middle['low'], middle['high'], hole=False)
    for cone, radius, z in ((upper, 'top', high), (lower, 'r', low), (wide, 'top', high), (wide_low, 'r', low)):
        if cone:
            edges.append(recipe_replies.ring(2, at, cone[radius], z))
            faces.append({'surface_type': 'cone', 'plane_normal': None, 'centroid': [0.0, 0.0, (cone['low'] + cone['high']) / 2]})
    inner = wide_low['high'] if wide_low else low, wide['low'] if wide else high
    cuts = [(s['low'], s['high'], s['r']) for s in (bore, part.solids.get('Relief')) if s]
    more = recipe_replies.coaxial(2, at, cuts, *inner, hole=True)
    return [{'name': 'Main', 'closed': True, 'bbox': {'min': [-r, -r, low], 'max': [r, r, high]}}], faces + more[0], edges + more[1], part.thread_replies()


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
        rng = random.Random(2326)
        for line in lines(True):
            for _ in range(6):
                at = rng.randrange(1, len(line.code))
                code = line.code[:at] + rng.choice(['', '-', '0', '1', '.', 'X', '9.5', '99999999999999999999']) + line.code[at + rng.choice([0, 1]):]
                theirs, ours = solidcraft(code), python(code)
                if theirs == (None, 'no template'):          # SolidCraft's own words: no design reads the code
                    self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code', code)
                elif re.match(r'[A-Z]+[ \-_/.]{2}', code):     # two marks after the type: SolidCraft may read a shorter type, so only the refusal is the same
                    self.assertEqual((theirs[0], ours[0]), (None, None), code)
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

    def test_every_type(self):
        self.assertEqual(list(cat.TYPES), STANDARD + PRECISION)

    def test_which_diameters_and_lengths_each_type_has(self):
        for typ in STANDARD + PRECISION:
            for d in (10, 10.5, 60, 61, 75, 76, 80, 81, 100):
                v = 10 if d > 20 else 8 if d == 10 else 6.5
                for length in (20, 75, 75.1, 80):
                    if length > 8 * v or (length > 50 and d - v < 4):
                        continue
                    fits = not (typ in ('FNCAA', 'FAASC', 'FSASC', 'FSASCR') and d > 60)
                    if length > 75:
                        fits = fits and not (d >= 76 and typ in ('FNCA', 'FNCLA', 'FNCLAB'))
                    self.offered(f'{typ}-V{v:g}-D{d:g}-L{length:g}', fits)

    def test_long_collars_of_small_diameter(self):
        for typ in STANDARD + PRECISION:
            self.offered(f'{typ}-V6-D10-L48', True)
            words = 'is offered up to L 64 only' if typ in STANDARD else 'L must be at most V x 8'
            self.assertIn(words, self.same(f'{typ}-V6-D10-L64.1')[1])
            self.assertNotIn('is offered up to', self.same(f'{typ}-V6-D10-L64')[1])

    def test_the_new_aluminum_types(self):
        for typ, anodized in (('FNCA', 'FNCLA'), ('FNCAA', 'FAASC')):          # the same limits as the anodized type
            one, other = cat.TYPES[typ], cat.TYPES[anodized]
            self.assertEqual((one['material'], one['surface']), ('2017 aluminum alloy', 'none printed'))
            for column in ('grade', 'wall', 'd_max', 'long_large', 'od_tolerance', 'material'):
                self.assertEqual(one[column], other[column], (typ, column))
            self.assertEqual(READER.parse(f'{typ}-V10-D20-L20')[0]['properties']['surface_treatment'], 'none printed')

    def test_walls(self):
        for (low, high), (soft, _) in GAPS.items():
            for d in (low, high):
                for typ, short, long in (('FNCLC', 2, 4), ('FNCLA', soft, max(soft, 4)), ('FNCA', soft, max(soft, 4))):
                    for length, gap in ((10, short), (50.1, long)):
                        v = d - gap
                        if not 3 <= v <= 90 or length > 8 * v:
                            continue
                        self.offered(f'{typ}-V{v:g}-D{d:g}-L{length:g}', True)
                        self.offered(f'{typ}-V{v + .5:g}-D{d:g}-L{length:g}', False)

    def test_length_against_the_bore(self):
        for v, longest in ((2, 16), (2.6, 20.8), (3, 24), (12, 96)):
            self.offered(f'FNCLSS-V{v}-D20-L{longest}', True)
            self.offered(f'FNCLSS-V{v}-D20-L{longest + .1:g}', False)

    def test_tolerance_alterations(self):
        for (low, high), (_, gap) in GAPS.items():
            for d in (max(low, 6), high):
                v = min(d - gap, 90)
                for alt in ('VKC', 'DKC', 'HKC', 'VKC-DKC', 'VKC-HKC'):
                    self.offered(f'FNCLC-V{v:g}-D{d:g}-L10-{alt}', True)
                    self.offered(f'FNCLAB-V{min(v, d - 10) if d > 20 else 3:g}-D{d:g}-L10-{alt}', (alt == 'VKC') and (d > 20 or d - 3 >= gap))
                    if d - gap + .5 <= 90 and d - gap + .5 <= d - 2:
                        self.offered(f'FNCLC-V{d - gap + .5:g}-D{d:g}-L10-{alt}', False)
        for code, fits in (('FNCLC-V3-D5.5-L10-DKC', False), ('FNCLC-V2.6-D6-L10-VKC', False), ('FNCLC-V2.6-D6-L10-HKC', True), ('FNCLC-V8-D20-L39.9-VKC', True), ('FNCLC-V8-D20-L40-VKC', True),
                           ('FNCLC-V8-D20-L40-DKC', True), ('FNCLC-V7.5-D20-L60-VKC', True)):
            self.offered(code, fits)

    def test_which_long_bores_have_the_relief(self):
        for code, relief in (('FNCLC-V8-D20-L40-VKC', True), ('FNCLC-V8-D20-L39.9-VKC', False), ('FNCLC-V8-D20-L40-VKC-DKC', True), ('FNCLC-V8-D20-L40-DKC', False), ('FNCLC-V7.5-D20-L60-VKC', False)):
            self.assertEqual(GEN.parse(code).relief, relief, code)
            self.assertEqual('relief_note' in READER.parse(code)[0]['properties'], relief, code)

    def test_chamfers(self):
        for v, d, length, alt, fits in ((10, 20, 20, 'CC3.5', True), (10, 20, 20, 'CC4', False), (10, 40, 20, 'CC10', True), (10, 40, 20, 'CC10.5', False), (10, 40, 15, 'CC10', True), (10, 40, 14.9, 'CC10', False),
                                        (10, 40, 25, 'WCC10', True), (10, 40, 24.9, 'WCC10', False), (10, 40, 20, 'CC0', False), (10, 40, 20, 'CC1.3', False), (10, 40, 20, 'CC', False), (10, 40, 20, 'CC0.5', True),
                                        (4, 16, 20, 'CC5', True), (4, 16, 20, 'CC5.5', False), (4, 16.5, 20, 'CC5', True), (4, 16.5, 20, 'CC5.5', False), (2.6, 15, 15, 'CC5', True), (2.6, 15, 15, 'CC5.5', False),
                                        (2.6, 16, 15, 'CC5.5', True), (2.6, 16, 15, 'CC6', False)):
            self.offered(f'FNCLM-V{v}-D{d}-L{length}-{alt}', fits)

    def test_chamfers_of_the_bore(self):
        # 2019 US p.2327, edition _001: 0.5 < CV <= 10, D <= 20, under (D - V)/2 - 0.7 up to D 16 and - 1 from D 16.5, L less the chamfers >= 5
        for v, d, length, alt, fits in ((8, 20, 20, 'CV0.5', False), (8, 20, 20, 'CV1', True), (8, 20, 20, 'CV4.5', True), (8, 20, 20, 'CV5', False), (8, 20, 20, 'CV1.2', False), (8, 21, 20, 'CV1', False),
                                        (8, 20, 10, 'WCV2.5', True), (8, 20, 10, 'WCV3', False), (8, 20, 10, 'CV4.5', True), (8, 16, 20, 'WCV3', True), (8, 16, 20, 'WCV3.5', False), (8, 16.5, 20, 'CV3', True),
                                        (8, 16.5, 20, 'CV3.5', False), (8, 20, 20, 'WCV0.5', False), (8, 20, 20, 'CV', False), (8, 20, 20, 'CV1-Q30', False), (8, 20, 20, 'CC1-CV1', False), (8, 20, 20, 'CV1-VKC', False)):
            self.offered(f'FNCLM-V{v}-D{d}-L{length}-{alt}', fits)
        self.assertIn('two step sizes', self.same('FNCLM-V15-D20-L20-CVE15.2')[1])

    def test_tapers(self):
        for angle, tangent in ((15, .267949), (20, .363970), (30, .577350), (60, 1.732051)):
            for cut in (.5, 1, 3.5, 5, 5.5, 8, 10, 14):
                fits = 10 >= tangent * cut + .5
                self.offered(f'FNCLM-V10-D30-L20-AC{cut:g}-Q{angle}', fits)
                self.offered(f'FNCLM-V10-D30-L20-WAC{cut:g}-Q{angle}', fits and cut <= 7.5)
        for alt in ('AC15.5-Q15', 'AC5-Q45', 'AC5', 'AC5-30', 'AC5-Q', 'AC0-Q30', 'AC1.2-Q30', 'CC1-Q30'):
            self.offered('FNCLM-V10-D60-L20-' + alt, False)

    def test_what_is_not_drawn(self):
        for alt in ('SLC', 'MC3', 'WMC5', 'CC1-VKC', 'DKC-VKC', 'DKC-HKC', 'VKC-VKC', 'KC'):
            self.offered('FNCLM-V10-D30-L20-' + alt, False)

    def test_other_spellings(self):
        for code, want in (('FNCLC-V10.0-D30-L40-WAC5.0-Q30', 'FNCLC-V10-D30-L40-WAC5-Q30'), ('fnclb-v10.5-d19.5-l50.5', 'FNCLB-V10.5-D19.5-L50.5')):
            self.assertEqual(self.same(code), (want, None))


class Shape(unittest.TestCase):
    def test_the_relief(self):          # 2019 US p.2327: V +0.1 to +0.5 between two ends of V x 2
        part = built('FSASC-V10.5-D45-L70.5-VKC')
        cut = part.solids['Relief']
        self.assertEqual([round(v, 3) for v in (2 * cut['r'], cut['low'], cut['high'])], [10.8, 21, 49.5])
        for key, change in (('low', .1), ('high', -.1), ('r', .11), ('r', -.11)):
            other = copy.deepcopy(part)
            other.solids['Relief'][key] += change
            self.assertTrue(failed('FSASC-V10.5-D45-L70.5-VKC', replies(other)), (key, change))
        for code, other in (('FNCLC-V10-D30-L50-VKC', 'FNCLC-V10-D30-L50'), ('FNCLC-V10-D30-L50', 'FNCLC-V10-D30-L50-VKC')):
            self.assertTrue(failed(code, replies(built(other))), code)

    def test_every_sample_code_passes_its_check(self):
        for line in lines(True):
            self.assertEqual(failed(line.code, replies(built(line.code))), set(), line.code)

    def test_a_taper_is_as_long_as_ac_along_the_axis(self):
        part = GEN.parse('FNCLC-V10-D30-L20-AC3.5-Q60')
        self.assertEqual((part.cut, part.both), (3.5, False))
        self.assertAlmostEqual(part.drop, 6.0621778, 6)
        cone = built('FNCLC-V10-D30-L20-AC3.5-Q60').solids['UpperEnd']
        self.assertAlmostEqual(cone['low'], 16.5)
        self.assertAlmostEqual(cone['top'], 15 - 6.0621778, 6)

    def test_which_end_is_cut(self):
        cut = {'upper end, cut across the face', 'upper end, cut along the axis'}
        outside, bore = cut | {'edges of D at z', 'edges of the narrowed end faces at z'}, cut | {'edges of the bore V at z', 'edges of the widened bore at z'}
        for code, rows in (('FNCLC-V10-D30-L20-CC2', outside), ('FNCLC-V10-D30-L20-AC3.5-Q60', outside), ('FNCLC-V8-D20-L20-CV2', bore),
                           ('FNCLC-V10-D30-L20-WCC2', set()), ('FNCLC-V8-D20-L20-WCV2', set()), ('FNCLC-V10-D30-L20', set())):
            self.assertEqual(failed(code, turned_over(replies(built(code)), 20)), rows, code)

    def test_the_check_measures_every_chamfer(self):
        for alt, solids in (('CC2', ('UpperEnd',)), ('WCC2', ('UpperEnd', 'LowerEnd')), ('CV2', ('BoreUpper',)), ('WCV2', ('BoreUpper', 'BoreLower')), ('WAC2-Q30', ('UpperEnd', 'LowerEnd'))):
            code = 'FNCLC-V8-D20-L20-' + alt
            for name in solids:
                end, rim = ('lower', 'r') if name in ('LowerEnd', 'BoreLower') else ('upper', 'top')
                part = built(code)
                part.solids[name][rim] += .1
                self.assertIn(f'{end} end, cut across the face', failed(code, replies(part)), (alt, name))
            self.assertLessEqual({'upper end, cut across the face', 'upper end, cut along the axis'}, failed(code, replies(built('FNCLC-V8-D20-L20'))), alt)

    def test_another_collar_fails(self):
        for code, others in (('FNCLC-V10-D30-L20', ('FNCLC-V10.5-D30-L20', 'FNCLC-V10-D31-L20', 'FNCLC-V10-D30-L20.1', 'FNCLC-V10-D30-L20-CC1')),
                             ('FNCLC-V10-D30-L20-CC2', ('FNCLC-V10-D30-L20-WCC2', 'FNCLC-V10-D30-L20-CC2.5', 'FNCLC-V10-D30-L20-AC2-Q30')),
                             ('FNCLC-V8-D20-L20-CV2', ('FNCLC-V8-D20-L20-WCV2', 'FNCLC-V8-D20-L20-CV2.5', 'FNCLC-V8-D20-L20-CC2', 'FNCLC-V8-D20-L20')),
                             ('FNCLC-V10-D30-L20-WAC2-Q30', ('FNCLC-V10-D30-L20-WAC2-Q20', 'FNCLC-V10-D30-L20-AC2-Q30'))):
            for other in others:
                self.assertTrue(failed(code, replies(built(other))), (code, other))
                self.assertTrue(failed(other, replies(built(code))), (other, code))

    def test_swapped_letters_fail(self):
        for one, two in (('v', 'd'), ('d', 'length'), ('v', 'length'), ('cut', 'drop')):
            part = GEN.parse('FNCLC-V10-D30-L20-AC3.5-Q60')
            first, second = getattr(part, one), getattr(part, two)
            setattr(part, one, second)
            setattr(part, two, first)
            self.assertTrue(failed(part, replies(built(part.code))), (one, two))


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

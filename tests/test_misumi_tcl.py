"""MISUMI flanged metal collars: the printed values, the two code readers, the recipe rows and the check."""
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

ID = 'misumi.tcl.flanged-collar'
DESIGN = 'tcl-flanged-collar'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric' / DESIGN
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)[DESIGN]
COMMANDS = recipe_replies.load(PKG)

# 2019 US p.2330, typed from the page: V -> D and the longest L of the standard types.
PRINTED = {2: ('5 6 8 10', 16), 3: ('5 6 8 10 12', 50), 4: ('6 8 10 12 13 14 15 16 20', 50), 5: ('8 10 12 13 14 15 16 20', 50), 6: ('8 10 12 13 14 15 16 20 25', 50),
           8: ('10 12 13 14 15 16 20 25 30', 100), 10: ('12 13 14 15 16 20 25 30 35 40 50', 100), 12: ('15 16 20 25 30 35 40 50', 100), 15: ('20 25 30 35 40 50 60', 100),
           16: ('20 25 30 35 40 50 60', 100), 20: ('25 30 35 40 50 60', 100), 25: ('30 35 40 50 60', 100), 30: ('40 50 60', 100)}
STANDARD = 'TCLB TCLM TCLA TCLSS'.split()
PLAIN = 'FTCLS FTCLC FTCLB FTCLM FTCLBB FTCLSS'.split()
ANODIZED, HARDENED = 'FTCLA FTCLAB'.split(), 'FTCLCH FTCLBH FTCLMH FTCLSK FTCLSH'.split()
PRECISION = 'FTCLMC FTCLMB FTCLMM'.split()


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
    """(bodies, faces, edges, threads) of the collar: the flange and the shank, the bore, and the cone of CC."""
    shank, flange, bore, cone = (part.solids.get(name) for name in ('Shank', 'Flange', 'Bore', 'Chamfer'))
    at, end = [0.0, 0.0], cone['high'] if cone else shank['high']
    faces, edges = recipe_replies.coaxial(2, at, [(s['low'], s['high'], s['r']) for s in (shank, flange)], 0.0, shank['high'], hole=False)
    if cone:
        edges.append(recipe_replies.ring(2, at, cone['top'], cone['high']))
        faces.append({'surface_type': 'cone', 'plane_normal': None, 'centroid': [0.0, 0.0, (cone['low'] + cone['high']) / 2]})
    more = recipe_replies.coaxial(2, at, [(bore['low'], bore['high'], bore['r'])], 0.0, end, hole=True)
    r = flange['r']
    return [{'name': 'Main', 'closed': True, 'bbox': {'min': [-r, -r, 0.0], 'max': [r, r, end]}}], faces + more[0], edges + more[1], part.thread_replies()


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
        rng = random.Random(2330)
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

    def test_every_type(self):
        self.assertEqual(set(cat.TYPES), {*STANDARD, *PLAIN, *ANODIZED, *HARDENED, *PRECISION, 'FTCMSH'})

    def test_every_standard_size(self):
        for v in (1, *PRINTED, 7, 40):
            for d in (5, 6, 8, 10, 12, 13, 14, 15, 16, 20, 25, 30, 35, 40, 50, 60):
                self.offered(f'TCLM{v}-{d}-10', v in PRINTED and str(d) in PRINTED[v][0].split())
        for v, (ds, longest) in PRINTED.items():
            for length, fits in ((9.9, False), (10, True), (10.1, True), (10.15, False), (longest, True), (longest + .1, False)):
                self.offered(f"TCLSS{v}-{ds.split()[0]}-{length:g}", fits)

    def test_the_flange_belongs_to_its_diameter(self):
        for d, low, high in ((4, 6, 20), (10, 6, 20), (10.5, 12.5, 30), (20, 12.5, 30), (21, 23, 40), (30, 23, 40), (31, 33, 50), (41, 43, 60), (51, 53, 70), (60, 53, 70)):
            for h in (low - 1, low, d + 1.5, d + 2, high, high + 1):
                whole = d <= 20 or h == int(h)
                self.offered(f'FTCLS-V2-D{d:g}-H{h:g}-T2-L12', low <= h <= high and h >= d + 2 and whole)

    def test_flange_thickness(self):
        for t in (.5, 1, 1.5, 2, 2.5, 3, 18, 19, 20, 20.5):
            for d, least in ((10, 1), (20, 2), (30, 3)):
                tail = f'-V4-D{d}-H{ {10: 14, 20: 26, 30: 36}[d]}-T{t:g}-L20'
                self.offered('FTCLB' + tail, t in (1, 2, 3, 18, 19))
                self.offered('FTCLBB' + tail, t in (2, 3, 18))
                self.offered('FTCLMM' + tail, least <= t <= 19)

    def test_walls(self):
        by_d = ((4, 2), (10, 2), (10.5, 4), (30, 4), (31, 6), (60, 6))
        flange = {4: 6, 10: 12, 10.5: 13, 30: 33, 31: 34, 60: 63}
        for d, gap in by_d:
            for typ, short, long in (('FTCLC', 2, 6), ('FTCLSK', gap, max(gap, 6)), ('FTCLBB', gap, max(gap, 6)), ('FTCMSH', gap, gap), ('FTCLMC', gap, gap)):
                for length, least in ((10, short), (50.1, long)):
                    for off in (-.5, 0):
                        v = d - least + off
                        if not 3 <= v <= 55 or length > 8 * v:
                            continue
                        self.offered(f'{typ}-V{v:g}-D{d:g}-H{flange[d]}-T4-L{length:g}', True)
                        self.offered(f'{typ}-V{d - least + .5:g}-D{d:g}-H{flange[d]}-T4-L{length:g}', False)

    def test_length_against_the_bore(self):
        for v, longest in ((2, 16), (2.6, 20.8), (3, 24), (12, 96)):
            self.offered(f'FTCLSS-V{v}-D20-H30-T4-L{longest}', True)
            self.offered(f'FTCLSS-V{v}-D20-H30-T4-L{longest + .1:g}', False)

    def test_who_takes_alterations(self):
        tail = '-V10-D20-H30-T4-L20'
        for typ in (*PLAIN, *PRECISION, *ANODIZED, *HARDENED, 'FTCMSH'):
            plain, precise = typ in PLAIN, typ in PRECISION
            for alt in ('TCB', 'TCC', 'TCD', 'TCE'):
                self.offered(f'{typ}{tail}-{alt}', plain)
            for alt in ('TSA', 'TSB', 'TSC', 'TSD', 'TSE'):
                self.offered(f'{typ}{tail}-{alt}', precise)
            for alt in ('VKC', 'CC1', 'CC4'):
                self.offered(f'{typ}{tail}-{alt}', plain or precise)
            for alt in ('CC4.5', 'CC5', 'CC0', 'CC1.2', 'CC', 'WCC1', 'VM4', 'VMA4', 'MC3', 'WMC5', 'SLC', 'TCA', 'TCB-CC1'):
                self.offered(f'{typ}{tail}-{alt}', False)
        self.offered('TCLB10-20-20-TCB', False)

    def test_the_limit_of_cc(self):
        for v, d, h, largest in ((2.6, 10, 12, 3), (6, 10, 12, 1), (10.5, 20, 30, 4), (17, 20, 30, .5), (30, 60, 70, 14)):
            self.offered(f'FTCLBB-V{v:g}-D{d}-H{h}-T3-L20-CC{largest:g}', d - v >= {10: 2, 20: 4, 60: 6}[d])
            self.offered(f'FTCLSS-V{v:g}-D{d}-H{h}-T3-L20-CC{largest:g}', True)
            self.offered(f'FTCLSS-V{v:g}-D{d}-H{h}-T3-L20-CC{largest + .5:g}', False)
        self.offered('FTCLSS-V18-D20-H30-T4-L20-CC0.5', False)     # (D - V)/2 - 0.5 is 0.5, and CC stays under it
        self.assertIn('WCC1 is not printed', self.same('FTCLSS-V10-D20-H30-T4-L20-WCC1')[1])

    def test_bore_tolerance_vkc(self):
        for v, d, h, length, fits in ((3, 5.5, 8, 12, False), (2.6, 6, 8, 12, False), (3, 6, 8, 15, True), (3, 6, 8, 15.1, False), (17, 20, 30, 20, True), (17.5, 20, 30, 20, False), (24, 30, 33, 20, True),
                                      (24.5, 30, 33, 20, False), (32, 40, 43, 20, True), (32.5, 40, 43, 20, False), (40, 50, 53, 20, True), (48, 60, 63, 20, True), (48.5, 60, 63, 20, False)):
            self.offered(f'FTCLC-V{v}-D{d}-H{h}-T4-L{length}-VKC', fits)

    def test_other_spellings(self):
        for code, want in (('TCLB10-20-60.0', 'TCLB10-20-60'), ('ftclb-v10.5-d20-h30-t4-l23.8-cc1.0', 'FTCLB-V10.5-D20-H30-T4-L23.8-CC1')):
            self.assertEqual(self.same(code), (want, None))


class Shape(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for line in lines(True):
            self.assertEqual(failed(line.code, replies(built(line.code))), set(), line.code)

    def test_the_flange_of_a_standard_collar(self):
        part = GEN.parse('TCLB10-20-60')
        self.assertEqual((part.v, part.d, part.h, part.t, part.length), (10, 20, 24, 5, 60))

    def test_the_flange_is_at_the_lower_end(self):
        for code, length in (('TCLB10-20-60', 60), ('FTCLB-V10.5-D20-H30-T4-L23.8', 23.8), ('FTCLS-V30-D60-H70-T20-L100-CC14', 100)):
            wrong = failed(code, turned_over(replies(built(code)), length))
            self.assertLessEqual({'edges of the flange H at z', 'edges of D at z'}, wrong, code)

    def test_l_includes_the_flange(self):
        part = built('TCLB10-20-60')
        for name, by in (('Shank', 5), ('Bore', 5)):             # L read as the length beyond the flange
            part.solids[name]['high'] += by
        self.assertIn('L, the other end', failed('TCLB10-20-60', replies(part)))

    def test_another_collar_fails(self):
        code = 'FTCLB-V10-D20-H30-T4-L23.8'
        for other in ('FTCLB-V10.5-D20-H30-T4-L23.8', 'FTCLB-V10-D19.5-H30-T4-L23.8', 'FTCLB-V10-D20-H29.5-T4-L23.8', 'FTCLB-V10-D20-H30-T5-L23.8', 'FTCLB-V10-D20-H30-T4-L23.9', 'FTCLB-V10-D20-H30-T4-L23.8-CC1'):
            self.assertTrue(failed(code, replies(built(other))), other)
            self.assertTrue(failed(other, replies(built(code))), other)

    def test_swapped_letters_fail(self):
        for one, two in (('v', 'd'), ('d', 'h'), ('t', 'length'), ('v', 'h'), ('t', 'v'), ('h', 'length'), ('t', 'chamfer')):
            part = GEN.parse('FTCLB-V10.5-D20-H30-T4-L23.8-CC1.5')
            first, second = getattr(part, one), getattr(part, two)
            setattr(part, one, second)
            setattr(part, two, first)
            self.assertTrue(failed(part, replies(built(part.code))), (one, two))

    def test_a_tolerance_alteration_changes_no_shape(self):
        for alt in ('TCB', 'TCE', 'VKC'):
            plain, changed = built('FTCLC-V10-D20-H30-T4-L25'), built('FTCLC-V10-D20-H30-T4-L25-' + alt)
            self.assertEqual(plain.solids, changed.solids)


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

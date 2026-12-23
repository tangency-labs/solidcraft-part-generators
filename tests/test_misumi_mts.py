"""MISUMI brass lead screw nuts: the printed values, the check, the recipe rows and the two code readers."""
import csv
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.mts.lead-screw-nut'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/lead-screw-nut'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['lead-screw-nut']

# 2019 US pp.836 and 837, typed from the page: d: (P, D, L1, D1, T, P.C.D., K)
COMPACT = {10: (2, 16, 19, 32, 4, 24, 3.3), 12: (2, 18, 24, 36, 5, 27, 4.3), 14: (3, 20, 24, 38, 5, 29, 4.3),
           16: (3, 22, 28, 40, 5, 31, 4.3), 20: (4, 26, 32, 44, 5, 35, 4.3), 22: (5, 28, 40, 50, 6, 39, 5.4),
           25: (5, 31, 40, 53, 6, 42, 5.4), 28: (5, 34, 45, 58, 7, 46, 6.6), 32: (6, 38, 45, 62, 7, 50, 6.6)}
SLOTTED = {14: (3, 22, 30, 44, 5, 31, 5.4), 16: (3, 28, 35, 51, 6, 38, 6.6), 20: (4, 32, 40, 56, 6, 42, 6.6),
           22: (5, 36, 50, 61, 7, 47, 6.6), 25: (5, 36, 50, 61, 7, 47, 6.6), 28: (5, 44, 56, 76, 8, 58, 9), 32: (6, 44, 56, 76, 8, 58, 9)}
FLANGED = {10: (2, 20, 24, 36, 5, 26, 4.3), 12: (2, 22, 30, 44, 5, 31, 5.4), **{d: SLOTTED[d] for d in (14, 16, 20, 25, 28, 32)}}
FINE = {16: (2, 28, 35, 51, 6, 38, 6.6), 20: (2, 32, 40, 56, 6, 42, 6.6)}
OFFERED = {'MTSPFR': (COMPACT, 10), 'MTSPFL': (COMPACT, 14), 'MTSPNR': (COMPACT, 14), 'MTSQR': (SLOTTED, 14), 'MTRFR': (FLANGED, 10),
           'MTXFR': (FINE, 16)}
NAMES = ('pitch', 'pilot_d', 'length', 'flange_d', 'flange_t', 'pcd', 'hole_d')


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


def recipe():
    return json.loads((PKG / 'lead-screw-nut.recipe.json').read_text())['commands']


def row(code):
    reply = READER.parse(code)[0]
    return next(c['params'] for c in recipe() if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])['values']


def described(thread):
    return f'A nut. Thread: {thread}. More words.'


def built(part, turn=0.0, mirror=False):
    """Faces, edges and measurement of the shape as the printed values make it, with the recipe row's numbers."""
    v = {k.removeprefix('param:'): float(x) for k, x in row(part.code).items() if k.startswith('param:')}
    bore, boss, outer = (v['d'] - v['pitch']) / 2, v['pilot_d'] / 2, v['flange_d'] / 2
    t, length, c, f = v['flange_t'], v['length'], .5, .4
    flip = lambda x: length - x if mirror else x
    cylinder = lambda radius, y=0.0, z=0.0: {'cylinder': {'radius': radius, 'origin': [0, y, z], 'axis': [1, 0, 0]}}

    def at(angle, radius):
        a = math.radians(angle + turn)
        return radius * math.cos(a), radius * math.sin(a)

    faces = [cylinder(bore), cylinder(boss), cylinder(outer)]
    off = part.hole_angles
    if part.shape == 'slotted':
        faces += [cylinder((v['pcd'] - v['hole_d']) / 2), cylinder((v['pcd'] + v['hole_d']) / 2)]
        off = [a + s * 35 for a in (90, 210, 330) for s in (-1, 1)]
    faces += [cylinder(v['hole_d'] / 2, *at(a, v['pcd'] / 2)) for a in off]
    plane = lambda normal, x=0.0, y=0.0: {'plane_normal': normal, 'centroid': [x, y, 0]}
    faces += [plane([1, 0, 0], flip(x)) for x in (0, t, length)]
    if part.shape == 'two_hole':
        faces += [plane([0, s, 0], t / 2, s * boss) for s in (-1, 1)]
    circles = [(outer, c), (outer - c, 0), (outer, t - c), (outer - c, t), (boss, length - c), (boss - c, length),
               (boss + f, t), (boss, t + f), (bore, 0), (bore, length)]
    edges = [{'start': [flip(x), r, 0], 'mid': [flip(x), -r, 0], 'end': [flip(x), 0, r]} for r, x in circles]
    across = boss if part.shape == 'two_hole' else outer
    body = {'closed': True, 'volume_mm3': checker.volume(part),
            'bbox': {'min': [0, -across, -outer], 'max': [length, across, outer]}}
    return {'bodies': [body]}, faces, edges, {'part_number': part.code, 'description': described(part.thread_size)}


def failed(code, shape=None):
    return {r[1] for r in checker.evaluate(GEN.parse(code), *(shape or built(GEN.parse(code)))).rows if not r[0]}


class Printed(unittest.TestCase):
    def test_every_offered_size_has_the_printed_values_in_its_recipe_row(self):
        for typ, (table, first) in OFFERED.items():
            self.assertEqual(cat.listed(typ), [str(d) for d in table if d >= first], typ)
            for d, values in table.items():
                if d >= first:
                    with self.subTest(code=f'{typ}{d}'):
                        got = row(f'{typ}{d}')
                        self.assertEqual(tuple(float(got[f'param:{n}']) for n in NAMES), values)
                        self.assertEqual(float(got['param:d']), d)

    def test_the_number_of_codes(self):
        self.assertEqual(sum(len(cat.listed(t)) for t in cat.TYPES), 40)
        self.assertEqual(sorted(l.code for l in GEN.codes() if l.valid), sorted(t + d for t in cat.TYPES for d in cat.listed(t)))


class Shape(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code), set())

    def test_the_mirror_image_fails(self):
        for code in ('MTSPFR20', 'MTSPNR20', 'MTSQR20'):
            got = failed(code, built(GEN.parse(code), mirror=True))
            self.assertIn('T: faces across the axis at x = 0, T and L1 only', got, code)
            self.assertIn('C0.5 at the boss end', got, code)

    def test_turned_holes_and_slots_fail(self):
        for code, turn in (('MTSPFR20', 45), ('MTSPNR20', 90), ('MTSQR20', 180), ('MTSQR20', 60)):
            got = failed(code, built(GEN.parse(code), turn=turn))
            self.assertEqual(len(got), 1, (code, turn))
            self.assertTrue(next(iter(got)).startswith('K and P.C.D.'), got)

    def test_swapped_values_fail(self):
        """A shape built with D and D1 - 2 K swapped, or with another size's table row, does not pass."""
        for code, other in (('MTSPFR20', 'MTSPFR22'), ('MTSQR22', 'MTSQR28'), ('MTRFR16', 'MTXFR16')):
            shape = built(GEN.parse(other))
            shape[3].update(part_number=code, description=described(GEN.parse(code).thread_size))
            self.assertTrue(failed(code, shape), (code, other))

    def test_the_hand_is_only_in_the_description(self):
        shape = built(GEN.parse('MTSPFL20'))
        shape[3]['part_number'] = 'MTSPFR20'
        self.assertEqual(failed('MTSPFR20', shape), {'screw size, pitch and hand of the thread'})

    def test_the_reader_gives_the_description_that_solidcraft_stores(self):
        # SolidCraft keeps the top-level `description` of resolve() on the part and drops `properties`.
        for code in ('MTSPFR20', 'MTSPFL20', 'MTSPFR12'):
            reply = READER.parse(code)[0]
            self.assertEqual(checker.stated_thread(reply['description']), GEN.parse(code).thread_size, code)
        self.assertIsNone(checker.stated_thread(None))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertEqual(len(lines), 18)
        for line in lines:
            code, message = line[1:].split('  # ', 1)
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_every_type_and_size_reads_alike_in_both_readers(self):
        for typ in (*cat.TYPES, *cat.NOT_MODELED):
            for d in range(8, 41):
                code = f'{typ}{d}'
                with self.subTest(code=code):
                    ours, theirs = python(code), solidcraft(code)
                    self.assertEqual(theirs, ours)
                    offered = typ in cat.TYPES and str(d) in cat.listed(typ)
                    self.assertEqual(ours[1] is None, offered)

    def test_one_spelling_per_part(self):
        for code in ('mtspfr20', 'MTSPFR-20', 'MTSPFR 20'):
            self.assertEqual(self.same(code), ('MTSPFR20', None))

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('MTSPFR20', 'MTSQR32', 'MTXFR16'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('lead-screw-nut').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        self.assertNotIn('g', [c['params']['name'] for c in recipe() if c['command'] == 'parameters.add'])

    def test_a_design_reads_back_as_its_code(self):
        for code in ('MTSPFL32', 'MTSQR14'):
            values = READER.parse(code)[0]['parameters']
            self.assertEqual(values['part_type'] + values['size_code'], code)

    def test_proof_dimensions_match_the_printed_outline(self):
        proof = GEN.module('proof')
        box = {'min': [0, -13, -22], 'max': [32, 13, 22]}
        build = {'properties': {'bodies': [{'bbox': box}]}}
        for item in proof.dimensions('MTSPNR20', None, None, build):
            self.assertLessEqual(abs(item['ours'] - item['printed']), item['tol'], item['item'])


if __name__ == '__main__':
    unittest.main()

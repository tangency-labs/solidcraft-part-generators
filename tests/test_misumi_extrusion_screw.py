"""MISUMI screws for aluminum extrusions (2019 US pp.2860-2861): the printed values, the code readers, the recipe rows and the check."""
import importlib.util
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/misumi/hfbcm/extrusion-screw'
sys.path.insert(0, str(ROOT))
from tests import rhai_reader                                         # noqa: E402

spec = importlib.util.spec_from_file_location('misumi_screw_catalogue', GEN / 'src/catalogue.py')
cat = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cat
spec.loader.exec_module(cat)


def load_check():
    from runtime import registry
    return [g for g in registry.generators() if g.id == 'misumi.hfbcm.extrusion-screw'][0].module('check')


def every_code():
    """Every type, size and length from 1 to 60, single and pack: offered or not."""
    for typ in cat.TYPES:
        for size in (2, 3, 4, 5, 6, 8, 10, 12, 14):
            for length in range(1, 61):
                yield f'{typ}{size}-{length}'
                yield f'{typ}{size}-{length}-SET1'


class Page(unittest.TestCase):
    def test_head_values(self):
        """Pinned to the printed tables: size -> (A, E, B) flat; key -> (A, E, B, C) button; size -> (D, H) truss."""
        flat = {3: (6, 1.7, 2), 4: (8, 2.3, 2.5), 5: (10, 2.8, 3), 6: (12, 3.3, 4), 8: (16, 4.4, 5), 10: (20, 5.5, 6), 12: (24, 6.5, 8)}
        button = {'HBCBM5': (9.5, 2.75, 3, 1.56), 'HBCBM6': (10.5, 3.3, 4, 2.08), 'HBCBM8': (14, 4.4, 5, 2.6), 'SBCB4': (7.5, 2.2, 2.5, 1.3),
                  'SBCB6': (10.5, 3.3, 4, 2.08), 'SBCB8': (14, 4.4, 5, 2.6), 'SBCB10': (17.5, 5.5, 6, 3.12), 'SBCB12': (21, 6.6, 8, 4.16)}
        truss = {3: (6.9, 1.9), 4: (9.4, 2.5), 5: (12, 3.1), 6: (14, 3.7)}
        for key, row in cat.SCREWS.items():
            head = cat.TYPES[row['part_type']]['head']
            if head == 'flat':
                self.assertEqual((row['A'], row['E'], row['B']), flat[row['size']], key)
            elif head == 'button':
                self.assertEqual((row['A'], row['E'], row['B'], row['C_min']), button[key], key)
            else:
                self.assertEqual((row['D'], row['H']), truss[row['size']], key)

    def test_counts_of_offered_codes(self):
        single = {t: sum(len(r['lengths'].split('|')) for r in cat.SCREWS.values() if r['part_type'] == t) for t in cat.TYPES}
        packs = {t: sum(len(r['set_lengths'].split('|')) for r in cat.SCREWS.values() if r['part_type'] == t and r['set_lengths'])
                 for t in cat.TYPES}
        self.assertEqual(single, {'HFBCM': 27, 'SHFBS': 27, 'HFBMB': 17, 'HBCBM': 7, 'SBCB': 6, 'HCBM': 14, 'SHCBM': 11, 'HCBMB': 9})
        self.assertEqual(packs, {'HFBCM': 27, 'SHFBS': 26, 'HFBMB': 16, 'HBCBM': 0, 'SBCB': 0, 'HCBM': 14, 'SHCBM': 9, 'HCBMB': 7})

    def test_the_letters_make_a_plausible_screw(self):
        """Known without the page: the socket is narrower than the head and the thread; the countersink needs less height than the head."""
        for key, row in cat.SCREWS.items():
            head = cat.TYPES[row['part_type']]['head']
            if head == 'truss':
                self.assertLess(row['H'], row['D'] / 2, key)
                continue
            self.assertLess(row['B'], row['size'], key)
            if head == 'flat':
                self.assertGreater(row['E'], (row['A'] - row['size']) / 2, key)
            else:
                self.assertLess(row['C_min'], row['E'], key)


class Readers(unittest.TestCase):
    def test_both_readers_agree_on_every_code(self):
        accepted = 0
        readers = rhai_reader.readers(GEN)
        for code in every_code():
            try:
                part, message = cat.parse(code), None
            except ValueError as error:
                part, message = None, str(error)
            design, shown = rhai_reader.read(GEN, code)
            self.assertEqual(shown, message, code)
            if part is None:
                continue
            accepted += 1
            reply = readers[design].parse(code)[0]
            self.assertEqual(design, f'extrusion-{part.head}-screw', code)
            self.assertEqual(reply['configuration'], part.key, code)
            self.assertEqual(reply['properties']['part_number'], part.code, code)
            self.assertEqual(reply['properties']['package_quantity'], part.pack, code)
        self.assertEqual(accepted, 118 + 99)

    def test_the_codes_the_page_marks_as_not_available(self):
        for code, words in (('HFBCM5-45', 'not a listed length'), ('HFBMB10-16', 'not offered here'), ('HFBMB4-6', 'not a listed length'),
                            ('SHFBS3-6', 'not a listed length'), ('SHCBM6-10-SET1', 'no 500-piece pack'),
                            ('HFBMB4-10-SET1', 'no 500-piece pack'), ('HBCBM6-20-SET1', 'no 500-piece pack')):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, words):
                cat.parse(code)


class Recipes(unittest.TestCase):
    def test_every_row_matches_the_data(self):
        seen = set()
        for design in ('flat', 'button', 'truss'):
            path = GEN / f'parametric/extrusion-{design}-screw/extrusion-{design}-screw.recipe.json'
            for command in json.loads(path.read_text())['commands']:
                if command['command'] != 'config.row':
                    continue
                key = command['params']['name']
                row, values = cat.SCREWS[key], command['params']['values']
                want = {'head_d': row['D'] if design == 'truss' else row['A'], 'head_h': row['H'] if design == 'truss' else row['E'],
                        'shank_d': row['size']}
                if design != 'truss':
                    want['socket_af'] = row['B']
                if design == 'button':
                    want['socket_depth'] = row['C_min']
                self.assertEqual({k.split(':')[1]: float(v) for k, v in values.items()}, want, key)
                seen.add(key)
        self.assertEqual(seen, set(cat.SCREWS))


def circle(radius, x):
    return {'start': [x, radius, 0], 'mid': [x, -radius, 0], 'end': [x, radius, 0]}


def measurement(part):
    """What inspect.measure, model.faces and model.edges report for a screw built to `part`'s numbers."""
    a, m, flat = part.A, part.size, part.head == 'flat'
    tip = part.length - part.E if flat else part.length
    faces = [{'cylinder': {'radius': m / 2, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}}]
    planes = [tip] + ([] if flat else [0])
    if part.head != 'truss':
        depth = part.C_min or .6 * part.E
        planes += [-part.E, -part.E + depth]
        for k in range(6):
            angle = math.radians(60 * k + 30)
            faces.append({'plane_normal': [0, math.cos(angle), math.sin(angle)],
                          'centroid': [-part.E + depth / 2, part.B / 2 * math.cos(angle), part.B / 2 * math.sin(angle)]})
    faces += [{'plane_normal': [1, 0, 0], 'centroid': [x, 0, 0]} for x in planes]
    body = {'closed': True, 'bbox': {'min': [-part.E, -a / 2, -a / 2], 'max': [tip, a / 2, a / 2]}}
    if flat:
        faces.append({'plane_normal': None, 'surface_type': 'cone', 'centroid': [-part.E / 2, 0, 0]})
        edges = [circle(a / 2, -part.E), circle(a / 2, -(a - m) / 2), circle(m / 2, 0), circle(m / 2, tip)]
    else:
        edges = [circle(a / 2, 0), circle(m / 2, 0), circle(m / 2, tip)]
    return {'bodies': [body]}, faces, edges


def mirrored(reply):
    """The same screw reflected in the seat plane x = 0: the head where the thread was."""
    measure, faces, edges = json.loads(json.dumps(reply))
    box = measure['bodies'][0]['bbox']
    box['min'][0], box['max'][0] = -box['max'][0], -box['min'][0]
    for face in faces:
        if face.get('centroid'):
            face['centroid'][0] *= -1
    for edge in edges:
        for point in edge.values():
            point[0] *= -1
    return measure, faces, edges


def failures(check, part, reply):
    return [r[1] for r in check.evaluate(part, *reply).rows if r[0] is False]


class Check(unittest.TestCase):
    CODES = ('HFBCM3-6', 'SHFBS12-20', 'HFBMB5-8', 'HBCBM5-10', 'SBCB12-35', 'HCBM3-6', 'SHCBM4-8', 'HCBMB6-12')

    def test_a_screw_built_to_the_table_passes(self):
        check = load_check()
        for code in self.CODES:
            with self.subTest(code=code):
                self.assertEqual(failures(check, cat.parse(code), measurement(cat.parse(code))), [])

    def test_swapped_letters_fail(self):
        import dataclasses
        check = load_check()
        for code in self.CODES:
            part = cat.parse(code)
            pairs = [('A', 'E'), ('E', 'length')] + ([('B', 'E')] if part.B and part.B != part.E else [])
            for one, two in pairs:
                if getattr(part, one) == getattr(part, two):
                    continue
                wrong = dataclasses.replace(part, **{one: getattr(part, two), two: getattr(part, one)})
                with self.subTest(code=code, swap=(one, two)):
                    self.assertTrue(failures(check, part, measurement(wrong)))

    def test_the_mirror_image_fails(self):
        check = load_check()
        for code in self.CODES:
            with self.subTest(code=code):
                part = cat.parse(code)
                self.assertTrue(failures(check, part, mirrored(measurement(part))))


if __name__ == '__main__':
    unittest.main()

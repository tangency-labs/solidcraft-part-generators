"""MISUMI one-slot 5 series brackets: the printed values, the check (sides, legs, mirror images), the recipes and the two code readers."""
import json
import math
import re
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from runtime.check import label
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.hbkts.extruded-bracket')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
MADE = list(cat.TYPES)


def built(code):
    """model.faces and the body box of the recipe's features for `code`: whole faces of each feature, not trimmed by the later ones."""
    part = GEN.parse(code)
    recipe = json.loads((GEN.dir / f'parametric/{part.design}/{part.design}.recipe.json').read_text())['commands']
    row = next(c['params'] for c in recipe if c['command'] == 'config.row' and c['params']['name'] == part.key)
    off = {k.removeprefix('suppress:') for k, v in row['values'].items() if k.startswith('suppress:') and v}
    names = {k.removeprefix('param:'): float(v) for k, v in row['values'].items() if k.startswith('param:')}

    def at(v):
        if isinstance(v, list):
            return [at(x) for x in v]
        return float(eval(v, {'__builtins__': {}}, dict(names))) if isinstance(v, str) else float(v)

    faces, box, sketch = [], [[math.inf] * 3, [-math.inf] * 3], {}

    def grow(point):
        for i in range(3):
            box[0][i], box[1][i] = min(box[0][i], point[i]), max(box[1][i], point[i])

    def flat(normal, centroid):
        faces.append({'plane_normal': normal, 'centroid': centroid})

    for command in recipe:
        name, p = command['command'], command['params']
        if p.get('name') in off:
            continue
        if name == 'sketch.create':
            sketch = {'x': at(p.get('offset', '0')), 'points': []}
        elif name == 'sketch.line':
            sketch['points'] = [at(q) for q in p['points']]
        elif name == 'solid.extrude':
            x, length, points = sketch['x'], at(p['distance']), sketch['points']
            for (a, b), (c, d) in zip(points, points[1:] + points[:1]):
                size = math.hypot(c - a, d - b)
                flat([0, (d - b) / size, (a - c) / size], [x + length / 2, (a + c) / 2, (b + d) / 2])
                if p.get('operation') != 'cut':
                    grow([x, a, b])
                    grow([x + length, a, b])
            if p['name'] == 'Tabs':
                for side in (x, x + length):
                    flat([1, 0, 0], [side, sum(q[0] for q in points) / len(points), -0.5])
        elif name == 'solid.cylinder':
            axis = {'X': [1, 0, 0], 'Y': [0, 1, 0], 'Z': [0, 0, 1]}[p['axis']]
            faces.append({'cylinder': {'radius': at(p['diameter']) / 2, 'origin': at(p['base']), 'axis': axis}})
    return {'bodies': [{'closed': True, 'bbox': {'min': box[0], 'max': box[1]}, 'volume_mm3': 1.0}]}, faces


def failed(code, change=None, measured=None):
    measurement, faces = built(measured or code)
    if change:
        change(measurement, faces)
    return [r[1] for r in checker.evaluate(GEN.parse(code), measurement, faces).rows if label(r[0]) == 'FAIL']


def mirror_x(measurement, faces):
    box = measurement['bodies'][0]['bbox']
    box['min'][0], box['max'][0] = -box['max'][0], -box['min'][0]
    for f in faces:
        point = f['cylinder']['origin'] if 'cylinder' in f else f['centroid']
        point[0] = -point[0]


def swap_y_z(measurement, faces):
    box = measurement['bodies'][0]['bbox']
    for end in ('min', 'max'):
        box[end][1], box[end][2] = box[end][2], box[end][1]
    for f in faces:
        for vector in ([f['cylinder']['origin'], f['cylinder']['axis']] if 'cylinder' in f else [f['centroid'], f['plane_normal']]):
            vector[1], vector[2] = vector[2], vector[1]


class Printed(unittest.TestCase):
    def test_outlines_and_holes_as_printed(self):
        """2019 US p.2696 and p.2697: foot, upright, width, hole diameter, hole distances."""
        keys = ('foot_len', 'up_len', 'width', 'hole_d', 'at_1')
        for code, want in {'HBLTS5': (35, 35, 14, 5.5, 25), 'HBLTS5-4': (35, 35, 14, 4.5, 25), 'HBLTV5': (35, 35, 19, 5.5, 25),
                           'HBKTS5': (35, 35, 14, 5.5, 25), 'HBLTH5': (35, 35, 12, 5.5, 25), 'HBLTSW5': (57, 57, 14, 5.5, 30),
                           'HBLTVW5': (57, 57, 19, 5.5, 30), 'HBLTF5': (37, 57, 14, 5.5, 30)}.items():
            row = cat.THICK[code]
            self.assertEqual(tuple(row[k] for k in keys), want, code)
            self.assertEqual((row['leg_t'], row['boss_at'], row['core_d']), (5, 12, 4.2), code)
        for code in ('HBKUS5', 'HBLUS5'):
            row = cat.ULTRA[code]
            self.assertEqual(tuple(row[k] for k in ('leg', 'leg_t', 'width', 'hole_d', 'at_1')), (51, 9, 14, 5.5, 41), code)
        self.assertEqual(cat.THICK['HBLTH5']['width'] / 2 - cat.THICK['HBLTH5']['hole_x'], 5)
        self.assertEqual((cat.THICK['HBLTSW5']['at_2'], cat.THICK['HBLTF5']['foot_n'], cat.THICK['HBLTF5']['up_n']), (50, 1, 2))

    def test_hblus5_cavity_is_scaled_on_its_own_figure(self):
        """The p.2696 section view is of HBKUS5 only; HBLUS5's cavity and web come from the HBLUS5 isometric."""
        keys = ('cav_off', 'cav_k', 'web_k')
        recipe = json.loads((GEN.dir / 'parametric/hbkts-ultra/hbkts-ultra.recipe.json').read_text())['commands']
        rows = {c['params']['name']: c['params']['values'] for c in recipe if c['command'] == 'config.row'}
        for code, want in {'HBLUS5': (4.8, 34.4, 39.4), 'HBKUS5': (5, 35, 40), 'HBKUSB5': (5, 35, 40)}.items():
            self.assertEqual(tuple(cat.ULTRA[code][k] for k in keys), want, code)
            self.assertEqual(tuple(float(rows[code][f'param:{k}']) for k in keys), want, code)


class Check(unittest.TestCase):
    def test_every_type_passes(self):
        for code in MADE:
            self.assertEqual(failed(code), [], code)

    def test_mirrored_eccentric_fails(self):
        for code in ('HBLTH5', 'HBLTHB5'):
            names = failed(code, mirror_x)
            self.assertIn('foot hole 1 from the +X side face', names)
            self.assertIn('upright hole 1 from the -X side face', names)

    def test_swapped_unequal_legs_fail(self):
        names = failed('HBLTF5', swap_y_z)
        self.assertIn('foot tip face, +Y', names)
        self.assertIn('foot hole count', names)

    def test_symmetric_types_are_their_own_mirror(self):
        for code in ('HBLTS5', 'HBKTS5', 'HBLTSW5', 'HBLUS5', 'HBKUS5'):
            self.assertEqual(failed(code, mirror_x), [], code)
            self.assertEqual(failed(code, swap_y_z), [], code)

    def test_other_types_fail(self):
        self.assertIn('foot hole count', failed('HBLTS5-4', measured='HBLTS5'))
        self.assertIn('+X side face', failed('HBLTV5', measured='HBLTS5'))
        self.assertIn('foot tabs stand 1 proud', failed('HBKTS5', measured='HBLTS5'))
        self.assertIn('foot underside or tabs, -Z', failed('HBLUS5', measured='HBKUS5'))


class Codes(unittest.TestCase):
    REFUSED = {
        'HBLTS': 'HBLTS: did you mean HBLTS5?',
        'HBKTS-SET': 'HBKTS-SET: did you mean HBKTS5-SET?',
        'HBLTS-4': 'HBLTS-4: did you mean HBLTS5-4?',
        'HBLTS54': 'HBLTS54: did you mean HBLTS5-4?',
        'HBLTS5C': 'HBLTS5C: did you mean HBLTS5-C?',
        'NBLTS5-4': 'did you mean HBLTS5-4?',
        'CHBLTS5-4': 'did you mean HBLTS5-4?',
        'NBLTS5-SET': 'no alteration is printed for NBLTS5',
        'HBLTSB5-C': 'C is not one printed alteration code of HBLTSB5',
        'HBKTST5-C': 'C is not one printed alteration code of HBKTST5',
        'HBKUSB5-SST': 'SST is not one printed alteration code of HBKUSB5',
        'HBLTVW5-SEC': 'SEC is not one printed alteration code of HBLTVW5',
        'HBLTS5X': 'is not an ordering code',
    }

    def test_refusals_give_the_same_words(self):
        for code, words in self.REFUSED.items():
            with self.assertRaises(ValueError, msg=code) as python:
                GEN.parse(code)
            self.assertIn(words, str(python.exception), code)
            self.assertEqual(rhai_reader.read(GEN.dir, code), (None, str(python.exception)), code)

    def test_every_offered_code_reads_alike(self):
        offered = [t for t in cat.TYPES] + [f'{t}-{a}' for t in cat.TYPES for a in cat._alts(t)]
        for code in offered + ['hblts5-4-set']:
            design, message = rhai_reader.read(GEN.dir, code)
            self.assertEqual(design, GEN.parse(code).design, message)
            self.assertEqual(READERS[design].parse(code)[0]['properties']['part_number'], code.upper())
            match = next(m for m in GEN.manifest['declares']['matches'] if re.match(m['pattern'], code, re.I))
            self.assertEqual(match['generator'], design, code)


if __name__ == '__main__':
    unittest.main()

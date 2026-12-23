"""MISUMI gas springs and brackets: printed values, both code readers, the check, the recipes and the codes."""
import copy
import dataclasses
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, recipe_units, registry
from tests import gas_spring_recipe, rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.hfgss.gas-spring')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
STEPS = {d: json.loads((GEN.dir / 'parametric' / d / (d + '.recipe.json')).read_text())['commands'] for d in READERS}


def python(code):
    try:
        return GEN.parse(code), None
    except ValueError as error:
        return None, str(error)


def built(code):
    design, message = rhai_reader.read(GEN.dir, code)
    assert design, message
    reply = READERS[design].parse(code)[0]
    return gas_spring_recipe.reply(STEPS[design], reply['configuration'])


def failures(part, parts):
    return [r[1] for r in checker.evaluate(part, *parts).rows if r[0] is False]


def codes(valid=True):
    return [c.code for c in GEN.codes() if c.valid == valid]


class Printed(unittest.TestCase):
    def test_tables(self):
        """p.2560 typed a second time."""
        hf = cat.STROKES['HFGSS']
        self.assertEqual({int(s): (r['lmax'], r['rate_percent'], r['mass_g']) for s, r in hf.items()},
                         {40: (106, 126, 49), 50: (126, 126, 55), 60: (146, 126, 61), 80: (186, 126, 73), 100: (226, 126, 84),
                          120: (266, 126, 96), 150: (326, 128, 113)})
        self.assertEqual({int(s): (r['lmax'], r['body_l'], r['mass_g']) for s, r in cat.STROKES['FRGSS'].items()},
                         {60: (171, 104.5, 140), 80: (211, 126.5, 190), 100: (251, 145.5, 200)})
        self.assertEqual({int(s): cat.forces(s) for s in cat.STROKES['FRGSS']},
                         {60: [100, 125, 150, 200], 80: [100, 150, 200, 300], 100: [100, 200, 300, 400]})
        a, b = cat.TIP['HFGSS-A'], cat.TIP['FRGSS-A']
        self.assertEqual([a[k] for k in ('body_d', 'eye_x', 'tip_total', 'eye_w', 'hole_d', 'tap_depth')], [10, 16, 21, 6, 6.1, 8])
        self.assertEqual([b[k] for k in ('body_d', 'eye_x', 'tip_total', 'eye_w', 'hole_d', 'tap_depth')], [15, 18, 25, 10, 8.1, 8])

    def test_brackets_agree_with_themselves(self):
        a, b = cat.BRACKETS['HFBRA'], cat.BRACKETS['HFBRB']
        self.assertEqual((a['width'], a['height']), (a['hole_pitch'] + 2 * a['edge'], a['hole_rise'] + 2 * a['edge']))
        self.assertEqual(b['width'], b['inner'] + 2 * b['sheet'])
        self.assertEqual(b['inner'], b['gap'] + 2 * b['spacer_t'])
        self.assertEqual(b['length'], b['hole_pitch'] + 2 * 9.5)


# Unprinted sizes, read from the vector paths of p.2560 (points). Each entry: drawn length, then the printed linear dimensions of the same
# drawing in the same direction as (drawn, printed). The value is the smallest scaling, rounded down to 0.1 mm.
A_ALONG = ((8.31, 8), (17.96, 16), (24.92, 21), (7.56, 6))
HF_B_ALONG, HF_B_ACROSS = ((11.77, 12), (23.17, 22)), ((9.72, 8), (12.10, 10))
FR_B_ALONG, FR_B_ACROSS = ((13.25, 8), (27.39, 18)), ((15.69, 12), (15.06, 13))
C_ALONG, C_ACROSS = ((29.94, 20), (42.31, 28), (13.60, 10)), ((20.03, 13),)          # across: the SW13 callout, no linear size
BRA_ALONG = ((2.39, 2.5), (6.32, 6.5), (5.66, 6), (.97, 1), (1.52, 1.5), (27.48, 28), (4.81, 5), (17.86, 18))
BRA_ACROSS = ((5.77, 6), (25.16, 26), (15.58, 16), (12.64, 13), (4.85, 5))           # not the 8, drawn as long as a 10
BRB_ALONG_PIN = ((15.07, 30), (9.19, 18), (1.84, 4), (1.46, 2.5), (6.13, 13), (1.48, 2.5), (3.58, 7), (1.20, 3))
BRB_ACROSS_PIN = ((34.40, 70), (25.13, 51), (4.56, 9.5), (2.53, 6), (17.66, 36), (.53, 1.2))
SCALED = {
    'flat_start': (6.37, A_ALONG), 'hf_shank_d': (9.59, HF_B_ACROSS), 'hf_neck_d': (5.39, HF_B_ALONG),
    'hf_flange_d': (10.62, HF_B_ALONG), 'hf_flange_t': (2.61, HF_B_ACROSS), 'fr_shank_d': (12.63, FR_B_ACROSS),
    'fr_neck_d': (8.86, FR_B_ALONG), 'fr_flange_d': (14.10, FR_B_ALONG), 'fr_flange_t': (3.80, FR_B_ACROSS),
    'boss_d': (13.60, C_ACROSS), 'neck_d': (5.65, C_ACROSS), 'boss_l': (16.56, C_ALONG), 'hex_l': (17.45, C_ALONG),
    'ring_d': (8.82, BRA_ACROSS), 'ring_t': (.49, BRA_ALONG), 'nut_t': (1.94, BRB_ALONG_PIN), 'slot_h': (1.236, BRB_ALONG_PIN),
    'collar_d': (5.72, BRB_ACROSS_PIN), 'spacer_d': (4.01, BRB_ACROSS_PIN),
}


class Scaled(unittest.TestCase):
    def test_smallest_scaling_of_the_same_drawing_and_direction(self):
        for key, (drawn, printed) in SCALED.items():
            want = int(drawn / max(d / value for d, value in printed) * 10) / 10
            self.assertEqual(cat.APPEARANCE[key], want, key)
        self.assertEqual(set(cat.APPEARANCE) - set(SCALED), {'bore_m5', 'bore_m6'})

    def test_recipes_carry_the_table_values(self):
        for design, steps in STEPS.items():
            for c in steps:
                if c['command'] == 'parameters.add' and c['params']['name'] in cat.APPEARANCE:
                    self.assertEqual(float(c['params']['expression']), cat.APPEARANCE[c['params']['name']], (design, c['params']['name']))

    def test_no_neck_borrows_the_stud_size(self):
        for design in ('hfgss-b', 'frgss-b'):
            necks = [c['params']['diameter'] for c in STEPS[design] if c['params'].get('name', '').endswith('Neck')]
            self.assertEqual(necks, [design[:2] + '_neck_d'] * 2)

    def test_no_boss_without_a_length_to_scale(self):
        measurement, faces = built('HFGSS-A-60-N100')
        self.assertEqual({f['cylinder']['radius'] for f in faces['Cylinder'] if 'cylinder' in f}, {7.5})


class Codes(unittest.TestCase):
    def test_accepted(self):
        for code in codes():
            part, message = python(code)
            self.assertIsNotNone(part, message)
            design, message = rhai_reader.read(GEN.dir, code)
            self.assertEqual(design, part.design, message)
            self.assertEqual(READERS[design].parse(code)[0]['properties']['part_number'], code)
        self.assertEqual(python('hfgss-a-60-n300')[0].code, 'HFGSS-A-60-N300')

    def test_refused_with_the_reason(self):
        for code, words in (('HFGSS-A-70-N300', 'offered: 40, 50, 60, 80, 100, 120, 150'), ('HFGSS-A-60-N410', '20 to 400 N'),
                            ('HFGSS-A-60-N10', '20 to 400 N'), ('HFGSS-A-60-N305', '10 N steps'),
                            ('HFGSS-A-60-300', 'write HFGSS-A-60-N300'), ('FRGSS-A-60-N100', 'write FRGSS-A-60-100'),
                            ('FRGSS-A-60-300', 'offered: 100 125 150 200'), ('FRGSS-A-80-125', 'offered: 100 150 200 300'),
                            ('FRGSS-B-120-100', 'offered: 60, 80, 100')):
            message = python(code)[1]
            self.assertIn(words, message, code)
            self.assertEqual(rhai_reader.read(GEN.dir, code), (None, message), code)
        for code in ('HFGSS-D-60-N300', 'FRGSS-C-60-100'):
            self.assertIsNone(python(code)[0])
            self.assertIsNone(rhai_reader.read(GEN.dir, code)[0])


class Geometry(unittest.TestCase):
    def test_every_code_builds_and_passes(self):
        for code in codes():
            self.assertEqual(failures(python(code)[0], built(code)), [], code)

    def test_unprinted_sizes_are_listed_and_never_compared(self):
        for code in codes():
            part = python(code)[0]
            measurement, faces = copy.deepcopy(built(code))
            free = checker.expected(part)[3]
            printed = checker.expected(part)[0]
            for body, listed in free.items():
                for face in faces[body]:
                    if 'cylinder' not in face:
                        continue
                    round_face = checker._cylinder(face['cylinder'])
                    on_axis = any(round_face[:2] == (axis, point) for _, axis, point in listed)
                    if on_axis and not any(checker._matches(round_face, w) for w in printed[body].values()):
                        face['cylinder']['radius'] *= 1.1
            rows = checker.evaluate(part, measurement, faces).rows
            self.assertEqual([r[1] for r in rows if r[0] is False], [], code)
            self.assertTrue([r for r in rows if r[0] == 'GAP'], code)

    def test_mirror_images_fail(self):
        for code, axes in (('HFGSS-A-60-N100', (0,)), ('HFGSS-B-60-N100', (0, 2)), ('HFGSS-C-60-N100', (0,)), ('HFBRA', (0,)),
                           ('HFBRB', (1,))):
            for axis in axes:
                measurement, faces = copy.deepcopy(built(code))
                for body in measurement['bodies']:
                    box = body['bbox']
                    box['min'][axis], box['max'][axis] = -box['max'][axis], -box['min'][axis]
                for body in faces:
                    for face in faces[body]:
                        face['centroid'][axis] *= -1
                        if 'cylinder' in face:
                            face['cylinder']['origin'][axis] *= -1
                self.assertNotEqual(failures(python(code)[0], (measurement, faces)), [], (code, axis))

    def test_swapped_values_fail(self):
        for code, a, b in (('HFGSS-A-60-N100', 'eye_x', 'tip_total'), ('HFGSS-A-60-N100', 'eye_w', 'hole_d'),
                           ('HFGSS-A-60-N100', 'rod_d', 'cyl_d'), ('HFGSS-A-60-N100', 'lmax', 'body_l'),
                           ('HFGSS-B-60-N100', 'stud_drop', 'stud_l'), ('HFGSS-B-60-N100', 'ball_x', 'ball_d'),
                           ('HFGSS-C-60-N100', 'hex_end', 'stud_l'), ('FRGSS-B-60-100', 'stud_drop', 'stud_l'),
                           ('FRGSS-A-60-100', 'eye_x', 'tip_total'), ('HFBRA', 'hole_pitch', 'hole_rise'), ('HFBRA', 'pin_seat', 'pin_end'),
                           ('HFBRA', 'face', 'bend_z'), ('HFBRB', 'spacer_t', 'gap'), ('HFBRB', 'head_t', 'collar_t'),
                           ('HFBRB', 'width', 'inner')):
            part = python(code)[0]
            size = dict(part.size, **{a: part.size[b], b: part.size[a]})
            self.assertNotEqual(size, part.size, (code, a, b))
            self.assertNotEqual(failures(dataclasses.replace(part, size=size), built(code)), [], (code, a, b))

    def test_length_runs_between_the_tip_faces(self):
        measurement = built('HFGSS-A-40-N20')[0]
        box = {b['name']: b['bbox'] for b in measurement['bodies']}
        self.assertEqual((box['Rod end tip']['max'][0], box['Cylinder end tip']['min'][0]), (0, 106))
        self.assertEqual((box['Cylinder']['min'][0], box['Cylinder']['max'][0]), (40, 106))


class Recipe(unittest.TestCase):
    def test_static_checks(self):
        for design, steps in STEPS.items():
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [], design)
            self.assertEqual(recipe_units.check(steps)[0], [], design)
            self.assertLessEqual(sum(c['command'] == 'parameters.add' for c in steps), 64)


if __name__ == '__main__':
    unittest.main()

"""MISUMI door catches: printed values, both code readers, the check, the recipes and the codes."""
import copy
import dataclasses
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, recipe_units, registry
from tests import catch_recipe, rhai_reader

ID = 'misumi.catch.door-catch'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
STEPS = {d: json.loads((GEN.dir / 'parametric' / d / (d + '.recipe.json')).read_text())['commands'] for d in READERS}


def python(code):
    try:
        return GEN.parse(code), None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READERS[design].parse(code)[0], None


def built(code):
    part = python(code)[0]
    reply = solidcraft(code)[0]
    return catch_recipe.reply(STEPS[part.design], reply['configuration'], reply['parameters'])


def failures(part, parts):
    return [r[1] for r in checker.evaluate(part, *parts).rows if r[0] is False]


def codes(valid=True):
    return [c.code for c in GEN.codes() if c.valid == valid]


class Printed(unittest.TestCase):
    def test_tables(self):
        """p.3270 typed a second time."""
        jm = {'JMCG1W': (26, 18, 6, 24.5, 17, 2.5, 3.3, 6, 3.3), 'JMCG2B': (24, 17, 7, 22, 15.5, 2, 2.5, 5.5, 2.5),
              'JMCG2W': (24, 17, 7, 22, 15.5, 2, 2.5, 5.5, 2.5)}
        for code, want in jm.items():
            row = cat.TABLES['jmcg'][code]
            self.assertEqual(tuple(row[k] for k in ('a_w', 'b_pitch', 'e_pos', 'g_w', 'h_pitch', 'l_t', 'd1_w', 'd1_l', 'd2')), want, code)
        self.assertEqual([cat.TABLES['mgcc'][f'MGCC{n}']['mass_g'] for n in range(1, 5)], [21, 22, 24, 25])
        self.assertEqual(cat.TABLES['mgccu']['MGCCU1']['closed'], 2 * cat.TABLES['mgccu']['MGCCU1']['high'])

    def test_unprinted_recess_radius_is_declared(self):
        """The corners at the inner end of the MGCCU screw recess have no printed radius: a table value of its own, named as not guaranteed."""
        self.assertEqual(cat.APPEARANCE['recess_r'], 5.0)
        self.assertIn('inner end of each screw recess', (GEN.dir / 'generator.toml').read_text())
        names = [c['params']['name'] for c in STEPS['mgccu-catch'] if c['command'] == 'parameters.add']
        self.assertIn('recess_r', names)
        self.assertNotIn('(pitch-flat_l)/2', json.dumps(STEPS['mgccu-catch']))


    def test_recipes_carry_the_table_values(self):
        for design, steps in STEPS.items():
            for c in steps:
                if c['command'] == 'parameters.add' and c['params']['name'] in cat.APPEARANCE:
                    self.assertEqual(float(c['params']['expression']), cat.APPEARANCE[c['params']['name']], (design, c['params']['name']))


class Codes(unittest.TestCase):
    def test_accepted(self):
        for code in codes():
            part, message = python(code)
            self.assertIsNotNone(part, message)
            self.assertEqual(solidcraft(code)[0]['properties']['part_number'], code)
        self.assertEqual(python('mgcc-3')[0].code, 'MGCC3')

    def test_both_readers_refuse_with_the_same_words(self):
        for code, words in (('MGCC5', 'offered: 1, 2, 3, 4'), ('MGCCU2', 'offered: 1'), ('JMCG1B', 'write JMCG1W'),
                            ('JMCG1', 'write JMCG1W'), ('JMCG2', 'JMCG2B or JMCG2W'), ('JMCG3W', 'offered: 1W, 2B, 2W'),
                            ('MGCC1W', 'offered: 1, 2, 3, 4')):
            for reader in (python, solidcraft):
                part, message = reader(code)
                self.assertIsNone(part, code)
                self.assertIn(words, message, code)
            self.assertEqual(python(code)[1], solidcraft(code)[1], code)


class Geometry(unittest.TestCase):
    def test_every_code_builds_and_passes(self):
        for code in codes():
            self.assertEqual(failures(python(code)[0], built(code)), [], code)

    def test_unprinted_sizes_are_listed_and_never_compared(self):
        other = {'strike_z': '0.9', 'jaw_x1': '16.2'}                   # the MGCCU arcs are changed on the faces below
        for code in codes():
            part, reply = python(code)[0], solidcraft(code)[0]
            steps = copy.deepcopy(STEPS[part.design])
            for c in steps:
                if c['command'] == 'parameters.add' and c['params']['name'] in other:
                    c['params']['expression'] = other[c['params']['name']]
            built_other = catch_recipe.reply(steps, reply['configuration'], reply['parameters'])
            if part.family == 'mgccu':
                for faces in built_other[1].values():
                    for face in faces:
                        round_face = face.get('cylinder')
                        if not round_face:
                            continue
                        origin, r = round_face['origin'], round_face['radius']
                        if abs(r - cat.APPEARANCE['recess_r']) < .005:              # another radius, still on the recess wall
                            origin[1] += (1 if origin[1] > 0 else -1) * 1.0
                            round_face['radius'] = r - 1.0
                        elif r > 10:                                                # another end radius, still reaching the length
                            origin[0] += (1 if origin[0] > 0 else -1) * 1.0
                            round_face['radius'] = r - 1.0
            rows = checker.evaluate(part, *built_other).rows
            self.assertEqual([r[1] for r in rows if r[0] is False], [], code)
            self.assertTrue([r for r in rows if r[0] == 'GAP'], code)

    def test_mirror_images_fail(self):
        for code, axes in (('MGCC3', (1, 2)), ('MGCCU1', (2,)), ('JMCG1W', (0, 2))):
            for axis in axes:
                measurement, faces, edges = copy.deepcopy(built(code))
                for body in measurement['bodies']:
                    box = body['bbox']
                    box['min'][axis], box['max'][axis] = -box['max'][axis], -box['min'][axis]
                for body in faces:
                    for face in faces[body]:
                        face['centroid'][axis] *= -1
                        if 'cylinder' in face:
                            face['cylinder']['origin'][axis] *= -1
                        else:
                            face['plane_normal'][axis] *= -1
                for body in edges:
                    for edge in edges[body]:
                        for point in edge.values():
                            point[axis] *= -1
                self.assertNotEqual(failures(python(code)[0], (measurement, faces, edges)), [], (code, axis))

    def test_swapped_letters_fail(self):
        for code, a, b in (('MGCC3', 'body_l', 'ear_pitch'), ('MGCC3', 'wall_t', 'foot_t'), ('MGCC3', 'ear_h', 'body_h'),
                           ('MGCC3', 'plate_pitch', 'ear_pitch'), ('MGCC3', 'sink_d', 'plate_hole'), ('MGCC3', 'hole_h', 'slot_c'),
                           ('MGCCU1', 'slot_l', 'slot_w'), ('MGCCU1', 'flat_l', 'pitch'), ('MGCCU1', 'high', 'low'),
                           ('MGCCU1', 'rec_w', 'wid'), ('JMCG1W', 'a_w', 'g_w'), ('JMCG1W', 'b_pitch', 'h_pitch'), ('JMCG1W', 'e_pos', 'l_t'),
                           ('JMCG2B', 'd1_w', 'd1_l'), ('JMCG1W', 'strike_t', 'l_t'), ('JMCG1W', 'total', 'tip')):
            part = python(code)[0]
            size = dict(part.size, **{a: part.size[b], b: part.size[a]})
            if size == part.size:
                continue
            self.assertNotEqual(failures(dataclasses.replace(part, size=size), built(code)), [], (code, a, b))


class Recipe(unittest.TestCase):
    def test_static_checks(self):
        for design, steps in STEPS.items():
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [], design)
            self.assertEqual(recipe_units.check(steps)[0], [], design)
            self.assertLessEqual(sum(c['command'] == 'parameters.add' for c in steps), 64)


if __name__ == '__main__':
    unittest.main()

"""MISUMI H type timing pulleys (ATP, ATPA, ATPT families): printed values, both code readers, the check, the recipe and the codes."""
import dataclasses
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, recipe_units, registry
from tests import pulley_recipe, rhai_reader

ID = 'misumi.atp.timing-pulley'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/atp-pulley'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['atp-pulley']
STEPS = json.loads((PKG / 'atp-pulley.recipe.json').read_text())['commands']

# 2019 US p.1360, typed from the page a second time: teeth -> (P.D., O.D., D, F, E, E of the D shape).
PRINTED = {14: (56.60, 55.22, 39, 61, 45, None), 19: (76.81, 75.44, 50, 87, 67, None), 26: (105.11, 103.73, 63, 111, 90, None),
           36: (145.53, 144.16, 71, 152, 130, None), 38: (153.62, 152.24, 88, 165, 140, 126), 44: (177.87, 176.50, 88, 190, 170, 152),
           50: (202.13, 200.76, 88, 210, 185, 175), 60: (242.55, 241.18, 88, None, 216, 216), 72: (291.06, 289.69, 88, None, 265, 265)}
WIDTH = {'H075': (21, 26, 41, None, None), 'H100': (27, 32, 47, 53, 58), 'H150': (40, 45, 60, 65, 70), 'H200': (54, 59, 74, None, None)}


def python(code):
    try:
        return GEN.parse(code), None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READER.parse(code)[0], None


def built(code):
    reply, message = solidcraft(code)
    assert reply, message
    return pulley_recipe.reply(STEPS, reply['configuration'], reply['parameters'])


def failures(part, measurement, faces):
    return [r[1] for r in checker.evaluate(part, measurement, faces).rows if r[0] is False]


def sweep():
    """Codes around every printed limit: each teeth row, width, shape and specification."""
    for key, row in cat.TEETH.items():
        teeth = key[1:]
        for width in ('H075', 'H100', 'H150', 'H200', 'H300', 'H050'):
            for shape in 'ABD':
                head = f'ATP{teeth}{width}-{shape}-'
                yield head + 'H25'
                if width != 'H150':
                    continue
                side = 'a' if shape == 'A' else 'b'
                for spec, column in (('H', 'h_'), ('P', 'p_'), ('N', 'n_'), ('HU', 'hu_'), ('PU', 'hu_')):
                    if not row[column + side]:
                        continue
                    for end in row[column + side].split(':'):
                        if spec in ('HU', 'PU'):
                            at = cat.LETTERS.index(end)
                            values = cat.LETTERS[max(at - 1, 0):at + 2]
                        else:
                            values = (int(end) - 1, int(end), int(end) + 1, 65, 66)
                        for value in values:
                            yield f'{head}{spec}{value}'
                if row['v_d_' + side]:
                    low, high = map(int, row['v_d_' + side].split(':'))
                    z0, z1 = map(int, row['v_z_' + side].split(':'))
                    for spec in 'VF':
                        for d, z, j in ((low, z1, '10'), (low, z1 + 1, '10'), (low, z0 - 1, '10'), (high, high + 1, '10'), (low, low + 2, '2.9'),
                                        (low, low + 2, '3'), (low, low + 2, '42.0'), (low, low + 2, '42.1'), (low, low + 2, '57'),
                                        (low, low + 2, '57.1'), (high + 1, z1, '10')):
                            yield f'{head}{spec}{d}-Z{z}-J{j}'
                if row['y_qr']:
                    low = int(row['y_d'].split(':')[0])
                    q0, q1 = map(int, row['y_qr'].split(':'))
                    for spec in ('Y', 'WB'):
                        for d, q, r, s, t in ((low, q1, q0, 9, 9), (low, q1 + 1, q0, 9, 9), (low, q1, q0 - 1, 9, 9), (q0, q0 + 1, q0 + 4, 9, 9),
                                              (q0, q0 + 4, q0 + 1, 9, 9), (low, q0 + 3, q0 + 3, 9, 9), (low, q1, q0 + 2, 2, 9),
                                              (low, q1, q0 + 2, 9, 29), (low, q1, q0 + 2, 28, 15)):
                            yield f'{head}{spec}{d}-Q{q}-R{r}-S{s}-T{t}'


class PrintedValues(unittest.TestCase):
    def test_tables(self):
        for teeth, (pd, od, hub, flange, e, ed) in PRINTED.items():
            row = cat.TEETH[f'T{teeth}']
            got = tuple(float(row[k]) if row[k] else None for k in ('pd', 'od', 'hub_d', 'flange_f', 'e_ab', 'e_d'))
            self.assertEqual(got, (pd, od, hub, flange, e, ed), teeth)
        for width, printed in WIDTH.items():
            got = tuple(float(v) if v else None for v in (cat.WIDTHS[width][k] for k in ('part_a', 'part_w', 'l_14_36', 'l_38_60', 'l_72')))
            self.assertEqual(got, printed, width)

    def test_overall_width_is_the_clear_width_and_2_5_each_side(self):
        for width, row in cat.WIDTHS.items():
            self.assertEqual(float(row['part_w']), float(row['part_a']) + 5, width)


class Readers(unittest.TestCase):
    def test_both_readers_give_the_same_verdict_and_message(self):
        accepted = refused = 0
        for code in sweep():
            part, message = python(code)
            reply, other = solidcraft(code)
            self.assertEqual(message, other, code)
            if part:
                self.assertEqual(reply['properties']['part_number'], part.code)
                accepted += 1
            else:
                refused += 1
        self.assertGreater(accepted, 300)
        self.assertGreater(refused, 300)

    def test_refusals_say_why_and_name_a_near_code(self):
        for code, words in (
                ('ATP30H150-A-N52', 'did you mean ATP30H150-A-N50?'),
                ('ATP30H150-A-N55', 'ends at 50N'),
                ('ATP30H150-A-N56', 'did you mean ATP30H150-A-N50?'),
                ('ATP18H150-B-N36', 'did you mean ATP18H150-B-N35?'),
                ('ATP18H150-B-N11', 'did you mean ATP18H150-B-N12?'),
                ('ATP18H150-B-C20', 'keyway dimensions'),
                ('ATP18H150-B-NUJ', 'keyway dimensions'),
                ('ATP18H300-A-H20', 'H300 is not offered'),
                ('ATP18H050-A-H20', 'not a belt width'),
                ('ATP23H150-A-H20', '23 teeth is not offered'),
                ('ATPA38H150-A-H20', 'aluminum type'),
                ('ATP38H075-A-H20', 'offered up to 36 teeth'),
                ('ATP38H150-B-H25', 'offered: A and D'),
                ('ATP60H150-A-H30', 'offered: D'),
                ('ATP18H150-D-H20', 'offered: A and B'),
                ('ATP50H150-D-H25', 'prints E (175)'),
                ('ATP18H150-K-H20', 'not a pulley shape'),
                ('ATP40H150-D-V25-Z40-J10', 'not available for the D shape'),
                ('ATP18H150-A-F20-Z30-J10', 'B shape only'),
                ('ATP18H150-B-Y20-Q30-R30-S5-T5', 'A shape only'),
                ('ATP18H150-A-H57', 'did you mean ATP18H150-A-H56?'),
                ('ATP18H150-B-H11', 'did you mean ATP18H150-B-H12?'),
                ('ATP18H150-A-PUE', 'headed P / N / C'),
                ('ATP18H150-A-PUG', 'headed P / N / C'),
                ('ATP18H150-A-HUE', 'did you mean ATP18H150-A-HUF?'),
                ('ATP18H150-B-F20-Z20-J10', 'no step'),
                ('ATP30H150-A-P66', 'did you mean ATP30H150-A-P65?'),
                ('ATP30H150-A-P71', 'did you mean ATP30H150-A-P65?'),
                ('ATP18H150-A-V20-Z21-J10', 'Z - d must be at least 2'),
                ('ATP18H150-A-V20-Z38-J42.5', 'J must be from 3.0 to 42 mm, W - 3.0'),
                ('ATP18H150-A-Y25-Q26-R30-S9-T9', 'Q - d must be at least 2'),
                ('ATP18H150-A-Y25-Q30-R30-S22-T21', 'S + T must be at most 42 mm'),
                ('ATP18H150-A-WB20-Q30-R29-S9-T9', 'Q - R must be at least 2'),
                ('ATP18H150-B-H20-KSC30-K4', 'alteration KSC30 is not modeled'),
                ('ATP18H150-B-H20-BC6.5', 'alteration BC6.5 is not modeled'),
                ('ATP18H150-B-H20-XYZ', 'not written as the catalog orders it'),
                ('ATP18H150-A-V20', 'expected ATP18H150-A-V<d>-Z<Z>-J<J>'),
                ('ATP18H150-A-H020', 'not written as the catalog orders it')):
            for reader in (python, solidcraft):
                part, message = reader(code)
                self.assertIsNone(part, code)
                self.assertIn(words, message, code)


class Geometry(unittest.TestCase):
    def test_every_accepted_code_of_the_sweep_builds_and_passes_the_check(self):
        count = 0
        for code in sweep():
            part, _ = python(code)
            if not part:
                continue
            measurement, faces = built(code)
            self.assertEqual(failures(part, measurement, faces), [], code)
            count += 1
        self.assertGreater(count, 300)

    def test_tapped_holes_by_bore(self):
        for code, thread in (('ATP18H150-A-P12', 'M4'), ('ATP18H150-A-P13', 'M5'), ('ATP18H150-A-P18', 'M6'), ('ATP18H150-B-P31', 'M8'),
                             ('ATP30H150-A-P47', 'M10'), ('ATP40H150-D-P50', 'M10')):
            part = python(code)[0]
            self.assertEqual(part.thread, thread + ' (Coarse)', code)
            reply = solidcraft(code)[0]
            self.assertEqual(reply['parameters']['screw'], int(thread[1:]), code)
        self.assertEqual(python('ATP18H150-B-P20')[0].screw_x, 60 - 8)
        self.assertEqual(python('ATP40H100-D-P25')[0].screw_x, 53 - 15)
        self.assertEqual(python('ATP18H150-A-P20')[0].screw_x, 22.5)

    def test_the_check_fails_for_the_mirror_image(self):
        for code in ('ATP18H150-B-H20', 'ATP18H150-B-P20', 'ATP40H100-D-H25', 'ATP18H150-A-V20-Z38-J10', 'ATP18H150-B-F20-Z40-J10',
                     'ATP30H150-A-Y25-Q42-R42-S9-T11', 'ATP30H150-A-WB25-Q50-R40-S9-T9'):
            part = python(code)[0]
            measurement, faces = built(code)
            turned = []
            for face in faces:
                face = dict(face, centroid=[part.overall - face['centroid'][0], *face['centroid'][1:]])
                if 'plane_normal' in face:
                    face['plane_normal'] = [-face['plane_normal'][0], 0, 0]
                turned.append(face)
            self.assertNotEqual(failures(part, measurement, turned), [], code)

    def test_the_check_fails_for_swapped_letters(self):
        for code, a, b in (('ATP18H150-B-H20', 'od', 'flange_f'), ('ATP18H150-B-H20', 'hub_d', 'shoulder_e'),
                           ('ATP18H150-B-H20', 'width_w', 'overall'), ('ATP40H100-D-H25', 'shoulder_e', 'hub_d'),
                           ('ATP18H150-A-V20-Z38-J10', 'near_d', 'near_h'), ('ATP30H150-A-Y25-Q44-R40-S9-T11', 'near_d', 'far_d'),
                           ('ATP30H150-A-Y25-Q44-R40-S9-T11', 'near_h', 'far_h'), ('ATP30H150-A-WB25-Q50-R40-S9-T9', 'near_d', 'near2_d')):
            part = python(code)[0]
            swapped = dataclasses.replace(part, **{a: getattr(part, b), b: getattr(part, a)})
            self.assertNotEqual(failures(swapped, *built(code)), [], (code, a, b))


class Keyway(unittest.TestCase):
    def test_every_n_bore_of_every_row_builds_and_passes(self):
        """The floor stays inside the material and the screw over the keyway still has length."""
        count = 0
        for key, row in cat.TEETH.items():
            for shape, side in (('A', 'a'), ('B', 'b'), ('D', 'b')):
                if not row['n_' + side]:
                    continue
                low, high = map(int, row['n_' + side].split(':'))
                for d in range(low, min(high, 50) + 1):
                    code = f'ATP{key[1:]}H150-{shape}-N{d}'
                    part, message = python(code)
                    if not part:
                        self.assertIn('shape', message, code)
                        continue
                    self.assertEqual(solidcraft(code)[1], None, code)
                    self.assertEqual(failures(part, *built(code)), [], code)
                    self.assertGreater(part.screw_reach - part.bore / 2 - part.key_t, 1, code)
                    count += 1
        self.assertGreater(count, 500)

    def test_printed_keyways(self):
        for d, printed in ((12, (4, 1.8)), (13, (5, 2.3)), (17, (5, 2.3)), (18, (6, 2.8)), (22, (6, 2.8)), (23, (8, 3.3)),
                           (30, (8, 3.3)), (31, (10, 3.3)), (38, (10, 3.3)), (39, (12, 3.3)), (44, (12, 3.3)), (45, (14, 3.8)),
                           (50, (14, 3.8))):
            part = python(f'ATP40H100-D-N{max(d, 20)}')[0] if d >= 20 else python(f'ATP18H150-A-N{d}')[0]
            self.assertEqual((part.key_b, part.key_t), printed, d)

    def test_a_wrong_keyway_fails_the_check(self):
        code = 'ATP18H150-B-N20'
        part = python(code)[0]
        measurement, faces = built(code)
        for change in (dict(key_b=8.0), dict(key_t=3.3), dict(key_b=0.0, key_t=0.0)):
            self.assertNotEqual(failures(dataclasses.replace(part, **change), measurement, faces), [], change)
        mirrored = [dict(f, centroid=[*f['centroid'][:2], -f['centroid'][2]]) for f in faces]
        self.assertNotEqual(failures(part, measurement, mirrored), [])


class Recipe(unittest.TestCase):
    def test_static_checks(self):
        self.assertEqual(recipe_units.check(STEPS)[0], [])
        self.assertLessEqual(sum(c['command'] == 'parameters.add' for c in STEPS), 64)

    def test_a_step_of_one_millimeter_is_refused_on_v_only(self):
        """p.1360 prints Z - d >= 2 for V; F has no such line."""
        self.assertIn('Z - d must be at least 2', python('ATP18H150-B-V20-Z21-J10')[1])
        self.assertIsNone(solidcraft('ATP18H150-B-F20-Z21-J10')[1])
        part, message = python('ATP18H150-B-F20-Z21-J10')
        self.assertIsNone(message)
        self.assertEqual(failures(part, *built(part.code)), [])

    def test_thread_faces_and_starts_are_numbers(self):
        """SolidCraft reads them as numbers; only the thread length may be an expression."""
        for c in STEPS:
            if c['command'] == 'solid.thread':
                for point in [f['point'] for f in c['params']['faces']] + [c['params']['from']]:
                    self.assertTrue(all(isinstance(v, (int, float)) for v in point), c['params']['name'])

    def test_one_tapped_size_at_a_time(self):
        reply = solidcraft('ATP18H150-B-P20')[0]
        _, _, holes = pulley_recipe.build(STEPS, reply['configuration'], reply['parameters'])
        self.assertEqual([h[2] for h in holes], [2.5, 2.5])


class Codes(unittest.TestCase):
    def test_every_code_of_the_list(self):
        rows = set()
        for line in (GEN.dir / 'codes.txt').read_text().splitlines():
            if not line or line.startswith('#'):
                continue
            code = line.split()[0]
            if code.startswith('!'):
                self.assertIsNone(python(code[1:])[0], code)
                self.assertIsNone(solidcraft(code[1:])[0], code)
                continue
            part, message = python(code)
            self.assertIsNotNone(part, message)
            self.assertEqual(failures(part, *built(code)), [], code)
            rows.add((part.teeth, part.width))
        self.assertEqual(len(rows), sum(c['command'] == 'config.row' for c in STEPS))


class CoaxialDiameters(unittest.TestCase):
    def test_an_inch_bore_halfway_between_two_roundings(self):
        """SolidCraft measures 47.625 a float bit above or below it: both are the printed R bore."""
        part = GEN.parse('ATPA16H075-A-HUR')
        printed = [d for _, d, *_ in checker.expected_cylinders(part)]
        self.assertIn(47.625, printed)

        def state(diameters):
            faces = [{'cylinder': {'radius': d / 2, 'axis': [1, 0, 0]}, 'centroid': [0, 0, 0]} for d in diameters]
            rows = checker.evaluate(part, {'bodies': []}, faces)
            return next(r[0] for r in rows.rows if r[1] == 'coaxial diameters')

        good = state(printed)
        for noise in (-1e-11, 1e-11):
            self.assertEqual(state([d + noise for d in printed]), good, noise)
        for wrong in ([d + .01 if d == 47.625 else d for d in printed], printed + [47.64], [d for d in printed if d != 47.625]):
            self.assertNotEqual(state(wrong), good)


if __name__ == '__main__':
    unittest.main()

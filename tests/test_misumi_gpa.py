"""MISUMI GPA 2GT timing pulleys: the printed values, the check, the recipe rows, the code reader."""
import csv
import dataclasses
import importlib.util
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/misumi/gpa/timing-pulley'
DESIGN = GEN / 'parametric/gpa-pulley'
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('misumi_gpa_catalogue', GEN / 'src/catalogue.py')
cat = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cat
spec.loader.exec_module(cat)


def load_check():
    from runtime import registry
    generator = [g for g in registry.generators() if g.id == 'misumi.gpa.timing-pulley'][0]
    return generator.module('check')


def reader(code):
    """Mirror generator.rhai from its generated tables only: (part number, configuration, bore)."""
    from runtime import fieldtemplate
    from tests import rhai_reader
    from runtime.table import read_csv
    match = fieldtemplate.load(DESIGN).match(code)
    if match is None:
        raise ValueError('no template matches')
    if match[0] > 0:             # a hyphen is missing: the refusal of the real generator.rhai
        raise ValueError(rhai_reader.read(GEN, code)[1])
    f = match[1]
    pulleys = {r['key']: r for r in read_csv(DESIGN / 'tables/pulleys.csv')}
    teeth, width, shape, bore = str(f['teeth']), str(f['width']), str(f['shape']), str(f['bore'])
    name = f'GPA{teeth}GT2{width}-{shape}-H{bore}'
    row = pulleys.get('T' + teeth)
    if row is None:
        raise ValueError(f'{name}: {teeth} teeth is not offered (2019 US catalog p.1340); offered: '
                         '14, 15, 16, 18, 20, 21, 22, 24, 25, 26, 28, 30, 32, 34, 36, 38, 40, 44, 48, 50, 60')
    if shape != 'A':
        raise ValueError(f'{name}: shape {shape} is not modeled here; only the A shape (flanged, no hub) is offered (2019 US catalog p.1340)')
    listed = str(row['bores_a_h']).split('|')
    if bore not in listed:
        raise ValueError(f'{name}: bore {bore} mm is not offered for {teeth} teeth (A shape, H round hole, whole millimeters, '
                         f"2019 US catalog p.1340); offered: {', '.join(listed)}")
    return f'GPA{teeth}GT2{width}-A-H{bore}', f'T{teeth}GT2{width}', int(bore)


def python(code):
    p = cat.parse(code)
    return p.code, p.key, p.bore


def measurement(part, grooved=False):
    """What inspect.measure and model.faces report for a pulley built to `part`'s numbers."""
    axis = [1, 0, 0]
    gap, end, t, w = part.edge_gap, part.edge_gap + part.belt_a, part.flange_t, part.width_w
    if grooved:         # version 0.1.2: the flanges at the outer ends, a groove of diameter E between flange and teeth
        steps = [(0, part.flange_f), (t, part.body_e), (gap, part.od), (end, part.body_e), (w - t, part.flange_f), (w, 0)]
    else:
        steps = [(0, part.body_e), (gap - t, part.flange_f), (gap, part.od), (end, part.flange_f), (end + t, part.body_e), (w, 0)]
    faces = [{'cylinder': {'radius': part.bore / 2, 'origin': [0, 0, 0], 'axis': axis}, 'centroid': [w / 2, 0, 0]}]
    before = 0
    for (x, d), (after, _) in zip(steps, steps[1:] + [(w, 0)]):
        faces.append({'plane_normal': [-1 if d > before else 1, 0, 0], 'centroid': [x, 0, 0]})     # outward normals
        if d:
            faces.append({'cylinder': {'radius': d / 2, 'origin': [0, 0, 0], 'axis': axis}, 'centroid': [(x + after) / 2, 0, 0]})
        before = d
    f = part.flange_f / 2
    body = {'closed': True, 'bbox': {'min': [0, -f, -f], 'max': [part.width_w, f, f]}}
    return {'bodies': [body]}, faces


class PrintedValues(unittest.TestCase):
    def test_drawing_values(self):
        """Pinned to the printed 2GT table: teeth -> (P.D., O.D., E, F)."""
        printed = {14: (8.91, 8.40, 6, 13), 15: (9.55, 9.04, 7, 14), 16: (10.19, 9.68, 7, 14), 18: (11.46, 10.95, 8, 16),
                   20: (12.73, 12.22, 9, 17), 21: (13.37, 12.86, 10, 18), 22: (14.01, 13.50, 10, 18), 24: (15.28, 14.77, 12, 20),
                   25: (15.92, 15.41, 12, 20), 26: (16.55, 16.04, 12, 21), 28: (17.83, 17.32, 14, 23), 30: (19.10, 18.59, 15, 24),
                   32: (20.37, 19.86, 17, 25), 34: (21.65, 21.14, 18, 27), 36: (22.92, 22.41, 18, 27), 38: (24.19, 23.68, 20, 29),
                   40: (25.46, 24.95, 21, 30), 44: (28.01, 27.50, 23, 32), 48: (30.56, 30.05, 26, 35), 50: (31.83, 31.32, 27, 36),
                   60: (38.20, 37.69, 33, 42)}
        self.assertEqual(sorted(r['teeth'] for r in cat.PULLEYS.values()), sorted(printed))
        for teeth, values in printed.items():
            row = cat.PULLEYS['T%d' % teeth]
            self.assertEqual((row['pd'], row['od'], row['body_e'], row['flange_f']), values, teeth)

    def test_widths(self):
        got = {k: (r['belt_mm'], r['part_a'], r['part_w'], r['flange_t'], r['edge_gap']) for k, r in cat.WIDTHS.items()}
        self.assertEqual(got, {'GT2040': (4, 5, 8.3, 1, 1.65), 'GT2060': (6, 7, 10.3, 1, 1.65), 'GT2090': (9, 10, 13.3, 1, 1.65)})
        for r in cat.WIDTHS.values():
            self.assertAlmostEqual(r['part_a'] + 2 * r['edge_gap'], r['part_w'])

    def test_bore_lists(self):
        bores = lambda teeth: [int(x) for x in cat.bores_of(teeth)]
        self.assertEqual(bores(14), [3])
        self.assertEqual(bores(16), [3, 4])
        self.assertEqual(bores(18), [4, 5])
        self.assertEqual(bores(20), [4, 5, 6])
        self.assertEqual(bores(24), [5, 6, 7, 8])
        self.assertEqual(bores(32), list(range(5, 14)))
        self.assertEqual(bores(60), list(range(8, 30)))
        for row in cat.PULLEYS.values():
            values = bores(row['teeth'])
            self.assertEqual(values, sorted(set(values)), row['teeth'])

    def test_counts(self):
        self.assertEqual(sum(len(cat.bores_of(r['teeth'])) for r in cat.PULLEYS.values()), 158)
        self.assertEqual(len(cat.all_codes()), 474)

    def test_voron_rows(self):
        """The Voron pulleys the page offers; the others are refused, never guessed."""
        for code in ('GPA20GT2060-A-H5', 'GPA20GT2090-A-H5'):
            part = cat.parse(code)
            self.assertEqual((part.teeth, part.bore, part.od, part.flange_f), (20, 5, 12.22, 17))
        for code in ('GPA16GT2060-A-H5', 'GPA80GT2060-A-H5', 'GPA20GT2060-B-H5'):
            with self.assertRaises(ValueError, msg=code):
                cat.parse(code)

    def test_geometry_is_consistent(self):
        for code in cat.all_codes():
            p = cat.parse(code)
            self.assertLess(p.bore, p.body_e, code)
            self.assertLess(p.body_e, p.od, code)
            self.assertLess(p.od, p.flange_f, code)
            self.assertAlmostEqual(p.pd - p.od, 0.51, places=2, msg=code)  # 2GT: O.D. is P.D. minus twice the pitch line offset


class SpecCheck(unittest.TestCase):
    def test_a_built_pulley_passes(self):
        check = load_check()
        for code in ('GPA20GT2060-A-H5', 'GPA20GT2090-A-H5', 'GPA14GT2040-A-H3', 'GPA60GT2090-A-H29'):
            part = cat.parse(code)
            rows = check.evaluate(part, *measurement(part))
            failed = [r for r in rows.rows if r[0] is False]
            self.assertEqual(failed, [], code)

    def test_a_wrong_value_is_caught(self):
        """A pulley built to a deliberately wrong table value fails the check against the printed value."""
        check = load_check()
        part = cat.parse('GPA20GT2060-A-H5')
        for field, wrong in (('bore', 6), ('body_e', 10), ('od', 12.5), ('flange_f', 18), ('width_w', 11.3), ('belt_a', 8),
                             ('flange_t', 1.5), ('edge_gap', 2)):
            bad = dataclasses.replace(part, **{field: wrong})
            rows = check.evaluate(part, *measurement(bad))
            self.assertTrue([r for r in rows.rows if r[0] is False], field)


    def test_a_groove_beside_the_teeth_is_caught(self):
        """The shape of version 0.1.2 for every code: 1.3 mm too wide between the flanges, E inside instead of outside them."""
        check = load_check()
        for code in cat.all_codes():
            part = cat.parse(code)
            rows = {r[1]: r for r in check.evaluate(part, *measurement(part, grooved=True)).rows}
            self.assertIs(rows['A clear width between the flanges'][0], False, code)
            self.assertAlmostEqual(float(rows['A clear width between the flanges'][3]), part.belt_a + 1.3, places=4)
            for name in ('x of the E shoulder center, near end', 'x of the E shoulder center, far end', 'x of flange outer face (1.65 - t)'):
                self.assertIs(rows[name][0], False, (code, name))


class Recipe(unittest.TestCase):
    @staticmethod
    def g(value):
        return ('%.4f' % float(value)).rstrip('0').rstrip('.')

    def rows(self):
        commands = json.loads((DESIGN / 'gpa-pulley.recipe.json').read_text())['commands']
        return {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}

    def test_recipe_rows_match_data(self):
        pulleys = list(csv.DictReader((GEN / 'data/pulleys.csv').open()))
        widths = list(csv.DictReader((GEN / 'data/widths.csv').open()))
        want = {}
        for p in pulleys:
            for w in widths:
                want[f"{p['key']}{w['key']}"] = {
                    'param:od': self.g(p['od']), 'param:body_d': self.g(p['body_e']), 'param:flange_d': self.g(p['flange_f']),
                    'param:belt_a': self.g(w['part_a']), 'param:width_w': self.g(w['part_w']),
                    'param:flange_t': self.g(w['flange_t']), 'param:edge_gap': self.g(w['edge_gap'])}
        self.assertEqual(self.rows(), want)
        self.assertEqual(len(want), 63)

    def test_a_wrong_recipe_value_differs(self):
        rows = self.rows()
        self.assertEqual(rows['T20GT2060']['param:od'], '12.22')
        rows['T20GT2060']['param:od'] = '12.5'
        self.assertNotEqual(rows['T20GT2060']['param:od'], self.g(cat.PULLEYS['T20']['od']))

    def test_profile_closes_on_the_printed_widths(self):
        commands = json.loads((DESIGN / 'gpa-pulley.recipe.json').read_text())['commands']
        line = [c for c in commands if c['command'] == 'sketch.line'][0]['params']
        self.assertTrue(line['closed'])
        xs = [p[0] for p in line['points']]
        self.assertEqual(xs[0], 0)
        self.assertEqual(xs[-1], 'width_w')

    def test_flanges_lie_against_the_teeth(self):
        """The recipe's own profile, for every tooth count, width and bore: A between the flanges, E outside them, no thin wall."""
        commands = json.loads((DESIGN / 'gpa-pulley.recipe.json').read_text())['commands']
        points = [c for c in commands if c['command'] == 'sketch.line'][0]['params']['points']
        rows = self.rows()
        for code in cat.all_codes():
            p = cat.parse(code)
            values = {k.removeprefix('param:'): float(v) for k, v in rows[p.key].items()}
            values['bore'] = p.bore
            at = [tuple(round(float(eval(str(v), {'__builtins__': {}}, values)), 6) for v in q) for q in points]
            e, f, od, d = p.body_e / 2, p.flange_f / 2, p.od / 2, p.bore / 2
            start, end = 1.65, round(1.65 + p.belt_a, 6)
            self.assertEqual(at, [(0, d), (0, e), (.65, e), (.65, f), (start, f), (start, od), (end, od), (end, f),
                                  (round(end + 1, 6), f), (round(end + 1, 6), e), (p.width_w, e), (p.width_w, d)], code)
            self.assertAlmostEqual(p.width_w - (end + 1), .65, places=6)
            self.assertGreaterEqual(e - d, 1, code)
            self.assertTrue(d < e < od < f, code)

    def test_tables_follow_data(self):
        import subprocess
        done = subprocess.run([str(ROOT / 'tools/tables'), '--check', str(GEN)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


class Reader(unittest.TestCase):
    def test_reader_matches_parser(self):
        """Every tooth count 10 to 99, width, shape A and B and bore 1 to 32: the same part, or the same refusal."""
        for teeth in range(10, 100):
            for width in ('040', '060', '090'):
                for shape in 'AB':
                    for bore in range(1, 33):
                        code = f'GPA{teeth}GT2{width}-{shape}-H{bore}'
                        try:
                            want = ('ok', reader(code))
                        except ValueError as error:
                            want = ('refused', str(error))
                        try:
                            got = ('ok', python(code))
                        except ValueError as error:
                            got = ('refused', str(error))
                        self.assertEqual(want, got, code)

    def test_every_offered_code(self):
        for code in cat.all_codes():
            self.assertEqual(python(code), reader(code), code)

    def test_codes_file(self):
        """Valid codes parse and reach their design; each refusal gives the reason written after it."""
        valid = 0
        for line in (GEN / 'codes.txt').read_text().splitlines():
            text, _, why = line.partition('#')
            text = text.strip()
            if not text:
                continue
            code = text.lstrip('!')
            if text.startswith('!'):
                with self.assertRaises(ValueError, msg=text) as refused:
                    cat.parse(code)
                self.assertEqual(str(refused.exception), why.strip(), text)
                with self.assertRaises(ValueError) as refused:
                    reader(code)
                self.assertEqual(str(refused.exception), why.strip(), text)
            else:
                valid += 1
                self.assertEqual(python(code), reader(code), text)
                self.assertIn(code, cat.all_codes())
        self.assertGreater(valid, 80)

    def test_codes_stay_ours(self):
        from runtime import registry
        for code in ('GPA20GT2060-A-H5', 'GPA20GT2090-A-H5', 'GPA32GT2060-A-H8'):
            self.assertEqual(registry.find(code).id, 'misumi.gpa.timing-pulley', code)

    def test_voron_rows_have_codes(self):
        lines = {l.split('#')[0].strip() for l in (GEN / 'codes.txt').read_text().splitlines()}
        for code in ('GPA20GT2060-A-H5', 'GPA20GT2090-A-H5'):
            self.assertIn(code, lines)


class Citations(unittest.TestCase):
    def test_idler_tables_are_cited_to_the_page_that_prints_them(self):
        # 2019_US_1424.pdf holds pp.1424-1425; the 2GT idler tables are on the right page, p.1425.
        readme = (Path(__file__).resolve().parents[1] / "vendors/misumi/gpa/timing-pulley/README.md").read_text()
        self.assertIn("flanged idlers with teeth (p.1425) prints", readme)


if __name__ == '__main__':
    unittest.main()

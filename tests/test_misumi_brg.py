"""MISUMI B, BR, FL and MFL small deep groove ball bearings: the printed values, the check, the recipe rows, the code reader."""
import csv
import dataclasses
import importlib.util
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/misumi/brg/ball-bearing'
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('misumi_brg_catalogue', GEN / 'src/catalogue.py')
cat = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cat
spec.loader.exec_module(cat)

DESIGNS = {'ball-bearing': ('B', 'BR'), 'flange-bearing': ('FL', 'MFL')}


def load_check():
    from runtime import registry
    generator = [g for g in registry.generators() if g.id == 'misumi.brg.ball-bearing'][0]
    return generator.module('check')


def reader(code):
    """Mirror the two generator.rhai readers from their generated tables only: (part number, row key)."""
    from runtime import fieldtemplate
    from runtime.table import read_csv
    for design, types in DESIGNS.items():
        pkg = GEN / 'parametric' / design
        match = fieldtemplate.load(pkg).match(code)
        if match is None:
            continue
        f = match[1]
        typ = f['part_type']
        series = str(f['series']).upper()
        bearings = {r['key']: r for r in read_csv(pkg / 'tables/bearings.csv')}
        kinds = {r['key']: r for r in read_csv(pkg / 'tables/types.csv')}
        key = typ + series
        if key not in bearings:
            raise ValueError(f"{typ}{series}ZZ: {series} is not a listed {typ} series (2019 US catalog p.{kinds[typ]['page']}); "
                             f"listed: {kinds[typ]['listed']}")
        return f'{typ}{series}ZZ', key
    raise ValueError('no template matches')


def python(code):
    p = cat.parse(code)
    return p.code, p.key


def measurement(part):
    """What inspect.measure and model.faces report for a bearing built to `part`'s numbers."""
    widest = part.D1 if part.flanged else part.D
    faces = [{'cylinder': {'radius': part.d / 2, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}},
             {'cylinder': {'radius': part.D / 2, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}}]
    if part.flanged:
        faces.append({'cylinder': {'radius': part.D1 / 2, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}})
        faces.append({'plane_normal': [1, 0, 0], 'centroid': [part.B - part.C, 0, 0]})
    body = {'closed': True, 'bbox': {'min': [0, -widest / 2, -widest / 2], 'max': [part.B, widest / 2, widest / 2]}}
    return {'bodies': [body]}, faces


class PrintedValues(unittest.TestCase):
    def test_drawing_values(self):
        """Pinned to the printed tables: key -> (d, D, B) and, for the flanged types, (D1, C)."""
        printed = {'B625': (5, 16, 5), 'B675': (5, 8, 2.5), 'B695': (5, 13, 4), 'B623': (3, 10, 4), 'B682': (2, 5, 2.3),
                   'B682A': (2.5, 6, 2.6), 'B638': (8, 28, 9), 'B608': (8, 22, 7),
                   'BR52': (2, 5, 2.5), 'BR148': (8, 14, 4), 'BR95': (5, 9, 3),
                   'FL695': (5, 13, 4, 15, 1), 'FL623': (3, 10, 4, 11.5, 1), 'FL625': (5, 16, 5, 18, 1),
                   'FL675': (5, 8, 2.5, 9.2, 0.6), 'FL682': (2, 5, 2.3, 6.1, 0.6), 'FL6905': (25, 42, 9, 45, 2),
                   'FL6700': (10, 15, 4, 16.5, 0.8), 'MFL104': (4, 10, 4, 11.6, 0.8), 'MFL148': (8, 14, 4, 15.6, 0.8)}
        for key, values in printed.items():
            row = cat.BEARINGS[key]
            self.assertEqual((row['d'], row['D'], row['B']), values[:3], key)
            if len(values) > 3:
                self.assertEqual((row['D1'], row['C']), values[3:], key)

    def test_counts(self):
        counts = {}
        for row in cat.BEARINGS.values():
            counts[row['part_type']] = counts.get(row['part_type'], 0) + 1
        self.assertEqual(counts, {'B': 35, 'BR': 11, 'FL': 45, 'MFL': 4})

    def test_every_row_is_plausible(self):
        """A ring is thicker than nothing, the flange is wider than the ring and thinner than the bearing."""
        for key, r in cat.BEARINGS.items():
            self.assertLess(r['d'], r['D'], key)
            self.assertGreater(r['B'], 0, key)
            if r['part_type'] in ('FL', 'MFL'):
                self.assertGreater(r['D1'], r['D'], key)
                self.assertLess(r['C'], r['B'], key)
            self.assertEqual(r['source'], 'S1' if r['part_type'] in ('B', 'BR') else 'S2', key)

    def test_series_digit_is_the_bore(self):
        """MISUMI names the 6xx and 6xxx series by the bore: the last digit of 68x, 69x, 60x, 62x, 63x is d in millimeters."""
        for key, r in cat.BEARINGS.items():
            s = str(r['series'])
            if r['part_type'] in ('B', 'FL') and len(s) == 3 and not s.endswith('A'):
                self.assertEqual(int(s[2]), r['d'], key)

    def test_voron_rows(self):
        """The four Voron bearings and the codes that match them by d, D and B."""
        want = {'B625ZZ': (5, 16, 5), 'B675ZZ': (5, 8, 2.5), 'FL695ZZ': (5, 13, 4), 'FL623ZZ': (3, 10, 4)}
        for code, (d, D, B) in want.items():
            p = cat.parse(code)
            self.assertEqual((p.d, p.D, p.B), (d, D, B), code)
        self.assertEqual((cat.parse('FL695ZZ').D1, cat.parse('FL695ZZ').C), (15, 1))
        self.assertEqual((cat.parse('FL623ZZ').D1, cat.parse('FL623ZZ').C), (11.5, 1))
        for code in ('B602ZZ', 'FL602ZZ', 'FL633ZZ', 'B999ZZ', 'MFL6700ZZ'):
            if code == 'B602ZZ':
                cat.parse(code)
            else:
                with self.assertRaises(ValueError, msg=code):
                    cat.parse(code)


class SpecCheck(unittest.TestCase):
    def test_a_built_bearing_passes(self):
        check = load_check()
        for code in ('B625ZZ', 'B675ZZ', 'BR148ZZ', 'FL695ZZ', 'FL623ZZ', 'MFL104ZZ'):
            part = cat.parse(code)
            rows = check.evaluate(part, *measurement(part))
            failed = [r for r in rows.rows if r[0] is False]
            self.assertEqual(failed, [], code)

    def test_a_wrong_value_is_caught(self):
        """A bearing built to a deliberately wrong table value fails the check against the printed value."""
        check = load_check()
        part = cat.parse('B625ZZ')
        for field, wrong in (('d', 6), ('D', 17), ('B', 6)):
            bad = dataclasses.replace(part, **{field: wrong})
            rows = check.evaluate(part, *measurement(bad))
            self.assertTrue([r for r in rows.rows if r[0] is False], field)
        flanged = cat.parse('FL695ZZ')
        for field, wrong in (('D1', 16), ('C', 1.5), ('D', 14)):
            bad = dataclasses.replace(flanged, **{field: wrong})
            rows = check.evaluate(flanged, *measurement(bad))
            self.assertTrue([r for r in rows.rows if r[0] is False], field)


class Recipes(unittest.TestCase):
    @staticmethod
    def g(value):
        return ('%.4f' % float(value)).rstrip('0').rstrip('.')

    def rows(self, design):
        commands = json.loads((GEN / f'parametric/{design}/{design}.recipe.json').read_text())['commands']
        return {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}

    def test_recipe_rows_match_data(self):
        data = list(csv.DictReader((GEN / 'data/bearings.csv').open()))
        for design, types in DESIGNS.items():
            want = {}
            for r in data:
                if r['part_type'] not in types:
                    continue
                values = {'param:bore_d': self.g(r['d']), 'param:outer_d': self.g(r['D']), 'param:width': self.g(r['B'])}
                if design == 'flange-bearing':
                    values.update({'param:flange_d': self.g(r['D1']), 'param:flange_t': self.g(r['C'])})
                want[r['key']] = values
            self.assertEqual(self.rows(design), want, design)

    def test_a_wrong_recipe_value_differs(self):
        rows = self.rows('flange-bearing')
        self.assertEqual(rows['FL695']['param:flange_t'], '1')
        rows['FL695']['param:flange_t'] = '2'
        self.assertNotEqual(rows['FL695']['param:flange_t'], self.g(cat.BEARINGS['FL695']['C']))

    def test_tables_follow_data(self):
        import subprocess
        done = subprocess.run([str(ROOT / 'tools/tables'), '--check', str(GEN)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


class Reader(unittest.TestCase):
    def test_reader_matches_parser(self):
        """Every type with every printed series, and every series shape of 2 to 4 characters near them: the same part, or the same refusal."""
        series = {str(r['series']) for r in cat.BEARINGS.values()}
        series |= {f'{n}' for n in range(10, 100)} | {f'{n}' for n in range(600, 700)} | {f'{n}A' for n in range(600, 700)}
        series |= {f'{n}' for n in range(6700, 6710)} | {f'{n}' for n in range(100, 150, 1)} | {'52A', '999', '6905', '6906'}
        for typ in ('B', 'BR', 'FL', 'MFL'):
            for s in sorted(series):
                code = f'{typ}{s}ZZ'
                try:
                    want = ('ok', reader(code))
                except ValueError as error:
                    want = ('refused', str(error))
                try:
                    got = ('ok', python(code))
                except ValueError as error:
                    got = ('refused', str(error))
                self.assertEqual(want, got, code)

    def test_lower_case_is_the_same_part(self):
        self.assertEqual(python('b625zz'), python('B625ZZ'))
        self.assertEqual(python('fl682azz'), python('FL682AZZ'))

    def test_codes_file(self):
        """Valid codes parse and reach their design; each refusal gives the reason written after it."""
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
                self.assertEqual(python(code), reader(code), text)

    def test_codes_stay_ours(self):
        from runtime import registry
        for code in ('B625ZZ', 'B675ZZ', 'BR148ZZ', 'FL695ZZ', 'FL623ZZ', 'MFL104ZZ'):
            self.assertEqual(registry.find(code).id, 'misumi.brg.ball-bearing', code)

    def test_voron_rows_have_codes(self):
        lines = {l.split('#')[0].strip() for l in (GEN / 'codes.txt').read_text().splitlines()}
        for code in ('B625ZZ', 'B675ZZ', 'FL695ZZ', 'FL623ZZ'):
            self.assertIn(code, lines)

    def test_every_data_row_is_offered(self):
        """Offered codes are exactly the rows of data/bearings.csv: the parser accepts each and no other series."""
        offered = {cat.parse(f"{r['part_type']}{r['series']}ZZ").key for r in cat.BEARINGS.values()}
        self.assertEqual(offered, set(cat.BEARINGS))


if __name__ == '__main__':
    unittest.main()

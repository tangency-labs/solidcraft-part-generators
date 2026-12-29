"""Offline catalog, whitelist, recipe-row and checker mutation tests; no solids built."""
import copy
import csv
import json
from pathlib import Path
import unittest

from runtime import registry
from runtime.fieldtemplate import load
from tests import rhai_reader

ROOT = Path(__file__).resolve().parents[1]
GEN = registry.Generator(ROOT / 'vendors/skf/thrustdd/ball-bearing')
CAT = GEN.module('catalogue')
CHECK = GEN.module('check')
PKG = next((GEN.dir / 'parametric').iterdir())
COMMANDS = json.loads(next(PKG.glob('*.recipe.json')).read_text())['commands']
ROWS = {c['params']['name']: {k.removeprefix('param:'): v for k, v in c['params']['values'].items()}
        for c in COMMANDS if c['command'] == 'config.row'}


def answer(fn, code):
    try:
        return fn(code)
    except ValueError as error:
        return str(error)


def python(code):
    p = CAT.parse(code)
    return p.code, p.row


def fixtures(row):
    """Synthetic inspection replies from command expressions, for mutation tests only."""
    values = {k: float(v) for k, v in row.items()}
    def number(v):
        return float(v) if isinstance(v, (int, float)) else float(eval(v, {'__builtins__': {}}, values))
    profiles, bodies, edges = {}, [], {}
    sketch = None
    for c in COMMANDS:
        p = c['params']
        if c['command'] == 'sketch.create':
            sketch = p['name']
        elif c['command'] == 'sketch.line':
            profiles[sketch] = [(number(x), number(y)) for x, y in p['points']]
        elif c['command'] == 'solid.revolve':
            corners = profiles[p['sketch']]
            name = p['body_name']
            xs, rs = [x for x, _ in corners], [y for _, y in corners]
            bodies.append(dict(name=name, closed=True, bbox={'min': [min(xs), -max(rs), -max(rs)], 'max': [max(xs), max(rs), max(rs)]}))
            edges[name] = [dict(start=[x, r, 0], mid=[x, -r, 0], end=[x, r, 0]) for x, r in corners]
    return {'bodies': bodies}, edges


def failures(part, measurement, edges):
    return [r for r in CHECK.evaluate(part, measurement, edges).rows if r[0] is False]


class CatalogTests(unittest.TestCase):
    def test_printed_samples(self):
        for code, expected in {'52202': [10, 32, 22, 5, 0.6, 0.3], '52208': [30, 68, 36, 9, 1, 0.6], '52236M': [150, 250, 98, 21, 1.5, 2]}.items():
            got = CAT.parse(code)
            self.assertEqual(tuple(got.values[k] for k in ['d', 'D', 'H', 'B', 'r12', 'r34']), tuple(expected), code)

    def test_all_codes_and_refusals_agree_with_reader(self):
        reader = next(iter(rhai_reader.readers(GEN.dir).values()))
        def rhai(code):
            result = reader.parse(code)
            if result is None:
                raise ValueError('`' + code.strip()[:40] + '` is not a ' + CAT.NAME + ' ordering code')
            reply, why = result
            if why is not None:
                raise ValueError(why)
            return reply['properties']['part_number'], reply['configuration']
        for c in GEN.codes():
            self.assertEqual(answer(python, c.code), answer(rhai, c.code), c.code)
            if c.valid:
                self.assertIsInstance(answer(python, c.code), tuple, c.code)
            else:
                self.assertIsInstance(answer(python, c.code), str, c.code)
        for row in CAT.ROWS:
            for suffix in ('C3', 'S1', 'GJN', 'P6', 'ZZ'):
                code = row['key'] + suffix
                self.assertEqual(answer(python, code), answer(rhai, code), code)
                self.assertIsInstance(answer(python, code), str, code)
            for code in (row['key'].lower(), row['designation']):
                self.assertEqual(answer(python, code), answer(rhai, code), code)
        for code in ['51202', '52406', '54207', '22205E', '3200ATN9']:
            self.assertIsNone(load(PKG).match(code), code)

    def test_namespace_against_every_existing_design(self):
        """Check both directions of ownership for the changed namespace only."""
        own = load(PKG)
        codes = [entry.code for entry in GEN.codes() if entry.valid]
        for other in registry.generators():
            if other.id == GEN.id:
                continue
            for manifest in other.dir.glob('parametric/*/generator.toml'):
                foreign = load(manifest.parent)
                for code in codes:
                    self.assertIsNone(foreign.match(code), (code, other.id))
            for entry in other.codes():
                if entry.valid:
                    self.assertIsNone(own.match(entry.code), (entry.code, other.id))

    def test_citations_tables_and_rows(self):
        self.assertEqual(len(CAT.ROWS), 38)
        for row in CAT.ROWS:
            self.assertEqual(row['source'], 'S1')
            self.assertTrue(row['page'] and row['dim_page'] and row['status'])
            self.assertEqual(set(ROWS[row['key']]), set({'bore_d': 'd', 'outer_d': 'D', 'height_h': 'H', 'shaft_width_b': 'B', 'housing_bore_d': 'D1', 'housing_corner_r': 'r12', 'shaft_corner_r': 'r34', 'housing_width': 'housing_t', 'shaft_outer_d': 'shaft_D'}))
            for parameter, letter in {'bore_d': 'd', 'outer_d': 'D', 'height_h': 'H', 'shaft_width_b': 'B', 'housing_bore_d': 'D1', 'housing_corner_r': 'r12', 'shaft_corner_r': 'r34', 'housing_width': 'housing_t', 'shaft_outer_d': 'shaft_D'}.items():
                self.assertEqual(float(ROWS[row['key']][parameter]), float(row[letter]))
        for name, expected in GEN.module('tables').tables(PKG.name).items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), expected)
        defaults = {c['params']['name']: c['params']['expression'] for c in COMMANDS if c['command'] == 'parameters.add'}
        self.assertIn(defaults.pop('ordering_code'), CAT.BEARINGS)
        self.assertIn(defaults, list(ROWS.values()))

    def test_checker_every_row_and_swapped_letters(self):
        for row in CAT.ROWS:
            part = CAT.parse(row['key'])
            m, e = fixtures(ROWS[part.row])
            self.assertEqual(failures(part, m, e), [], part.code)
            for parameter in ['bore_d', 'outer_d', 'height_h', 'shaft_width_b', 'housing_corner_r', 'shaft_corner_r']:
                wrong = dict(ROWS[part.row])
                wrong[parameter] = str(float(wrong[parameter]) * 1.05)
                self.assertTrue(failures(part, *fixtures(wrong)), (part.code, parameter))
        first = CAT.parse(CAT.ROWS[0]['key'])
        for a, b in [['bore_d', 'outer_d'], ['height_h', 'shaft_width_b'], ['housing_corner_r', 'shaft_corner_r']]:
            wrong = dict(ROWS[first.row])
            wrong[a], wrong[b] = wrong[b], wrong[a]
            self.assertTrue(failures(first, *fixtures(wrong)), (a, b))

    def test_mirror(self):
        part = CAT.parse('52202')
        m, e = fixtures(ROWS[part.row])
        width = part.values['H']
        for b in m['bodies']:
            lo, hi = b['bbox']['min'][0], b['bbox']['max'][0]
            b['bbox']['min'][0], b['bbox']['max'][0] = width-hi, width-lo
        for edges in e.values():
            for edge in edges:
                for p in edge.values():
                    p[0] = width-p[0]
        self.assertEqual(bool(failures(part, m, e)), False)

    def test_gaps_never_pass(self):
        part = CAT.parse(CAT.ROWS[0]['key'])
        rows = CHECK.evaluate(part, *fixtures(ROWS[part.row])).rows
        self.assertTrue(any(r[0] == 'GAP' for r in rows))
        self.assertFalse(any(r[0] is True and 'shoulder' in r[1] for r in rows))

    def test_shaft_outside_scales_against_d_only(self):
        from decimal import Decimal, ROUND_FLOOR
        for row in CAT.ROWS:
            expected = Decimal(row['D']).quantize(Decimal('.1'), rounding=ROUND_FLOOR)
            self.assertEqual(Decimal(CAT.SCALED[row['key']]['shaft_D']), expected, row['key'])
            self.assertEqual(Decimal(ROWS[row['key']]['shaft_outer_d']), expected, row['key'])
            self.assertEqual(CAT.SCALED[row['key']]['status'], 'derived')
        # This small size used to be reduced from 32 to 19.3 by the bore scale.
        self.assertEqual(ROWS['52202']['shaft_outer_d'], '32.0')
        for name in ('README.md', 'sources.toml', 'generator.toml'):
            text = (GEN.dir / name).read_text()
            self.assertIn('D only', text)
            self.assertIn('housing bore corner', text)
            self.assertIn('our choice', text)
        comments = {c['params']['name']: c['params'].get('comment', '') for c in COMMANDS
                    if c['command'] == 'parameters.add'}
        self.assertIn('Scaled housing_t', comments['housing_width'])
        self.assertIn('Scaled shaft_D', comments['shaft_outer_d'])

    def test_scaled_shaft_outside_and_housing_bore_corner_are_gaps(self):
        for row in CAT.ROWS:
            part = CAT.parse(row['key'])
            changed = dict(ROWS[part.row])
            changed['shaft_outer_d'] = str(float(changed['shaft_outer_d']) - .1)
            rows = CHECK.evaluate(part, *fixtures(changed))
            self.assertFalse(any(r[0] is False for r in rows.rows), part.code)
            outside = next(r for r in rows.rows if r[1] == 'Shaft washer outside')
            self.assertEqual(outside[0], 'GAP')
            self.assertIn('D only', outside[-1])
            corner = next(r for r in rows.rows if r[1] == 'Housing bore corner')
            self.assertEqual(corner[0], 'GAP')
            self.assertIn('Our choice', corner[-1])


if __name__ == '__main__':
    unittest.main()

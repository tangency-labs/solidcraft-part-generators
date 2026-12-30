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
GEN = registry.Generator(ROOT / 'vendors/skf/dracbb/ball-bearing')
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
        for code, expected in {'3200ATN9': [10, 30, 14, 0.6], '3307DJ1': [35, 80, 34.9, 1.5], '3322A': [110, 240, 92.1, 3]}.items():
            got = CAT.parse(code)
            self.assertEqual(tuple(got.values[k] for k in ['d', 'D', 'B', 'r12']), tuple(expected), code)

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
        for code in ['32004X', '30205', '22205E', '1200ETN9', 'NU205ECP']:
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
        self.assertEqual(len(CAT.ROWS), 119)
        for row in CAT.ROWS:
            self.assertEqual(row['source'], 'S1')
            self.assertTrue(row['page'] and row['dim_page'] and row['status'])
            self.assertEqual(set(ROWS[row['key']]), set({'bore_d': 'd', 'outer_d': 'D', 'width_b': 'B', 'inner_shoulder_d': 'shoulder_inner', 'outer_shoulder_d': 'shoulder_outer', 'corner_r': 'r12'}))
            for parameter, letter in {'bore_d': 'd', 'outer_d': 'D', 'width_b': 'B', 'inner_shoulder_d': 'shoulder_inner', 'outer_shoulder_d': 'shoulder_outer', 'corner_r': 'r12'}.items():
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
            for parameter in ['bore_d', 'outer_d', 'width_b', 'corner_r']:
                wrong = dict(ROWS[part.row])
                wrong[parameter] = str(float(wrong[parameter]) * 1.05)
                self.assertTrue(failures(part, *fixtures(wrong)), (part.code, parameter))
        first = CAT.parse(CAT.ROWS[0]['key'])
        for a, b in [['bore_d', 'outer_d'], ['width_b', 'corner_r']]:
            wrong = dict(ROWS[first.row])
            wrong[a], wrong[b] = wrong[b], wrong[a]
            self.assertTrue(failures(first, *fixtures(wrong)), (a, b))

    def test_mirror(self):
        part = CAT.parse('3307DJ1')
        m, e = fixtures(ROWS[part.row])
        width = part.values['B']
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

    def test_mixed_a_shoulder_letters_and_snap_ring_gap(self):
        for name in ('README.md', 'sources.toml', 'generator.toml'):
            text = (GEN.dir / name).read_text()
            for phrase in ('d2/D2', 'd1/D1', '3212 A and 3312 A upward'):
                self.assertIn(phrase, text, name)
            self.assertNotIn('snap ring inner diameter', text, name)
        self.assertNotIn('snap ring inner diameter', (GEN.dir / 'codes.txt').read_text())
        reader = next(iter(rhai_reader.readers(GEN.dir).values()))
        self.assertEqual(len(CAT.REFUSED), 5)
        for key, row in CAT.REFUSED.items():
            self.assertIn('does not print the snap ring gap geometry', row['reason'])
            self.assertNotIn('inner diameter', row['reason'])
            self.assertEqual(answer(python, key), row['reason'])
            self.assertEqual(reader.parse(key)[1], row['reason'])


if __name__ == '__main__':
    unittest.main()

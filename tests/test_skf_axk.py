"""Offline catalog, reader and recipe regression checks; these do not build solids."""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from runtime import registry
import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'skf.axk.thrust-bearing')
cat = GEN.module('catalogue')
check = GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
PRINTED = {'AXK0414TN': (4, 14, 2, None), 'AS0414': (4, 14, 1, None), 'LS1024': (10, 24, 2.75, 0.3), 'LS160200': (160, 200, 9.5, 1)}


def recipe(part):
    for pkg in (GEN.dir / 'parametric').iterdir():
        path = pkg / (pkg.name + '.recipe.json')
        if not path.exists():
            continue
        commands = json.loads(path.read_text())['commands']
        for c in commands:
            if c['command'] == 'config.row' and c['params']['name'] == part.row:
                return commands, {k.removeprefix('param:'): float(v) for k, v in c['params']['values'].items()}
    raise AssertionError(part.row)


def measurement(commands, values, mirror=None):
    sketches, bodies, edges = {}, [], {}
    def val(e):
        return float(e) if isinstance(e, (int, float)) else eval(e, {'__builtins__': {}}, values)
    for c in commands:
        p = c['params']
        if c['command'] == 'sketch.create':
            sketch = p['name']
        elif c['command'] == 'sketch.line':
            sketches[sketch] = [(val(x), val(y)) for x, y in p['points']]
        elif c['command'] == 'solid.revolve':
            points = sketches[p['sketch']]
            if mirror is not None:
                points = [(mirror-x, y) for x, y in points]
            name = p['body_name']
            top = max(y for _, y in points)
            xs = [x for x, _ in points]
            bodies.append({'name': name, 'closed': True,
                           'bbox': {'min': [min(xs), -top, -top], 'max': [max(xs), top, top]}})
            edges[name] = [{'start': [x,y,0], 'mid': [x,-y,0], 'end': [x,y,0]} for x,y in points]
    return {'bodies': bodies}, edges


def bad(rows):
    return [r for r in rows.rows if r[0] is False]


def python(code):
    try:
        p = cat.parse(code)
        return p.code, p.row
    except ValueError as error:
        return str(error)


def reader(code):
    for r in READERS.values():
        got = r.parse(code)
        if got is None:
            continue
        reply, refused = got
        return refused if refused else (reply['properties']['part_number'], reply['configuration'])
    from runtime.fieldtemplate import default_no_match
    return default_no_match(code, cat.code_name(code))


class CatalogTests(unittest.TestCase):
    def test_printed_samples_and_count(self):
        self.assertEqual(len(cat.ROWS), 88)
        for code, expected in PRINTED.items():
            part = cat.parse(code)
            self.assertEqual(tuple(part.values[k] for k in ('d', 'D', 'B', 'r')), expected, code)

    def test_every_designation_and_refusal_has_reader_parity(self):
        for line in GEN.codes():
            self.assertEqual(reader(line.code), python(line.code), line.code)
            self.assertEqual(isinstance(python(line.code), tuple), line.valid, line.code)
        for row in cat.ROWS:
            for code in (row['designation'], row['key'].lower(), row['key']+'C3', row['key']+'S2', row['key']+'MT33'):
                self.assertEqual(reader(code), python(code), code)
            for suffix in ('C3', 'S2', 'MT33', 'P6'):
                self.assertIsInstance(python(row['key']+suffix), str)

    def test_refusals_name_reason_and_alternative(self):
        for code, row in cat.REFUSALS.items():
            self.assertEqual(python(code), row['reason'])
            self.assertEqual(reader(code), row['reason'])
        for code in ['AXKX414TN', 'LS0414', 'LS0515']:
            self.assertIsInstance(python(code), str, code)
            self.assertEqual(reader(code), python(code), code)

    def test_saved_fields_round_trip(self):
        for row in cat.ROWS:
            for r in READERS.values():
                got = r.parse(row['key'])
                if got is None:
                    continue
                reply, refused = got
                self.assertIsNone(refused)
                fields = r.call('fields', reply['configuration'], reply['parameters'])
                self.assertEqual(r.parse(r.templates.print(fields))[0], reply)
                break
            else:
                self.fail(row['key'])

    def test_all_rows_and_mutated_values(self):
        for row in cat.ROWS:
            part = cat.parse(row['key'])
            commands, values = recipe(part)
            rows = check.evaluate(part, *measurement(commands, values))
            self.assertEqual(bad(rows), [], row['key'])
            self.assertTrue(any(r[0] == 'GAP' for r in rows.rows))
            for parameter in values:
                if parameter == 'rolling_inset':
                    continue
                changed = dict(values)
                changed[parameter] += .1
                self.assertTrue(bad(check.evaluate(part, *measurement(commands, changed))), (row['key'], parameter))

    def test_mirrors_and_swapped_letters(self):
        for row in cat.ROWS:
            part = cat.parse(row['key'])
            commands, values = recipe(part)
            turned = check.evaluate(part, *measurement(commands, values, mirror=part.values['B']))
            self.assertEqual(bool(bad(turned)), part.kind == 'LS', row['key'])
            for a,b in [('bore_d','width_b'), ('width_b','outer_d'), ('inner_shoulder','outer_shoulder')]:
                if a not in values or b not in values or values[a] == values[b]:
                    continue
                changed = dict(values)
                changed[a],changed[b] = changed[b],changed[a]
                self.assertTrue(bad(check.evaluate(part, *measurement(commands, changed))), (row['key'], a, b))

    def test_recipe_defaults_and_profiles(self):
        for part_row in cat.ROWS:
            commands, values = recipe(cat.parse(part_row['key']))
            self.assertNotIn('g', values)
            for c in commands:
                if c['command'] == 'sketch.line':
                    points = [[float(e) if isinstance(e, (int, float)) else eval(e, {'__builtins__': {}}, values)
                               for e in point] for point in c['params']['points']]
                    for i, point in enumerate(points):
                        self.assertGreater(point[1], 0)
                        self.assertNotEqual(point, points[i-1])
                    area = sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(points, points[1:]+points[:1]))/2
                    self.assertGreater(area, 0)
        for pkg in (GEN.dir/'parametric').iterdir():
            commands = json.loads((pkg/(pkg.name+'.recipe.json')).read_text())['commands']
            defaults = {c['params']['name']: c['params']['expression'] for c in commands
                        if c['command'] == 'parameters.add' and c['params']['name'] != 'ordering_code'}
            self.assertTrue(any(all(c['params']['values'].get('param:'+p) == v for p,v in defaults.items())
                                for c in commands if c['command'] == 'config.row'))
            self.assertEqual(commands[-1]['command'], 'config.activate')

    def test_foreign_codes_are_not_claimed_by_templates(self):
        for code in ['ASBC8', 'ASLC35-ALW', 'LSMSBH4-15', 'LSMSB6.5-30']:
            for reader in READERS.values():
                self.assertIsNone(reader.templates.match(code), code)

    def test_missing_body_unprinted_extra_edge_and_non_circular_edge(self):
        part = cat.parse(cat.ROWS[0]['key'])
        commands, values = recipe(part)
        measured, edges = measurement(commands, values)
        self.assertTrue(bad(check.evaluate(part, {'bodies': []}, edges)))
        body = next(iter(edges))
        edges[body].append({'start':[.123,1,0], 'mid':[.123,-1,0], 'end':[.123,1,0]})
        self.assertEqual(bad(check.evaluate(part, measured, edges)), [])
        self.assertEqual(check.circles([{'start':[0,1,0], 'mid':[.5,-1,0], 'end':[1,1,0]}]), [])

    def test_extra_profile_inventory_is_gap(self):
        for row in cat.ROWS:
            part = cat.parse(row['key'])
            commands, values = recipe(part)
            measured, edges = measurement(commands, values)
            for body in edges:
                edges[body].append({'start': [.123, 1, 0], 'mid': [.123, -1, 0], 'end': [.123, 1, 0]})
            rows = check.evaluate(part, measured, edges)
            self.assertEqual(bad(rows), [], part.code)
            inventory = [r for r in rows.rows if 'extra profile circles' in r[1]]
            self.assertTrue(inventory, part.code)
            self.assertTrue(all(r[0] == 'GAP' for r in inventory), part.code)

    def test_ls_outside_corner_is_our_choice(self):
        for row in cat.ROWS:
            part = cat.parse(row['key'])
            if part.kind != 'LS':
                continue
            commands, values = recipe(part)
            measured, edges = measurement(commands, values)
            # Omit the two chosen outside-chamfer circles; keep the printed outside at x=0.
            edges['Main'] = [edge for edge in edges['Main']
                             if not (edge['start'][0] > 0 and edge['start'][1] > part.values['d']/2 + part.values['r'])]
            rows = check.evaluate(part, measured, edges)
            self.assertEqual(bad(rows), [], part.code)
            corner = next(r for r in rows.rows if r[1] == 'LS outside corner')
            self.assertEqual(corner[0], 'GAP')
            self.assertFalse(any(r[0] is True and ('r outside' in r[1] or 'outside, back' in r[1]) for r in rows.rows))
        for name in ('README.md', 'sources.toml', 'generator.toml'):
            text = (GEN.dir / name).read_text()
            self.assertIn('bore corner', text)
            self.assertIn('outside corner', text)
            self.assertIn('our choice', text)
        for pkg in (GEN.dir / 'parametric').iterdir():
            self.assertIn('The outside corner is drawn the same by our choice', (pkg / 'generator.rhai').read_text())


if __name__ == '__main__':
    unittest.main()

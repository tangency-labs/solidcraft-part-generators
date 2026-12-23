"""Offline recipe and reader invariants; insertion itself is validated in CI.

The readers cannot run without SolidCraft, so these tests evaluate the recipe
expressions with the committed table values and check the geometry they give.
"""
from runtime.preview_fit import PREVIEW_BYTE_LIMIT
import ast
import csv
import itertools
import json
from pathlib import Path
import re
import sys
import tomllib
import unittest

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO / 'vendors/hiwin/qw/guideway/parametric'
sys.path.insert(0, str(REPO))
from runtime import fieldtemplate  # noqa: E402
from runtime import rhai_depth  # noqa: E402
from tests.shape_revision import number  # noqa: E402
DESIGNS = ('qw-block', 'qw-assembly')
MODELS = [f'QWH{s}CA' for s in ('17', '21', '27', '35')] + [f'QWW{s}CC' for s in ('17', '21', '27', '35')]


def commands(design):
    return json.loads((ROOT / design / f'{design}.recipe.json').read_text())['commands']


def table(design, name):
    with (ROOT / design / 'tables' / f'{name}.csv').open(newline='') as stream:
        return {r['key']: r for r in csv.DictReader(stream)}


def parameters(design):
    return {c['params']['name']: c['params'] for c in commands(design) if c['command'] == 'parameters.add'}


def values_for(model, design):
    """Parameter values a reader would set for one model, from the committed tables."""
    size = model[3:5]
    block, rail = table(design, 'blocks')[model], table(design, 'rails')[size]
    values = {}
    for name in parameters(design):
        for row in (block, rail):
            if name in row and row[name] not in ('NONE', '-', ''):
                try:
                    values[name] = float(row[name])
                except ValueError:
                    pass
                break
    values.update(block_length=float(table(design, 'protection')[size + '-SS']['length']),
                  block_start=0.0, rail_length=1000.0, end_distance=20.0, hole_count=2.0,
                  block_count=2.0, block_pitch=300.0)
    return values


def profile(design, sketch, values, revision=2):
    """The sketch as (X, Z) points at one shape revision; X grows to the right as seen from the grease nipple end."""
    cmds = commands(design)
    values = dict(values, shape_revision=revision)
    for name, spec in parameters(design).items():
        if name not in values and spec.get('unit') != 'text':
            values[name] = number(spec['expression'], values)
    at = next(i for i, c in enumerate(cmds) if c['command'] == 'sketch.create' and c['params']['name'] == sketch)
    line = cmds[at + 1]['params']
    assert line['closed']
    return [(number(x, values), -number(z, values)) for x, z in line['points']]


def cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


class RecipeTests(unittest.TestCase):
    def test_package_and_entry_limits(self):
        package = ROOT.parent
        for path in package.rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts:
                with self.subTest(file=path.relative_to(package)):
                    self.assertLess(path.stat().st_size, PREVIEW_BYTE_LIMIT)
        manifest = tomllib.loads((package / 'generator.toml').read_text())
        for entry in manifest['entry'].values():
            self.assertTrue((package / 'src' / (entry.split(':')[0] + '.py')).is_file(), entry)

    def test_reader_schema_and_string_method_limits(self):
        for design in DESIGNS:
            folder = ROOT / design
            manifest = tomllib.loads((folder / 'generator.toml').read_text())
            for spec in manifest['parameters'].values():
                self.assertIn(spec['type'], {'choice', 'map', 'int', 'decimal', 'text'})
            for path in (folder / 'tables').glob('*.csv'):
                self.assertRegex(path.stem, r'^[A-Za-z0-9_]+$')
            script = (folder / 'generator.rhai').read_text()
            self.assertNotRegex(script, r'\.(?:trim|make_upper|pad|truncate)\s*\(')
            # These recipes use config.row values rather than column bindings.
            self.assertFalse([c for c in commands(design) if c['command'] == 'config.column'])

    def test_reader_depth_with_lane_limits(self):
        # Use the repository's conservative parser estimate, with the stricter
        # package limits rather than its older global thresholds.
        for design in DESIGNS:
            script = (ROOT / design / 'generator.rhai').read_text()
            for line, depth, in_function in rhai_depth.depths(script):
                with self.subTest(design=design, line=line):
                    self.assertLessEqual(depth, 14 if in_function else 12)

    def test_recipe_expression_names_and_configuration_targets(self):
        expression_keys = {
            'expression', 'offset', 'points', 'distance', 'position',
            'diameter', 'depth', 'cb_diameter', 'cb_depth', 'height',
            'base', 'length', 'width', 'corner', 'count1', 'count2',
            'spacing1', 'spacing2',
        }

        def names(value):
            if isinstance(value, list):
                return set().union(*(names(item) for item in value))
            text = re.sub(r'\bif\(', 'if_(', re.sub(r'(?<=\d) mm\b', '', str(value)))
            return {node.id for node in ast.walk(ast.parse(text, mode='eval')) if isinstance(node, ast.Name)} - {'if_', 'ge', 'gt', 'eq'}

        for design in DESIGNS:
            cmds = commands(design)
            declared = set(parameters(design))
            features = {c['params']['name'] for c in cmds
                        if c['command'].startswith('solid.') and 'name' in c['params']}
            rows = {c['params']['name'] for c in cmds if c['command'] == 'config.row'}
            for command in cmds:
                kind, params = command['command'], command['params']
                with self.subTest(design=design, command=kind, name=params.get('name')):
                    for key in expression_keys & params.keys():
                        self.assertFalse(names(params[key]) - declared, (key, params[key]))
                    if kind == 'config.configure':
                        self.assertFalse(set(params['params']) - declared)
                        self.assertFalse(set(params['features']) - features)
                    elif kind == 'config.row':
                        for key in params['values']:
                            prefix, target = key.split(':', 1)
                            self.assertIn(prefix, ('param', 'suppress'))
                            self.assertIn(target, declared if prefix == 'param' else features)
                    elif kind == 'config.activate':
                        self.assertIn(params['name'], rows)

    def test_every_section_is_a_simple_polygon_for_every_size(self):
        sketches = {'qw-block': ['BlockSection', 'RailClearance'],
                    'qw-assembly': ['RailSection', 'BlockSection', 'RailClearance']}
        for design, model in itertools.product(DESIGNS, MODELS):
            values = values_for(model, design)
            for sketch in sketches[design]:
                points = profile(design, sketch, values)
                edges = list(zip(points, points[1:] + points[:1]))
                with self.subTest(design=design, model=model, sketch=sketch):
                    self.assertTrue(all(abs(a[0] - b[0]) + abs(a[1] - b[1]) > .01 for a, b in edges))
                    for (i, (a, b)), (j, (c, d)) in itertools.combinations(enumerate(edges), 2):
                        if j - i in (1, len(edges) - 1):
                            continue
                        crossing = (cross(a, b, c) * cross(a, b, d) < -1e-9 and
                                    cross(c, d, a) * cross(c, d, b) < -1e-9)
                        self.assertFalse(crossing, (i, j, a, b, c, d))

    def test_printed_side_step_is_inside_every_block(self):
        for design, model in itertools.product(DESIGNS, MODELS):
            v = values_for(model, design)
            self.assertGreater(v['side_depth'], 0)
            self.assertGreater(v['block_width']/2-v['s_e2x'], 0)
            self.assertLess(v['side_depth'], v['assembly_height']-v['block_base'])
            # seen from the grease nipple end only the left wall (-X) steps in below T; released parts have the step on both
            step = (v['block_width']/2, v['assembly_height']-v['side_depth'])
            for revision, signs in ((1, (-1, 1)), (2, (-1,))):
                points = profile(design, 'BlockSection', v, revision)
                for sign in signs:
                    self.assertTrue(any(abs(x-sign*step[0]) < 1e-6 and abs(z-step[1]) < 1e-6 for x, z in points))

    def test_holes_stay_inside_the_block_and_clear_of_the_rail(self):
        for model in MODELS:
            v = values_for(model, 'qw-block')
            flange = model.startswith('QWW')
            with self.subTest(model=model):
                half = v['mount_span_x'] / 2
                self.assertLess(half + v['mount_d'] / 2, v['block_width'] / 2)
                self.assertLess(v['mount_span_y'] + v['mount_d'], v['body_length'])
                self.assertGreater(v['hole_depth'], v['thread_depth'])
                if v['cols'] == 3:
                    # The middle column is blind above the rail clearance.
                    self.assertGreater(v['assembly_height'] - v['hole_depth'], v['rail_height'] + .5)
                    self.assertEqual(v['s_zc'], v['assembly_height'])
                if flange:
                    self.assertGreater(half - v['pocket_d'] / 2, v['rail_width'] / 2 + .3)
                    self.assertGreater(v['assembly_height'] - v['ear'], v['block_base'])
                cap = (v['block_length'] - v['body_length']) / 2
                self.assertGreater(cap, v['end_offset_k2'] + v['side_d'] / 2)
                nipple_bottom = v['assembly_height'] - v['height_h2'] - v['nipple_d'] / 2
                self.assertGreater(nipple_bottom, v['rail_height'])

    def test_top_ports_are_distinct_from_side_screws_and_inside_each_cap(self):
        for design, model in itertools.product(DESIGNS, MODELS):
            v = values_for(model, design)
            v.update(top_port_d=2.0, top_port_depth=.5)
            cmds = commands(design)
            ports = [c['params'] for c in cmds if c['params'].get('name', '').startswith('TopPort')]
            row = next(c['params']['values'] for c in cmds
                       if c['command'] == 'config.row' and c['params']['name'] == model)
            active = [p for p in ports if not row['suppress:' + p['name']]]
            self.assertEqual(len(active), 0 if '17' in model else 2)
            for port in active:
                self.assertEqual(port['axis'], 'Z')
                self.assertIn('end_offset_k1', port['base'][1])
                self.assertNotIn('end_offset_k2', port['base'][1])
                y = number(port['base'][1], v)
                r = v['top_port_d'] / 2
                cap = (v['block_length'] - v['body_length']) / 2
                self.assertEqual(number(port['base'][0], v), 0)
                if port['name'].endswith('Front'):
                    self.assertGreater(y - r, 0)
                    self.assertLess(y + r, cap - .3)
                else:
                    self.assertGreater(y - r, v['block_length'] - cap + .3)
                    self.assertLess(y + r, v['block_length'])
            for c in cmds:
                if c['params'].get('name', '').startswith('SideHole'):
                    self.assertEqual(c['params']['axis'], 'X')
                    self.assertIn('end_offset_k2', c['params']['base'][1])
            if design == 'qw-assembly':
                pattern = next(c for c in cmds if c['params'].get('name') == 'MoreBlocks')
                self.assertIn('Block', pattern['params']['bodies'])
                self.assertLess(max(cmds.index(c) for c in cmds if c['params'] in ports), cmds.index(pattern))

    def test_rail_holes_are_one_counterbored_hole_patterned(self):
        for design in ('qw-assembly',):
            by_name = {c['params'].get('name'): c['params'] for c in commands(design)}
            self.assertEqual(by_name['RailHole']['type'], 'counterbore')
            self.assertEqual((by_name['RailHoles']['count1'], by_name['RailHoles']['count2']), ('hole_count', 2))
            self.assertEqual(parameters(design)['hole_count']['unit'], '')

    def test_blocks_are_patterned_bodies_and_pockets_are_flange_only(self):
        pattern = next(c['params'] for c in commands('qw-assembly') if c['params'].get('name') == 'MoreBlocks')
        self.assertEqual((pattern['bodies'], pattern['count1']), (['Block', 'Nipple'], 'block_count'))
        for design in ('qw-block', 'qw-assembly'):
            rows = {c['params']['name']: c['params']['values'] for c in commands(design)
                    if c['command'] == 'config.row'}
            self.assertEqual(set(rows), set(MODELS))
            for model, values in rows.items():
                self.assertEqual({k: v for k, v in values.items() if k in ('suppress:Pocket', 'suppress:Pockets')},
                                 {'suppress:Pocket': model.startswith('QWH'),
                                  'suppress:Pockets': model.startswith('QWH')})

    def test_every_reader_column_is_a_table_column_and_a_parameter(self):
        for design in DESIGNS:
            script = (ROOT / design / 'generator.rhai').read_text()
            declared = set(parameters(design))
            assigned = set(re.findall(r'params\.([a-z_0-9]+) =', script))
            for loop, source in re.findall(r'for column in \[(.*?)\] \{\s*params\[column\] = table\("(\w+)"',
                                           script, re.S):
                names = re.findall(r'"(\w+)"', loop)
                self.assertTrue(set(names) <= set(next(iter(table(design, source).values()))), (design, names))
                assigned |= set(names)
            assigned |= set(re.findall(r'[{,]\s*([a-z_]+): (?:fields|layout)', script))
            with self.subTest(design=design):
                configured = {k.removeprefix('param:') for c in commands(design)
                              if c['command'] == 'config.row' for k in c['params']['values']
                              if k.startswith('param:')}
                # these follow from the others in the recipe itself, so a saved part gets them too; side_d is 3 in every row, the recipe's default
                derived = {'cap_width', 'side_face', 'center_row', 'center_thread', 'center_pocket_d', 'center_pocket_end', 'center_bore', 'side_d', 'out_r', 'lip_z', 'edge_r', 'edge_c'}
                self.assertEqual(declared - assigned - configured, derived)
                self.assertEqual(float(parameters(design)['side_d']['expression']), 3)
                self.assertEqual({float(r['side_d']) for r in table(design, 'blocks').values()}, {3.0})
                self.assertLessEqual(len(assigned), 64)
                self.assertEqual(assigned - declared, set())

    def test_every_valid_code_fits_exactly_one_design_template(self):
        templates = {design: fieldtemplate.load(ROOT / design) for design in DESIGNS}
        kinds = {'qw-block': 'preload', 'qw-assembly': 'count'}
        for line in (ROOT.parent / 'codes.txt').read_text().splitlines():
            if not line or line.startswith(('#', '!')):
                continue
            code = line.split()[0]
            matches = {d: t.match(code) for d, t in templates.items() if t.match(code) is not None}
            with self.subTest(code=code):
                self.assertEqual(len(matches), 1, matches)
                design, (_, fields) = next(iter(matches.items()))
                self.assertIn(kinds[design], fields)

    def test_assembly_static_parameters_match_each_size(self):
        rails = table('qw-assembly', 'rails')
        for c in commands('qw-assembly'):
            if c['command'] == 'config.row':
                for key, value in c['params']['values'].items():
                    if key == 'param:end_offset_k1':
                        expected = table('qw-assembly', 'blocks')[c['params']['name']]['end_offset_k1']
                        self.assertEqual(value, expected.replace('-', '0'))
                    elif key.startswith('param:'):
                        self.assertEqual(value, rails[c['params']['name'][3:5]][key[6:]])

    def test_script_size_and_no_fillets(self):
        for design in DESIGNS:
            self.assertLess(len((ROOT / design / 'generator.rhai').read_bytes()), 32 * 1024)
            tomllib.loads((ROOT / design / 'generator.toml').read_text())
            self.assertFalse(any('fillet' in c['command'] for c in commands(design)))


if __name__ == '__main__':
    unittest.main()

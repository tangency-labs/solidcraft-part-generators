"""Every CG configuration, evaluated from its committed recipe, satisfies the checker.

The offline evaluator (tests/cg_model.py) is not SolidCraft: this proves the
recipes, the rules, the reader's parameters and the checker agree with each
other. Real geometry is measured by CI.
"""
import importlib.util
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
import cg_model  # noqa: E402

GEN = ROOT / 'vendors/hiwin/cg/guideway'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


check = load('cg_model_check', GEN / 'src/check.py')
recipe = load('cg_model_recipe', GEN / 'src/recipe.py')
BLOCKS = cg_model.rules_module.BLOCKS


def length_for(size):
    """A standard rail long enough for two blocks of any length."""
    pitch, end, _ = cg_model.rules_module.rail_pattern(size, 570 if size == 45 else 280)
    stations = int((500 - 2 * end) // pitch) + 2
    return int((stations - 1) * pitch + 2 * end)


def rows_for(code, shift=(0, 0, 0)):
    part, measurement, components = cg_model.model(code, shift)
    if part.kind == 'assembly':
        return check.evaluate_assembly(part, measurement, components).rows
    adapter = check.evaluate_rail if part.kind == 'rail' else check.evaluate_block
    return adapter(part, measurement, components[0][1], components[0][2]).rows


class CGModels(unittest.TestCase):
    def assert_no_failure(self, code, shift=(0, 0, 0)):
        with self.subTest(code=code, shift=shift):
            rows = rows_for(code, shift)
            self.assertEqual([r[1:4] for r in rows if not r[0]], [])
            self.assertTrue(rows)
            return rows

    def test_assembly_reader_returns_updated_parameters(self):
        reader = recipe.reader_text('cg-assembly')
        self.assertIn('params = place_blocks(part, params);', reader)
        helper = reader.split('fn place_blocks(part, params) {', 1)[1]
        self.assertTrue(helper.rstrip().endswith('params\n}'))

    def test_hole_order_ignores_kernel_axis_noise(self):
        original = check.axis_cylinders

        def noisy(faces, axis):
            cylinders = original(faces, axis)
            if axis != 2:
                return cylinders
            result = []
            for cylinder in cylinders:
                item = dict(cylinder)
                origin = list(item['origin'])
                origin[0] += 1e-10 if origin[1] < 70 else -1e-10
                item['origin'] = origin
                result.append(item)
            return result

        with patch.object(check, 'axis_cylinders', side_effect=noisy):
            self.assert_no_failure('CGH45CAZ0C')
            self.assert_no_failure('CGL45CAZ0C')
            # The extra pair in six-hole flanges shares one Y station.
            for model, spec in BLOCKS.items():
                if spec['C1']:
                    self.assert_no_failure(model + 'Z0C')

    def test_outer_hole_order_at_rounding_boundary(self):
        # Opposite axis errors straddle decimal bins but remain inside the
        # measurement allowance; they must not reverse longitudinal stations.
        original = check.axis_cylinders

        def noisy(faces, axis):
            cylinders = original(faces, axis)
            if axis != 2:
                return cylinders
            result = []
            for cylinder in cylinders:
                item = dict(cylinder)
                origin = list(item['origin'])
                origin[0] += 6e-8 if origin[1] < 70 else -6e-8
                item['origin'] = origin
                result.append(item)
            return result

        with patch.object(check, 'axis_cylinders', side_effect=noisy):
            for code in ('CGH45CAZ0C', 'CGL45CAZ0C'):
                self.assert_no_failure(code, (5e-8, 0, 0))

    def test_ci_option_codes_keep_their_design(self):
        for code, design in (('CGH25CAZ0C+DD', 'cg-block'),
                             ('CGW25CCZAH+DD', 'cg-block'),
                             ('CGR25T580H+RC', 'cg-guideway')):
            part = cg_model.rules_module.parse(code)
            self.assertEqual(cg_model.design_of(part), design)
            self.assert_no_failure(code)

    def test_rail_seed_is_never_suppressed_by_mounting(self):
        # A suppressed seed can invalidate downstream cuts during recompute.
        features = recipe.rail_features()
        cuts = [c['params']['name'] for c in features
                if c['params'].get('operation') == 'cut']
        self.assertEqual(cuts, ['ThroughHole', 'Counterbore'])
        rules = recipe.rail_rules()
        self.assertFalse(any(r['effect']['feature'] == 'ThroughHole' for r in rules))
        for size in cg_model.rules_module.SIZES:
            for mounting in ('R', 'T'):
                length = 570 if size == 45 else 280
                self.assert_no_failure(f'CGR{size}{mounting}{length}C')

    def test_rail_cutters_cross_exterior_faces_and_keep_printed_floors(self):
        # Coincident end faces are unnecessary for cuts. Check both mounting
        # styles and every configuration, including each blind endpoint.
        cuts = {c['params']['name']: c['params'] for c in recipe.rail_features()
                if c['params'].get('operation') == 'cut'}
        for size in cg_model.rules_module.SIZES:
            for mounting in ('R', 'T'):
                length = 570 if size == 45 else 280
                part = cg_model.rules_module.parse(f'CGR{size}{mounting}{length}C')
                env, _ = cg_model.state(part)
                def value(expression):
                    return eval(str(expression), {'__builtins__': {}}, env)
                with self.subTest(size=size, mounting=mounting):
                    bore = cuts['ThroughHole']
                    low = value(bore['base'][2])
                    high = low + value(bore['height'])
                    self.assertLess(low, 0)
                    if mounting == 'R':
                        self.assertGreater(high, env['rail_height'])
                    else:
                        self.assertAlmostEqual(high, env['thread_depth'])
                    counter = cuts['Counterbore']
                    floor = value(counter['base'][2])
                    self.assertAlmostEqual(floor, env['rail_height']-env['counter_depth'])
                    self.assertGreater(floor + value(counter['height']), env['rail_height'])

    def test_committed_recipes_are_current(self):
        self.assertEqual(recipe.main(['--check']), 0)

    def test_every_accepted_sample_code_has_no_offline_spec_failure(self):
        # Exercise the exact published CI inputs, including three-block and
        # sealed assemblies, rather than only the generated one/two-block grid.
        codes = (GEN / 'codes.txt').read_text().splitlines()
        accepted = [line.strip() for line in codes
                    if line.strip() and not line.lstrip().startswith(('#', '!'))]
        self.assertTrue(accepted)
        for code in accepted:
            self.assert_no_failure(code)

    def test_every_block_with_and_without_double_seals(self):
        for model, row in BLOCKS.items():
            for suffix in ('', '+DD'):
                rows = self.assert_no_failure(model + 'Z0C' + suffix)
                measured = {r[1] for r in rows if r[0] is True}
                for label in check.BLOCK_LABELS:
                    if row[label]:
                        self.assertIn('block.' + label, measured, (model, label))

    def test_every_block_on_both_rail_types(self):
        for model in BLOCKS:
            length = length_for(int(model[3:5]))
            self.assert_no_failure(f'{model}1R{length}Z0C')
            self.assert_no_failure(f'{model}2T{length}ZAP+DD+CS')

    def test_every_rail_size_mounting_and_end_station_counts(self):
        for size in cg_model.rules_module.SIZES:
            row = cg_model.lengths()[size]
            pitch, end = float(row['P']), float(row['E'])
            longest = int((float(row['max_length']) - 2 * end) // pitch) + 1
            for mounting in 'RT':
                for stations in (1, 2, 5, longest):
                    length = int((stations - 1) * pitch + 2 * end)
                    self.assert_no_failure(f'CGR{size}{mounting}{length}C')

    def test_translation_does_not_move_any_assembly_result(self):
        for code in ('CGW25HC2R460ZAC', 'CGH15CA3T580Z0P'):
            self.assert_no_failure(code, (123, -321, 87))

    def test_a_wrong_recipe_value_fails_its_row(self):
        part, measurement, components = cg_model.model('CGW25CCZ0C')
        faces = components[0][1]
        for face in faces:
            cylinder = face.get('cylinder')
            if cylinder and cylinder['axis'] == [1, 0, 0]:
                cylinder['origin'][2] -= .1
        rows = check.evaluate_block(part, measurement, faces, components[0][2]).rows
        self.assertEqual([r[1] for r in rows if not r[0]], ['block.H3'])

    def test_blind_port_floors_do_not_become_tunnel_walls(self):
        for model in BLOCKS:
            part, measurement, components = cg_model.model(model + 'Z0C')
            body, faces, edges = components[0]
            floors = [f for f in faces if f.get('surface_type') == 'plane'
                      and abs(f['plane_normal'][0]) == 1
                      and any(c.get('cylinder') and c['cylinder']['axis'] == [1, 0, 0]
                              and abs(f.get('area', 0)-3.141592653589793*c['cylinder']['radius']**2) < 1e-7
                              for c in faces)]
            self.assertTrue(floors, model)
            self.assert_no_failure(model + 'Z0C')
            # Additional blind-port floors at nearby X stations must not
            # replace the rail-clearance walls, even when listed first.
            from copy import deepcopy
            decoys = deepcopy(floors)
            for face in decoys:
                face['centroid'][0] += .17
            rows = check.evaluate_block(part, body, decoys + faces, edges).rows
            self.assertEqual([r[1] for r in rows if not r[0]], [], model)
            # Removing a real tunnel wall cannot borrow a port end disk.
            tunnel = check.planes(faces, 0)
            left = [coordinate for sign, coordinate, _ in tunnel
                    if sign > 0 and coordinate < 0]
            self.assertTrue(left)
            missing = [f for f in faces if not
                       (f.get('plane_normal') == [1, 0, 0]
                        and abs(f['centroid'][0]+float(BLOCKS[model]['WR'])/2) < 1e-7)]
            values, _ = check.block_measurements(body, missing, edges)
            self.assertNotIn('block.N', values)

    def test_missing_block_geometry_fails(self):
        part, measurement, _ = cg_model.model('CGH25CAZ0C')
        rows = check.evaluate_block(part, measurement, [], []).rows
        failed = {r[1] for r in rows if not r[0]}
        for label in ('L1', 'G', 'K1', 'K2', 'T', 'H2', 'H3', 'M', 'l', 'N'):
            self.assertIn('block.' + label, failed)


class CGPortFit(unittest.TestCase):
    def test_appearance_features_fit_every_block(self):
        """Ports, nipple and pockets stay on the faces they are cut from."""
        radius, drop = recipe.PORT_D / 2, recipe.CAP_DROP
        for model, row in BLOCKS.items():
            value = {k: float(row[k]) for k in
                     ('H', 'H1', 'H2', 'H3', 'L', 'L1', 'C', 'K1', 'K2', 'HR', 'WR', 'B', 'M', 'T', 'W')}
            values, _ = recipe.block_values(model, BLOCKS)
            with self.subTest(model=model):
                cap = (value['L'] - value['L1']) / 2
                top = (value['L'] - value['C']) / 2 - value['K1']
                self.assertTrue(radius < top < cap - radius)
                self.assertTrue(radius < value['K2'] < cap - radius)
                self.assertLessEqual(value['H'] - value['H3'] + radius, value['H'] - drop)
                self.assertGreater(float(values['cap_width']) / 2 - recipe.PORT_DEPTH, value['WR'] / 2)
                self.assertGreater(value['H'] - value['H2'] - recipe.NIPPLE_D / 2, value['HR'] - 2)
                self.assertGreater(value['B'] / 2 - value['M'] / 2, value['WR'] / 2)
                self.assertLess(value['T'], value['H'] - value['H1'])
                if row['T1']:
                    pocket = float(values['pocket_width'])
                    self.assertGreater(pocket, value['M'])
                    self.assertGreater(float(row['T1']), value['T'])
                    self.assertGreater(value['B'] / 2 - pocket / 2, value['WR'] / 2)


if __name__ == '__main__':
    unittest.main()

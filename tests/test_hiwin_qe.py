"""Catalog ledger and Python grammar; no optional PDF dependencies."""
import importlib.util
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('qe_catalogue',ROOT/'vendors/hiwin/qe/guideway/src/guideway.py')
qe = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = qe
spec.loader.exec_module(qe)

class QE(unittest.TestCase):
    def test_all_printed_variants(self):
        self.assertEqual(len(qe.BLOCKS),30)
        for key in qe.BLOCKS:
            self.assertEqual(qe.parse(key+'ZAC').block,key)

    def test_examples(self):
        for line in (ROOT/'vendors/hiwin/qe/guideway/codes.txt').read_text().splitlines():
            line = line.split('#', 1)[0].strip()
            if not line: continue
            if line.startswith('!'):
                with self.assertRaises(ValueError): qe.parse(line[1:])
            else: qe.parse(line)

    def test_rules(self):
        for code in ['QEH15CAZBC','QEW25CAZACM','QEW25CAZAC+DD+KK',
                     'QEW15CAEZAC']:
            with self.assertRaises(ValueError): qe.parse(code)

    def test_printed_relations(self):
        for r in qe.BLOCKS.values():
            self.assertAlmostEqual(float(r['W']),float(r['WR'])+2*float(r['N']))
            self.assertAlmostEqual(float(r['W']),float(r['B'])+2*float(r['B1']))

    def test_no_fillets_claimed(self):
        import json
        recipe = json.loads((ROOT/'vendors/hiwin/qe/guideway/parametric/qe-guideway/qe-guideway.recipe.json').read_text())
        self.assertFalse(any(c['command']=='sketch.fillet' for c in recipe['commands']))

    def test_material_and_axis_fields(self):
        p = qe.parse('QEW15CA2R1000ZAPMIII+KK+RC')
        self.assertEqual((p.material, p.rail_mounting, p.rails_per_axis),
                         ('stainless steel', 'R', 3))
        self.assertEqual(qe.parse('QEH20CAZAC').rails_per_axis, 1)
        self.assertIsNone(qe.parse('QEH20CAZAC').rail_mounting)

    def test_checker_component_selection_and_mass_gap(self):
        import importlib
        check = importlib.import_module('vendors.hiwin.qe.guideway.src.check')
        for code in ('EGR15R1000C', 'QEH15CAZAC', 'QEH15CA2R1000ZAP'):
            part = rail_component(code) if code.startswith(('EGR', 'QER')) else qe.parse(code)
            selected = list(check.spec_rows(part))
            names = {r['dimension'] for r in selected}
            if part.kind == 'rail':
                self.assertEqual(names, check.RAIL_DIMENSIONS | {'rail_length'})
            elif part.kind == 'block':
                self.assertFalse(names & check.RAIL_DIMENSIONS)
            else:
                self.assertTrue(check.RAIL_DIMENSIONS <= names)
            # Even catalogue-exact injected values cannot turn mass into PASS.
            measured = {r['dimension']: float(r['value']) for r in selected}
            rows = check.evaluate(part, measured).rows
            for row in rows:
                if row[1] in check.MASS_DIMENSIONS:
                    self.assertEqual(row[0], 'GAP')
                    self.assertEqual(row[3], '-')
            missing = check.evaluate(part, {}).rows
            self.assertTrue(all(r[0] is False for r in missing
                                if r[1] not in check.MASS_DIMENSIONS
                                and not (part.kind != 'rail' and
                                         r[1] in check.UNMODELED_BLOCK_DIMENSIONS)))

    def test_explicit_feature_gaps_all_blocks_and_protection_options(self):
        from vendors.hiwin.qe.guideway.src import check
        for key in qe.BLOCKS:
            for suffix in ('', '+ZZ', '+DD', '+KK'):
                part = qe.parse(key+'ZAC'+suffix)
                selected = {r['dimension']: r for r in check.spec_rows(part)}
                injected = {k: float(r['value']) for k, r in selected.items()}
                for actual in ({}, injected):
                    rows = {r[1]: r for r in check.evaluate(part, actual).rows}
                    for label, reason in check.UNMODELED_BLOCK_DIMENSIONS.items():
                        if label not in selected:
                            continue
                        row = rows[label]
                        self.assertEqual(row[0], 'GAP')
                        self.assertEqual(row[2:4], (selected[label]['value'], '-'))
                        self.assertEqual(row[5], selected[label]['source']+
                                         ' p.'+selected[label]['page'])
                        self.assertIn(reason, row[6])
                    # A broken modeled feature must still fail, never become GAP.
                    for label in ('W', 'H', 'H1', 'L_max', 'N', 'hole_d'):
                        self.assertIs(rows[label][0], bool(actual))

    def test_protection_lengths_all_variants(self):
        import importlib
        check = importlib.import_module('vendors.hiwin.qe.guideway.src.check')
        self.assertEqual(len(qe.PROTECTION), 40)
        for key in qe.BLOCKS:
            for option in ('SS', 'ZZ', 'DD', 'KK'):
                suffix = '' if option == 'SS' else '+' + option
                part = qe.parse(key + 'ZAC' + suffix)
                selected = {r['dimension']: r for r in check.spec_rows(part)}
                self.assertEqual(selected['L']['source'], 'S114')
                self.assertEqual(selected['L_max']['page'], '114')
                self.assertEqual(selected['L']['value'], part.protection_spec['L'])
                self.assertGreater(float(selected['L_max']['value']),
                                   float(selected['L']['value']))
        part = qe.parse('QEH15CAZAC+KK')
        self.assertEqual(part.protection_spec['L'], '62.8')
        self.assertEqual(part.protection_spec['L_max'], '67.2')
        rail = rail_component('EGR15R1000C')
        self.assertIsNone(rail.protection_spec)
        self.assertNotIn('L_max', {r['dimension'] for r in check.spec_rows(rail)})


class GrammarCoverage(unittest.TestCase):
    def test_interchangeable_choices(self):
        for key in qe.BLOCKS:
            for preload in ('Z0', 'ZA'):
                for accuracy in ('C', 'H', 'P'):
                    for option in ('', '+ZZ', '+DD', '+KK'):
                        with self.subTest(key=key, preload=preload, accuracy=accuracy, option=option):
                            part = qe.parse(key + preload + accuracy + option)
                            self.assertEqual(part.kind, 'block')
                            self.assertEqual(part.preload, preload)
                            self.assertEqual(part.accuracy, accuracy)

    def test_assembly_only_choices(self):
        for size in ('15', '20', '25', '30', '35'):
            for preload in ('Z0', 'ZA', 'ZB'):
                for accuracy in ('C', 'H', 'P', 'SP', 'UP'):
                    for axes, expected in (('', 1), ('II', 2), ('III', 3), ('IV', 4)):
                        code = 'QEW' + size + 'CB2R1000' + preload + accuracy + axes + '+KK+RC'
                        with self.subTest(code=code):
                            part = qe.parse(code)
                            self.assertEqual(part.kind, 'assembly')
                            self.assertEqual(part.rails_per_axis, expected)
                            self.assertEqual(part.rail_mounting, 'R')
                            self.assertEqual(part.count, 2)

    def test_standalone_rail_ownership(self):
        for prefix in ('EGR', 'QER'):
            for size in ('15', '20', '25', '30', '35'):
                with self.assertRaises(ValueError):
                    qe.parse(f'{prefix}{size}R1000C')
        with self.assertRaisesRegex(ValueError, 'p.108: an EGR rail is made by hiwin.eg.guideway'):
            qe.parse('EGR15R1000C')

    def test_named_refusals(self):
        cases = {
            'QEH15CBZAC': 'square blocks',
            'QEW15CAZAC+RC': 'RC requires a rail',
            'QEW15CAZAC+ZZ+ZZ': 'options must be distinct',
            'QEW15CAZAC+DD+KK': 'choose one dust protection',
            'QEW15CAZAC+UNKNOWN': 'options must be distinct',
            'QEW15CAEZAC': 'special E geometry',
            'QEW15CAZBC': 'block requires Z0/ZA',
            'QEW15CAZASP': 'block requires Z0/ZA',
            'QEW15CA0R1000ZAC': 'assembly requires count',
            'QEW15CA2R1000ZACI': 'p.108 note 1: matched rails are counted',
            'QEW15CA2R1000ZACL': 'assembly requires count',
        }
        for code, reason in cases.items():
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, reason):
                qe.parse(code)

    def test_ordered_rail_length_is_a_required_measurement(self):
        import importlib
        check = importlib.import_module('vendors.hiwin.qe.guideway.src.check')
        for length in (100, 1000, 4000):
            for code in (f'EGR15R{length}C', f'QEW15CB1R{length}ZAP'):
                part = rail_component(code) if code.startswith(('EGR', 'QER')) else qe.parse(code)
                spec = next(r for r in check.spec_rows(part)
                            if r['dimension'] == 'rail_length')
                self.assertEqual((float(spec['value']), spec['source'], spec['page']),
                                 (length, 'S109', '109'))
                for measured, expected in (({}, False),
                                           ({'rail_length': length + 1}, False),
                                           ({'rail_length': length}, True)):
                    row = next(r for r in check.evaluate(part, measured).rows
                               if r[1] == 'rail_length')
                    self.assertIs(row[0], expected)
        block = qe.parse('QEH15CAZAC')
        self.assertNotIn('rail_length', {r['dimension'] for r in check.spec_rows(block)})


class RailMeasurements(unittest.TestCase):
    """Synthetic face replies test probes without requiring SolidCraft."""

    def fixture(self, size='15'):
        from vendors.hiwin.qe.guideway.src import check
        part = rail_component(f'EGR{size}R1000C')
        s = {k: float(v) for k, v in part.spec.items()
             if k in ('WR', 'HR', 'd', 'D', 'P', 'E')}
        measurement = {'bodies': [{'closed': True, 'bbox': {
            'min': [-s['WR']/2, 0, 0], 'max': [s['WR']/2, 1000, s['HR']]}}]}
        faces = []
        _, s['E'] = qe.rail_layout(1000, s['P'], s['D'])
        y = s['E']
        while y <= 1000-s['E']:
            for label in ('d', 'D'):
                faces.append({'cylinder': dict(radius=s[label]/2,
                                               origin=[0, y, 7], axis=[0, 0, 1])})
            y += s['P']
        return check, part, measurement, faces

    def test_all_sizes_and_unmeasured_depth(self):
        for size in ('15', '20', '25', '30', '35'):
            check, part, measurement, faces = self.fixture(size)
            actual = check.rail_measurements(part, measurement, faces)
            rows = {r[1]: r[0] for r in check.evaluate(part, actual).rows}
            for label in ('WR', 'HR', 'rail_length', 'd', 'D', 'P'):
                self.assertIs(rows[label], True, (size, label))
            compatible = (1000-2*float(part.spec['E'])) % float(part.spec['P']) == 0
            self.assertIs(rows['E'], True)
            self.assertIs(rows['h'], False)
            self.assertEqual(rows['rail_kg_m'], 'GAP')

    def test_cut_end_is_required_measurement(self):
        from vendors.hiwin.qe.guideway.src import check
        for size in ('15', '20', '25', '30', '35'):
            part = rail_component(f'EGR{size}R141C')
            _, end = qe.rail_layout(141, float(part.spec['P']), float(part.spec['D']))
            for actual in ({}, {'E': end}, {'E': end+1}):
                row = next(r for r in check.evaluate(part, actual).rows if r[1] == 'E')
                self.assertEqual(float(row[2]), end)
                self.assertEqual(row[5], 'S056 p.56')
                self.assertIs(row[0], actual.get('E') == end)

    def test_cut_end_gap_cannot_hide_bores_outside_rail(self):
        for size in ('15', '20', '25', '30', '35'):
            for direction in (-1, 1):
                check, part, measurement, faces = self.fixture(size)
                radius = float(part.spec['D'])/2
                # Keep every diameter and pitch correct while moving the
                # entire pattern beyond one end of the measured solid.
                target = radius/2 if direction < 0 else 1000-radius/2
                anchor = 0 if direction < 0 else -1
                shift = target-faces[anchor]['cylinder']['origin'][1]
                for face in faces:
                    face['cylinder']['origin'][1] += shift
                actual = check.rail_measurements(part, measurement, faces)
                rows = {r[1]: r for r in check.evaluate(part, actual).rows}
                for label in ('d', 'D', 'P'):
                    self.assertIs(rows[label][0], False, (size, direction, label))
                self.assertEqual(check.depth_commands(part, measurement, faces), [])

    def test_split_walls_and_reversed_axes(self):
        import copy
        check, part, measurement, faces = self.fixture()
        split = copy.deepcopy(faces)
        for face in split:
            face['cylinder']['axis'] = [0, 0, -2]
            face['cylinder']['origin'][2] = -13
        self.assertEqual(check.rail_measurements(part, measurement, faces),
                         check.rail_measurements(part, measurement, faces + split))

    def test_errors_cannot_be_averaged_away(self):
        for label in ('d', 'D', 'P', 'E'):
            check, part, measurement, faces = self.fixture()
            if label in ('d', 'D'):
                offset = 0 if label == 'd' else 1
                faces[4+offset]['cylinder']['radius'] += .1
                faces[6+offset]['cylinder']['radius'] -= .1
            else:
                indexes = (4, 5) if label == 'P' else (-2, -1)
                for i in indexes:
                    faces[i]['cylinder']['origin'][1] += .2
            actual = check.rail_measurements(part, measurement, faces)
            row = next(r for r in check.evaluate(part, actual).rows if r[1] == label)
            self.assertIs(row[0], False, label)

    def test_missing_off_axis_or_unpaired_holes_fail(self):
        for defect in ('missing', 'unpaired', 'off_centre', 'tilted'):
            check, part, measurement, faces = self.fixture()
            if defect == 'missing':
                del faces[4:6]
            elif defect == 'unpaired':
                del faces[4]
            elif defect == 'off_centre':
                faces[4]['cylinder']['origin'][0] = 1
            else:
                faces[4]['cylinder']['axis'] = [0, 1, 0]
            rows = check.evaluate(part, check.rail_measurements(part, measurement, faces)).rows
            self.assertTrue(any(r[0] is False for r in rows if r[1] in ('d', 'D', 'P')))

    def test_absent_or_multiple_or_open_bodies(self):
        check, part, measurement, faces = self.fixture()
        for bodies in ([], measurement['bodies'] * 2,
                       [dict(measurement['bodies'][0], closed=False)]):
            self.assertEqual(check.rail_measurements(part, {'bodies': bodies}, faces), {})

    def test_invalid_bounds_leave_all_dimensions_unmeasured(self):
        import copy
        check, part, measurement, faces = self.fixture()
        for field in ('min', 'max'):
            for invalid in (None, [], [0, 1], [0, 1, 2, 3],
                            [False, 0, 1], ['0', 0, 1],
                            [float('nan'), 0, 1], [0, float('inf'), 1]):
                reply = copy.deepcopy(measurement)
                reply['bodies'][0]['bbox'][field] = invalid
                with self.subTest(field=field, invalid=invalid):
                    self.assertEqual(check.rail_measurements(part, reply, faces), {})
                    self.assertEqual(check.block_measurements(reply), {})
                    self.assertEqual(check.depth_commands(part, reply, faces), [])
        for hi in ([0, 0, 0], [-100, -100, -100]):
            reply = copy.deepcopy(measurement)
            reply['bodies'][0]['bbox']['max'] = hi
            self.assertEqual(check.rail_measurements(part, reply, faces), {})
            self.assertEqual(check.block_measurements(reply), {})

    def test_depth_commands_cover_each_observed_shoulder(self):
        for size in ('15', '20', '25', '30', '35'):
            check, part, measurement, faces = self.fixture(size)
            commands = check.depth_commands(part, measurement, faces)
            self.assertEqual(len(commands), len(faces)//2)
            for command in commands:
                self.assertEqual(command['command'], 'inspect.measure')
                top, shoulder = command['params']['items']
                self.assertEqual(top['body'], part.code)
                self.assertEqual(top['point'][1], shoulder['point'][1])
                self.assertGreater(top['point'][0], float(part.spec['D'])/2)
                self.assertGreater(shoulder['point'][0], float(part.spec['d'])/2)
                self.assertLess(shoulder['point'][0], float(part.spec['D'])/2)
            self.assertEqual(check.depth_commands(part, {'bodies': []}, faces), [])
            self.assertEqual(check.depth_commands(part, measurement, faces[:-1]), [])

    def test_depth_needs_every_finite_measurement_and_keeps_worst(self):
        from vendors.hiwin.qe.guideway.src import check
        self.assertEqual(check.measured_depth([{'distance_mm': 4.5}], 1, 4.5), 4.5)
        self.assertEqual(check.measured_depth(
            [{'distance_mm': 4.6}, {'distance_mm': 4.3}], 2, 4.5), 4.3)
        for replies, count in (([], 0), ([], 1), ([{}], 1),
                               ([{'distance_mm': None}], 1),
                               ([{'distance_mm': float('nan')}], 1),
                               ([{'distance_mm': float('inf')}], 1),
                               ([{'distance_mm': -1}], 1),
                               ([{'distance_mm': True}], 1),
                               ([{'distance_mm': '4.5'}], 1)):
            self.assertIsNone(check.measured_depth(replies, count, 4.5))

    def test_check_uses_returned_depth_not_probe_spacing(self):
        from unittest.mock import patch
        check, part, measurement, faces = self.fixture()
        count = len(check.depth_commands(part, measurement, faces))
        for depth, expected in ((4.5, True), (4.8, False), (None, False)):
            with patch.object(check, 'run_measure', side_effect=[
                    [measurement, {'faces': faces}],
                    [{'distance_mm': depth} for _ in range(count)]]) as run:
                rows = check.check(part, 'unused.sc', ROOT/'.lane').rows
            self.assertEqual(run.call_count, 2)
            self.assertIs(next(r[0] for r in rows if r[1] == 'h'), expected)


class BlockMeasurements(unittest.TestCase):
    def test_envelopes_for_every_variant_and_protection(self):
        from vendors.hiwin.qe.guideway.src import check
        for key in qe.BLOCKS:
            for suffix in ('', '+ZZ', '+DD', '+KK'):
                part = qe.parse(key + 'ZAC' + suffix)
                spec = {r['dimension']: float(r['value'])
                        for r in check.spec_rows(part)}
                width, length = spec['W'], spec['L_max']
                measurement = {'bodies': [{'closed': True, 'bbox': {
                    'min': [-width/2, -length/2, spec['H1']],
                    'max': [width/2, length/2, spec['H']]}}]}
                actual = check.block_measurements(measurement)
                self.assertEqual(set(actual), {'W', 'L_max', 'H', 'H1'})
                self.assertNotIn('L', actual)
                self.assertTrue(all(r[0] is True for r in
                                    check.evaluate(part, actual).rows
                                    if r[1] in actual))
                measurement['bodies'][0]['bbox']['max'][0] += 1
                self.assertFalse(next(r[0] for r in check.evaluate(
                    part, check.block_measurements(measurement)).rows
                                      if r[1] == 'W'))

    def test_invalid_bounds_supply_no_measurements(self):
        from vendors.hiwin.qe.guideway.src.check import block_measurements
        for bounds in ({}, {'min': [0]*3},
                       {'min': [0]*3, 'max': [1, 1]},
                       {'min': [0]*3, 'max': [1, 1, float('nan')]},
                       {'min': [0]*3, 'max': [1, 1, float('inf')]},
                       {'min': [0]*3, 'max': [1, 1, True]},
                       {'min': [0]*3, 'max': [1, 1, 0]}):
            self.assertEqual(block_measurements(
                {'bodies': [{'closed': True, 'bbox': bounds}]}), {})
        for bodies in ([], [{'closed': False}], [{}, {}]):
            self.assertEqual(block_measurements({'bodies': bodies}), {})

    def test_check_inspects_the_block(self):
        from unittest.mock import patch
        from vendors.hiwin.qe.guideway.src import check
        measurement = {'bodies': [{'closed': True, 'bbox': {
            'min': [-17, -30, 4], 'max': [17, 30, 24]}}]}
        with patch.object(check, 'run_measure', return_value=[measurement, {'faces': []}]) as run:
            rows = check.check(qe.parse('QEH15CAZAC'), 'design', 'output').rows
        self.assertEqual(run.call_args_list[0].args[1], [
            {'command': 'inspect.measure', 'params': {}},
            {'command': 'model.faces', 'params': {'body': 'Block'}}])
        self.assertTrue(next(r[0] for r in rows if r[1] == 'W'))
        self.assertFalse(next(r[0] for r in rows if r[1] == 'L_max'))


class BlockHoleMeasurements(unittest.TestCase):
    def fixture(self, model):
        from vendors.hiwin.qe.guideway.src import check
        part = qe.parse(model+'ZAC')
        spec = part.spec
        width, height, bottom = (float(spec[k]) for k in ('W', 'H', 'H1'))
        measurement = {'bodies': [{'closed': True, 'bbox': {
            'min': [-width/2, -100, bottom], 'max': [width/2, 100, height]}}]}
        ys = [0] if model[-2] == 'S' else [-float(spec['C'])/2, float(spec['C'])/2]
        faces = [{'cylinder': {'radius': float(spec['hole_d'])/2,
                              'axis': [0, 0, 1], 'origin': [x, y, height]}}
                 for x in [-float(spec['B'])/2, float(spec['B'])/2] for y in ys]
        return check, part, measurement, faces

    def test_every_variant(self):
        for model in qe.BLOCKS:
            check, part, measurement, faces = self.fixture(model)
            actual = check.block_hole_measurements(part, measurement, faces)
            labels = ('B', 'B1', 'hole_d') if model[-2] == 'S' else ('B', 'B1', 'C', 'hole_d')
            for label in labels:
                self.assertAlmostEqual(actual[label], float(part.spec[label]), msg=(model, label))

    def test_pattern_defects(self):
        for defect in ('missing', 'duplicate_corner', 'tilted', 'diameter', 'spacing'):
            check, part, measurement, faces = self.fixture('QEH15CA')
            if defect == 'missing':
                faces.pop()
            elif defect == 'duplicate_corner':
                faces[0]['cylinder']['origin'] = [-1, -1, 24]
            elif defect == 'tilted':
                faces[0]['cylinder']['axis'] = [1, 0, 0]
            elif defect == 'diameter':
                faces[0]['cylinder']['radius'] += .1
            else:
                faces[0]['cylinder']['origin'][0] += .1
            actual = check.block_hole_measurements(part, measurement, faces)
            rows = check.evaluate(part, actual).rows
            self.assertTrue(any(r[0] is False for r in rows if r[1] in ('B', 'C', 'hole_d')), defect)

    def test_split_walls(self):
        import copy
        check, part, measurement, faces = self.fixture('QEW35CB')
        split = copy.deepcopy(faces)
        for face in split:
            face['cylinder']['axis'] = [0, 0, -2]
            face['cylinder']['origin'][2] = -19
        self.assertEqual(check.block_hole_measurements(part, measurement, faces),
                         check.block_hole_measurements(part, measurement, faces+split))


class BlockDepthMeasurements(unittest.TestCase):
    fixture = BlockHoleMeasurements.fixture

    def test_depth_selection_for_every_variant(self):
        for model in qe.BLOCKS:
            check, part, measurement, faces = self.fixture(model)
            commands = check.block_depth_commands(part, measurement, faces)
            if model.startswith('QEW'):
                self.assertEqual(commands, [])
                continue
            self.assertEqual(len(commands), len(faces))
            for command in commands:
                land, floor = command['params']['items']
                self.assertEqual(land['body'], part.code)
                self.assertAlmostEqual(land['point'][2]-floor['point'][2],
                                       float(part.spec['hole_depth']))
                self.assertGreater(abs(land['point'][0]-floor['point'][0]),
                                   float(part.spec['hole_d'])/2)

    def test_missing_holes_do_not_schedule_depths(self):
        check, part, measurement, faces = self.fixture('QEH15CA')
        self.assertEqual(check.block_depth_commands(part, measurement, faces[:-1]), [])

    def test_check_uses_distances_and_requires_every_floor(self):
        from unittest.mock import patch
        check, part, measurement, faces = self.fixture('QEH15CA')
        for values, passed in (([6]*4, True), ([6, 6, 6, 7], False),
                               ([6]*3, False), ([6, 6, 6, None], False)):
            replies = [{'distance_mm': value} for value in values]
            with patch.object(check, 'run_measure', side_effect=[
                    [measurement, {'faces': faces}], replies]) as run:
                rows = check.check(part, 'design', 'output').rows
            self.assertIs(next(r[0] for r in rows if r[1] == 'hole_depth'), passed)
            self.assertEqual(run.call_args.args[3], 'qe-block-depth')

class BlockRecipeFit(unittest.TestCase):
    """Offline geometric constraints; these do not replace a SolidCraft build."""

    def test_every_block_configuration_has_valid_mounting_cuts(self):
        import json
        from qe_recipe import commands as recipe_commands
        commands = recipe_commands((ROOT/'vendors/hiwin/qe/guideway/parametric/qe-guideway/qe-guideway.recipe.json').read_text())
        rows = [c['params'] for c in commands if c['command'] == 'config.row']
        self.assertEqual({r['name'] for r in rows},
                         {key+':'+option for key in qe.BLOCKS
                          for option in ('SS', 'ZZ', 'DD', 'KK')})
        holes = [c['params'] for c in commands if c['command'] == 'solid.cylinder'
                 and c['params']['name'].startswith('Mount')]
        self.assertEqual(len(holes), 4)
        for row in rows:
            with self.subTest(configuration=row['name']):
                env = {k[6:]: float(v) for k,v in row['values'].items()
                       if k.startswith('param:')}
                def number(expression):
                    # Only the authored arithmetic expressions, with no builtins.
                    return eval(str(expression), {'__builtins__': {}}, env)
                self.assertGreater(env['rail_height'], env['bottom_height'])
                self.assertGreater(env['assembly_height'], env['rail_height'])
                active = [h for h in holes if not row['values'].get('suppress:'+h['name'], False)]
                expected = 2 if row['name'].split(':')[0][-2] == 'S' else 4
                self.assertEqual(len(active), expected)
                centers = []
                for hole in active:
                    x,y,z = map(number, hole['base'])
                    radius = number(hole['diameter'])/2
                    self.assertGreater(radius, 0)
                    self.assertGreater(number(hole['height']), 0)
                    self.assertLess(abs(x)+radius, env['block_width']/2)
                    self.assertLess(abs(y)+radius, env['block_length']/2)
                    self.assertGreater(abs(x)-radius, env['rail_width']/2)
                    self.assertGreaterEqual(z, env['bottom_height']-1e-9)
                    self.assertAlmostEqual(z+number(hole['height']), env['assembly_height'])
                    for px,py,pr in centers:
                        self.assertGreater((x-px)**2+(y-py)**2, (radius+pr)**2)
                    centers.append((x,y,radius))

class EndViewReferences(unittest.TestCase):
    def test_every_variant_has_cited_two_axis_scale(self):
        from vendors.hiwin.qe.guideway.src import proof
        self.assertEqual(set(proof.DRAWINGS), set(qe.BLOCKS))
        for key, reference in proof.DRAWINGS.items():
            row = proof.ENDVIEWS[key]
            block = qe.BLOCKS[key]
            sx = float(row['span_x_pt']) / float(block['W'])
            sy = float(row['span_y_pt']) / float(block['H'])
            self.assertAlmostEqual(float(row['scale_x_pt_mm']), sx, places=8)
            self.assertAlmostEqual(float(row['scale_y_pt_mm']), sy, places=8)
            self.assertAlmostEqual(float(row['scale_x_vs_y']), sx/sy, places=8)
            self.assertAlmostEqual(float(row['half_stroke_mm']), .25/min(sx, sy), places=8)
            self.assertEqual(reference['page'], int(block['page'])+2)
            self.assertEqual(reference['stroke_pt'], .5)
            self.assertEqual(row['source'], block['source'])
            self.assertIn('x/y scale ratio', ' '.join(proof.notes(key+'ZAC', {}, {})))

    def test_plane_uses_measured_selected_cap(self):
        from vendors.hiwin.qe.guideway.src import proof
        from unittest.mock import patch
        build = {'edges': {'body': 'Block1 capA'}, 'measure': {'bodies': [
            {'name': 'Block1 capA', 'bbox': {'min': [-24, -143.5, 6.2],
                                           'max': [24, -129.5, 33]}}]}}
        points = [(-24, -129.5, 6.2), (24, -129.5, 6.2),
                  (24, -129.5, 33), (-24, -129.5, 33)]
        build['edges']['edges'] = [dict(index=i, start=list(a), end=list(b),
            mid=[(x+y)/2 for x, y in zip(a, b)], length=sum((x-y)**2 for x,y in zip(a,b))**.5)
            for i, (a, b) in enumerate(zip(points, points[1:]+points[:1]))]
        self.assertEqual(proof.end_plane(build), -129.5)
        with patch('runtime.proof.section.properties', side_effect=ValueError('no edges')):
            with self.assertRaisesRegex(ValueError, 'no edges'):
                proof.end_plane(build)

    def test_cap_filter_keeps_closed_boundary_and_rejects_annotations(self):
        from vendors.hiwin.qe.guideway.src import proof
        def line(a, b, width=.5):
            return dict(op='stroke', width=width, items=[('l', a, b)])
        boundary = [line((0, 0), (2, 0)), line((2, 0), (2, 1)),
                    line((2, 1), (0, 1)), line((0, 1), (0, 0))]
        paths = boundary + [line((0, 0), (4, 0), .2),
                            line((5, 5), (6, 6)), line((.5, .5), (1, .5))]
        self.assertCountEqual(proof.cap_paths(paths, (0, 0)), boundary)


class StainlessRailLength(unittest.TestCase):
    def test_stainless_rail_stops_at_2000(self):
        qe.parse('QEH15CA1R2000ZAPM')
        qe.parse('QEH15CA1R2020ZAP')
        for count in range(1, 5):
            with self.assertRaisesRegex(ValueError, 'p.56 note 4'):
                qe.parse(f'QEH15CA{count}R2020ZAPM')

    def test_every_design_reader_has_the_same_limit(self):
        for path in sorted((ROOT / 'vendors/hiwin/qe/guideway/parametric').glob('*/generator.rhai')):
            self.assertIn('if material == "stainless steel" && length_mm > 2000 { refuse("invalid", "p.56 note 4', path.read_text(), path.parent.name)


class CapSeeds(unittest.TestCase):
    def test_each_printed_end_view_has_a_cap_seed_inside_its_clip(self):
        from vendors.hiwin.qe.guideway.src import proof
        self.assertEqual(set(proof.CAP_SEEDS), {row['page'] for row in proof.ENDVIEWS.values()})
        for row in proof.ENDVIEWS.values():
            x, y = proof.CAP_SEEDS[row['page']]
            x0, y0, x1, y1 = (float(v) for v in row['clip'].split(','))
            self.assertTrue(x0 < x < x1 and y0 < y < y1, row['model'])


class PackageTableKeys(unittest.TestCase):
    def test_every_package_table_has_unique_nonempty_first_column(self):
        import csv
        from vendors.hiwin.qe.guideway.src.tables import tables
        generated = tables('qe-guideway')
        packages = ROOT/'vendors/hiwin/qe/guideway/parametric'
        for path in packages.glob('*/tables/*.csv'):
            with self.subTest(table=path.name), path.open(newline='') as stream:
                rows = list(csv.reader(stream))
                self.assertEqual(rows, generated[path.name])
                self.assertEqual(rows[0][0], 'key')
                keys = [row[0] for row in rows[1:]]
                self.assertTrue(all(keys))
                self.assertEqual(len(keys), len(set(keys)))
                if path.name == 'blocks.csv':
                    self.assertEqual(set(keys), set(qe.BLOCKS))
                    for row in rows[1:]:
                        self.assertEqual(dict(zip(rows[0], row)), qe.BLOCKS[row[0]])

    def test_table_generation_rejects_repeated_missing_or_wrong_keys(self):
        from unittest.mock import mock_open, patch
        from vendors.hiwin.qe.guideway.src.tables import tables
        cases = (
            ('key,size\nQEH15SA,15\nQEH15SA,20\n', 'repeated key'),
            ('key,size\n,15\n', 'empty or repeated key'),
            ('size,key\n15,QEH15SA\n', 'first column must be key'),
        )
        for contents, reason in cases:
            with self.subTest(contents=contents):
                with patch.object(pathlib.Path, 'open', mock_open(read_data=contents)):
                    with self.assertRaisesRegex(ValueError, reason):
                        tables('qe-guideway')


class InvalidCylinderMeasurements(unittest.TestCase):
    def test_invalid_surface_invalidates_whole_pattern(self):
        import copy
        from vendors.hiwin.qe.guideway.src import check
        rail_fixture = RailMeasurements().fixture()
        block_fixture = BlockHoleMeasurements().fixture('QEH15CA')
        defects = [None, False, {}, {'radius': 2},
                   {'radius': 2, 'axis': [0, 0, 0], 'origin': [0, 0, 0]}]
        valid = {'radius': 2, 'axis': [0, 0, 1], 'origin': [0, 20, 0]}
        for key in ('radius', 'axis', 'origin'):
            for value in (True, '2', float('nan'), float('inf'), None):
                bad = copy.deepcopy(valid)
                bad[key] = value if key == 'radius' else [0, value, 1]
                defects.append(bad)
        for radius in (0, -2):
            defects.append(dict(valid, radius=radius))
        for key in ('axis', 'origin'):
            for vector in ([], [0, 1], [0, 0, 1, 0], 'XYZ'):
                defects.append(dict(valid, **{key: vector}))
        # cylinder=None denotes an ordinary noncylindrical face; exclude it
        # from malformed cylinders and exercise malformed face records instead.
        for bad in defects[1:]:
            for fixture, probe in ((rail_fixture, check.rail_measurements),
                                   (block_fixture, check.block_hole_measurements)):
                _, part, measurement, faces = fixture
                with self.subTest(code=part.code, cylinder=bad):
                    damaged = faces + [{'cylinder': bad}]
                    actual = probe(part, measurement, damaged)
                    self.assertNotIn('hole_d', actual)
                    self.assertNotIn('d', actual)
        for faces in (None, {}, [None], [False]):
            self.assertIsNone(check.measured_cylinders(faces))
        self.assertEqual(check.measured_cylinders([{'cylinder': None}, {}]), [])

    def test_invalid_inspection_does_not_schedule_depth_probes(self):
        from vendors.hiwin.qe.guideway.src import check
        for fixture, commands in ((RailMeasurements().fixture(), check.depth_commands),
                                  (BlockHoleMeasurements().fixture('QEH15CA'),
                                   check.block_depth_commands)):
            _, part, measurement, faces = fixture
            self.assertEqual(commands(part, measurement,
                                      faces + [{'cylinder': {'radius': 2}}]), [])


    def test_axis_magnitude_does_not_change_measurements(self):
        import copy
        from vendors.hiwin.qe.guideway.src import check
        for fixture, probe in ((RailMeasurements().fixture(), check.rail_measurements),
                              (BlockHoleMeasurements().fixture('QEH15CA'),
                               check.block_hole_measurements)):
            _, part, measurement, faces = fixture
            baseline = probe(part, measurement, faces)
            for scale in (1e-200, -1e-200, 1e200, -1e200):
                changed = copy.deepcopy(faces)
                for face in changed:
                    face['cylinder']['axis'] = [0, 0, scale]
                with self.subTest(code=part.code, scale=scale):
                    self.assertEqual(probe(part, measurement, changed), baseline)


class BlockClearanceMeasurements(unittest.TestCase):
    fixture = BlockHoleMeasurements.fixture

    @staticmethod
    def walls(part, left=0, right=0):
        """Sides, steps and tunnel walls, as a real block reports them."""
        w, n = float(part.spec['W'])/2, float(part.spec['N'])
        return [{'plane_normal': [s, 0, 0], 'centroid': [x, 0, z]} for s, x, z in (
            (-1, -w, 29), (-1, -w+.2, 15), (1, -w+n+left, 12),
            (1, w, 29), (1, w-.2, 15), (-1, w-n+right, 12))]

    def test_channel_walls_do_not_define_N(self):
        for model in qe.BLOCKS:
            check, part, measurement, _ = self.fixture(model)
            nominal = float(part.spec['N'])
            for left, right, passed in ((0, 0, True), (.1, 0, False), (0, -.1, False), (.1, .1, False)):
                with self.subTest(model=model, left=left, right=right):
                    value = check.block_clearance_measurement(part, measurement, self.walls(part, left, right))
                    self.assertAlmostEqual(value, nominal)

    def test_only_missing_outer_bounds_leave_N_unmeasured(self):
        check, part, measurement, _ = self.fixture('QEH15CA')
        walls = self.walls(part)
        self.assertIsNone(check.block_clearance_measurement(part, {}, walls))
        self.assertAlmostEqual(check.block_clearance_measurement(part, measurement, None), float(part.spec['N']))
        self.assertAlmostEqual(check.block_clearance_measurement(part, measurement, walls[:-1]), float(part.spec['N']))
        extra = {'plane_normal': [1, 0, 0], 'centroid': [walls[2]['centroid'][0]+1, 0, 12]}
        self.assertAlmostEqual(check.block_clearance_measurement(part, measurement, walls+[extra]), float(part.spec['N']))


def rail_component(code):
    """Synthetic rail component for probe tests; never an accepted ordering code."""
    from dataclasses import replace
    import re
    from vendors.hiwin.qe.guideway.src.guideway import parse
    size, mount, length, suffix = re.fullmatch(r'(?:EG|QE)R(\d{2})([RU])(\d+)(.*)', code).groups()
    assembly = parse(f'QEH{size}CA1{mount}{length}ZA{suffix}')
    return replace(assembly, kind='rail', block=None, count=0, preload='NONE')


class QEOfferedCodes(unittest.TestCase):
    """Fit, block count and matched-rail numerals (S108 note 1, S114, S116-S118)."""
    FIT = ('p.114: the ordered blocks at their maximum length do not fit on this rail '
           '(each block is centered in an equal length of the rail)')
    DESIGNS = ROOT/'vendors/hiwin/qe/guideway/parametric'

    def refused(self, code):
        with self.assertRaises(ValueError) as raised:
            qe.parse(code)
        return str(raised.exception)

    def test_sets_that_do_not_fit_are_refused(self):
        for code in ('QEH15SA3R128ZAC', 'QEH15CA4R238ZAC', 'QEH30SA4R270ZAC'):
            with self.subTest(code=code):
                self.assertEqual(self.refused(code), self.FIT)

    def test_a_fitting_refuses_no_set(self):
        for code in ('QEH15SA3R130ZAC', 'QEH15CA4R247ZAC', 'QEH30SA4R310ZAC'):
            self.assertGreater(qe.parse(code).count, 1)

    def test_a_block_at_its_maximum_length_fits_its_share_of_the_rail(self):
        for key in qe.BLOCKS:
            longest = float(qe.PROTECTION[f'QE{key[3:6]}:SS']['L_max'])
            for count in (1, 2, 3, 4):
                for length in range(100, 700, 7):
                    try:
                        qe.parse(f'{key}{count}R{length}ZAC')
                    except ValueError as error:
                        if str(error) != self.FIT:
                            continue
                        self.assertLess(length/count, longest)
                    else:
                        self.assertGreaterEqual(length/count, longest)

    def test_numerals_have_no_printed_maximum(self):
        for numeral, rails in (('II', 2), ('IV', 4), ('V', 5), ('IX', 9), ('XIV', 14)):
            self.assertEqual(qe.parse('QEH15CA2R1000ZAC'+numeral).rails_per_axis, rails)
        for numeral in ('I', 'IIII', 'VX', 'XXXX'):
            self.assertIn('p.108 note 1', self.refused('QEH15CA2R1000ZAC'+numeral))

    def test_every_reader_has_the_same_messages(self):
        messages = [self.refused(code) for code in
                    ('QEH15CA5R1000ZAC', 'QEH15CA2T1000ZAC', 'QEH15CA2R1000ZACI')]
        for name in ('qe-guideway', 'qe-single-assembly', 'qe-assembly', 'qe-3-assembly', 'qe-4-assembly'):
            reader = (self.DESIGNS/name/'generator.rhai').read_text()
            for message in messages:
                self.assertIn(message, reader, name)
            if name != 'qe-guideway':
                self.assertIn(self.FIT, reader, name)

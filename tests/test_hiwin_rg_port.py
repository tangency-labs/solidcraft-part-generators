"""Offline preservation checks, with no PDF dependency."""
import importlib.util
import pathlib
import sys
import unittest
import unittest.mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
DIRECTORY = ROOT/'vendors/hiwin/rg/guideway'
spec = importlib.util.spec_from_file_location('rg_catalogue_test', DIRECTORY/'src/catalogue.py')
rg = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = rg
spec.loader.exec_module(rg)


class RGPort(unittest.TestCase):
    def test_registered_examples_and_refusals(self):
        for line in (DIRECTORY/'codes.txt').read_text().splitlines():
            if not line or line.startswith('#'): continue
            code = line.split()[0]
            with self.subTest(code=code):
                if code.startswith('!'):
                    with self.assertRaises(ValueError): rg.parse(code[1:])
                else: self.assertEqual(rg.parse(code).code, code)

    def test_workbench_tables_and_codes_preserved(self):
        reference = ROOT/'.codex-ref/workbench/vendors/hiwin/rg/guideway'
        if not reference.exists(): self.skipTest('local reference unavailable')
        for path in [*reference.glob('data/*.csv')]:
            self.assertEqual(path.read_bytes(), (DIRECTORY/path.relative_to(reference)).read_bytes())

    def test_registered_refusals_keep_catalog_rule_in_every_design(self):
        # The runtime reports the first design's substantive refusal. A block
        # reader tried before the rail reader must retain the rail's rule.
        from runtime.table import read_csv
        refused = [line[1:].split()[0] for line in
                   (DIRECTORY/'codes.txt').read_text().splitlines()
                   if line.startswith('!')]
        for reader in DIRECTORY.glob('parametric/*/generator.rhai'):
            source = reader.read_text()
            lookup = 'let reason = table("refusals", code, "reason");'
            with self.subTest(design=reader.parent.name):
                self.assertIn(lookup, source)
                self.assertIn('refuse("invalid", reason.to_string());', source)
                # Run this before any geometry-family-specific validation.
                resolve = source.split('fn resolve(fields) {', 1)[1]
                prefix, tail = resolve.split(lookup, 1)
                self.assertNotIn('require_valid(', prefix)
                self.assertNotIn('require_modeled(', prefix)
                self.assertTrue(tail.lstrip().startswith('if type_of(reason) != "()"'))
                rows = {r['key']: r['reason'] for r in
                        read_csv(reader.parent/'tables/refusals.csv')}
                for code in refused:
                    with self.assertRaises(ValueError) as result:
                        rg.parse(code)
                    self.assertEqual(rows[code], str(result.exception))

    def test_no_rounds_need_tangent_clearance(self):
        import json
        for path in DIRECTORY.glob('parametric/*/*.recipe.json'):
            commands = json.loads(path.read_text())['commands']
            self.assertFalse(any(c['command'] in ('sketch.fillet', 'solid.fillet') for c in commands))


class RGIndependentRows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from types import ModuleType
        package = ModuleType('rg_check_test')
        package.__path__ = [str(DIRECTORY/'src')]
        sys.modules[package.__name__] = package
        import importlib
        cls.check = importlib.import_module('rg_check_test.check')
        cls.proof = importlib.import_module('rg_check_test.proof')

    def test_body_inventory_and_closure_evidence(self):
        for code in ('RGR15R160', 'RGW45CC', 'RGH20HA2R1000ZAH'):
            part = rg.parse(code)
            names = (['Rail'] if part.kind != 'block' else [])
            names += [f'Block {i+1}'+suffix for i in range(part.n_blocks)
                      for suffix in ('', ' front end envelope (appearance, approximate)',
                                     ' rear end envelope (appearance, approximate)',
                                     ' grease fitting (appearance, approximate)')]
            bodies = [dict(name=name, closed=True) for name in names]
            def statuses(items):
                return {row[1]: row[0] for row in self.check.evaluate(
                    part, dict(bodies=items), {}).rows}
            with self.subTest(code=code):
                rows = statuses(bodies)
                self.assertEqual(rows['expected body inventory'], True)
                self.assertEqual(rows['unique measured body names'], True)
                self.assertTrue(all(rows[name+' closed solid'] == True for name in names))
                self.assertEqual(statuses(bodies[:-1])['expected body inventory'], False)
                self.assertEqual(statuses(bodies+[dict(name='Unexpected', closed=True)])[
                    'expected body inventory'], False)
                self.assertEqual(statuses(bodies+[bodies[0]])[
                    'unique measured body names'], False)
                for evidence in (False, None):
                    changed = [dict(body) for body in bodies]
                    changed[0]['closed'] = evidence
                    self.assertEqual(statuses(changed)[names[0]+' closed solid'], False)
                changed = [dict(body) for body in bodies]
                changed[0].pop('closed')
                self.assertEqual(statuses(changed)[names[0]+' closed solid'], False)

    def test_rail_cylinders_are_measured(self):
        p = rg.parse('RGR15R160')
        faces = [{'cylinder': dict(origin=[p.end_distance+i*p.rail['P'], 0, 10],
                    axis=[0, 0, 1], radius=d/2)}
                 for i in range(p.holes) for d in (p.rail['d'], p.rail['D'])]
        measurement = {'bodies': [{'name': 'Rail', 'bbox': {'min': [0, -7.5, 0], 'max': [160, 7.5, 16.5]}}]}
        def rows(fs):
            return self.check.evaluate(p, measurement, {'Rail': fs}, p.rail['h']).rows
        self.assertTrue(all(r[0] is True for r in rows(faces)
                            if r[1].startswith('rail ')
                            and not r[1].startswith('rail mounting bolt ')))
        faces[0]['cylinder']['radius'] += .5
        self.assertTrue(any(r[0] is False for r in rows(faces) if r[1].startswith('rail d')))

    def test_printed_pitch_uses_neighboring_measured_axes(self):
        for size in rg.SIZES:
            part = rg.parse(f'RGR{size}R1020')
            faces = [{'cylinder': dict(origin=[part.end_distance+i*part.rail['P'], 0, 0],
                      axis=[0, 0, 1], radius=part.rail['d']/2)}
                     for i in range(part.holes)]
            def pitch_rows():
                return [r for r in self.check.evaluate(
                    part, {'bodies': []}, {'Rail': faces}).rows
                    if r[1].startswith('rail P ')]
            with self.subTest(size=size):
                self.assertEqual(len(pitch_rows()), part.holes-1)
                self.assertTrue(all(r[0] is True for r in pitch_rows()))
                faces[1]['cylinder']['origin'][0] += 1
                self.assertTrue(any(r[0] is False for r in pitch_rows()))
                faces.pop()
                self.assertTrue(all(r[0] is False for r in pitch_rows()))

    def test_overall_length_requires_both_end_envelopes(self):
        p = rg.parse('RGW45CC')
        def box(lo, hi):
            return dict(bbox=dict(min=[lo, -60, 8], max=[hi, 60, 60]))
        bodies = [dict(name='Block 1', **box(-53, 53)),
                  dict(name='Block 1 front end envelope (appearance, approximate)', **box(-76.6, -53)),
                  dict(name='Block 1 rear end envelope (appearance, approximate)', **box(53, 76.6))]
        def length_row():
            return next(r for r in self.check.evaluate(p, dict(bodies=bodies), {}).rows
                        if 'L overall' in r[1])
        self.assertIs(length_row()[0], True)
        bodies[-1]['bbox']['max'][0] += 1
        self.assertIs(length_row()[0], False)
        bodies.pop()
        self.assertIs(length_row()[0], False)

    def test_missing_geometry_never_passes(self):
        p = rg.parse('RGW45CC')
        rows = self.check.evaluate(p, {'bodies': []}, {}).rows
        self.assertTrue(any(r[0] is False and 'nominal diameter' in r[1] for r in rows))
        self.assertTrue(any('block_kg' in r[1] and r[0] is not True for r in rows))
        self.assertTrue(any('H3' in r[1] and r[0] is not True for r in rows))

    def test_dimension_citations_select_the_printed_series_table(self):
        for series, mount, page, table in (('RGH', 'A', 166, 1), ('RGW', 'C', 168, 3)):
            for size in rg.SIZES:
                for load in ('C', 'H'):
                    if size == '15' and load == 'H':
                        continue
                    for suffix in ('', '1R1020', '+ZZ'):
                        code = f'{series}{size}{load}{mount}{suffix}'
                        with self.subTest(code=code):
                            part = rg.parse(code)
                            rows = self.check.evaluate(part, {'bodies': []}, {}).rows
                            for row in rows:
                                if row[1].startswith('Block 1') and any(
                                        row[1] == 'Block 1 '+label for label in
                                        ('W', 'H', 'H1', 'L1', 'B', 'B1', 'C')):
                                    self.assertIn(f'p.{page} table ({table})', row[5])
                            overall = next(r for r in rows if r[1] == 'Block 1 L overall end envelope')
                            self.assertIn('p.161 Table 2-9-22' if part.dust else
                                          f'p.{page} table ({table})', overall[5])

    def test_printed_rail_bolt_dimensions_are_explicit_gaps(self):
        from runtime.check import GAP
        from runtime.table import read_csv
        for rail in read_csv(rg.DATA/'rails.csv'):
            size = rail['size']
            for code in (f'RGR{size}R1020', f'RGW{size}CC1R1020'):
                with self.subTest(code=code):
                    rows = self.check.evaluate(rg.parse(code), {'bodies': []}, {}).rows
                    bolts = [r for r in rows if r[1].startswith('rail mounting bolt ')]
                    self.assertEqual(len(bolts), 2)
                    diameter, length = rail['bolt'][1:].split('x')
                    self.assertEqual([r[2] for r in bolts], [diameter, length])
                    for row in bolts:
                        self.assertEqual(row[0], GAP)
                        self.assertEqual(row[3], '-')
                        self.assertIn('p.168 table (3)' if code.startswith('RGW') else 'p.166 table (1)', row[5])
                        self.assertIn('not modeled', row[6])
            rows = self.check.evaluate(rg.parse(f'RGW{size}CC'), {'bodies': []}, {}).rows
            self.assertFalse(any(r[1].startswith('rail mounting bolt ') for r in rows))

    def test_omissions_stay_gaps_without_observed_body(self):
        from runtime.check import GAP
        p = rg.parse('RGW45CC')
        measurement = {'bodies': [dict(name='Block 1', volume_mm3=100000,
            bbox=dict(min=[-53, -60, 8], max=[53, 60, 60]))]}
        rows = self.check.evaluate(p, measurement, {}).rows
        omissions = [r for r in rows if 'body volume mm3 shown' in r[1]]
        self.assertTrue(omissions)
        self.assertTrue(all(r[0] == GAP for r in omissions))
        self.assertTrue(all('body volume' in r[-1] for r in omissions))
        missing = self.check.evaluate(p, {'bodies': []}, {}).rows
        self.assertTrue(all(r[0] == GAP for r in missing if 'body volume mm3 shown' in r[1]))

    def test_hole_pattern_dimensions_respond_to_mutation(self):
        p = rg.parse('RGW45CC')
        b = p.block
        centres = [(x*b['C']/2, y*b['B']/2) for x in (-1, 1) for y in (-1, 1)]
        centres += [(x*b['C1']/2, 0) for x in (-1, 1)]
        faces = [dict(cylinder=dict(origin=[x, y, 60], axis=[0, 0, 1], radius=6)) for x, y in centres]
        measurement = dict(bodies=[dict(name='Block 1', bbox=dict(min=[-53, -60, 8], max=[53, 60, 60]))])
        def pattern():
            return {r[1]: r[0] for r in self.check.evaluate(p, measurement, {'Block 1': faces}).rows}
        for key in ('B', 'B1', 'C', 'C1'):
            self.assertIs(pattern()['Block 1 '+key], True)
        faces[0]['cylinder']['origin'][1] -= 1
        self.assertIs(pattern()['Block 1 B'], False)
        self.assertIs(pattern()['Block 1 B1'], False)

    def test_proof_registration_covers_both_series_all_sizes(self):
        self.assertEqual(len(self.proof.DRAWINGS), 16)
        self.assertEqual(self.proof.drawing('RGW45CC')['plane'], 'x')
        self.assertEqual(self.proof.drawing('RGW45CC')['at'], -rg.parse('RGW45CC').block['L1']/2)
        self.assertEqual(self.proof.drawing('RGR15R160')['at'], 0)

    def test_auxiliary_rows_and_masses_cover_all_printed_blocks(self):
        from runtime.table import read_csv
        rows = read_csv(DIRECTORY/'data/supplement.csv')
        self.assertEqual(len(rows), 30)
        for r in rows:
            for key in ('K1', 'K2', 'G', 'T', 'H2', 'H3', 'block_kg', 'rail_kg_m'):
                self.assertGreater(float(r[key]), 0)
            self.assertEqual(r['source'], 'S17')


class RGGrammar(unittest.TestCase):
    def test_catalogue_accessory_rules(self):
        for code in ('RGW25CC+UNKNOWN', 'RGW25CC+ZZ/KK', 'RGW25CC+E2/E2', 'RGR25R640+ZZ', 'RGW25CC+RC'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'p.15[23]'):
                rg.parse(code)
        self.assertEqual(rg.parse('RGR25R640+RC').options, 'RC')
        self.assertEqual(rg.parse('RGW25CC1R640+KK/E2+RC').dust, 'KK')

class RGMountingDepth(unittest.TestCase):
    def test_depth_is_independent_of_nominal_parameters(self):
        RGIndependentRows.setUpClass()
        for code in ('RGH20CA', 'RGW45CC'):
            part = rg.parse(code)
            depth = part.block['M_depth']
            def depths(actual):
                return [r for r in RGIndependentRows.check.evaluate(
                    part, {'bodies': []}, {}, mounting_depths=actual).rows
                    if 'nominal bore depth' in r[1]]
            self.assertEqual(len(depths([depth]*6)), 6 if part.series == "RGH" else 4)
            self.assertTrue(all(r[0] is True for r in depths([depth]*6)))
            self.assertTrue(all(r[0] is False for r in depths([depth+1]*6)))
            self.assertTrue(all(r[0] is False for r in depths([depth-1]*6)))
            self.assertTrue(all(r[0] is False for r in depths([])))

    def test_measure_commands_keep_rail_and_block_depths_separate(self):
        from unittest.mock import patch
        RGIndependentRows.setUpClass()
        checker = RGIndependentRows.check
        for code in ('RGH20CA', 'RGH20CA2R1000ZAH', 'RGR15R160'):
            part = rg.parse(code)
            captured = []
            def measure(design, commands, out, prefix):
                captured.extend(commands)
                names = (int(part.kind != 'block') + 4*part.n_blocks)
                replies = [dict(bodies=[])] + [dict(faces=[])]*names
                if part.kind != 'block':
                    replies.append(dict(distance_mm=part.rail['h']))
                replies += [dict(distance_mm=part.block['M_depth']) for _ in range(6*part.n_blocks)]
                if part.kind == 'block':
                    replies += [dict(distance_mm=part.block['N'])]*2
                return replies
            with patch.object(checker, 'run_measure', side_effect=measure):
                rows = checker.check(part, None, None).rows
            depths = [r for r in rows if 'nominal bore depth' in r[1]]
            self.assertEqual(len(depths), 6*part.n_blocks)
            for index, depth in enumerate(depths):
                expected = True
                self.assertEqual(depth[0], expected)
            if part.kind != 'block':
                self.assertIs(next(r[0] for r in rows if r[1] == 'rail h counterbore depth'), True)
            floor_start = 1+int(part.kind != 'block')+4*part.n_blocks+int(part.kind != 'block')
            floor_commands = captured[floor_start:floor_start+6*part.n_blocks]
            self.assertEqual(len(floor_commands), 6*part.n_blocks)
            for command in floor_commands:
                items = command['params']['items']
                self.assertAlmostEqual(items[1]['point'][2]-items[0]['point'][2], part.block['M_depth'])


class RGRailLengthMeasurements(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        RGIndependentRows.setUpClass()
        cls.check = RGIndependentRows.check

    def test_pitch_and_end_distances_all_registered_rails(self):
        for line in (DIRECTORY/'codes.txt').read_text().splitlines():
            if not line or line.startswith(('#', '!')):
                continue
            part = rg.parse(line.split()[0])
            if part.kind == 'block':
                continue
            with self.subTest(code=part.code):
                rail = part.rail
                faces = [dict(cylinder=dict(
                    origin=[part.end_distance+i*rail['P'], 0, 0],
                    axis=[0, 0, 1], radius=d/2))
                    for i in range(part.holes) for d in (rail['d'], rail['D'])]
                box = dict(min=[0, -rail['WR']/2, 0],
                           max=[part.rail_length, rail['WR']/2, rail['HR']])
                measurement = dict(bodies=[dict(name='Rail', bbox=box)])
                def measured(fs=faces):
                    return {r[1]: r[0] for r in self.check.evaluate(
                        part, measurement, {'Rail': fs}).rows
                        if r[1].startswith(('rail P interval', 'rail E '))}
                self.assertEqual(len(measured()), part.holes+1)
                self.assertTrue(all(v is True for v in measured().values()))
                faces[0]['cylinder']['origin'][0] += 1
                changed = measured()
                self.assertIs(changed['rail P interval 1'], False)
                self.assertIs(changed['rail E first'], False)
                self.assertIs(changed['rail E last'], True)
                faces[0]['cylinder']['origin'][0] -= 1
                box['max'][0] += 1
                self.assertIs(measured()['rail E last'], False)
                self.assertTrue(all(v is False for v in measured([]).values()))

    def test_standalone_block_has_no_rail_omission_rows(self):
        part = rg.parse('RGW45CC')
        rows = self.check.evaluate(part, dict(bodies=[]), {}).rows
        self.assertFalse(any(r[1].startswith(('rails ', 'rail ')) for r in rows))

    def test_missing_drawing_scale_is_disclosed(self):
        notes = RGIndependentRows.proof.notes('RGW45CC', {}, {})
        self.assertTrue(any('ratio has not been measured' in n for n in notes))
        notes = RGIndependentRows.proof.notes('RGW45CC', {}, {'scale_x_vs_y': 1.25})
        self.assertTrue(any('1.250000' in n for n in notes))


class RGOverhangMeasurements(unittest.TestCase):
    def test_each_side_uses_measured_rail_and_block(self):
        RGIndependentRows.setUpClass()
        part = rg.parse('RGH20CA2R1000ZAH')
        rail = dict(min=[0, -10, 0], max=[1000, 10, 21])
        block = dict(min=[400, -22, 5], max=[457.5, 22, 34])
        measurement = dict(bodies=[dict(name='Rail', bbox=rail),
                                  dict(name='Block 1', bbox=block)])
        def overhangs():
            return {r[1]: r[0] for r in RGIndependentRows.check.evaluate(
                part, measurement, {}).rows if r[1].startswith('Block 1 N ')}
        self.assertTrue(all(v is True for v in overhangs().values()))
        rail['min'][1] -= 1
        self.assertIs(overhangs()['Block 1 N left rail-side overhang'], False)
        self.assertIs(overhangs()['Block 1 N right rail-side overhang'], True)
        rail['min'][1] += 1
        block['min'][1] += 1
        block['max'][1] += 1
        self.assertTrue(all(v is False for v in overhangs().values()))
        measurement['bodies'].pop(0)
        self.assertTrue(all(v is False for v in overhangs().values()))

    def test_standalone_overhang_uses_face_measurements(self):
        RGIndependentRows.setUpClass()
        part = rg.parse('RGW45CC')
        def measured(values):
            return [r for r in RGIndependentRows.check.evaluate(
                part, {'bodies': []}, {}, channel_margins=values).rows
                if 'rail-side overhang' in r[1]]
        self.assertTrue(all(r[0] is True for r in measured([part.block['N']]*2)))
        self.assertTrue(all(r[0] is False for r in measured([])))
        changed = measured([part.block['N']+1, part.block['N']])
        self.assertIs(changed[0][0], False)
        self.assertIs(changed[1][0], True)

    def test_overhang_uses_rail_sides_not_channel_walls(self):
        RGIndependentRows.setUpClass()
        check = RGIndependentRows.check
        part = rg.parse('RGW45CC')
        half, n = part.block['W']/2, part.block['N']
        measurement = {'bodies': [
            {'name': 'Block 1', 'bbox': {'min': [-50, -half, 8], 'max': [50, half, 60]}},
            {'name': 'Rail', 'bbox': {'min': [-50, -half+n, 0], 'max': [50, half-n, 30]}}]}
        self.assertEqual(check.channel_overhangs(measurement), (n, n))
        measurement['bodies'][1]['bbox']['min'][1] += .1
        self.assertAlmostEqual(check.channel_overhangs(measurement)[0], n+.1)
        self.assertEqual(check.channel_overhangs({}), (None, None))

    def test_proof_plane_is_front_face_for_every_registered_block(self):
        RGIndependentRows.setUpClass()
        for line in (DIRECTORY/'codes.txt').read_text().splitlines():
            if not line or line.startswith(('#', '!')): continue
            part = rg.parse(line.split()[0])
            if not part.block: continue
            front = -part.block['L1']/2 if part.kind == 'block' else 0
            with self.subTest(code=part.code):
                self.assertAlmostEqual(RGIndependentRows.proof.drawing(part.code)['at'],
                                       front)


class RGEdgeMargins(unittest.TestCase):
    def test_each_margin_detects_translated_pattern_for_every_block(self):
        RGIndependentRows.setUpClass()
        for series, mount in (('RGH', 'A'), ('RGW', 'C')):
            for size in rg.SIZES:
                for load in ('C', 'H'):
                    if size == '15' and load == 'H':
                        continue
                    part = rg.parse(f'{series}{size}{load}{mount}')
                    b = part.block
                    box = dict(min=[-b['L1']/2, -b['W']/2, b['H1']],
                               max=[b['L1']/2, b['W']/2, b['H']])
                    measurement = dict(bodies=[dict(name='Block 1', bbox=box)])
                    faces = [dict(cylinder=dict(origin=[x*b['C']/2, y*b['B']/2, b['H']],
                                 axis=[0, 0, 1], radius=float(b['M'][1:])/2))
                             for x in (-1, 1) for y in (-1, 1)]
                    def margins():
                        return [r for r in RGIndependentRows.check.evaluate(
                            part, measurement, {'Block 1': faces}).rows
                            if 'B1 ' in r[1] and 'edge margin' in r[1]]
                    with self.subTest(code=part.code):
                        self.assertEqual(len(margins()), 2)
                        self.assertTrue(all(r[0] is True for r in margins()))
                        for face in faces:
                            face['cylinder']['origin'][1] += .25
                        self.assertTrue(all(r[0] is False for r in margins()))
                        faces.pop()
                        self.assertTrue(all(r[0] is False for r in margins()))


class RGAuxiliaryInstances(unittest.TestCase):
    def test_each_block_has_its_own_auxiliary_and_mass_evidence(self):
        from runtime.check import GAP
        RGIndependentRows.setUpClass()
        part = rg.parse('RGH20CA2R1000ZAH')
        def omissions(bodies):
            return {r[1]: r for r in RGIndependentRows.check.evaluate(
                part, dict(bodies=bodies), {}).rows}
        bodies = [dict(name=f'Block {i}', volume_mm3=100+i) for i in (1, 2)]
        rows = omissions(bodies)
        for i in (1, 2):
            for key in ('block_kg',):
                row = rows[f'Block {i} {key} (body volume mm3 shown)']
                self.assertEqual(row[0], GAP)
                self.assertEqual(float(row[3]), 100+i)
        bodies.pop()
        rows = omissions(bodies)
        self.assertEqual(rows['Block 1 K1 front'][0], False)
        self.assertEqual(rows['Block 2 K1 front'][0], False)
        self.assertEqual(sum('rail_kg_m' in name for name in rows), 1)

    def test_standalone_block_reports_no_rail_mass(self):
        RGIndependentRows.setUpClass()
        rows = RGIndependentRows.check.evaluate(
            rg.parse('RGW45CC'), dict(bodies=[]), {}).rows
        self.assertFalse(any('rail_kg_m' in r[1] for r in rows))


class RGBlockCoverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        RGIndependentRows.setUpClass()
        import importlib
        cls.tables = importlib.import_module('rg_check_test.tables')

    def test_all_block_dimensions_have_recipe_rows(self):
        import json
        import tomllib
        folder = DIRECTORY/'parametric/rg-block-1'
        commands = json.loads((folder/'rg-block-1.recipe.json').read_text())['commands']
        rows = {c['params']['name']: c['params']['values'] for c in commands
                if c['command'] == 'config.row'}
        manifest = tomllib.loads((folder/'generator.toml').read_text())['rows']
        codes = list(self.tables.block_configurations())
        self.assertEqual(len(codes), 120)
        for code in codes:
            with self.subTest(code=code):
                part = rg.parse(code)
                self.assertIn(code, manifest)
                for param, field in [('block_width', 'W'), ('block_height', 'H'),
                                     ('block_bottom', 'H1'), ('block_length', 'L'),
                                     ('body_length', 'L1'), ('hole_b', 'B'), ('hole_c', 'C')]:
                    self.assertEqual(float(rows[code]['param:'+param]), part.block[field])

    def test_every_suffix_agrees_with_independent_parser(self):
        suffixes = list(self.tables.block_suffixes())
        self.assertEqual(len(suffixes), len({r[0] for r in suffixes}))
        for stem in ('RGH15CA', 'RGW65HC'):
            for suffix, dust in suffixes:
                code = stem+('' if suffix == 'NONE' else suffix)
                with self.subTest(code=code):
                    part = rg.parse(code)
                    self.assertEqual(part.dust, None if dust == 'NONE' else dust)
                    canonical = stem+('' if dust == 'NONE' else '+'+dust)
                    self.assertEqual(part.block, rg.parse(canonical).block)
        accepted = {r[0] for r in suffixes}
        for suffix in ('ZB', 'SP', 'UP', '+RC', '+SS', '+ZZ/KK', '+E2/E2', '+ZZ/', '1R1000'):
            self.assertNotIn(suffix, accepted)

    def test_only_block_reader_gets_expanded_tables(self):
        for design in ('rg-rail-0', 'rg-set-1', 'rg-set-2'):
            self.assertNotIn('block_suffixes.csv', self.tables.tables(design))

class RGRailGrammarProperties(unittest.TestCase):
    def test_2400_computed_lengths(self):
        # Independent enumeration of integer lengths, not a code lookup table.
        import math
        count = refused = 0
        for size in rg.SIZES:
            r = rg.RAILS[size]
            for length in range(100, 4000, 13):
                count += 1
                beyond = length % r['P']            # past the last whole pitch: 2E of the layout that is not standard
                if 0 < beyond <= r['D'] and (length-2*r['Es']) % r['P']:
                    refused += 1
                    with self.assertRaisesRegex(rg.NotModelled, 'counterbore runs into the end face'):
                        rg.parse(f'RGR{size}R{length}P+RC')
                    continue
                part = rg.parse(f'RGR{size}R{length}P+RC')
                self.assertAlmostEqual((part.holes-1)*r['P']+2*part.end_distance, length)
                standard = (length-2*r['Es'])/r['P']
                if standard >= 1 and math.isclose(standard, round(standard), abs_tol=1e-9):
                    self.assertEqual(part.end_distance, r['Es'])
                else:
                    self.assertGreater(part.end_distance, 0)
                    self.assertLessEqual(part.end_distance, r['P']/2)
        self.assertEqual(count, 2400)
        self.assertGreater(refused, 0)

    def test_500_invalid_lengths(self):
        for length in range(4001, 4501):
            with self.assertRaisesRegex(ValueError, 'maximum.*p.165'):
                rg.parse(f'RGR25R{length}')

    def test_one_to_four_blocks_are_modeled_and_more_are_refused(self):
        for count in (1, 2, 3, 4):
            self.assertEqual(rg.parse(f'RGH25CA{count}R1000').n_blocks, count)
            self.assertTrue((DIRECTORY/'parametric'/f'rg-set-{count}'/f'rg-set-{count}.recipe.json').is_file())
        for count in (5, 7, 100):
            with self.assertRaises(rg.NotModelled) as raised:
                rg.parse(f'RGH25CA{count}R4000')
            self.assertEqual(str(raised.exception),
                             f'{count} blocks on one rail is not modeled: the designs cover 1 to 4 blocks (p.152)')
        for gone in ('rg-set-7', 'rg-set-100'):
            self.assertFalse((DIRECTORY/'parametric'/gone).exists())

class RGBlockAssemblyProperties(unittest.TestCase):
    def test_fixture_contract(self):
        import json
        cases = {'valid': [], 'invalid': []}
        for path in sorted((DIRECTORY/'grammar-cases').glob('*.json')):
            for kind, rows in json.loads(path.read_text()).items():
                cases[kind].extend(rows)
        self.assertGreaterEqual(len(cases['valid']), 2000)
        self.assertGreaterEqual(len(cases['invalid']), 500)
        for case in cases['valid']:
            with self.subTest(code=case['code']):
                part = rg.parse(case['code'])
                for field, attr in [('kind','kind'), ('size','size'), ('load','load'),
                                    ('count','n_blocks'), ('preload','preload'),
                                    ('accuracy','precision'), ('dust','dust'),
                                    ('length','rail_length'), ('block','block')]:
                    self.assertEqual(getattr(part, attr), case[field])
                if part.kind == 'set':
                    self.assertAlmostEqual((part.holes-1)*part.rail['P']+2*part.end_distance,
                                           case['length'])
        for case in cases['invalid']:
            with self.subTest(code=case['code']), self.assertRaisesRegex(ValueError, 'p\\.15[23]|p\\.165'):
                rg.parse(case['code'])

    def test_non_sample_dimension_tables(self):
        RGBlockCoverage.setUpClass()
        for design in ('rg-block-1','rg-set-1','rg-set-2'):
            tables = RGBlockCoverage.tables.tables(design)
            self.assertEqual(len(tables['dimensions.csv'])-1, 120)
            reader = (DIRECTORY/'parametric'/design/'generator.rhai').read_text()
            self.assertNotIn('table("codes"', reader)
            self.assertIn('table("dimensions"', reader)


class RGReaderDepth(unittest.TestCase):
    @staticmethod
    def maximum_depth(source):
        # Include control blocks and map literals: expressions inside an if or
        # loop body also consume the engine's expression-depth allowance.
        from runtime.rhai_depth import _strip
        depth = maximum = 0
        for char in _strip(source):
            if char in "([{":
                depth += 1
                maximum = max(maximum, depth)
            elif char in ")]}":
                depth -= 1
        return maximum

    def test_depth_guard_rejects_24_levels(self):
        source = 'fn resolve(f) {' + 'if true {'*4 + 'table("x", "y", "z");' + '}'*5
        self.assertGreaterEqual(self.maximum_depth(source)*4, 24)

    def test_no_nested_method_arguments_in_readers(self):
        # A receiver and an argument can both consume parser levels even when
        # a simple count of open delimiters appears safe.
        import re
        for path in DIRECTORY.glob('parametric/*/generator.rhai'):
            with self.subTest(design=path.parent.name):
                source = path.read_text()
                self.assertIsNone(re.search(r'\.\w+\([^);\n]*\.\w+\(', source))
                self.assertNotIn(').', source)

    def test_depth_guard_detects_nested_control_expressions(self):
        source = 'fn resolve(f) {' + 'if true {'*7 + 'table("x", "y", "z");' + '}'*8
        self.assertGreaterEqual(self.maximum_depth(source)*4, 32)

    def test_readers_keep_control_and_expression_depth_at_most_16(self):
        from runtime.rhai_depth import too_deep
        for path in DIRECTORY.glob('parametric/*/generator.rhai'):
            with self.subTest(design=path.parent.name):
                source = path.read_text()
                self.assertLessEqual(self.maximum_depth(source)*4, 16)
                self.assertEqual(too_deep(source), [])

class RGSampleFieldCoverage(unittest.TestCase):
    def test_each_supported_field_value_has_a_ci_sample(self):
        parts = [rg.parse(line.split()[0])
                 for line in (DIRECTORY/'codes.txt').read_text().splitlines()
                 if line.strip() and not line.startswith(('#', '!'))]
        for field, expected in (
            ('size', set(rg.SIZES)), ('kind', {'rail', 'block', 'set'}),
            ('preload', {None, 'Z0', 'ZA', 'ZB'}),
            ('precision', {None, 'H', 'P', 'SP', 'UP'}),
            ('dust', {None, 'ZZ', 'DD', 'KK'}),
            ('mount', {None, 'A', 'C'}), ('load', {None, 'C', 'H'})):
            with self.subTest(field=field):
                self.assertEqual({getattr(p, field) for p in parts}, expected)
        self.assertEqual({p.n_blocks for p in parts if p.kind == 'set'}, {1, 2, 3, 4})
        self.assertTrue(any(p.rail_length % 1 for p in parts))
        options = {t for p in parts for t in (p.options or '').replace('/', '+').split('+')}
        self.assertTrue({'ZZ', 'DD', 'KK', 'E2', 'RC'} <= options)

class RGPackageExpressionBudget(unittest.TestCase):
    def test_packaged_reader_budget(self):
        import importlib.util
        path = DIRECTORY/'src/reader_depth.py'
        spec = importlib.util.spec_from_file_location('rg_reader_depth', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for design, depth in module.report(DIRECTORY):
            with self.subTest(design=design):
                self.assertLessEqual(depth, 14)
        for expression in ('a+'*20+'a;', '['*8+'0'+']'*8,
                           '#{x: '*8+'0'+'}'*8):
            self.assertGreater(module.measure(expression), 14)

class RGScopedReaderBudget(unittest.TestCase):
    def test_script_and_function_limits_are_distinct(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location('rg_budget', DIRECTORY/'src/reader_depth.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        top, function = module.budgets('let x = [[[[[0]]]]]; fn resolve(f) { [[[[[0]]]]]; }')
        self.assertEqual(top[2], 12)
        self.assertEqual(function[2], 14)
        self.assertLessEqual(top[1], top[2])
        self.assertLessEqual(function[1], function[2])
        self.assertGreater(module.budgets('let x = [[[[[[0]]]]]];')[0][1], 12)
        for path in DIRECTORY.glob('parametric/*/generator.rhai'):
            for name, depth, limit in module.budgets(path.read_text()):
                with self.subTest(design=path.parent.name, function=name):
                    self.assertLessEqual(depth, limit)

class RGAssemblyBodyNames(unittest.TestCase):
    def test_registered_counts_have_explicit_named_bodies(self):
        import json
        counts = {rg.parse(line.split()[0]).n_blocks
                  for line in (DIRECTORY/'codes.txt').read_text().splitlines()
                  if line.strip() and not line.startswith(('#', '!'))
                  and rg.parse(line.split()[0]).kind == 'set'}
        for count in counts:
            recipe = DIRECTORY/'parametric'/f'rg-set-{count}'/f'rg-set-{count}.recipe.json'
            commands = json.loads(recipe.read_text())['commands']
            names = {c['params'].get('body_name') for c in commands
                     if c['command'] == 'solid.box'}
            self.assertTrue({f'Block {i+1}' for i in range(count)} <= names)
            self.assertNotIn('Block %d' % (count+1), names)
            self.assertNotIn('block_length+10', recipe.read_text())

    def test_accuracy_c_is_rejected_before_roman_suffix(self):
        for path in (DIRECTORY/'parametric').glob('rg-set-*/generator.rhai'):
            reader = path.read_text()
            self.assertLess(reader.index('accuracy class C does not exist'),
                            reader.index('let matched = "NONE"'))
        with self.assertRaises(ValueError):
            rg.parse('RGH25CA1R640ZAC')

class RGFlangeDeclarations(unittest.TestCase):
    def test_side_steps_require_faces_and_bore_depth_uses_t1(self):
        from runtime.check import GAP
        from runtime.table import read_csv
        RGIndependentRows.setUpClass()
        for row in read_csv(DIRECTORY/'data/rgw.csv'):
            size = row['size']
            part = rg.parse(f'RGW{size}CC2R1020')
            self.assertEqual(part.block['M_depth'], float(row['T1']))
            rows = RGIndependentRows.check.evaluate(
                part, dict(bodies=[]), {},
                mounting_depths=[float(row['T1'])]*12).rows
            for i in (1, 2):
                thickness = [r for r in rows if r[1].startswith((f'Block {i} T ', f'Block {i} right side wall'))]
                self.assertEqual(len(thickness), 2)
                self.assertTrue(all(r[0] == False for r in thickness))
                self.assertEqual(float(thickness[0][2]), float(row['T']))
            depths = [r for r in rows if 'nominal bore depth' in r[1]]
            self.assertEqual(len(depths), 8)
            for index, depth in enumerate(depths):
                expected = True
                self.assertEqual(depth[0], expected)
            self.assertTrue(all('T1' in r[5] for r in depths))
            pockets = [r for r in rows if r[1].endswith('roof depth T1')]
            self.assertEqual(len(pockets), 8)
            self.assertTrue(all(float(r[2]) == float(row['T1']) and r[0] is False for r in pockets))

class RGAuxiliaryAxes(unittest.TestCase):
    def test_each_printed_size_and_load_uses_distinct_datums(self):
        from runtime.table import read_csv
        RGIndependentRows.setUpClass()
        for detail in read_csv(DIRECTORY/'data/supplement.csv'):
            code = detail['series']+detail['size']+detail['load']+('A' if detail['series']=='RGH' else 'C')
            part = rg.parse(code)
            b = part.block
            box = dict(min=[-b['L1']/2,-b['W']/2,b['H1']], max=[b['L1']/2,b['W']/2,b['H']])
            grease = dict(min=[-b['L']/2-float(detail['G']),-1,b['H']-float(detail['H2'])-1],
                          max=[-b['L']/2,1,b['H']-float(detail['H2'])+1])
            bodies = [dict(name='Block 1 front end envelope (appearance, approximate)', bbox=dict(min=[-b['L']/2,-b['W']/2,b['H1']], max=[-b['L1']/2,b['W']/2,b['H']])), dict(name='Block 1', bbox=box),dict(name='Block 1 grease fitting (appearance, approximate)',bbox=grease)]
            faces = {'Block 1': [dict(cylinder=dict(axis=[0,0,1],radius=1,
                     origin=[x*b['C']/2,y*b['B']/2,b['H']]))
                     for x in (-1,1) for y in (-1,1)]}
            for sign,end in ((-1,'front'),(1,'rear')):
                faces[f'Block 1 {end} end envelope (appearance, approximate)'] = [
                    dict(cylinder=dict(axis=[0,0,1],radius=1,origin=[sign*(b['C']/2+float(detail['K1'])),0,b['H']-2])),
                    dict(cylinder=dict(axis=[0,1,0],radius=1,origin=[sign*(b['L1']/2+float(detail['K2'])),-b['W']/2,b['H']-float(detail['H3'])]))]
            def auxiliary():
                return [r for r in RGIndependentRows.check.evaluate(part,dict(bodies=bodies),faces).rows
                        if any(' '+k+' ' in r[1] or r[1].endswith(' '+k) for k in ('K1','K2','G','H2','H3'))]
            with self.subTest(code=code):
                self.assertEqual(len(auxiliary()),13)
                self.assertTrue(all(r[0] is True for r in auxiliary()))
                # A moved mounting datum must change K1 even though the port
                # itself has not moved. Missing mounting evidence cannot pass.
                faces['Block 1'][0]['cylinder']['origin'][0] -= .25
                self.assertIs(next(r[0] for r in auxiliary() if r[1] == 'Block 1 K1 front'), False)
                faces['Block 1'][0]['cylinder']['origin'][0] += .25
                saved = faces.pop('Block 1')
                self.assertEqual(sum(r[0] is False for r in auxiliary()), 2)
                faces['Block 1'] = saved
                box['max'][0] += .5
                self.assertIs(next(r[0] for r in auxiliary() if r[1] == 'Block 1 K2 rear'), False)
                box['max'][0] -= .5
                for key, group in faces.items():
                    if key == 'Block 1':
                        continue
                    for face in group:
                        face['cylinder']['origin'][0] += .25
                self.assertEqual(sum(r[0] is False for r in auxiliary()),4)
                grease['min'][0] -= .25
                grease['max'][2] += .5
                self.assertEqual(sum(r[0] is False for r in auxiliary()),7)


class RGVectorScales(unittest.TestCase):
    def test_cubic_handles_do_not_set_drawing_scale_or_clip_membership(self):
        from vendors.hiwin.rg.guideway.src.vector_measurements import scales, curve_extrema
        # The curve reaches Y=75, although its handles lie at Y=100.
        item = ('c', (0, 0), (0, 100), (60, 100), (60, 0))
        result = scales([dict(op='stroke', width=.5, items=[item])],
                        dict(clip=[0, 0, 60, 80], stroke_pt=.5), 30, 25)
        self.assertEqual(result['bbox_pt'], [0, 0, 60, 75])
        self.assertEqual(result['scale_x'], 2)
        self.assertEqual(result['scale_y'], 3)
        self.assertAlmostEqual(result['uncertainty_y'], 1/12)
        points = curve_extrema(('c', (0, 0), (20, 100), (40, -100), (60, 0)))
        self.assertAlmostEqual(max(p[1] for p in points), 100/(3**.5*2))
        self.assertAlmostEqual(min(p[1] for p in points), -100/(3**.5*2))
        # Degenerate cubics exercise the linear derivative branch.
        self.assertEqual(curve_extrema(('c', (0, 0), (1, 1), (2, 2), (3, 3))),
                         [(0, 0), (3, 3)])

    def test_two_axis_scale_ignores_other_strokes(self):
        import importlib
        from types import ModuleType
        package = ModuleType('rg_vector_test')
        package.__path__ = [str(DIRECTORY/'src')]
        sys.modules[package.__name__] = package
        measure = importlib.import_module('rg_vector_test.vector_measurements')
        paths = [dict(op='stroke', width=.5, items=[('l', (0, 0), (60, 20))]),
                 dict(op='stroke', width=.25, items=[('l', (0, 0), (90, 90))]),
                 dict(op='stroke', width=.5, items=[('l', (0, 0), (200, 200))])]
        spec = dict(clip=[0, 0, 100, 100], stroke_pt=.5)
        result = measure.scales(paths, spec, 30, 20)
        self.assertEqual(result['scale_x'], 2)
        self.assertEqual(result['scale_y'], 1)
        self.assertEqual(result['scale_x_vs_y'], 2)
        self.assertEqual(result['uncertainty_x'], .125)
        self.assertEqual(result['uncertainty_y'], .25)
        with self.assertRaises(ValueError):
            measure.scales([], spec, 30, 20)


class RGDiagnosticMapping(unittest.TestCase):
    def test_vector_and_raster_mapping_share_nonzero_origin(self):
        import importlib
        from types import ModuleType
        package = ModuleType('rg_mapping_test')
        package.__path__ = [str(DIRECTORY/'src')]
        sys.modules[package.__name__] = package
        module = importlib.import_module('rg_mapping_test.vector_measurements')
        result = dict(pt_per_mm=3, origin_mm=[4, 10], stroke_mm=.2,
                      clip_mm=[[-6, 0], [14, 20]],
                      segments=[['l', [[-6, 0], [14, 20]]]],
                      all_paths_mm=[['stroke', .2, [['l', [[-6, 0], [14, 20]]]]]])
        mapped = module.map_diagnostic(result, dict(scale_x=2, scale_y=4,
                                                    scale_x_vs_y=.5))
        self.assertEqual(mapped['segments'][0][1], [(-11, 2.5), (19, 17.5)])
        self.assertEqual(mapped['clip_mm'], mapped['segments'][0][1])
        a, b, c, d, e, f = mapped['raster_transform']
        for source, target in zip(mapped['raster_clip_mm'], mapped['clip_mm']):
            x, y = source
            self.assertEqual((a*x-c*y+e, b*x-d*y+f), (target[0], -target[1]))
        self.assertAlmostEqual(mapped['stroke_mm'], .3)
        self.assertEqual(mapped['scale_x_vs_y'], .5)
        self.assertEqual(mapped['all_paths_mm'][0][2], mapped['segments'])


class RGFittingDatum(unittest.TestCase):
    def test_translated_fitting_fails_printed_front_projection(self):
        from runtime.table import read_csv
        RGIndependentRows.setUpClass()
        for detail in read_csv(DIRECTORY/'data/supplement.csv'):
            code = detail['series']+detail['size']+detail['load']+('A' if detail['series'] == 'RGH' else 'C')
            part = rg.parse(code)
            b = part.block
            for count in (1, 2):
                part = rg.parse(code if count == 1 else code+'2R1020')
                bodies = []
                for i in range(count):
                    center = 0 if count == 1 else 510+(i-.5)*(b['L']+rg.block_gap(part.series, part.size, part.load))
                    bodies += [dict(name=f'Block {i+1}', bbox=dict(
                        min=[center-b['L1']/2, -b['W']/2, b['H1']],
                        max=[center+b['L1']/2, b['W']/2, b['H']])),
                        dict(name=f'Block {i+1} grease fitting (appearance, approximate)', bbox=dict(
                            min=[center-b['L']/2-float(detail['G']), -1, b['H']-float(detail['H2'])-1],
                            max=[center-b['L']/2, 1, b['H']-float(detail['H2'])+1])),
                        dict(name=f'Block {i+1} front end envelope (appearance, approximate)', bbox=dict(
                            min=[center-b['L']/2, -b['W']/2, b['H1']],
                            max=[center-b['L1']/2, b['W']/2, b['H']]))]
                def projection_rows():
                    return [r for r in RGIndependentRows.check.evaluate(part, dict(bodies=bodies), {}).rows
                            if 'G front projection' in r[1]]
                with self.subTest(code=part.code):
                    self.assertEqual(len(projection_rows()), count)
                    self.assertTrue(all(r[0] is True for r in projection_rows()))
                    for body in bodies[1::3]:
                        for bound in ('min', 'max'):
                            body['bbox'][bound][0] += .25
                    self.assertTrue(all(r[0] is False for r in projection_rows()))
                    for body in bodies[1::3]:
                        for bound in ('min', 'max'):
                            body['bbox'][bound][0] -= .25
                    # A moving end datum cannot be hidden by nominal L.
                    for body in bodies[2::3]:
                        body['bbox']['min'][0] += .25
                    self.assertTrue(all(r[0] is False for r in projection_rows()))
                    for body in bodies[2::3]:
                        body['bbox']['min'][0] -= .25
                    self.assertTrue(all(r[0] is True for r in projection_rows()))
                    saved = bodies[:]
                    bodies[:] = [body for body in saved if 'front end envelope' not in body['name']]
                    self.assertTrue(all(r[0] is False for r in projection_rows()))
                    bodies[:] = [body for body in saved if 'grease fitting' not in body['name']]
                    self.assertTrue(all(r[0] is False for r in projection_rows()))


class RGProofDatumRows(unittest.TestCase):
    setUpClass = classmethod(RGIndependentRows.setUpClass.__func__)
    def test_vertical_rows_use_rail_base_for_every_size_and_load(self):
        from runtime.table import read_csv
        for detail in read_csv(DIRECTORY/'data/supplement.csv'):
            mount = 'A' if detail['series'] == 'RGH' else 'C'
            prefix = detail['series']+detail['size']+detail['load']+mount
            for suffix in ('',):  # Assembly proof uses Rail; real reply coverage tests it separately.
                code = prefix+suffix
                part = rg.parse(code)
                b = part.block
                bottom = b['H1'] if part.kind == 'block' else 0
                props = dict(bbox=[-b['W']/2, b['W']/2, bottom, b['H']])
                rows = {r['item']: r for r in self.proof.dimensions(code, props, {})}
                with self.subTest(code=code):
                    self.assertEqual(set(rows), {'W', 'H', 'H1'} if not suffix else {'W', 'H'})
                    for row in rows.values():
                        self.assertEqual(row['ours'], row['printed'])
                    # Translating the section preserves its height and width,
                    # but must change both datum-based vertical measurements.
                    props['bbox'][2] += 1
                    props['bbox'][3] += 1
                    shifted = {r['item']: r for r in self.proof.dimensions(code, props, {})}
                    self.assertEqual(shifted['H']['ours']-shifted['H']['printed'], 1)
                    if not suffix:
                        self.assertEqual(shifted['H1']['ours']-shifted['H1']['printed'], 1)


class RGPackageMetadata(unittest.TestCase):
    def test_mutation_chains_with_nested_arguments_and_comments(self):
        from vendors.hiwin.rg.guideway.src.package_audit import chained_string_mutations
        for code in ('code.pad(width()).to_string()',
                     'code.to_string().trim()',
                     'code.make_upper(/* comment */).len()',
                     'code.truncate(size(2, nested())).len()'):
            with self.subTest(code=code):
                self.assertTrue(chained_string_mutations(code))
        for code in ('code.trim();', 'fields.code.trim();',
                     'code.pad(width());', '// code.trim().len()\ncode.trim();',
                     '/* code.trim().len() */ code.trim();',
                     'let message = "code.trim().len()";'):
            with self.subTest(code=code):
                self.assertEqual(chained_string_mutations(code), [])

    def test_metadata_limits_and_mutations(self):
        import tempfile
        from vendors.hiwin.rg.guideway.src.package_audit import package_metadata_errors
        self.assertEqual(package_metadata_errors(DIRECTORY), [])
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            design = root/'parametric'/'test'
            (design/'tables').mkdir(parents=True)
            manifest = design/'generator.toml'
            reader = design/'generator.rhai'
            manifest.write_text('[parameters]\ncode = {type="text"}\n[rows.test]\nstatus="needs_review"\n')
            reader.write_text('fn resolve(f) { let x = "a.trim().foo()"; }')
            self.assertEqual(package_metadata_errors(root), [])
            manifest.write_text('[parameters]\ncode = {type="float"}\n[rows.test]\nstatus="unknown"\n')
            reader.write_text('fn resolve(f) { f.code.trim().to_string(); }')
            (design/'tables'/'bad-name.csv').write_text('value\n'+('x'*513)+'\n')
            errors = package_metadata_errors(root)
            for message in ('parameter type', 'row status', 'table name', '512 characters', 'in-place string'):
                with self.subTest(message=message):
                    self.assertTrue(any(message in error for error in errors), errors)


class RGExpressionAudit(unittest.TestCase):
    def test_nested_plane_coordinates_are_checked(self):
        from vendors.hiwin.rg.guideway.src.package_audit import expression_tokens
        plane = dict(origin=[0, 0, 'block_height + missing_height'],
                     x_dir=[1, 0, 0], y_dir=[0, 1, 0])
        self.assertEqual(set(expression_tokens(plane)),
                         {'block_height', 'missing_height'})

    def test_recipe_parameter_names_are_parser_safe(self):
        import json
        from vendors.hiwin.rg.guideway.src.package_audit import UNIT_NAMES, RESERVED_NAMES
        for path in DIRECTORY.glob('parametric/*/*.recipe.json'):
            names = {c['params']['name'] for c in json.loads(path.read_text())['commands']
                     if c['command'] == 'parameters.add'}
            with self.subTest(design=path.parent.name):
                self.assertFalse(names & (UNIT_NAMES | RESERVED_NAMES))

    def test_forbidden_names_are_rejected(self):
        from vendors.hiwin.rg.guideway.src.package_audit import parameter_name_errors
        for name in ('mm', 'in', 'deg', 'thread', 'default', 'fn'):
            with self.subTest(name=name):
                self.assertEqual(parameter_name_errors([name], 'recipe'),
                                 [f'recipe: forbidden parameter name {name}'])
        self.assertEqual(parameter_name_errors(['thread_d', 'block_height'], 'recipe'), [])


class RGConfigurationAudit(unittest.TestCase):
    def test_configuration_targets_resolve_in_every_recipe(self):
        import json
        from vendors.hiwin.rg.guideway.src.package_audit import configuration_errors
        for path in DIRECTORY.glob('parametric/*/*.recipe.json'):
            with self.subTest(design=path.parent.name):
                self.assertEqual(configuration_errors(
                    json.loads(path.read_text())['commands'], path.name), [])

    def test_unknown_targets_are_rejected_in_each_configuration_command(self):
        from vendors.hiwin.rg.guideway.src.package_audit import configuration_errors
        declared = [dict(command='parameters.add', params=dict(name='height')),
                    dict(command='solid.box', params=dict(name='Envelope'))]
        for command, params in [
                ('config.configure', dict(params=['height'], features=['Envelope'])),
                ('config.column', dict(target='param:height')),
                ('config.column', dict(target='suppress:Envelope')),
                ('config.row', dict(values={'param:height': '20', 'suppress:Envelope': True}))]:
            with self.subTest(command=command, params=params):
                self.assertEqual(configuration_errors(
                    declared+[dict(command=command, params=params)], 'recipe'), [])
                # Removing declarations must reject references, including row values.
                self.assertTrue(configuration_errors(
                    [dict(command=command, params=params)], 'recipe'))

    def test_empty_parameter_values_are_rejected(self):
        from vendors.hiwin.rg.guideway.src.package_audit import configuration_errors
        declared = [dict(command='parameters.add', params=dict(name='option'))]
        for value, valid in [('', False), ('NONE', True), ('0', True), (0, True)]:
            with self.subTest(value=value):
                command = dict(command='config.row',
                               params=dict(values={'param:option': value}))
                errors = configuration_errors(declared+[command], 'recipe')
                self.assertEqual(not errors, valid)


class RGEntryAudit(unittest.TestCase):
    def test_check_import_must_be_at_module_level(self):
        from tempfile import TemporaryDirectory
        from vendors.hiwin.rg.guideway.src.package_audit import entry_errors
        examples = [
            ('from runtime.check import run_measure\n', True),
            ('from runtime.check import Rows, run_measure\n', True),
            ('def check():\n    from runtime.check import run_measure\n', False),
            ('if False:\n    from runtime.check import run_measure\n', False),
            ('from runtime.check import run_measure as other\n', False),
            ('# from runtime.check import run_measure\n', False),
        ]
        with TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            (root/'src').mkdir()
            (root/'generator.toml').write_text('[entry]\ncheck = "verify:check"\n')
            for source, valid in examples:
                with self.subTest(source=source):
                    (root/'src/verify.py').write_text(source)
                    self.assertEqual(entry_errors(root) == [], valid)
            (root/'src/verify.py').unlink()
            self.assertEqual(entry_errors(root), ['Missing entry verify:check'])


class RGPackageLimits(unittest.TestCase):
    def test_all_offline_limits(self):
        from vendors.hiwin.rg.guideway.src.package_audit import audit
        self.assertEqual(audit(), [])


class RGMassDisclosures(unittest.TestCase):
    def test_all_printed_masses_are_disclosed_without_dummy_actuals(self):
        RGIndependentRows.setUpClass()
        proof = RGIndependentRows.proof
        from runtime.table import read_csv
        for row in read_csv(DIRECTORY/'data/supplement.csv'):
            mount = 'A' if row['series'] == 'RGH' else 'C'
            code = row['series']+row['size']+row['load']+mount
            with self.subTest(code=code):
                notes = proof.mass_notes(code)
                self.assertEqual(len(notes), 1)
                self.assertIn('printed '+row['block_kg']+' kg', notes[0])
                self.assertIn(row['page'], notes[0])
                self.assertIn('GAP:', notes[0])
                self.assertIn('No measured mass', notes[0])
                self.assertEqual(proof.independent(code, {}, {}), [])
        notes = proof.mass_notes('RGH20CA2R1000ZAH')
        self.assertEqual(len(notes), 3)
        self.assertIn('2.76 kg/m', notes[0])
        self.assertIn('2.76 kg.', notes[0])
        self.assertIn('Block 1', notes[1])
        self.assertIn('Block 2', notes[2])
        notes = proof.mass_notes('RGR15R160')
        self.assertEqual(len(notes), 1)
        self.assertIn('0.288 kg.', notes[0])


class RGReaderSyntaxLimits(unittest.TestCase):
    def test_reserved_declarations_and_map_keys(self):
        from vendors.hiwin.rg.guideway.src.package_audit import reader_syntax_errors
        for source in ('let thread = 1;', 'const async = 2;',
                       'fn private() {}', 'fn valid(thread) {}', 'for match in values {}',
                       'let row = #{thread: 1};', 'let row = #{ok: 1, new: 2};'):
            with self.subTest(source=source):
                self.assertTrue(any('reserved Rhai name' in e
                                    for e in reader_syntax_errors(source)))
        self.assertEqual(reader_syntax_errors(
            'let thread_d = "let thread = 1;"; // const async = 2;\n'
            '/* #{new: 1} */ let row = #{thread_d: 1};'), [])

    def test_loops_require_their_own_line(self):
        from vendors.hiwin.rg.guideway.src.package_audit import reader_syntax_errors
        for loop in ('for item in values {}', 'while true {}', 'loop {}'):
            with self.subTest(loop=loop):
                self.assertEqual(reader_syntax_errors('  '+loop), [])
                self.assertTrue(reader_syntax_errors('let x = 1; '+loop))
                self.assertEqual(reader_syntax_errors('// '+loop+'\n"'+loop+'";'), [])


class RGMapExpressionAudit(unittest.TestCase):
    def test_nested_map_conditionals_and_masked_text(self):
        from vendors.hiwin.rg.guideway.src.package_audit import reader_syntax_errors
        for source in (
                'let row = #{a: if flag { 1 } else { 2 }};',
                'let row = #{a: #{b: f(if flag { 1 } else { 2 })}};',
                'let row = #{a: #{b: 1}, c: if flag { 2 } else { 3 }};'):
            with self.subTest(source=source):
                self.assertTrue(any('inline if-expression' in e
                                    for e in reader_syntax_errors(source)))
        for source in (
                'let value = if flag { 1 } else { 2 }; let row = #{a: value};',
                'let row = #{a: "if flag { 1 }"}; // #{a: if flag {}}',
                '/* #{a: if flag {}} */ let row = #{a: f(1)};',
                'let row = #{a: #{b: 1}}; if flag { let x = 1; }'):
            with self.subTest(source=source):
                self.assertEqual(reader_syntax_errors(source), [])

    def test_size_limit_applies_only_to_inserted_package(self):
        import tempfile
        from vendors.hiwin.rg.guideway.src.package_audit import package_file_errors
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            for directory in ('parametric/design', 'shots', 'checks/0.1.0'):
                (root/directory).mkdir(parents=True)
                (root/directory/'large').write_bytes(b' '*(200*1024))
            (root/'PROOF-example.md').write_bytes(b' '*(200*1024))
            errors = package_file_errors(root)
            self.assertEqual(errors, ['parametric/design/large: file exceeds package limit'])
            (root/'parametric/design/large').write_bytes(b' '*(200*1024-1))
            self.assertEqual(package_file_errors(root), [])

class RGCenterBoreDefects(unittest.TestCase):
    def test_all_catalog_sizes_require_nominal_depth(self):
        RGIndependentRows.setUpClass()
        for kind, mount in [('H', 'A'), ('W', 'C')]:
            for size in rg.SIZES:
                for load in ('C', 'H'):
                    if size == '15' and load == 'H':
                        continue
                    part = rg.parse(f'RG{kind}{size}{load}{mount}')
                    with self.subTest(code=part.code):
                        for offset, expected in [(0, True), (-1, False)]:
                            rows = RGIndependentRows.check.evaluate(
                                part, dict(bodies=[]), {},
                                mounting_depths=[part.block['M_depth']+offset]*6).rows
                            depths = [r for r in rows if 'nominal bore depth' in r[1]]
                            self.assertEqual([r[0] for r in depths], [expected]*(6 if kind == 'H' else 4))


class RGBoreEvidence(unittest.TestCase):
    def test_missing_depths_fail_for_every_bore(self):
        RGIndependentRows.setUpClass()
        part = rg.parse('RGW20HC2R820ZBP')
        rows = RGIndependentRows.check.evaluate(part, dict(bodies=[]), {}).rows
        depths = [r for r in rows if 'nominal bore depth' in r[1]]
        self.assertEqual(len(depths), 8)
        self.assertTrue(all(r[0] is False for r in depths))

    def test_every_bore_defect_fails(self):
        from runtime.check import GAP
        RGIndependentRows.setUpClass()
        part = rg.parse('RGW20HC2R820ZBP')
        rows = RGIndependentRows.check.evaluate(
            part, dict(bodies=[]), {}, mounting_depths=[9]*12).rows
        depths = [r for r in rows if 'nominal bore depth' in r[1]]
        self.assertEqual([r[0] for r in depths],
                         [False]*8)

    def test_rail_checks_cite_the_active_block_table(self):
        RGIndependentRows.setUpClass()
        for code, page in [('RGH20CA1R340ZAP', 'p.166 table (1)'),
                           ('RGW20CC1R340ZAP', 'p.168 table (3)')]:
            with self.subTest(code=code):
                rows = RGIndependentRows.check.evaluate(
                    rg.parse(code), dict(bodies=[]), {}).rows
                for label in ('WR', 'HR', 'rail cylindrical walls'):
                    row, = [r for r in rows if r[1] == label]
                    self.assertIn(page, row[5])

class RGPublishedCodeParity(unittest.TestCase):
    def test_every_printed_block_and_suffix_against_reader_tables(self):
        from runtime import fieldtemplate
        from runtime.table import read_csv
        from vendors.hiwin.rg.guideway.src.tables import block_configurations
        folder = DIRECTORY/'parametric/rg-block-1'
        template = fieldtemplate.load(folder)
        dimensions = {r['key']: r for r in read_csv(folder/'tables/dimensions.csv')}
        suffixes = read_csv(folder/'tables/block_suffixes.csv')
        for stem in block_configurations():
            if '+' in stem:
                continue
            for row in suffixes:
                suffix = '' if row['key'] == 'NONE' else row['key']
                code = stem+suffix
                self.assertIsNotNone(template.match(code), code)
                part = rg.parse(code)
                dust = '' if row['dust'] == 'NONE' else '+'+row['dust']
                selected = dimensions[(stem+dust)[2:]]
                for parameter, field in (('block_width', 'W'), ('block_height', 'H'),
                                         ('body_length', 'L1'), ('block_length', 'L'),
                                         ('thread_depth', 'M_depth')):
                    self.assertEqual(float(selected[parameter]), part.block[field], code)

class RGMountingTopology(unittest.TestCase):
    def test_all_size_rows_separate_outer_and_center_depths(self):
        import json
        for path in (DIRECTORY/'parametric').glob('*/*.recipe.json'):
            commands = json.loads(path.read_text())['commands']
            for command in commands:
                if command['command'] != 'config.row':
                    continue
                for values in command['params'].values():
                    if not isinstance(values, dict) or 'param:center_depth' not in values:
                        continue
                    f = lambda key: float(values['param:'+key])
                    is_flange = 'RGW' in str(command['params'])
                    if is_flange:
                        self.assertLess(f('center_depth'), f('block_height')-f('rail_height')-.3)
                        self.assertLess(f('center_depth'), f('thread_depth'))
                        self.assertAlmostEqual(f('center_roof'), f('block_height')-f('center_depth'))
                        self.assertGreater(f('hole_b')/2-f('thread_d')/2, f('rail_width')/2)
                    else:
                        self.assertEqual(f('center_depth'), f('thread_depth'))
                        self.assertLess(f('center_roof'), f('block_bottom'))
                        self.assertGreater(f('block_height')-f('center_depth'), f('rail_height'))
                    self.assertGreater(f('block_height')-f('thread_depth'), f('block_bottom'))
            channels = [c['params'] for c in commands if c['command']=='solid.box'
                        and c['params'].get('name','').endswith(' rail channel')]
            for channel in channels:
                self.assertEqual(channel['width'], 'rail_width')
                self.assertEqual(channel['height'], 'rail_height-block_bottom')
                self.assertEqual(channel['corner'][1:], ['-rail_width/2', 'block_bottom'])
            holes = [c['params'] for c in commands if c['command']=='solid.hole'
                     and c['params'].get('sketch','').startswith('Mount')]
            for hole in holes:
                self.assertEqual(hole['depth'], 'center_depth' if hole['sketch'].endswith('Center') else 'thread_depth+3*flange_in')

    def test_center_thread_depth_is_the_scaled_one_not_the_channel_depth(self):
        RGIndependentRows.setUpClass()
        want = dict(zip(('15', '20', '25', '30', '35', '45', '55', '65'), (2.3, 1.9, 2.7, 3.3, 5.8, 6.4, 7.7, 6.9)))
        for size in rg.SIZES:
            part = rg.parse(f'RGW{size}CC')
            through = part.block['H']-part.rail['HR']-.3
            self.assertEqual(rg.CENTER_DEPTH[size], want[size])
            for actual, passes in ((want[size], True), (through, False), (part.block['M_depth'], False), (None, False)):
                rows = RGIndependentRows.check.evaluate(part, dict(bodies=[]), {},
                    mounting_depths=[part.block['M_depth']]*4+[actual]*2).rows
                got = [r[0] for r in rows if 'center thread depth' in r[1]]
                self.assertEqual(got, [passes]*2, (size, actual))

    def test_the_wider_center_bore_is_required(self):
        RGIndependentRows.setUpClass()
        check = RGIndependentRows.check
        part = rg.parse('RGW35CC')
        top, end = 48, 48-30.2-.3
        station = (part.block['C1']/2, 0)

        def rows(radius=7, start=5.8, stop=end):
            face = dict(surface_type='cylinder', origin=[*station, 0], axis=[0, 0, 1], radius=radius, internal=True)
            edges = [dict(start=[station[0]+radius, 0, top-z], mid=[station[0]-radius, 0, top-z],
                          end=[station[0]+radius, 0, top-z]) for z in (start, stop)]
            out = check.Rows()
            check.center_bore_rows(out, part, 'Block 1', dict(max=[0, 0, top]), [face], edges, [station], 'S17')
            return [r[0] for r in out.rows]

        with unittest.mock.patch.object(check, 'hole_cylinders', lambda faces: faces):
            self.assertEqual(rows(), [True]*3)
            self.assertEqual(rows(radius=5), [False]*3)
            self.assertEqual(rows(start=12)[1], False)
            self.assertEqual(rows(stop=12)[2], False)


class RGReviewCitations(unittest.TestCase):
    def test_matched_rail_count_has_no_four_rail_catalog_limit(self):
        # S17 p.152 gives a Roman numeral count, without an upper bound.
        self.assertEqual(rg.parse('RGW25CC2R640ZAPV').kind, 'set')
        import tomllib
        rows = tomllib.loads((DIRECTORY/'sources.toml').read_text())['dimension']
        grammar = next(r for r in rows if r['id'] == 1600)
        self.assertNotIn('I-IV', grammar['item'])

    def test_nonstandard_end_distance_has_no_invented_minimum(self):
        # S17 p.165 caps nonstandard E at P/2, but prints no minimum: only an end hole that would run into the end face is refused.
        part = rg.parse('RGR25R612')
        self.assertEqual((part.holes, part.end_distance), (21, 6.0))
        with self.assertRaisesRegex(ValueError, 'runs into the end face'):
            rg.parse('RGR25R611')

class RGSideStep(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        RGIndependentRows.setUpClass()
        cls.check = RGIndependentRows.check

    def test_side_step_evidence_is_independent_of_holes(self):
        box = dict(min=[-30, -24, 5], max=[30, 24, 40])
        def ledge(y, z, normal=-1):
            return dict(point=[0, y, z], plane_normal=[0, 0, normal])
        faces = [ledge(-23.8, 30.5), ledge(23.8, 30.5)]
        for sign in (-1, 1):
            self.assertEqual(self.check.side_depths(box, faces, sign), [9.5])
            self.assertEqual(self.check.side_depths(box, [], sign), [])
            for depth in (2, 8, 20):
                self.assertEqual(self.check.side_depths(
                    box, faces+[ledge(sign*17, 40-depth, 1)], sign), [9.5])
        self.assertEqual(self.check.side_depths(box, faces[:1], 1), [])

    def test_all_printed_steps_are_inside_steel_body(self):
        from runtime.table import read_csv
        for row in read_csv(DIRECTORY/'data/supplement.csv'):
            part = rg.parse(row['series']+row['size']+row['load']+('A' if row['series']=='RGH' else 'C'))
            with self.subTest(code=part.code):
                self.assertGreater(float(row['T']), 0)
                self.assertGreater(part.block['H']-float(row['T']), part.block['H1'])
                if part.series == 'RGW':
                    self.assertGreater(part.block['M_depth'], float(row['T']))

    def test_missing_step_fails_dimension_rows(self):
        part = rg.parse('RGH25CA')
        measurement = dict(bodies=[dict(name='Block 1', closed=True,
            bbox=dict(min=[-32.25, -24, 5.5], max=[32.25, 24, 40]))])
        # seen from the grease nipple end (-X): the left wall (+Y) steps in at T, the right one (-Y) runs on at W/2
        def ledge(sign):
            return dict(point=[0, sign*23.8, 30.5], plane_normal=[0, 0, -1])
        def wall(sign, inset):
            return dict(centroid=[0, sign*(24-inset), 18], plane_normal=[0, sign, 0])
        drawn = [ledge(1), wall(1, .34), wall(-1, 0)]
        def statuses(faces, depths=()):
            return {row[1]: row[0] for row in self.check.evaluate(
                part, measurement, {'Block 1': faces}, mounting_depths=depths).rows}
        left = 'Block 1 T side step left, seen from the nipple end (+Y)'
        right = 'Block 1 right side wall from the center plane, seen from the nipple end (-Y)'
        both = [ledge(1), wall(1, .34), ledge(-1), wall(-1, .34)]
        mirrored = [ledge(-1), wall(-1, .34), wall(1, 0)]
        none = [wall(1, 0), wall(-1, 0)]
        for faces, wanted in ((drawn, (True, True)), (both, (True, False)), (mirrored, (False, False)),
                              (none, (False, True)), ([], (False, False))):
            for depths in ((), [1]*6):
                got = statuses(faces, depths)
                self.assertEqual((got[left], got[right]), wanted, faces)

class RGProofHandedness(unittest.TestCase):
    def test_the_drawing_left_is_plus_y_in_the_section(self):
        """The page looks from the grease nipple end (-X); the section on an X plane is seen from +X."""
        RGIndependentRows.setUpClass()
        drawn = dict(origin_mm=[0, 20], clip_mm=[(-30, 0), (30, 40)], segments=[['l', [(-24, 5), (-23.5, 30)]]],
                     all_paths_mm=[['stroke', .5, [['l', [(-24, 5), (-23.5, 30)]]]]], raster_transform=[2, 0, 0, 3, 0, 1])
        result = RGIndependentRows.proof.mirrored(drawn)
        self.assertEqual(result['segments'], [['l', [(24, 5), (23.5, 30)]]])
        self.assertEqual(result['all_paths_mm'][0][2], result['segments'])
        self.assertEqual(result['clip_mm'], [(30, 0), (-30, 40)])
        self.assertEqual(result['raster_transform'], [-2, 0, 0, 3, 0, 1])


class RGRealReplySelection(unittest.TestCase):
    """Surface samples are arbitrary; centroids and oriented datums are evidence."""

    def test_all_steps_ignore_bottoms_and_inner_reliefs(self):
        import random
        from runtime.table import read_csv
        RGIndependentRows.setUpClass()
        check = RGIndependentRows.check
        for row in read_csv(DIRECTORY/'data/supplement.csv'):
            part = rg.parse(row['series']+row['size']+row['load']+
                            ('A' if row['series'] == 'RGH' else 'C'))
            b = part.block
            box = dict(min=[-b['L1']/2, -b['W']/2, b['H1']],
                       max=[b['L1']/2, b['W']/2, b['H']])
            def face(y, z, normal=-1):
                return dict(index=0, name='surface', exact=True,
                            surface_type='plane', area=1,
                            centroid=[0, y, z], point=[1, y, z],
                            plane_normal=[0, 0, normal])
            for side in (-1, 1):
                t = float(row['T'])
                ledge = face(side*(b['W']/2-.1), b['H']-t)
                # A second piece of the same plane must not count as T1.
                split = dict(ledge, centroid=[2, ledge['centroid'][1], b['H']-t])
                faces = [ledge, split,
                         face(side*b['W']*.4, b['H1']),
                         face(side*b['W']*.35, b['H']-1),
                         face(side*b['W']*.4, b['H']-2, 1)]
                if part.series == 'RGW':
                    flange = face(side*b['W']*.45, b['H']-b['M_depth'])
                    faces.append(flange)
                random.Random(42).shuffle(faces)
                with self.subTest(code=part.code, side=side):
                    depths = check.side_depths(box, faces, side)
                    self.assertEqual(depths[0], t)
                    if part.series == 'RGW':
                        self.assertAlmostEqual(depths[1], b['M_depth'])
                        # A displaced flange must be measured as displaced,
                        # even if an inner face has the expected height.
                        flange['centroid'][2] += .5
                        flange['point'][2] += .5
                        self.assertNotAlmostEqual(check.side_depths(box, faces, side)[1],
                                            b['M_depth'])
                    ledge['centroid'][2] += .5
                    split['centroid'][2] += .5
                    self.assertEqual(check.side_depths(box, faces, side)[0], t-.5)


class RGOfferedCodes(unittest.TestCase):
    """Codes the catalog does not sell, or that cannot exist, are refused (S17 pp.152-153, 165-168)."""

    def refused(self, code, exception=ValueError):
        with self.assertRaises(exception) as raised:
            rg.parse(code)
        return str(raised.exception)

    def test_special_block_and_rail_are_refused(self):
        for code in ('RGH25CAE', 'RGH25CAE1R640', 'RGW25CCEZAP+ZZ', 'RGH25CAE1R1035.5EZ0+ZZ/E2+RC'):
            self.assertEqual(self.refused(code, rg.NotModelled), rg.SPECIAL_BLOCK)
        for code in ('RGR20R640EH+RC', 'RGR20R640E', 'RGH25CA1R640EZAP', 'RGW25CC2R1000EZAP'):
            self.assertEqual(self.refused(code, rg.NotModelled), rg.SPECIAL_RAIL)
        self.assertIn('special block E', rg.SPECIAL_BLOCK)
        self.assertIn('special rail E', rg.SPECIAL_RAIL)

    def test_blocks_must_fit_the_rail_with_their_fittings(self):
        import math
        for key, G in rg._GREASE.items():
            series, size, load = key
            mount = 'A' if series == 'RGH' else 'C'
            base = f'{series}{size}{load}{mount}'
            L = rg.block_dims(series[2], size, load, mount)['L']
            gap = rg.block_gap(*key)
            self.assertGreaterEqual(gap, G + 5)          # a fitting never reaches the next block
            for count in (1, 2, 3, 4):
                need = math.ceil((count*L + (count-1)*gap + 2*G)*10 + 1e-6)/10     # shortest rail in 0.1 mm steps
                if need >= rg.MIN_LEN and need + .5 <= rg.MAX_LEN:
                    exact = f'{base}{count}R{need:.1f}'.replace('.0', '')
                    try:
                        self.assertEqual(rg.parse(exact).n_blocks, count)
                    except rg.NotModelled as refusal:       # they fit; only the end holes of a rail that short do not
                        self.assertIn('counterbore runs into the end face', str(refusal))
                if need - .5 >= rg.MIN_LEN and need - .5 < count*L + (count-1)*gap + 2*G:
                    short = f'{base}{count}R{need - .5:.1f}'.replace('.0', '')
                    self.assertTrue(self.refused(short).startswith(
                        'the ordered blocks with their grease fittings and the gaps between blocks do not fit on the rail'))

    def test_the_100_blocks_example_does_not_fit(self):
        self.assertIn('do not fit on the rail', self.refused('RGH25CA4R400'))
        self.assertIn('not modeled', self.refused('RGH25CA100R1063.5Z0UPIV+ZZ/E2+RC'))

    def test_single_rail_has_no_numeral(self):
        self.assertEqual(self.refused('RGH25CA1R640ZAPI'),
                         'a single rail has no numeral: order RGH25CA1R640ZAP (p.152)')
        self.assertEqual(self.refused('RGW25CC2R1000ZBPI+ZZ'),
                         'a single rail has no numeral: order RGW25CC2R1000ZBP+ZZ (p.152)')
        self.assertEqual(self.refused('RGH25CA1R640I'), 'a single rail has no numeral: order RGH25CA1R640 (p.152)')

    def test_rg_has_no_material_letter_in_the_numeral(self):
        for letter in 'MLCD':
            self.assertEqual(self.refused(f'RGH25CA2R1000ZAP{letter}'),
                             'the matched-rail numeral uses I, V and X only: L, C, D and M are not offered for RG (p.152)')
        for numeral in ('II', 'III', 'IV', 'V', 'VI', 'IX', 'X'):
            self.assertEqual(rg.parse(f'RGH25CA2R1000ZAP{numeral}').n_blocks, 2)

    def test_decimal_lengths_stay(self):
        self.assertEqual(rg.parse('RGR45R3982.5').rail_length, 3982.5)

    def test_readers_carry_the_same_messages(self):
        sets = [p for p in (DIRECTORY/'parametric').glob('rg-set-*/generator.rhai')]
        self.assertEqual(len(sets), 4)
        for path in sets:
            source = path.read_text()
            for message in (rg.SPECIAL_BLOCK, rg.SPECIAL_RAIL,
                            'the matched-rail numeral uses I, V and X only: L, C, D and M are not offered for RG (p.152)',
                            'a single rail has no numeral: order ',
                            'blocks on one rail is not modeled: the designs cover 1 to 4 blocks (p.152)',
                            'the ordered blocks with their grease fittings and the gaps between blocks do not fit on the rail: '
                            'order fewer blocks or a longer rail (p.152; grease fitting G, p.166, 168)'):
                self.assertIn(message, source, path.parent.name)
        self.assertIn(rg.SPECIAL_RAIL, (DIRECTORY/'parametric/rg-rail-0/generator.rhai').read_text())
        self.assertIn(rg.SPECIAL_BLOCK, (DIRECTORY/'parametric/rg-block-1/generator.rhai').read_text())
        for path in sets:
            self.assertIn('(grease + 5.0)', path.read_text())

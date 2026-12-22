"""Offline regression for the preserved EG catalog and refusal list."""
import importlib.util
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIR = ROOT / 'vendors/hiwin/eg/guideway'
spec = importlib.util.spec_from_file_location('eg_catalogue_tests', DIR / 'src/catalogue.py')
eg = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = eg
spec.loader.exec_module(eg)


class EgCatalogue(unittest.TestCase):
    def test_assembly_count_matches_recipe_capacity(self):
        for size in eg.SIZES:
            for series, mount in (('EGH', 'A'), ('EGW', 'A'), ('EGW', 'B')):
                for load in ('S', 'C'):
                    prefix = f'{series}{size}{load}{mount}'
                    for count in (1, 2):
                        with self.subTest(code=prefix, count=count):
                            self.assertEqual(eg.parse(f'{prefix}{count}R1000').n_blocks, count)
                    for count in (3, 4):
                        with self.subTest(code=prefix, count=count):
                            with self.assertRaisesRegex(eg.NotModelled, 'at most two blocks.*p.45'):
                                eg.parse(f'{prefix}{count}R1000')

    def test_u_mounting_never_uses_r_holes(self):
        reader = (DIR / 'parametric/eg-guideway/generator.rhai').read_text()
        self.assertIn('if mounting == "U" { refuse("not_modelled",', reader)
        self.assertIn('p.53 Table 2-2-15', reader)
        self.assertIn('pp.56-59 do not print U', reader)
        codes = [line.split('#')[0].strip() for line in
                 (DIR / 'codes.txt').read_text().splitlines()]
        for size, length in (('15', 160), ('30', 1000)):
            for code in (f'EGR{size}U{length}', f'EGH{size}SA1U{length}',
                         f'EGW{size}CA2U1000'):
                with self.subTest(code=code):
                    with self.assertRaisesRegex(eg.NotModelled, 'p.53.*pp.56-59'):
                        eg.parse(code)
                    self.assertEqual(eg.parse(code.replace('U', 'R')).rail_mount, 'R')
            self.assertIn(f'!EGR{size}U{length}', codes)

    def test_reader_overrides_are_declared_design_parameters(self):
        """Guard the parameter boundary that previously broke every CI build."""
        import json
        import re
        design = DIR / 'parametric/eg-guideway'
        recipe = json.loads((design / 'eg-guideway.recipe.json').read_text())
        declared = {c['params']['name'] for c in recipe['commands']
                    if c['command'] == 'parameters.add'}
        reader = (design / 'generator.rhai').read_text()
        # Check direct writes, map initialization and the table-driven pairs.
        emitted = set(re.findall(r'params\.(\w+)\s*=', reader))
        for literal in re.findall(r'let params = #\{(.*?)\};', reader, re.S):
            emitted.update(re.findall(r'(\w+)\s*:', literal))
        emitted.update(re.findall(r'\[\[?"(\w+)", "[^"]+"\]', reader))
        self.assertTrue(emitted, 'No reader parameter writes found')
        self.assertEqual(emitted - declared, set())
        self.assertNotIn('code', emitted)
        self.assertNotIn('params.code', reader)
        self.assertIn('part_number: code', reader)

    def test_codes(self):
        for line in (DIR / 'codes.txt').read_text().splitlines():
            code = line.split('#')[0].strip()
            if not code:
                continue
            with self.subTest(code=code):
                if code.startswith('!'):
                    with self.assertRaises(eg.CodeError):
                        eg.parse(code[1:])
                else:
                    part = eg.parse(code)
                    if part.kind != 'block':
                        self.assertAlmostEqual(part.rail_length, (part.holes-1)*part.rail['P']+2*part.end_distance)

    def test_rail_length_rules_across_sizes(self):
        # Independently printed standard lengths and hole counts, p.56.
        for size, length, count in [('15', 160, 3), ('20', 640, 11),
                                    ('25', 1600, 27), ('30', 3000, 38),
                                    ('35', 3960, 50)]:
            with self.subTest(size=size):
                part = eg.parse(f'EGR{size}R{length}')
                self.assertEqual(part.holes, count)
                self.assertEqual(part.end_distance, 20)
                with self.assertRaisesRegex(eg.NotModelled, 'p.53.*pp.56-59'):
                    eg.parse(f'EGR{size}U{length}H')
        for invalid in ('EGR15R160SP', 'EGR15R160UP'):
            with self.assertRaises(eg.CodeError):
                eg.parse(invalid)
        # Nonstandard ends follow E <= P/2, not the standard Es minimum.
        self.assertEqual(eg.parse('EGR15R180').end_distance, 30)
        with self.assertRaisesRegex(eg.NotModelled, 'counterbore'):
            eg.parse('EGR15R181')
        self.assertEqual(eg.parse('EGR15R1980M').rail_length, 1980)
        self.assertEqual(eg.parse('EGR15R2000M').end_distance, 10)
        self.assertEqual(eg.parse('EGW20SA1R500').end_distance, 10)
        for size in eg.SIZES:
            rail = eg.RAILS[size]
            for length in range(100, 4001):
                count = __import__('math').ceil(length/rail['P'])
                end = (length-(count-1)*rail['P'])/2
                if end <= rail['D']/2:
                    with self.assertRaises(eg.NotModelled):
                        eg.parse(f'EGR{size}R{length}')
                else:
                    part = eg.parse(f'EGR{size}R{length}')
                    self.assertEqual(part.holes, count)
                    self.assertEqual(part.end_distance, end)
                    self.assertLessEqual(end, rail['P']/2)
        with self.assertRaisesRegex(eg.CodeError, 'maximum 2000'):
            eg.parse('EGR15R2001M')

    def test_rail_values_fit_package_parameter_bounds(self):
        """Valid Eq.2.2 ends must survive package parameter validation."""
        import tomllib
        design = DIR / 'parametric/eg-guideway'
        bounds = tomllib.loads((design / 'generator.toml').read_text())['parameters']
        for size in eg.SIZES:
            for length in range(100, 4001):
                try:
                    part = eg.parse(f'EGR{size}R{length}')
                except eg.NotModelled:
                    continue
                values = {'rail_length': part.rail_length,
                          'rail_end': part.end_distance, 'rail_count': part.holes}
                for key, value in values.items():
                    self.assertLessEqual(bounds[key]['min'], value,
                                         f'{part.code}: {key} below package minimum')
                    self.assertGreaterEqual(bounds[key]['max'], value,
                                            f'{part.code}: {key} above package maximum')
        # Decimal lengths may approach the counterbore radius from above.
        # The geometry rule, rather than a rounded parameter minimum, limits E.
        for size in eg.SIZES:
            rail = eg.RAILS[size]
            length = 2*rail['P']+rail['D']+.002
            part = eg.parse(f'EGR{size}R{length:.3f}')
            self.assertGreater(part.end_distance, rail['D']/2)
            self.assertLessEqual(bounds['rail_end']['min'], part.end_distance)

    def test_special_parts_and_accessories_are_never_standard_envelopes(self):
        for code in ('EGR15R160E', 'EGH20CAE', 'EGH20CAE1R640',
                     'EGH20CA1R640E', 'EGR15R160+RC', 'EGH20CA+E2',
                     'EGH20CA1R640II', 'EGH20CA1R640+DD'):
            with self.subTest(code=code), self.assertRaises(eg.NotModelled):
                eg.parse(code)

    def test_model_number_fields_across_block_sizes(self):
        for size in eg.SIZES:
            for kind, mount in (('H', 'A'), ('W', 'A'), ('W', 'B')):
                for load in ('S', 'C'):
                    for suffix in ('', 'Z0C', 'ZAH'):
                        with self.subTest(size=size, kind=kind, mount=mount, load=load, suffix=suffix):
                            block = eg.parse(f'EG{kind}{size}{load}{mount}{suffix}')
                            self.assertEqual(block.block['n_holes'], 2 if load == 'S' else 4)
                            assembly = eg.parse(f'EG{kind}{size}{load}{mount}2R1000ZBSP')
                            self.assertEqual(assembly.n_blocks, 2)
                            self.assertEqual(assembly.block, block.block)
        for code in ('EGH20CAZB', 'EGW25SASP', 'EGH15SAM', 'EGW20CAM'):
            with self.subTest(code=code), self.assertRaises(eg.CodeError):
                eg.parse(code)

    def test_no_fillets_to_overrun_edges(self):
        import json
        recipe = DIR / 'parametric/eg-guideway/eg-guideway.recipe.json'
        self.assertFalse(any('fillet' in c['command'] for c in json.loads(recipe.read_text())['commands']))

    def test_recipe_rows_match_all_accepted_codes(self):
        import json
        rows = {c['params']['name'] for c in json.loads(
            (DIR / 'parametric/eg-guideway/eg-guideway.recipe.json').read_text())['commands']
                if c['command'] == 'config.row'}
        codes = {line.split('#')[0].strip() for line in (DIR / 'codes.txt').read_text().splitlines()}
        self.assertEqual({r for r in rows if not r.endswith('_H')},
                         {c for c in codes if c and not c.startswith('!')})

    def test_check_never_echoes_an_unmeasured_dimension(self):
        import importlib
        from unittest.mock import patch
        name = 'eg_check_tests'
        package = type(sys)(name)
        package.__path__ = [str(DIR / 'src')]
        sys.modules[name] = package
        checker = importlib.import_module(name + '.check')
        with patch.object(checker, 'run_measure', return_value=[{'bodies': []}]):
            for code in ('EGR15R160', 'EGH20CA', 'EGW35SA', 'EGW15CBZAP'):
                with self.subTest(code=code):
                    rows = checker.check(eg.parse(code), None, None).rows
                    self.assertTrue(rows)
                    self.assertTrue(all(r[0] is False for r in rows if r[0] != 'GAP'))
                    self.assertTrue(any('mass' in r[1] for r in rows))

    def test_assembly_gaps_and_mass_cover_each_block(self):
        import importlib
        from unittest.mock import patch
        name = 'eg_assembly_gap_tests'
        package = type(sys)(name)
        package.__path__ = [str(DIR / 'src')]
        sys.modules[name] = package
        checker = importlib.import_module(name + '.check')
        bodies = [{'name': 'Block 1', 'volume_mm3': 111},
                  {'name': 'Block 2', 'volume_mm3': 222}]
        with patch.object(checker, 'run_measure', return_value=[{'bodies': bodies}]):
            rows = checker.check(eg.parse('EGH20CA2R1000ZAH'), None, None).rows
        gaps = {row[1]: row for row in rows if row[0] == 'GAP'}
        for dimension in ('T',):
            self.assertIn('Block '+dimension, gaps)
            self.assertIn('Block 2 '+dimension, gaps)
        masses = [row for row in gaps.values() if 'mass kg (' in row[1]]
        self.assertEqual(len(masses), 2)
        self.assertNotEqual(masses[0][3], masses[1][3])
        self.assertEqual(masses[0][2], masses[1][2])

    def test_mounting_checks_detect_shifted_axis(self):
        import importlib
        from unittest.mock import patch
        name = 'eg_mount_tests'
        package = type(sys)(name)
        package.__path__ = [str(DIR / 'src')]
        sys.modules[name] = package
        checker = importlib.import_module(name + '.check')
        part = eg.parse('EGH20CA')
        bodies = [{'name': 'Block 1', 'bbox': {'min': [-24.05, -21, 6], 'max': [24.05, 21, 28]}}]
        for side, x in [(-1, (-34.55, -24.05)), (1, (24.05, 34.55))]:
            bodies.append({'name': f'Block 1 End {side} (appearance, approximate)',
                           'bbox': {'min': [x[0], -21, 6], 'max': [x[1], 21, 28]}})
        def measured(shift):
            faces = [{'cylinder': {'axis': [0, 0, 1], 'origin': [x, y+shift, 28], 'radius': 2.5}}
                     for x in (-16, 16) for y in (-16, 16)]
            with patch.object(checker, 'run_measure', return_value=[{'bodies': bodies}, {'faces': faces}]):
                return {r[1]: r[0] for r in checker.check(part, None, None).rows}
        good = measured(0)
        for label in ('B', 'B1 side 1', 'B1 side 2', 'C', 'L', 'mounting hole count'):
            self.assertIs(good['Block 1 '+label], True)
        self.assertEqual(good['Block 1 N'], 'GAP')
        bad = measured(1)
        self.assertIs(bad['Block 1 B1 side 1'], False)
        self.assertIs(bad['Block 1 B1 side 2'], False)

    def test_counterbore_depth_uses_measured_distance(self):
        import importlib
        from unittest.mock import patch
        name = 'eg_depth_tests'
        package = type(sys)(name)
        package.__path__ = [str(DIR / 'src')]
        sys.modules[name] = package
        checker = importlib.import_module(name + '.check')
        for depth, expected in ((4.5, True), (5.5, False), (None, False)):
            reply = [{'bodies': []}, {'faces': []}, {'distance_mm': depth}]
            with patch.object(checker, 'run_measure', return_value=reply) as measure:
                rows = checker.check(eg.parse('EGR15R160'), None, None).rows
                self.assertIs(next(r[0] for r in rows if r[1] == 'Rail h'), expected)
                commands = measure.call_args.args[1]
                self.assertEqual(commands[-1]['command'], 'inspect.measure')

    def test_printed_masses_cover_every_size(self):
        from runtime.table import read_csv
        rows = read_csv(DIR / 'data/masses.csv')
        self.assertEqual({(r['series'], r['size']) for r in rows},
                         {(s, z) for s in ('EGH', 'EGW') for z in eg.SIZES})
        self.assertTrue(all(r['source'] == 'S15' and float(r['short_kg']) > 0 for r in rows))

    def test_proof_is_lazy_and_compares_rail_end_sections(self):
        import importlib
        from unittest.mock import patch
        name = 'eg_proof_tests'
        package = type(sys)(name)
        package.__path__ = [str(DIR / 'src')]
        sys.modules[name] = package
        with patch.dict(sys.modules, {'pypdf': None, 'pypdf.generic': None}):
            proof = importlib.import_module(name + '.proof')
            self.assertEqual(set(proof.DRAWINGS), set(eg.SIZES))
            spec = proof.drawing('EGR15R160')
            self.assertEqual((spec['plane'], spec['at'], spec['page']), ('x', 0, 60))
            self.assertEqual(len(proof.BLOCK_DRAWINGS), 30)
            for size in eg.SIZES:
                for series, mount in (('EGH', 'A'), ('EGW', 'A'), ('EGW', 'B')):
                    for load in ('S', 'C'):
                        code = f'{series}{size}{load}{mount}'
                        part = eg.parse(code)
                        spec = proof.drawing(code)
                        self.assertEqual((spec['plane'], spec['at']), ('x', -part.block['L1']/2))
                        self.assertEqual(spec['page'], 59 if series == 'EGH' else (60 if mount == 'A' else 61))
                        self.assertIn(f'{series}-{load}{mount}', spec['source_html'])
                        other_load = 'C' if load == 'S' else 'S'
                        self.assertEqual(spec['clip'], proof.drawing(
                            f'{series}{size}{other_load}{mount}')['clip'])
                        self.assertEqual(spec['size_mm'], (part.block['W'], part.block['H']-part.block['H1']))
                        self.assertEqual(spec['origin_mm'], (0, (part.block['H']+part.block['H1'])/2))
                        dims = proof.dimensions(code, {'bbox': [-part.block['W']/2,
                            part.block['W']/2, part.block['H1'], part.block['H']]}, {})
                        self.assertTrue(all(d['ours'] == d['printed'] for d in dims))

    def test_reader_tables_have_unique_keys(self):
        import csv
        for path in (DIR / 'parametric/eg-guideway/tables').glob('*.csv'):
            with path.open() as stream:
                rows = list(csv.reader(stream))[1:]
            with self.subTest(table=path.name):
                self.assertEqual(len(rows), len({row[0] for row in rows}))

    def test_mass_omissions_are_gaps_when_body_was_measured(self):
        import importlib
        from unittest.mock import patch
        from runtime.check import GAP
        name = 'eg_mass_gap_tests'
        package = type(sys)(name)
        package.__path__ = [str(DIR / 'src')]
        sys.modules[name] = package
        checker = importlib.import_module(name + '.check')
        for code, body in [('EGR15R160', 'Rail'), ('EGH20CA', 'Block 1')]:
            with patch.object(checker, 'run_measure', return_value=[{
                'bodies': [{'name': body, 'volume_mm3': 1000}]}]):
                rows = checker.check(eg.parse(code), None, None).rows
            mass = [r for r in rows if 'mass' in r[1]]
            self.assertEqual(len(mass), 1)
            self.assertEqual(mass[0][0], GAP)

    def test_mounting_depth_is_kernel_measurement(self):
        import importlib
        from unittest.mock import patch
        name = 'eg_blind_depth_tests'
        package = type(sys)(name)
        package.__path__ = [str(DIR / 'src')]
        sys.modules[name] = package
        checker = importlib.import_module(name + '.check')
        for depth, expected in [(7, True), (8, False), (None, False)]:
            with patch.object(checker, 'run_measure', return_value=[
                {'bodies': []}, {'faces': []}, {'distance_mm': depth}]):
                rows = checker.check(eg.parse('EGH20CA'), None, None).rows
            self.assertIs(next(r[0] for r in rows if r[1] == 'Block 1 mounting depth l'), expected)

    def test_bottom_mounting_uses_printed_clearance_diameter(self):
        import importlib
        from unittest.mock import patch
        name = 'eg_bottom_tests'
        package = type(sys)(name)
        package.__path__ = [str(DIR / 'src')]
        sys.modules[name] = package
        checker = importlib.import_module(name + '.check')
        part = eg.parse('EGW15CBZAP')
        for diameter, expected in [(4.5, True), (5, False)]:
            faces = [{'cylinder': {'axis': [0, 0, 1], 'origin': [x, y, 24],
                                   'radius': diameter/2}}
                     for x in (-13, 13) for y in (-20.5, 20.5)]
            with patch.object(checker, 'run_measure', return_value=[
                {'bodies': []}, {'faces': faces}]):
                rows = checker.check(part, None, None).rows
            bores = [r for r in rows if 'mounting diameter' in r[1]]
            self.assertEqual(len(bores), 4)
            self.assertTrue(all(r[0] is expected for r in bores))


class EgIndependentPositions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import importlib
        name = 'eg_position_tests'
        package = type(sys)(name)
        package.__path__ = [str(DIR / 'src')]
        sys.modules[name] = package
        cls.checker = importlib.import_module(name + '.check')

    def test_assembly_heights_use_measured_rail_base(self):
        from unittest.mock import patch
        from copy import deepcopy
        for size in eg.SIZES:
            for series in ('EGH', 'EGW'):
                part = eg.parse(f'{series}{size}CA2R1000')
                for rail_shift, block_shift in ((0, 0), (2, 0), (2, 2), (None, 0)):
                    bodies = []
                    if rail_shift is not None:
                        bodies.append({'name': 'Rail', 'bbox': {
                            'min': [0, -part.rail['WR']/2, rail_shift],
                            'max': [1000, part.rail['WR']/2, part.rail['HR']+rail_shift]}})
                    for index in (1, 2):
                        bodies.append({'name': f'Block {index}', 'bbox': {
                            'min': [0, -part.block['W']/2, part.block['H1']+block_shift],
                            'max': [part.block['L1'], part.block['W']/2,
                                    part.block['H']+block_shift]}})
                    with self.subTest(size=size, series=series, rail=rail_shift,
                                      block=block_shift), patch.object(
                            self.checker, 'run_measure', return_value=[{'bodies': deepcopy(bodies)}]):
                        rows = self.checker.check(part, None, None).rows
                        heights = [r for r in rows if r[1] in {
                            f'Block {index} {label}' for index in (1, 2) for label in ('H', 'H1')}]
                        self.assertEqual(len(heights), 4)
                        self.assertTrue(all(r[0] is (rail_shift == block_shift) for r in heights))

    def test_missing_and_wrong_bores_retain_every_diameter_row(self):
        from unittest.mock import patch
        for size in eg.SIZES:
            for series, mount in (('EGH', 'A'), ('EGW', 'A'), ('EGW', 'B')):
                for load in ('S', 'C'):
                    part = eg.parse(f'{series}{size}{load}{mount}')
                    nominal = part.block.get('hole_d', float(part.block['M'][1:]))
                    count = part.block['n_holes']
                    for found, diameter in ((0, nominal), (count-1, nominal),
                                            (count, nominal+1), (count, nominal)):
                        with self.subTest(code=f'{series}{size}{load}{mount}', found=found, diameter=diameter):
                            faces = [{'cylinder': {'axis': [0, 0, 1],
                                      'origin': [j, 0, part.block['H']],
                                      'radius': diameter/2}} for j in range(found)]
                            with patch.object(self.checker, 'run_measure', return_value=[
                                    {'bodies': []}, {'faces': faces}]):
                                rows = self.checker.check(part, None, None).rows
                            bores = [r for r in rows if 'mounting diameter' in r[1]]
                            self.assertEqual(len(bores), count)
                            self.assertEqual(sum(r[0] is True for r in bores),
                                             found if diameter == nominal else 0)

    def test_whole_pattern_shift_fails_even_when_spacing_is_correct(self):
        from unittest.mock import patch
        part = eg.parse('EGH20CA')
        for shift in (0, 1):
            faces = [{'cylinder': {'axis': [0, 0, 1],
                       'origin': [x+shift, y, 28], 'radius': 2.5}}
                     for x in (-16, 16) for y in (-16, 16)]
            with patch.object(self.checker, 'run_measure', return_value=[
                    {'bodies': []}, {'faces': faces}]):
                rows = self.checker.check(part, None, None).rows
            positions = [r for r in rows if 'mounting center' in r[1] and r[1].endswith(' X')]
            self.assertEqual(len(positions), 4)
            self.assertTrue(all(r[0] is (shift == 0) for r in positions))

    def test_assembly_n_uses_both_measured_rail_edges(self):
        from unittest.mock import patch
        part = eg.parse('EGH20CA2R1000ZAH')
        for shift in (0, 1, None):
            bodies = [{'name': f'Block {i}', 'bbox': {
                'min': [0, -21, 6], 'max': [100, 21, 28]}}
                for i in (1, 2)]
            if shift is not None:
                bodies.append({'name': 'Rail', 'bbox': {
                    'min': [0, -10+shift, 0], 'max': [1000, 10+shift, 15.5]}})
            with patch.object(self.checker, 'run_measure', return_value=[{'bodies': bodies}]):
                rows = self.checker.check(part, None, None).rows
            offsets = [r for r in rows if r[1] in {
                f'Block {i} N{suffix}' for i in (1, 2) for suffix in ('', ' side 2')}]
            self.assertEqual(len(offsets), 4)
            self.assertTrue(all(r[0] is (shift == 0) for r in offsets))

    def test_longitudinal_faces_cannot_shift_with_correct_lengths(self):
        from unittest.mock import patch
        part = eg.parse('EGH20CA')
        faces = [{'cylinder': {'axis': [0, 0, 1],
                   'origin': [x, y, 28], 'radius': 2.5}}
                 for x in (-16, 16) for y in (-16, 16)]
        for steel_shift, end_shift in ((0, 0), (1, 0), (0, 1)):
            bodies = [{'name': 'Block 1', 'bbox': {
                'min': [-24.05+steel_shift, -21, 6],
                'max': [24.05+steel_shift, 21, 28]}}]
            for side, low, high in ((-1, -34.55, -24.05), (1, 24.05, 34.55)):
                bodies.append({'name': f'Block 1 End {side} (appearance, approximate)',
                    'bbox': {'min': [low+end_shift, -21, 6],
                             'max': [high+end_shift, 21, 28]}})
            with patch.object(self.checker, 'run_measure', return_value=[
                    {'bodies': bodies}, {'faces': faces}]):
                rows = {r[1]: r[0] for r in self.checker.check(part, None, None).rows}
            for dimension, shift in (('L1', steel_shift), ('L', end_shift)):
                self.assertIs(rows['Block 1 '+dimension], True)
                for side in (1, 2):
                    self.assertIs(rows[f'Block 1 {dimension} centered span side {side}'], shift == 0)
        with patch.object(self.checker, 'run_measure', return_value=[{'bodies': bodies}]):
            rows = self.checker.check(part, None, None).rows
        centered = [r for r in rows if 'centered span' in r[1]]
        self.assertEqual(len(centered), 4)
        self.assertTrue(all(r[0] is False for r in centered))

    def test_kernel_rounding_does_not_reverse_mounting_pair(self):
        from unittest.mock import patch
        for code in ('EGW35SA', 'EGH20CA', 'EGW15CBZAP'):
            part = eg.parse(code)
            xs = [0] if part.load == 'S' else [-part.block['C']/2, part.block['C']/2]
            for shift in (0, 1):
                faces = [{'cylinder': {'axis': [0, 0, 1],
                           'origin': [x + (1e-12 if y < 0 else -1e-12), y+shift, 0],
                           'radius': float(part.block['M'][1:])/2}}
                         for x in xs for y in (-part.block['B']/2, part.block['B']/2)]
                with patch.object(self.checker, 'run_measure', return_value=[
                        {'bodies': []}, {'faces': faces}]):
                    rows = self.checker.check(part, None, None).rows
                positions = [r for r in rows if 'mounting center' in r[1]]
                self.assertEqual(len(positions), 2*len(faces))
                ys = [r for r in positions if r[1].endswith(' Y')]
                self.assertTrue(all(r[0] is (shift == 0) for r in ys))

    def test_egw15_h2_uses_printed_value(self):
        from unittest.mock import patch
        # Both EGW15 tables (p.58 table (2) EGW-SA/CA, p.59 table (3) EGW-SB/CB)
        # print H2 5.5, as does EGH15 (p.57). 7.5 was a misreading.
        self.assertEqual(float(eg._EGH['15']['H2']), 5.5)
        self.assertEqual(float(eg._EGW['15']['H2']), 5.5)
        for load in ('S', 'C'):
            for mount in ('A', 'B'):
                part = eg.parse(f'EGW15{load}{mount}')
                for measured_drop in (7.5, 5.5):
                    bodies = [dict(name='Block 1', bbox=dict(
                        min=[-12, -26, 4.5], max=[12, 26, 24])),
                        dict(name='Block 1 Grease (appearance, approximate)',
                             bbox=dict(min=[-30, -.5, 24-measured_drop-.5],
                                       max=[-24, .5, 24-measured_drop+.5]))]
                    with self.subTest(load=load, mount=mount, drop=measured_drop):
                        with patch.object(self.checker, 'run_measure',
                                          return_value=[{'bodies': bodies}]):
                            rows = self.checker.check(part, None, None).rows
                        row = next(r for r in rows if r[1] == 'Block 1 H2')
                        self.assertIs(row[0], measured_drop == 5.5)

    def test_grease_datums_use_measured_bounds_for_every_size(self):
        from unittest.mock import patch
        for size in eg.SIZES:
            for series, mount in (('EGH', 'A'), ('EGW', 'A'), ('EGW', 'B')):
                for load in ('S', 'C'):
                    part = eg.parse(f'{series}{size}{load}{mount}')
                    raw = (eg._EGH if series == 'EGH' else eg._EGW)[size]
                    length, height = part.block['L'], part.block['H']
                    extension, drop = float(raw['G']), float(raw['H2'])
                    for shift, missing in ((0, False), (1, False), (0, True)):
                        # Translate every datum away from the recipe origin.
                        center, top = 123, height+17
                        end = center-length/2
                        bodies = [dict(name='Block 1', bbox=dict(
                            min=[center-part.block['L1']/2, -50, 17],
                            max=[center+part.block['L1']/2, 50, top])),
                            dict(name='Block 1 End -1 (appearance, approximate)',
                                 bbox=dict(min=[end, -50, 17], max=[end+1, 50, top]))]
                        if not missing:
                            bodies.append(dict(name='Block 1 Grease (appearance, approximate)',
                                bbox=dict(min=[end-extension+shift, -.5, top-drop-.5+shift],
                                          max=[end+shift, .5, top-drop+.5+shift])))
                        with self.subTest(size=size, series=series, load=load,
                                          mount=mount, shift=shift, missing=missing):
                            with patch.object(self.checker, 'run_measure',
                                              return_value=[{'bodies': bodies}]):
                                rows = self.checker.check(part, None, None).rows
                            datums = [r for r in rows if r[1] in (
                                'Block 1 G', 'Block 1 H2', 'Block 1 grease attachment')]
                            self.assertEqual(len(datums), 3)
                            self.assertTrue(all(r[0] is (shift == 0 and not missing)
                                                for r in datums))

    def test_unmodeled_printed_features_are_declared_gaps(self):
        from unittest.mock import patch
        from runtime.check import GAP
        for code in ('EGH20CA', 'EGW35SA', 'EGW15CBZAP'):
            with patch.object(self.checker, 'run_measure', return_value=[{'bodies': []}]):
                rows = self.checker.check(eg.parse(code), None, None).rows
            features = [r for r in rows if r[1] in {
                'Block '+label for label in ('K1', 'K2', 'T', 'T1', 'H3')}]
            self.assertEqual(bool(features), not code.startswith('EGW35SA'))
            self.assertTrue(all(r[0] == GAP and r[3] == '-' for r in features))

    def test_egw_top_depth_measured_and_missing_depth_fails(self):
        from unittest.mock import patch
        for depth, expected in ((10, True), (9, False), (None, False)):
            with patch.object(self.checker, 'run_measure', return_value=[
                    {'bodies': []}, {'faces': []}, {'distance_mm': depth}]) as measure:
                rows = self.checker.check(eg.parse('EGW35SA'), None, None).rows
            self.assertIs(next(r[0] for r in rows if r[1] == 'Block 1 mounting depth T'), expected)
            self.assertTrue(any(c['command'] == 'inspect.measure' and 'items' in c['params']
                                for c in measure.call_args.args[1]))

    def test_rail_pitch_and_end_distances_measure_each_interval(self):
        from unittest.mock import patch
        for middle, expected in ((80, True), (81, False)):
            faces = [{'cylinder': {'axis': [0, 0, 1],
                       'origin': [x, 0, 0], 'radius': radius}}
                     for x in (20, middle, 140) for radius in (1.75, 3)]
            replies = [{'bodies': [{'name': 'Rail', 'bbox': {
                'min': [0, -7.5, 0], 'max': [160, 7.5, 12.5]}}]},
                {'faces': faces}, {'distance_mm': 4.5}]
            with patch.object(self.checker, 'run_measure', return_value=replies):
                rows = self.checker.check(eg.parse('EGR15R160'), None, None).rows
            pitch = [r for r in rows if 'Rail P interval' in r[1]]
            self.assertEqual(len(pitch), 2)
            self.assertTrue(all(r[0] is expected for r in pitch))
            self.assertTrue(all(r[0] is True for r in rows if 'Rail E end' in r[1]))

    def test_rail_positions_use_measured_faces_for_every_size(self):
        from unittest.mock import patch
        for size in eg.SIZES:
            part = eg.parse(f'EGR{size}R1000')
            for translated, misplaced, missing in ((False, False, False),
                    (True, False, False), (True, True, False), (True, False, True)):
                dx, dy = (17, -9) if translated else (0, 0)
                rail = part.rail
                faces = [{'cylinder': {'axis': [0, 0, 1],
                          'origin': [dx+part.end_distance+j*rail['P']+int(misplaced),
                                     dy+int(misplaced), 0], 'radius': rail[label]/2}}
                         for label in ('d', 'D') for j in range(part.holes)]
                bodies = [] if missing else [{'name': 'Rail', 'bbox': {
                    'min': [dx, dy-rail['WR']/2, 0],
                    'max': [dx+1000, dy+rail['WR']/2, rail['HR']]}}]
                with self.subTest(size=size, translated=translated,
                                  misplaced=misplaced, missing=missing), patch.object(
                        self.checker, 'run_measure', return_value=[
                            {'bodies': bodies}, {'faces': faces}]):
                    rows = self.checker.check(part, None, None).rows
                    positions = [r for r in rows if r[1].startswith(('Rail D ', 'Rail d '))
                                 and ('center Y' in r[1] or 'position E+iP' in r[1])]
                    self.assertEqual(len(positions), 4*part.holes)
                    self.assertTrue(all(r[0] is (not misplaced and not missing)
                                        for r in positions))

    def test_every_blind_bore_depth_is_measured(self):
        from unittest.mock import patch
        for code in ('EGH20CA', 'EGW35SA', 'EGW25CA2R640ZAP'):
            part = eg.parse(code)
            count = part.n_blocks * part.block['n_holes']
            face_count = part.n_blocks + (part.kind != 'block')
            prefix = [{'bodies': []}] + [{'faces': []}] * face_count
            if part.kind != 'block':
                prefix += [{'distance_mm': part.rail['h']}] * part.holes
            for bad in (None, count-1):
                depths = [{'distance_mm': part.block['M_depth'] + (1 if j == bad else 0)}
                          for j in range(count)]
                with patch.object(self.checker, 'run_measure', return_value=prefix+depths) as measure:
                    rows = self.checker.check(part, None, None).rows
                measured = [r for r in rows if 'mounting depth' in r[1]]
                self.assertEqual(len(measured), count)
                self.assertEqual(sum(r[0] is False for r in measured), int(bad is not None))
                commands = [c for c in measure.call_args.args[1]
                            if c['command'] == 'inspect.measure' and 'items' in c['params']][-count:]
                points = [tuple(c['params']['items'][1]['point']) for c in commands]
                self.assertEqual(len(set(points)), count)
            with patch.object(self.checker, 'run_measure', return_value=prefix):
                rows = self.checker.check(part, None, None).rows
            self.assertTrue(all(r[0] is False for r in rows if 'mounting depth' in r[1]))

    def test_nonstandard_length_rejects_old_hole_layout(self):
        """CI regression: eight holes at E=40 must fail for a 500 mm rail."""
        from unittest.mock import patch
        for size in eg.SIZES:
            part = eg.parse(f'EGR{size}R500')
            for missing in (False, True):
                count = part.holes - int(missing)
                end = (500-(count-1)*part.rail['P'])/2
                faces = [{'cylinder': {'axis': [0, 0, 1],
                           'origin': [end+j*part.rail['P'], 0, 0],
                           'radius': part.rail[key]/2}}
                         for key in ('D', 'd') for j in range(count)]
                replies = [{'bodies': [{'name': 'Rail', 'bbox': {
                    'min': [0, -part.rail['WR']/2, 0],
                    'max': [500, part.rail['WR']/2, part.rail['HR']]}}]},
                    {'faces': faces}]
                with self.subTest(size=size, missing=missing), patch.object(
                        self.checker, 'run_measure', return_value=replies):
                    rows = self.checker.check(part, None, None).rows
                    counts = [r for r in rows if r[1] in ('Rail D count', 'Rail d count')]
                    ends = [r for r in rows if r[1].startswith('Rail E end')]
                    self.assertEqual(len(counts), 2)
                    self.assertEqual(len(ends), 2)
                    self.assertTrue(all(r[0] is (not missing) for r in counts+ends))
        assembly = eg.parse('EGW20SA1R500')
        self.assertEqual((assembly.holes, assembly.end_distance), (9, 10))

    def test_every_rail_counterbore_depth_is_measured(self):
        from unittest.mock import patch
        part = eg.parse('EGR15R160')
        for bad in (None, 1, 2):
            reply = [{'bodies': []}, {'faces': []}] + [
                {'distance_mm': part.rail['h']+(1 if j == bad else 0)}
                for j in range(part.holes)]
            with patch.object(self.checker, 'run_measure', return_value=reply) as measure:
                rows = self.checker.check(part, None, None).rows
            depths = [r for r in rows if r[1].startswith('Rail h')]
            self.assertEqual(len(depths), part.holes)
            self.assertEqual(sum(r[0] is False for r in depths), int(bad is not None))
            points = [c['params']['items'][1]['point'][0]
                      for c in measure.call_args.args[1][-part.holes:]]
            self.assertEqual(len(set(points)), part.holes)


class EgEvidence(unittest.TestCase):
    @staticmethod
    def module(suffix):
        import importlib
        name = 'eg_evidence_tests'
        package = type(sys)(name)
        package.__path__ = [str(DIR / 'src')]
        sys.modules[name] = package
        return importlib.import_module(name + '.' + suffix)

    def test_dimension_rows_cite_the_ordered_mounting_table(self):
        from unittest.mock import patch
        checker = self.module('check')
        for series, mount, page, table in [('EGH', 'A', 57, 1),
                                          ('EGW', 'A', 58, 2),
                                          ('EGW', 'B', 59, 3)]:
            for size in eg.SIZES:
                for load in ('S', 'C'):
                    code = f'{series}{size}{load}{mount}'
                    with self.subTest(code=code), patch.object(
                            checker, 'run_measure', return_value=[{'bodies': []}]):
                        rows = checker.check(eg.parse(code), None, None).rows
                        self.assertTrue(rows)
                        for row in rows:
                            self.assertIn(f'S15 p.{page} table ({table})', row[5])

    def test_rail_uncertainty_uses_the_current_drawing_scale(self):
        proof = self.module('proof')
        for size, stroke in [('15', .258), ('35', .584)]:
            with self.subTest(size=size):
                notes = proof.notes(f'EGR{size}R160', {},
                                    {'stroke_mm': stroke, 'scale_x_vs_y': 1.07576})
                self.assertIn(f'{stroke/2:.4f} mm', ' '.join(notes))
                self.assertIn('not to scale', ' '.join(notes))


class EgBlockOverlay(unittest.TestCase):
    module = staticmethod(EgEvidence.module)
    def test_top_view_keeps_length_horizontal_without_rotation(self):
        from unittest.mock import patch
        import types
        import copy
        proof = self.module('proof')
        path = [['l', [(2, 3), (5, 7)]]]
        original = dict(segments=path, all_paths_mm=[['stroke', .2, path]],
                        clip_mm=[(-4, -8), (4, 8)], scale_x_vs_y=1.2, stroke_mm=.2)
        drawing = types.ModuleType('runtime.proof.drawing')
        calls = []
        def outline(*args, **kwargs):
            calls.append(args)
            return copy.deepcopy(original)
        drawing.outline = outline
        # Stub the complete PDF-dependent module for the whole operation.
        with patch.dict(sys.modules, {'runtime.proof.drawing': drawing}):
            with patch('runtime.proof.drawing', drawing, create=True):
                for series, mount in [('EGH', 'A'), ('EGW', 'A'), ('EGW', 'B')]:
                    for size in eg.SIZES:
                        for load in ('S', 'C'):
                            code = f'{series}{size}{load}{mount}'
                            part = eg.parse(code)
                            result = proof.outline(code, None, proof.drawing(code))
                            self.assertEqual(calls[-1][4], (part.block['W'], part.block['H']-part.block['H1']))
                            sx, sy = 11/12, 1.1
                            self.assertEqual(result['raster_clip_mm'], original['clip_mm'])
                            for actual, expected in zip(result['raster_transform'], [sx, 0, 0, sy, 0, (part.block['H']+part.block['H1'])/2*(sy-1)]):
                                self.assertAlmostEqual(actual, expected)
                            for actual, expected in zip(result['segments'][0][1], path[0][1]):
                                self.assertAlmostEqual(actual[0], expected[0]*sx)
                                self.assertAlmostEqual(actual[1], (expected[1]-(part.block['H']+part.block['H1'])/2)*sy+(part.block['H']+part.block['H1'])/2)
                            self.assertAlmostEqual(result['stroke_mm'], .22)
                            self.assertAlmostEqual(result['all_paths_mm'][0][1], .22)
                            self.assertEqual(result['scale_x_vs_y'], 1.2)

    def test_rail_axis_scaling_preserves_nonzero_origin(self):
        from unittest.mock import patch
        import types
        proof = self.module('proof')
        drawing = types.ModuleType('runtime.proof.drawing')
        drawing.outline = lambda *args, **kwargs: dict(
            segments=[['l', [[-6, 0], [6, 10]]]],
            all_paths_mm=[], clip_mm=[[-6, 0], [6, 10]],
            scale_x_vs_y=2, stroke_mm=.2)
        # runtime.proof.pdfvec imports pypdf; this test never opens a PDF,
        # so stub it as the other generators' tests do (CI quick has no pypdf).
        pdf_stub = {'pypdf': types.SimpleNamespace(PdfReader=None),
                    'pypdf.generic': types.SimpleNamespace(ContentStream=None)}
        with patch.dict(sys.modules, {'runtime.proof.drawing': drawing, **pdf_stub}):
            with patch('runtime.proof.drawing', drawing, create=True), patch(
                    'runtime.proof.pdfvec.page_paths', return_value=[]):
                result = proof.outline('EGR15R160', None,
                                       dict(page=0, clip=[], stroke_pt=.5,
                                            size_mm=(15, 12.5), origin_mm=(0, 5)))
        self.assertEqual(result['segments'][0][1], [[-4.5, -2.5], [4.5, 12.5]])
        self.assertEqual(result['raster_transform'], [.75, 0, 0, 1.5, 0, 2.5])
        self.assertAlmostEqual(result['stroke_mm'], .3)


class EgStandaloneDatum(unittest.TestCase):
    def test_no_nominal_rail_datum_counts_as_a_measurement(self):
        import importlib
        from unittest.mock import patch
        from runtime.check import GAP
        name = 'eg_standalone_datum_tests'
        package = type(sys)(name)
        package.__path__ = [str(DIR / 'src')]
        sys.modules[name] = package
        checker = importlib.import_module(name + '.check')
        for size in eg.SIZES:
            for series, mount in (('EGH', 'A'), ('EGW', 'A'), ('EGW', 'B')):
                for load in ('S', 'C'):
                    code = f'{series}{size}{load}{mount}'
                    with self.subTest(code=code), patch.object(
                            checker, 'run_measure', return_value=[{'bodies': []}]):
                        rows = checker.check(eg.parse(code), None, None).rows
                    datum = [r for r in rows if r[1] in ('Block 1 N', 'Block 1 N side 2')]
                    self.assertEqual(len(datum), 2)
                    self.assertTrue(all(r[0] == GAP and r[3] == '-' for r in datum))
                    self.assertTrue(all('no measured rail datum' in r[-1] for r in datum))


class EgPortDatums(unittest.TestCase):
    def test_port_cuts_fit_end_extensions_for_every_size(self):
        for series, mount in (('EGH', 'A'), ('EGW', 'A'), ('EGW', 'B')):
            for size in eg.SIZES:
                raw = (eg._EGH if series == 'EGH' else eg._EGW)[size]
                for load in ('S', 'C'):
                    block = eg.parse(f'{series}{size}{load}{mount}').block
                    for position in ((block['C'] or 0)/2+float(raw['K1_sa' if load == 'S' else 'K1_ca']),
                                     block['L1']/2+float(raw['K2'])):
                        self.assertGreater(position-.5, block['L1']/2)
                        self.assertLess(position+.5, block['L']/2)
                    self.assertGreater(block['H']-1, eg.parse(f'{series}{size}{load}{mount}').rail['HR'])
                    self.assertGreater(float(raw['H3'])-.5, 0)
                    self.assertLess(float(raw['H3'])+.5, block['H']-block['H1'])

    def test_ports_all_sizes_missing_shifted_duplicate_and_mounting_axes(self):
        from unittest.mock import patch
        checker = EgEvidence.module('check')
        for series, mount in (('EGH', 'A'), ('EGW', 'A'), ('EGW', 'B')):
            for size in eg.SIZES:
                for load in ('S', 'C'):
                    part = eg.parse(f'{series}{size}{load}{mount}')
                    raw = (checker._EGH if series == 'EGH' else checker._EGW)[size]
                    center = 123.0
                    half = (part.block['C'] or 0)/2
                    for mutation in ('none', 'missing', 'shifted', 'duplicate', 'axis'):
                        def measure(design, commands, out, tag):
                            replies = []
                            for command in commands:
                                if command['command'] == 'inspect.measure':
                                    replies.append({'bodies': [{'name': 'Block 1', 'bbox': {
                                        'min': [center-part.block['L1']/2, -50, 0],
                                        'max': [center+part.block['L1']/2, 50, 80]}}]})
                                    continue
                                body = command['params']['body']
                                if body == 'Block 1':
                                    replies.append({'faces': [{'cylinder': {
                                        'axis': [0, 0, 1], 'radius': 2,
                                        'origin': [x+(1 if mutation == 'axis' else 0), y, 0]}}
                                        for x in sorted(set((center-half, center+half)))
                                        for y in (-part.block['B']/2, part.block['B']/2)]})
                                    continue
                                side = -1 if 'End -1' in body else 1
                                delta = 1 if mutation == 'shifted' else 0
                                ports = [{'cylinder': {'axis': axis, 'radius': .5, 'origin': origin}}
                                         for axis, origin in (
                                             ([0, 0, 1], [center+side*(half+float(raw['K1_sa' if load == 'S' else 'K1_ca']))+delta, 0, 79]),
                                             ([0, 1, 0], [center+side*(part.block['L1']/2+float(raw['K2']))+delta, -50, 80-float(raw['H3'])+delta]))]
                                if mutation == 'missing':
                                    ports = []
                                if mutation == 'duplicate':
                                    ports += [{'cylinder': dict(port['cylinder'], origin=[
                                        port['cylinder']['origin'][0]+.1, *port['cylinder']['origin'][1:]])}
                                              for port in ports]
                                replies.append({'faces': ports})
                            return replies
                        with self.subTest(series=series, size=size, load=load, mutation=mutation), patch.object(
                                checker, 'run_measure', side_effect=measure):
                            rows = checker.check(part, None, None).rows
                        for dimension in ('K1', 'K2', 'H3'):
                            datums = [r for r in rows if r[1].startswith('Block 1 '+dimension+' side')]
                            self.assertEqual(len(datums), 2)
                            expected = mutation == 'none' or (mutation == 'axis' and dimension != 'K1')
                            self.assertEqual(all(r[0] is True for r in datums), expected)


class EgPrintedDimensionCoverage(unittest.TestCase):
    """Missing kernel geometry must retain every printed dimensional row."""

    def test_all_block_dimensions_for_every_variant_and_inserted_block(self):
        from unittest.mock import patch
        from runtime.check import GAP
        checker = EgEvidence.module('check')
        common = ('H', 'H1', 'N', 'W', 'B', 'B1', 'L1', 'L',
                  'K1', 'K2', 'G', 'H2', 'H3')
        for series, mount in (('EGH', 'A'), ('EGW', 'A'), ('EGW', 'B')):
            for size in eg.SIZES:
                for load in ('S', 'C'):
                    code = f'{series}{size}{load}{mount}2R1000'
                    with self.subTest(code=code), patch.object(
                            checker, 'run_measure', return_value=[{'bodies': []}]):
                        rows = checker.check(eg.parse(code), None, None).rows
                        for block in (1, 2):
                            prefix = f'Block {block} '
                            labels = list(common)
                            if load == 'C':
                                labels.append('C')
                            for dimension in labels:
                                matches = [r for r in rows if r[1] == prefix+dimension
                                           or r[1].startswith(prefix+dimension+' side')]
                                self.assertTrue(matches, (code, block, dimension))
                                self.assertTrue(all(r[0] is False for r in matches), matches)
                            # T/T1 currently have explicit omissions. Never allow
                            # those declarations to turn into successful rows.
                            gap_prefix = 'Block ' if block == 1 else prefix
                            gaps = ['T'] if series == 'EGH' else []
                            if series == 'EGW' and mount == 'B':
                                gaps.append('T')
                            for dimension in gaps:
                                matches = [r for r in rows if r[1] == gap_prefix+dimension]
                                self.assertEqual(len(matches), 1)
                                self.assertEqual(matches[0][0], GAP)
                            bores = [r for r in rows if r[1].startswith(prefix+'mounting diameter')]
                            self.assertTrue(bores, code)
                            self.assertTrue(all(r[0] is False for r in bores))
                            if mount == 'A':
                                depth = 'l' if series == 'EGH' else 'T'
                                matches = [r for r in rows if r[1].startswith(prefix+'mounting depth '+depth)]
                                self.assertTrue(matches, code)
                                self.assertTrue(all(r[0] is False for r in matches))

    def test_all_rail_dimensions_retain_failures_without_geometry(self):
        from unittest.mock import patch
        checker = EgEvidence.module('check')
        for size in eg.SIZES:
            with self.subTest(size=size), patch.object(
                    checker, 'run_measure', return_value=[{'bodies': []}]):
                rows = checker.check(eg.parse(f'EGR{size}R1000'), None, None).rows
                for label in ('Rail length', 'WR', 'HR', 'Rail D 1 diameter',
                              'Rail d 1 diameter', 'Rail h', 'Rail P interval 1',
                              'Rail E end 1', 'Rail E end 2'):
                    matches = [r for r in rows if r[1] == label]
                    self.assertEqual(len(matches), 1, label)
                    self.assertIs(matches[0][0], False, label)


class EgOfferedCodes(unittest.TestCase):
    """Blocks must not be longer than the rail; matched rails are refused for every numeral."""

    def test_the_gap_holds_a_grease_fitting_where_the_rail_has_room(self):
        for table, kind, load in ((eg._EGH, 'H', 'C'), (eg._EGW, 'W', 'C')):
            for size in eg.SIZES:
                fitting = eg.num(table[size]['G'])
                block = eg.parse(f'EG{kind}{size}{load}A1R1000').block['L']
                for length in range(100, 1000):
                    try:
                        step = eg.block_step(kind, size, block, 2, length)
                    except eg.CodeError as error:
                        self.assertEqual(str(error), eg.FIT_RULE)
                        self.assertLess(length, 2*block)
                        continue
                    self.assertAlmostEqual(step-block, min(fitting+5, length-2*block))
                    self.assertLessEqual(step+block, length+1e-9)
                self.assertAlmostEqual(step, block+fitting+5)

    def test_a_fitting_refuses_no_set(self):
        for code in ('EGH20SA2R111', 'EGW35CA2R227', 'EGW35CA2R220'):
            self.assertEqual(eg.parse(code).n_blocks, 2)

    def test_blocks_longer_than_the_rail_are_refused(self):
        for code in ('EGW35CA2R211', 'EGH25CA2R160'):
            with self.subTest(code=code), self.assertRaises(eg.CodeError) as raised:
                eg.parse(code)
            self.assertEqual(str(raised.exception), eg.FIT_RULE)

    def test_every_numeral_is_refused_as_not_modeled(self):
        for numeral in ('II', 'IV', 'V', 'VI', 'X'):
            with self.subTest(numeral=numeral), self.assertRaises(eg.NotModelled):
                eg.parse('EGH25CA2R500'+numeral)

    def test_reader_and_checker_share_the_rule(self):
        reader = (DIR / 'parametric/eg-guideway/generator.rhai').read_text()
        self.assertIn(f'"{eg.FIT_RULE}"', reader)
        self.assertIn('let gap = fitting+5.0;', reader)
        self.assertNotIn('block_length+10.0', reader)
        self.assertIn('tail.starts_with("V") || tail.starts_with("X")', reader)
        check = (DIR / 'src/check.py').read_text()
        self.assertIn('from .catalogue import _EGH, _EGW, block_step', check)
        self.assertNotIn("part.block['L']+10", check)

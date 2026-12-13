"""Catalog transcription and incomplete-envelope regression checks."""
import importlib.util
import json
import unittest
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/crg/guideway'
spec = importlib.util.spec_from_file_location('crg_catalogue', ROOT / 'src/guideway.py')
reader = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = reader
spec.loader.exec_module(reader)

class CRGTests(unittest.TestCase):
    def test_printed_sizes(self):
        self.assertEqual({r['size'] for r in reader.BLOCKS.values()}, {'15','20','25','30','35','45','55','65'})
        self.assertEqual(len(reader.BLOCKS), 43)
    def test_reader(self):
        for model in reader.BLOCKS:
            self.assertEqual(reader.parse(model+'ZAP+CS').model, model)
    def test_refusals(self):
        for code in ('CRGH15HAZAP+CS','CRGH20CAZBP+CS','CRGH20CAZASP+CS','CRGH20CAZAP+KK+CS'):
            with self.assertRaises(ValueError): reader.parse(code)
    def test_fillet_fit(self):
        recipe = json.loads((ROOT / 'parametric/crg-block/crg-block.recipe.json').read_text())
        # This envelope has no rounds; no pair can consume an edge.
        self.assertFalse(any(c['command'] == 'sketch.fillet' for c in recipe['commands']))
        for row in reader.BLOCKS.values():
            self.assertGreater(float(row['H']), float(row['H1']))

    def test_catalogue_family_limits(self):
        for family, count in [('CRGH', 15), ('CRGL', 13), ('CRGW', 15)]:
            self.assertEqual(sum(m.startswith(family) for m in reader.BLOCKS), count)
        for code in ('CRGL65CAZAP+CS', 'CRGW15HCZAP+CS', 'CRGW20CAZAP+CS'):
            with self.assertRaisesRegex(ValueError, 'not tabulated'):
                reader.parse(code)
        self.assertEqual(reader.BLOCKS['CRGL15CA']['tap_depth'], '5.5')
        self.assertEqual(reader.BLOCKS['CRGW65HC']['C1'], '82')
        self.assertEqual(reader.BLOCKS['CRGW65HC']['K1'], '72.3')

    def test_check_rows_and_missing_model(self):
        import types
        package = types.ModuleType('crg_check_test')
        package.__path__ = [str(ROOT / 'src')]
        sys.modules[package.__name__] = package
        from importlib import import_module
        check = import_module('crg_check_test.check')
        for model, spec in reader.BLOCKS.items():
            part = reader.parse(model+'ZAP+CS')
            measurement = {'bodies': [{'closed': True, 'bbox': {'min': [0, -float(spec['W'])/2, float(spec['H1'])],
                                               'max': [float(spec['L']), float(spec['W'])/2, float(spec['H'])]}}]}
            faces = []
            for side in (-1, 1):
                for y in (-float(spec['B'])/2, 0, float(spec['B'])/2):
                    pitch = spec['C1'] if y == 0 and spec['C1'] else spec['C']
                    x = (float(spec['L']) + side*float(pitch))/2
                    faces.append({'cylinder': {'axis': [0, 0, 1],
                                  'origin': [x, y, float(spec['H'])],
                                  'radius': float(spec['nominal_M'])/2}})
            depth = float(spec['tap_depth']) if spec.get('tap_depth') else float(spec['H'])-float(spec['H1'])
            depths = [depth]*6
            result = check.evaluate(part, measurement, faces, depths).rows
            # Cylinder direction sign and split walls do not change a bore.
            from copy import deepcopy
            split = deepcopy(faces)
            for face in split:
                cylinder = face['cylinder']
                cylinder['axis'] = [0, 0, -1]
                cylinder['origin'][2] += 3
            equivalent = check.evaluate(part, measurement, faces+split, depths).rows
            self.assertFalse(any(r[0] is False for r in equivalent), model)
            # Even a small tilt that passed the old abs(axis.z) > .999
            # filter must fail. Keep the origin at the printed center.
            for axis in (0, 1):
                tilted = deepcopy(faces)
                tilted[0]['cylinder']['axis'][axis] = .01
                result_tilted = check.evaluate(part, measurement, tilted, depths).rows
                self.assertTrue(any(r[0] is False and 'axis drift' in r[1]
                                    for r in result_tilted), model)
            extra = deepcopy(faces)
            extra.append({'cylinder': {'axis': [1, 0, 0],
                         'origin': [0, 0, 10], 'radius': 1}})
            self.assertTrue(any(r[0] is False and r[1] == 'six nominal mounting holes'
                                for r in check.evaluate(part, measurement, extra, depths).rows))
            commands = check.depth_commands(part)
            self.assertEqual(len(commands), len(depths))
            if depths:
                bad_depths = depths.copy()
                bad_depths[2] += 1
                self.assertTrue(any(r[0] is False for r in check.evaluate(part, measurement, faces, bad_depths).rows))
                self.assertTrue(any(r[0] is False for r in check.evaluate(part, measurement, faces).rows))
                for command, depth in zip(commands, depths):
                    floor, top = command['params']['items']
                    self.assertAlmostEqual(top['point'][2]-floor['point'][2], depth)
                    if spec.get('tap_depth'):
                        self.assertGreater(abs(top['point'][1]-floor['point'][1]), float(spec['nominal_M'])/2)
                    else:
                        self.assertEqual(top['point'][:2], floor['point'][:2])
                        self.assertEqual(floor['point'][2], float(spec['H1']))
                        hole = faces[commands.index(command)]['cylinder']['origin']
                        self.assertGreater(abs(floor['point'][1]-hole[1]), float(spec['nominal_M'])/2)
            if not spec['tap_depth']:
                faces[1]['cylinder']['origin'][0] += 1
                bad = check.evaluate(part, measurement, faces).rows
                self.assertTrue(any(r[0] is False and r[1] == 'C1' for r in bad))
                faces[1]['cylinder']['origin'][0] -= 1
            if faces:
                # The former four-corner pattern must fail the printed 6-M rule.
                corners = [face for face in faces if face['cylinder']['origin'][1] != 0]
                four = check.evaluate(part, measurement, corners, depths).rows
                self.assertTrue(any(r[0] is False and r[1] == 'six nominal mounting holes' for r in four))
                self.assertTrue(any(r[0] is False for r in check.evaluate(part, measurement).rows))
                faces[0]['cylinder']['radius'] += 1
                self.assertTrue(any(r[0] is False for r in check.evaluate(part, measurement, faces, depths).rows))
                faces[0]['cylinder']['radius'] -= 1
            self.assertFalse(any(r[0] is False for r in result), model)
            # Keep the measured length while moving the entire envelope.
            # Hole centers remain at their catalog locations. The former
            # length-only test could accept this longitudinal displacement.
            for axis, label in ((0, 'L'), (1, 'W')):
                bbox = measurement['bodies'][0]['bbox']
                for bound in ('min', 'max'):
                    bbox[bound][axis] += 1
                moved = check.evaluate(part, measurement, faces, depths).rows
                for suffix in (' minimum datum', ' maximum datum'):
                    self.assertTrue(any(r[0] is False and r[1] == label+suffix
                                        for r in moved), model)
                for bound in ('min', 'max'):
                    bbox[bound][axis] -= 1

            measurement['bodies'][0]['closed'] = False
            self.assertTrue(any(r[0] is False and r[1] == 'closed measured body'
                                for r in check.evaluate(part, measurement, faces, depths).rows))
            measurement['bodies'][0]['closed'] = True
            if faces:
                faces[0]['cylinder']['origin'][1] += 1
                self.assertTrue(any(r[0] is False and r[1] == 'B1 hole 1'
                                    for r in check.evaluate(part, measurement, faces, depths).rows))
                faces[0]['cylinder']['origin'][1] -= 1
            gaps = {r[1] for r in result if r[0] == 'GAP'}
            self.assertIn('block mass kg', gaps)
            rail = reader.RAILS[part.size]
            for label in ('WR', 'HR', 'HC', 'D', 'h', 'd', 'P', 'E', 'mass kg/m'):
                name = 'companion rail ' + label
                matching = [r for r in result if r[1] == name]
                self.assertEqual(len(matching), 1)
                row = matching[0]
                self.assertEqual(row[0], 'GAP')
                self.assertEqual(row[3], '-')
                key = 'rail_kg_m' if label == 'mass kg/m' else label
                self.assertEqual(row[2], f"{float(rail[key]):.4g}")
                self.assertIn('printed p.' + rail['page'], row[5])
            for key in ('B', 'C', 'nominal_M', 'B1', 'C1', 'T1', 'tap_depth'):
                if spec.get(key) and key not in ('B', 'C', 'nominal_M', 'B1', 'tap_depth', 'C1'):
                    self.assertIn(key, gaps)
            missing = check.evaluate(part, {}).rows
            self.assertTrue(any(r[0] is False for r in missing), model)
            broken = {'bodies': [{'closed': True, 'bbox': {'min': [0, 0, 0], 'max': [1, 1, 1]}}]}
            self.assertTrue(any(r[0] is False for r in check.evaluate(part, broken).rows))

    def test_refusal_rules(self):
        for code, rule in [('CRGH20CAZBP+CS', 'ZB preload'),
                           ('CRGH20CAZASP+CS', 'SP/UP accuracy'),
                           ('CRGR25R1240P+CS', 'rail recipe'),
                           ('CRGW35CC2R1640ZAPII+CS', 'assembly recipe'),
                           ('CRGH20CAEZAP+CS', 'special block')]:
            with self.assertRaisesRegex(ValueError, rule):
                reader.parse(code)

    def test_code_samples(self):
        for line in (ROOT / 'codes.txt').read_text().splitlines():
            code = line.strip()
            if not code or code.startswith('#'): continue
            if code.startswith('!'):
                with self.assertRaises(ValueError, msg=code): reader.parse(code[1:])
            else:
                self.assertEqual(reader.parse(code).code, code)

    def test_square_mounting_recipe(self):
        recipe = json.loads((ROOT / 'parametric/crg-block/crg-block.recipe.json').read_text())
        cuts = [c['params'] for c in recipe['commands'] if c['command'] == 'solid.cylinder']
        self.assertEqual(len(cuts), 6)
        self.assertTrue(all(c['operation'] == 'cut' for c in cuts))
        for command in recipe['commands']:
            if command['command'] != 'config.row': continue
            row = command['params']
            spec = reader.BLOCKS[row['name'].split('|')[0]]
            square = bool(spec['tap_depth'])
            for cut in cuts:
                self.assertFalse(row['values']['suppress:'+cut['name']])
            self.assertEqual(float(row['values']['param:center_pitch_x']), float(spec['C1'] or spec['C']))
            if not square:
                self.assertEqual(float(row['values']['param:hole_depth']), float(spec['H'])-float(spec['H1']))
            if square:
                self.assertLess(float(spec['tap_depth']), float(spec['H'])-float(spec['H1']))
                self.assertLess(float(spec['nominal_M']), float(spec['B']))
                self.assertLess(float(spec['nominal_M']), float(spec['C']))


class CRGIdentityTests(unittest.TestCase):
    def test_ordering_identity_configurations(self):
        import tomllib
        folder = ROOT / 'parametric/crg-block'
        recipe = json.loads((folder / 'crg-block.recipe.json').read_text())
        rows = {c['params']['name']: c['params']['values']
                for c in recipe['commands'] if c['command'] == 'config.row'}
        metadata = tomllib.loads((folder / 'generator.toml').read_text())['rows']
        expected = {model+'|'+preload+'|'+accuracy
                    for model in reader.BLOCKS
                    for preload in ('Z0', 'ZA') for accuracy in ('H', 'P')}
        self.assertEqual(set(rows), expected)
        self.assertEqual(set(metadata), expected)
        for model in reader.BLOCKS:
            base = rows[model+'|ZA|P']
            for preload in ('Z0', 'ZA'):
                for accuracy in ('H', 'P'):
                    identity = model+'|'+preload+'|'+accuracy
                    self.assertEqual(rows[identity], base)
                    part = reader.parse(model+preload+accuracy+'+CS')
                    self.assertEqual((part.model, part.preload, part.accuracy),
                                     (model, preload, accuracy))
                    self.assertEqual(metadata[identity]['page'], reader.BLOCKS[model]['page'])

class EndJigCoverageTests(unittest.TestCase):
    def test_every_size_and_material_has_cited_dimensions(self):
        self.assertEqual(len(reader.END_JIGS), 16)
        for size in reader.RAILS:
            for material in ('plastic', 'metal'):
                row = reader.END_JIGS[size, material]
                self.assertEqual((row['source'], row['page']), ('S186', '186'))
                self.assertEqual(row['HC'], reader.RAILS[size]['HC'])
                self.assertAlmostEqual(float(row['H3']), float(row['HC'])+float(row['H2']))
                self.assertAlmostEqual(float(row['N']), float(row['N1'])+float(row['N2']))

    def test_unmodeled_jig_labels_are_gaps(self):
        from importlib import import_module
        import types
        package = types.ModuleType('crg_jig_test')
        package.__path__ = [str(ROOT / 'src')]
        sys.modules[package.__name__] = package
        check = import_module('crg_jig_test.check')
        from runtime.check import GAP
        for model in reader.BLOCKS:
            rows = check.evaluate(reader.parse(model+'ZAP+CS'), {}).rows
            jig_rows = [r for r in rows if ' end jig ' in r[1]]
            self.assertEqual(len(jig_rows), 16)
            self.assertTrue(all(r[0] == GAP and 'S186' in r[5] for r in jig_rows))
            self.assertEqual({r[1] for r in jig_rows}, {
                f'{material} end jig {label}' for material in ('plastic', 'metal')
                for label in ('H3', 'HC', 'H2', 'N', 'N1', 'N2', 'B', 'B1')})

class CRGInstallationTests(unittest.TestCase):
    def test_printed_installation_limits(self):
        expected = {
            '15': (.5, .5, 3, 4, 4), '20': (.5, .5, 3.5, 5, 5),
            '25': (1, 1, 5, 5, 5.5), '30': (1, 1, 5, 5, 6),
            '35': (1, 1, 6, 6, 6.5), '45': (1, 1, 7, 8, 8),
            '55': (1.5, 1.5, 9, 10, 10), '65': (1.5, 1.5, 10, 10, 12)}
        self.assertEqual(set(reader.INSTALLATION), set(expected))
        for size, values in expected.items():
            row = reader.INSTALLATION[size]
            self.assertEqual(tuple(float(row[k]) for k in
                                   ('r1_max', 'r2_max', 'E1', 'E2', 'H1')), values)
            self.assertEqual((row['source'], row['page'], row['status']),
                             ('S182', '182', 'labelled'))

    def test_installation_checks_do_not_claim_mating_geometry(self):
        import types
        from importlib import import_module
        package = types.ModuleType('crg_installation_test')
        package.__path__ = [str(ROOT / 'src')]
        sys.modules[package.__name__] = package
        check = import_module(package.__name__ + '.check')
        from runtime.check import GAP
        for model, spec in reader.BLOCKS.items():
            part = reader.parse(model + 'ZAP+CS')
            low = [0, -float(spec['W'])/2, float(spec['H1'])]
            high = [float(spec['L']), float(spec['W'])/2, float(spec['H'])]
            measurement = {'bodies': [{'closed': True, 'bbox': {'min': low, 'max': high}}]}
            rows = check.evaluate(part, measurement).rows
            installation = [r for r in rows if r[1].startswith('installation ')]
            self.assertEqual(len(installation), 5)
            self.assertEqual(sum(r[0] == GAP for r in installation), 4)
            clearance = next(r for r in installation if r[1] == 'installation clearance H1')
            self.assertIs(clearance[0], True)
            self.assertIn('S182', clearance[5])
            low[2] += 1
            changed = check.evaluate(part, measurement).rows
            self.assertIs(next(r for r in changed if r[1] == clearance[1])[0], False)
            missing = check.evaluate(part, {}).rows
            self.assertIs(next(r for r in missing if r[1] == clearance[1])[0], False)

class CRGProtectionTests(unittest.TestCase):
    def test_printed_protection_lengths(self):
        expected = {
            '15C': '68 70 70 74.4 72.4 74.4 74.4 78.8',
            '20C': '86 88 88 92.4 90.4 92.4 92.4 96.8',
            '20H': '106 108 108 112.4 110.4 112.4 112.4 116.8',
            '25C': '97.9 101.5 99.9 105.9 102.3 105.9 104.3 110.3',
            '25H': '114.4 118 116.4 122.4 118.8 122.4 120.8 126.8',
            '30C': '109.8 113.4 112.8 118.8 114.6 118.2 117.6 123.6',
            '30H': '131.8 135.4 134.8 140.8 136.6 140.2 139.6 145.6',
            '35C': '124 129.4 127 135 129 134.4 132 140',
            '35H': '151.5 156.9 154.5 162.5 156.5 161.9 159.5 167.5',
            '45C': '153.2 156.4 156.2 164.2 160.4 163.6 163.4 171.4',
            '45H': '187 190.2 190 198 194.2 197.4 197.2 205.2',
            '55C': '183.7 186.9 186.7 194.7 190.9 194.1 193.9 201.9',
            '55H': '232 235.2 235 243 239.2 242.4 242.2 250.2',
            '65C': '232 236 235 245 240.8 244.8 243.8 253.8',
            '65H': '295 299 298 308 303.8 307.8 306.8 316.8'}
        self.assertEqual(len(reader.PROTECTION_LENGTHS), 60)
        for model, values in expected.items():
            actual = []
            for option in ('SS', 'ZZ', 'DD', 'KK'):
                row = reader.PROTECTION_LENGTHS['CRG'+model, option]
                self.assertEqual((row['source'], row['page']), ('S179', '179'))
                actual.extend(float(row[k]) for k in ('L', 'maximum_L'))
            self.assertEqual(actual, list(map(float, values.split())))

    def test_thickness_and_independent_rows(self):
        import types
        from importlib import import_module
        package = types.ModuleType('crg_protection_test')
        package.__path__ = [str(ROOT / 'src')]
        sys.modules[package.__name__] = package
        check = import_module(package.__name__ + '.check')
        expected = [(2.2, 1), (2.2, 1), (2.2, 1), (2.4, 1.5),
                    (2.5, 1.5), (3.6, 1.5), (3.6, 1.5), (4.4, 1.5)]
        for size, pair in zip(reader.RAILS, expected):
            row = reader.PROTECTION_THICKNESS[size]
            self.assertEqual(tuple(float(row[k]) for k in ('t1', 't2')), pair)
            self.assertEqual((row['source'], row['page']), ('S179', '179'))
        for model, spec in reader.BLOCKS.items():
            part = reader.parse(model+'ZAP+CS')
            measurement = {'bodies': [{'closed': True, 'bbox': {
                'min': [0, -float(spec['W'])/2, float(spec['H1'])],
                'max': [float(spec['L']), float(spec['W'])/2, float(spec['H'])]}}]}
            rows = check.evaluate(part, measurement).rows
            nominal = next(r for r in rows if r[1] == 'standard protection nominal L')
            self.assertIs(nominal[0], True, model)
            for name in ('standard protection maximum L', 'dust protection t1', 'dust protection t2'):
                row = next(r for r in rows if r[1] == name)
                self.assertEqual((row[0], row[3]), ('GAP', '-'))
                self.assertIn('S179', row[5])
            measurement['bodies'][0]['bbox']['max'][0] += 1
            rows = check.evaluate(part, measurement).rows
            self.assertIs(next(r for r in rows if r[1] == nominal[1])[0], False)
            rows = check.evaluate(part, {}).rows
            self.assertIs(next(r for r in rows if r[1] == nominal[1])[0], False)

class CRGOrderingTests(unittest.TestCase):
    def test_printed_examples(self):
        request = reader.ordering('CRGW35CCE2R1640EZAPII+KK+CS')
        self.assertEqual((request.kind, request.model, request.blocks, request.length,
                          request.preload, request.accuracy, request.matched_rails,
                          request.protection, request.special_block, request.special_rail),
                         ('assembly', 'CRGW35CC', 2, 1640, 'ZA', 'P', 'II', 'KK', True, True))
        for code, cover in [('CRGR25R1240EP+CS', True), ('CRGR25R1200EP', False)]:
            request = reader.ordering(code)
            self.assertEqual((request.kind, request.size, request.accuracy,
                              request.special_rail, request.cover_strip),
                             ('rail', '25', 'P', True, cover))
        request = reader.ordering('CRGW25CCEZAP+KK+CS')
        self.assertEqual((request.kind, request.special_block, request.protection),
                         ('block', True, 'KK'))

    def test_lengths_and_precision(self):
        for size in reader.RAILS:
            for length in (100, 4000):
                for accuracy in ('H', 'P'):
                    request = reader.ordering(f'CRGR{size}R{length}{accuracy}+CS')
                    self.assertEqual(request.length, length)
            for length in (99, 4001):
                with self.assertRaisesRegex(ValueError, 'p.174'):
                    reader.ordering(f'CRGR{size}R{length}P+CS')
        for preload in ('Z0', 'ZA', 'ZB'):
            for accuracy in ('H', 'P', 'SP', 'UP'):
                request = reader.ordering(f'CRGH20CA2R1000{preload}{accuracy}II+CS')
                self.assertEqual((request.preload, request.accuracy), (preload, accuracy))
        for bad in ('CRGR20R1000SP+CS', 'CRGR20B1000P+CS',
                    'CRGH20CA0R1000ZAPII+CS', 'CRGH20CA2R1000ZAPIIII+CS',
                    'CRGH20CA2R1000ZAPII+SS+CS', 'CRGW20CAZAP+CS'):
            with self.assertRaises(ValueError, msg=bad):
                reader.ordering(bad)

    def test_decoder_does_not_claim_unbuilt_geometry(self):
        for code in ('CRGR20R1000P+CS', 'CRGH20CA2R1000ZBP II+CS'.replace(' ', ''),
                     'CRGW25CCEZAP+KK+CS'):
            reader.ordering(code)
            with self.assertRaises(ValueError):
                reader.parse(code)


class CRGRailLayoutTests(unittest.TestCase):
    def test_all_sizes_retain_both_printed_ends(self):
        # Independent transcription: P, E and one integer-length pattern.
        expected = {'15': (30, 20, 100), '20': (30, 20, 100),
                    '25': (30, 20, 100), '30': (40, 20, 120),
                    '35': (40, 20, 120), '45': (52.5, 22.5, 150),
                    '55': (60, 30, 120), '65': (75, 35, 145)}
        for size, (pitch, end, length) in expected.items():
            with self.subTest(size=size):
                for cover in ('', '+CS'):
                    request = reader.ordering(f'CRGR{size}R{length}P{cover}')
                    layout = reader.standard_rail_layout(request)
                    self.assertEqual((layout.pitch, layout.end), (pitch, end))
                    self.assertEqual(layout.centers[0], end)
                    self.assertEqual(length-layout.centers[-1], end)
                    self.assertTrue(all(b-a == pitch for a, b in
                                        zip(layout.centers, layout.centers[1:])))
                    # Adjacent length remains grammatically valid but must
                    # not silently acquire a made-up symmetric end distance.
                    other = reader.ordering(f'CRGR{size}R{length+1}P{cover}')
                    with self.assertRaisesRegex(ValueError, '2E'):
                        reader.standard_rail_layout(other)

    def test_fractional_pitch_and_request_kind(self):
        layout = reader.standard_rail_layout(reader.ordering('CRGR45R150P+CS'))
        self.assertEqual(layout.centers, (22.5, 75, 127.5))
        with self.assertRaisesRegex(ValueError, 'special rail'):
            reader.standard_rail_layout(reader.ordering('CRGR45R150EP+CS'))
        with self.assertRaisesRegex(ValueError, 'rail or assembly'):
            reader.standard_rail_layout(reader.ordering('CRGH20CAZAP+CS'))
        layout = reader.standard_rail_layout(reader.ordering('CRGH20CA2R100ZAPII+CS'))
        self.assertEqual(layout.centers, (20, 50, 80))

class CRGFieldDiagnosticTests(unittest.TestCase):
    def test_invalid_fields_name_the_broken_rule(self):
        cases = {
            'HG20CAZAP+CS': 'model prefix',
            'CRGH16CAZAP+CS': 'size must',
            'CRGH20CCZAP+CS': 'not tabulated',
            'CRGH20AAZAP+CS': 'load/mounting',
            'CRGH20CAZCP+CS': 'preload code',
            'CRGH20CAZAQ+CS': 'accuracy',
            'CRGH20CAZAP': 'end in',
            'CRGH20CAZAP+SS+CS': 'protection',
            'CRGH20CA0R1000ZAPII+CS': 'blocks per rail',
            'CRGH20CA2B1000ZAPII+CS': 'assembly requires',
            'CRGR20B1000P+CS': 'rail mounting',
            'CRGR20R99P+CS': '100–4000',
            'CRGR20R1000SP+CS': 'accuracy',
        }
        for code, rule in cases.items():
            with self.subTest(code=code):
                with self.assertRaisesRegex(ValueError, rule):
                    reader.ordering(code)

    def test_every_size_and_protection_preserves_ordering_fields(self):
        for model in reader.BLOCKS:
            for protection in ('SS', 'ZZ', 'KK', 'DD'):
                suffix = '' if protection == 'SS' else '+' + protection
                block = reader.ordering(model + 'ZAP' + suffix + '+CS')
                self.assertEqual(block.protection, protection)
                for preload in ('Z0', 'ZA', 'ZB'):
                    for accuracy in ('H', 'P', 'SP', 'UP'):
                        code = model + '2R1000' + preload + accuracy + 'II' + suffix + '+CS'
                        assembly = reader.ordering(code)
                        self.assertEqual((assembly.model, assembly.blocks,
                                          assembly.matched_rails, assembly.protection,
                                          assembly.preload, assembly.accuracy),
                                         (model, 2, 'II', protection, preload, accuracy))


class CRGOptionalProtectionCoverageTests(unittest.TestCase):
    def test_every_optional_printed_length_has_an_unmeasured_gap(self):
        import types
        from importlib import import_module
        package = types.ModuleType('crg_optional_coverage')
        package.__path__ = [str(ROOT / 'src')]
        sys.modules[package.__name__] = package
        check = import_module(package.__name__ + '.check')
        from runtime.check import GAP
        for model, spec in reader.BLOCKS.items():
            rows = check.evaluate(reader.parse(model + 'ZAP+CS'), {}).rows
            for option in ('ZZ', 'DD', 'KK'):
                published = reader.PROTECTION_LENGTHS[
                    'CRG' + spec['size'] + model[-2], option]
                for label in ('L', 'maximum_L'):
                    matching = [r for r in rows if r[1] == option + ' protection ' + label]
                    self.assertEqual(len(matching), 1, (model, option, label))
                    row = matching[0]
                    self.assertEqual(row[0], GAP)
                    self.assertEqual(row[2], f"{float(published[label]):.4g}")
                    self.assertEqual(row[3], '-')
                    self.assertIn(published['source'], row[5])
                    self.assertIn('printed p.' + published['page'], row[5])
                    self.assertIn('2-10-17', row[5])

class CRGRailMeasurementTests(unittest.TestCase):
    def test_every_size_and_measurement_mutations(self):
        import types
        from copy import deepcopy
        from importlib import import_module
        package = types.ModuleType('crg_rail_measurement')
        package.__path__ = [str(ROOT / 'src')]
        sys.modules[package.__name__] = package
        check = import_module(package.__name__ + '.rail_check')
        lengths = dict(zip(reader.RAILS, (100, 100, 100, 120, 120, 150, 120, 145)))
        for size, length in lengths.items():
            request = reader.ordering(f'CRGR{size}R{length}P')
            spec = reader.RAILS[size]
            width, height = float(spec['WR']), float(spec['HR'])
            layout = reader.standard_rail_layout(request)
            measurement = {'bodies': [{'closed': True, 'bbox': {
                'min': [0, -width/2, 0], 'max': [length, width/2, height]}}]}
            faces = [{'cylinder': {'radius': float(spec[label])/2,
                      'axis': [0, 0, 1], 'origin': [x, 0, height]}}
                     for label in ('d', 'D') for x in layout.centers]
            depths = [float(spec['h'])]*len(layout.centers)
            def fails(m=measurement, f=faces, d=depths):
                return any(row[0] is False for row in check.evaluate(request, m, f, d).rows)
            self.assertFalse(fails(), size)
            self.assertTrue(fails({}))
            self.assertTrue(fails(f=faces[:-1]))
            self.assertTrue(fails(d=[]))
            bad = depths.copy()
            bad[0] += 1
            self.assertTrue(fails(d=bad))
            for key, delta in (('radius', 1), ('origin', [1, 0, height]),
                               ('axis', [.01, 0, 1])):
                changed = deepcopy(faces)
                if key == 'radius':
                    changed[0]['cylinder'][key] += delta
                else:
                    changed[0]['cylinder'][key] = delta
                self.assertTrue(fails(f=changed), (size, key))
            split = deepcopy(faces)
            for face in split:
                face['cylinder']['axis'] = [0, 0, -1]
                face['cylinder']['origin'][2] += 10
            self.assertFalse(fails(f=faces+split))
            for axis in range(3):
                changed = deepcopy(measurement)
                for bound in ('min', 'max'):
                    changed['bodies'][0]['bbox'][bound][axis] += 1
                self.assertTrue(fails(m=changed), (size, axis))
            gaps = [row for row in check.evaluate(request, measurement, faces, depths).rows
                    if row[0] == 'GAP']
            self.assertEqual({row[1] for row in gaps}, {'HC', 'rail mass kg/m'})
            self.assertTrue(all(row[3] == '-' and 'S183' in row[5] for row in gaps))

class CRGRefusedFamilySamplesTests(unittest.TestCase):
    def test_every_size_has_decodable_but_unbuilt_family_samples(self):
        samples = set((ROOT / 'codes.txt').read_text().splitlines())
        for size in reader.RAILS:
            codes = [f'CRGR{size}R1000P+CS',
                     f'CRGH{size}CA2R1000ZAPII+CS']
            codes.extend(f'CRGH{size}CAZAP+{option}+CS'
                         for option in ('ZZ', 'DD', 'KK'))
            for code in codes:
                with self.subTest(code=code):
                    self.assertIn('!' + code, samples)
                    reader.ordering(code)
                    with self.assertRaises(ValueError):
                        reader.parse(code)

class CRGMatchedRailCountTests(unittest.TestCase):
    def test_matched_count_is_required_for_every_tabulated_model(self):
        for model in reader.BLOCKS:
            for preload in ('Z0', 'ZA', 'ZB'):
                for accuracy in ('H', 'P', 'SP', 'UP'):
                    prefix = f'{model}2R1000{preload}{accuracy}'
                    with self.subTest(prefix=prefix):
                        with self.assertRaisesRegex(ValueError, 'p.173: matched rail count is required'):
                            reader.ordering(prefix + '+CS')
                        for count in ('I', 'II', 'IV', 'IX', 'XL', 'XC', 'CD', 'CM'):
                            request = reader.ordering(prefix + count + '+CS')
                            self.assertEqual(request.matched_rails, count)
                            self.assertEqual(request.kind, 'assembly')

    def test_noncanonical_counts_are_not_silently_normalized(self):
        for count in ('IIII', 'VV', 'IIV', 'VX', 'IC', 'XM', 'IL', 'DD', 'MCMC'):
            with self.subTest(count=count):
                with self.assertRaisesRegex(ValueError, 'canonical positive Roman numerals'):
                    reader.ordering('CRGH20CA2R1000ZAP' + count + '+CS')

    def test_interchangeable_blocks_do_not_have_a_matched_count(self):
        for count in ('I', 'II', 'IV'):
            with self.assertRaises(ValueError):
                reader.ordering('CRGH20CAZAP' + count + '+CS')

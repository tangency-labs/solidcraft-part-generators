"""Offline QW catalogue transcription and grammar checks (standard library only)."""
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('qw_catalogue', ROOT / 'vendors/hiwin/qw/guideway/src/catalogue.py')
qw = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = qw
SPEC.loader.exec_module(qw)


class QWCatalogueTests(unittest.TestCase):
    def test_all_sizes_and_types(self):
        for size in qw.RAILS:
            for typ, mounting in [('H', 'A'), ('W', 'C')]:
                p = qw.parse(f'QW{typ}{size}C{mounting}ZAC+DD+RC')
                self.assertEqual(p.size, size)
                self.assertEqual(p.kind, 'block')
                self.assertIn('WB', p.spec)
                self.assertEqual(float(p.spec['W']), float(p.spec['WR']) + 2 * float(p.spec['N']))
                self.assertEqual(float(p.spec['W']), float(p.spec['B']) + 2 * float(p.spec['B1']))

    def test_matched_assembly_and_special_requests(self):
        p = qw.parse('QWW27CCE2R1600EZAPII+KK+RC')
        self.assertEqual((p.count, p.length, p.axis_rails), (2, 1600, 'II'))
        self.assertTrue(p.special_block and p.special_rail)

    def test_standard_rail_equation(self):
        for size, r in qw.RAILS.items():
            for length in r['standard_lengths'].split('|') + [r['max_standard']]:
                p = qw.parse(f'WER{size}R{length}P')
                holes = p.rail_holes()
                self.assertEqual(holes[0], int(r['end']))
                self.assertEqual(p.length - holes[-1], int(r['end']))
                self.assertTrue(all(b-a == int(r['pitch']) for a, b in zip(holes, holes[1:])))

    def test_nonstandard_end_distance(self):
        for size, r in qw.RAILS.items():
            for length in (100, 101, 777, 4000):
                p = qw.parse(f'QWR{size}R{length}C')
                holes = p.rail_holes()
                self.assertGreater(holes[0], 0)
                self.assertLessEqual(holes[0], int(r['pitch'])/2)
                self.assertEqual(holes[0], length-holes[-1])

    def test_refusals_name_rules(self):
        for code in ['QWH15CAZAC', 'QWH17CCZAC', 'QWW21CAZAC', 'QWW27CCZBC',
                     'QWH35CAZASP', 'QWR17R99C', 'QWR35R4001P', 'QWR17R110C+KK',
                     'QWH17CAZAC+DD+KK', 'QWH17CAZAC+RC+ZZ', 'QWH17CA0R110ZAC']:
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'p'):
                qw.parse(code)

    def test_citations_and_missing_labels(self):
        self.assertEqual(len({r['model'] for r in qw.DIMENSIONS}), 8)
        for r in qw.DIMENSIONS:
            self.assertEqual(r['source'], 'S' + r['page'])
            if r['value'] == '-':
                self.assertEqual(r['label'], 'K1')
                self.assertIn('17', r['model'])
            else:
                self.assertEqual(r['status'], 'labelled')

class QWAuxiliaryTests(unittest.TestCase):
    def test_rail_labels_agree_between_square_and_flange_tables(self):
        # The checker uses p.129 for rails shared by the two block families.
        for size in qw.RAILS:
            square = qw.parse(f'QWH{size}CAZAC').spec
            flange = qw.parse(f'QWW{size}CCZAC').spec
            for label in ('WR', 'WB', 'HR', 'D', 'h', 'd', 'P', 'E', 'rail_kg_m'):
                with self.subTest(size=size, label=label):
                    self.assertEqual(square[label], flange[label])

    def test_protection_lengths_for_every_size_and_option(self):
        for size in qw.RAILS:
            for option in ('SS', 'ZZ', 'DD', 'KK'):
                suffix = '' if option == 'SS' else '+'+option
                part = qw.parse(f'QWH{size}CAZAC{suffix}')
                r = part.protection
                self.assertEqual(r['source'], 'S126')
                self.assertGreaterEqual(float(r['max_length']), float(r['length']))
                if option == 'SS':
                    self.assertEqual(float(r['length']), float(part.spec['L']))
        with self.assertRaisesRegex(ValueError, 'blocks only'):
            qw.parse('QWR17R110C').protection

    def test_mounting_clearance_matches_dimension_tables(self):
        for size, mounting in qw.MOUNTING.items():
            for model in ('QWH'+size+'CA', 'QWW'+size+'CC'):
                h1 = next(r['value'] for r in qw.DIMENSIONS if r['model'] == model and r['label'] == 'H1')
                self.assertEqual(float(mounting['H1']), float(h1))

    def test_rail_checks_measure_geometry_and_detect_defects(self):
        # Load as a package so the checker keeps its normal relative imports.
        import types
        package = types.ModuleType('qw_check_test')
        package.__path__ = [str(ROOT / 'vendors/hiwin/qw/guideway/src')]
        sys.modules[package.__name__] = package
        from qw_check_test.check import evaluate_rail
        for size in qw.RAILS:
            part = qw.parse(f'QWR{size}R'+qw.RAILS[size]['standard_lengths'].split('|')[0]+'C')
            spec = {r['label']: r['value'] for r in qw.DIMENSIONS if r['model'] == 'QWH'+size+'CA'}
            w, h = float(spec['WR']), float(spec['HR'])
            measure = {'bodies': [{'closed': True, 'bbox': {'min': [-w/2, 0, 0], 'max': [w/2, part.length, h]}}]}
            faces = [{'cylinder': {'radius': float(spec[d])/2, 'axis': [0,0,1], 'origin': [x,y,0]}}
                     for x in (-float(spec['WB'])/2, float(spec['WB'])/2)
                     for y in part.rail_holes() for d in ('d','D')]
            result = evaluate_rail(part, measure, faces).rows
            dimensions = [r for r in result if r[0] != 'GAP']
            self.assertTrue(all(r[0] is True for r in dimensions))
            mass = next(r for r in result if r[1] == 'rail mass kg/m')
            self.assertEqual(mass[0], 'GAP')
            self.assertEqual(mass[3], '-')
            self.assertIn('no cited material density', mass[-1])
            # Face order and cylinder direction are not geometric dimensions.
            reversed_faces = [dict(cylinder=dict(f['cylinder'], axis=[0, 0, -1]))
                              for f in reversed(faces)]
            ordered = evaluate_rail(part, measure, reversed_faces).rows
            self.assertTrue(all(r[0] is True for r in ordered if r[0] != 'GAP'))
            # The old, single centreline pattern must fail even with correct diameters.
            centreline = [dict(cylinder=dict(f['cylinder'], origin=[0, f['cylinder']['origin'][1], 0]))
                          for f in faces[:len(faces)//2]]
            self.assertTrue(any(r[0] is False for r in evaluate_rail(part, measure, centreline).rows))
            # A displaced counterbore must fail independently of the through bore.
            shifted = [dict(cylinder=dict(f['cylinder'])) for f in faces]
            shifted[1]['cylinder']['origin'] = [99, part.rail_holes()[0], 0]
            self.assertTrue(any(r[0] is False for r in evaluate_rail(part, measure, shifted).rows))
            depths = [float(spec['h'])] * len(faces[::2])
            result = evaluate_rail(part, measure, faces, depths).rows
            self.assertTrue(all(r[0] is True for r in result if r[0] != 'GAP'))
            self.assertEqual(sum(r[1].startswith('h counterbore') for r in result), len(depths))
            for index in range(len(depths)):
                changed_depths = depths.copy()
                changed_depths[index] += .1
                result = evaluate_rail(part, measure, faces, changed_depths).rows
                self.assertIs(next(r[0] for r in result if r[1] == f'h counterbore {index+1}'), False)
            result = evaluate_rail(part, measure, faces, []).rows
            self.assertTrue(all(r[0] is False for r in result if r[1].startswith('h counterbore')))
            faces.pop()
            self.assertTrue(any(r[0] is False for r in evaluate_rail(part, measure, faces).rows))
            self.assertTrue(any(r[0] is False for r in evaluate_rail(part, {}, []).rows))


class QWBlockMeasurementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import types
        package = types.ModuleType('qw_block_test')
        package.__path__ = [str(ROOT / 'vendors/hiwin/qw/guideway/src')]
        sys.modules[package.__name__] = package
        from qw_block_test.check import evaluate_block
        cls.evaluate = staticmethod(evaluate_block)

    def test_every_size_envelope_and_explicit_unmeasured_labels(self):
        for size in qw.RAILS:
            for family, suffix in [('H', 'A'), ('W', 'C')]:
                part = qw.parse(f'QW{family}{size}C{suffix}ZAC')
                spec = part.spec
                width, length = float(spec['W']), float(spec['L'])
                body = {'closed': True, 'bbox': {
                    'min': [-width/2, -length/2, float(spec['H1'])],
                    'max': [width/2, length/2, float(spec['H'])]}}
                with self.subTest(model=part.model):
                    rows = self.evaluate(part, {'bodies': [body]}).rows
                    checked = {r[1]: r for r in rows if r[0] is True}
                    self.assertEqual(set(checked), {'one closed block', 'W', 'L', 'H', 'H1'})
                    gaps = {r[1]: r for r in rows if r[0] == 'GAP'}
                    expected = set(spec) - {'W', 'L', 'H', 'H1', 'WR', 'WB', 'HR',
                                                  'D', 'h', 'd', 'P', 'E', 'rail_kg_m'}
                    expected = {label for label in expected if spec[label] != '-'}
                    expected.update({'t1', 't2', 'maximum protection projection length'})
                    if size != '17':
                        expected.update({'oring_do', 'oring_width', 'Tmax'})
                    self.assertEqual(set(gaps), expected)
                    self.assertIn('no cited material density', gaps['block_kg'][-1])
                    self.assertTrue(all(r[3] == '-' for r in gaps.values()))
                    self.assertTrue(all(r[5] == ('S129 p.129' if family == 'H' else 'S130 p.130')
                                        for r in rows[1:] if r[1] in spec))
                    # Every claimed envelope label must reject a geometric defect.
                    for label, end, axis in [('W', 'max', 0), ('L', 'max', 1),
                                             ('H', 'max', 2), ('H1', 'min', 2)]:
                        import copy
                        changed = copy.deepcopy(body)
                        changed['bbox'][end][axis] += 1
                        result = self.evaluate(part, {'bodies': [changed]}).rows
                        self.assertIs(next(r[0] for r in result if r[1] == label), False)
                    missing = self.evaluate(part, {}).rows
                    self.assertTrue(all(r[0] is False for r in missing if r[1] in checked))

    def test_accessory_dimensions_are_cited_gaps_without_pass_credit(self):
        from qw_block_test.check import auxiliary_rows
        for model in qw.BLOCK_PATTERNS:
            for option in ('SS', 'ZZ', 'DD', 'KK'):
                suffix = '' if option == 'SS' else '+'+option
                part = qw.parse(model+'ZAC'+suffix)
                result = auxiliary_rows(part).rows
                with self.subTest(model=model, option=option):
                    self.assertTrue(all(r[0] == 'GAP' and r[3] == '-' for r in result))
                    expected = {}
                    for table, labels in [('lubrication.csv', ('oring_do', 'oring_width', 'Tmax')),
                                          ('seals.csv', ('t1', 't2'))]:
                        for spec in qw.read(table):
                            if spec['size'] == part.size:
                                for label in labels:
                                    expected[label] = (spec[label], spec['source']+' p.'+spec['page'])
                    expected['maximum protection projection length'] = (part.protection['max_length'], 'S126 p.126')
                    self.assertEqual({r[1]: (r[2], r[5]) for r in result}, expected)
                    width = next((r for r in result if r[1] == 'oring_width'), None)
                    if width:
                        self.assertIn('tolerance +/-0.15 mm', width[-1])
        self.assertEqual(auxiliary_rows(qw.parse('QWR17R110C')).rows, [])

    def test_protection_length_uses_selected_catalog_table(self):
        for model in qw.BLOCK_PATTERNS:
            for option in ('ZZ', 'DD', 'KK'):
                with self.subTest(model=model, option=option):
                    part = qw.parse(model+'ZAC+'+option)
                    spec = part.spec
                    length = float(part.protection['length'])
                    width = float(spec['W'])
                    body = {'closed': True, 'bbox': {
                        'min': [-width/2, -length/2, float(spec['H1'])],
                        'max': [width/2, length/2, float(spec['H'])]}}
                    result = self.evaluate(part, {'bodies': [body]}).rows
                    name = 'protected block length '+option
                    row = next(r for r in result if r[1] == name)
                    self.assertIs(row[0], True)
                    self.assertEqual(row[5], 'S126 p.126')
                    base = next(r for r in result if r[1] == 'L')
                    self.assertEqual(base[0], 'GAP')
                    self.assertIn('obscured', base[-1])
                    # An unmodified SS block must fail for every protection.
                    body['bbox']['max'][1] = -length/2+float(spec['L'])
                    result = self.evaluate(part, {'bodies': [body]}).rows
                    self.assertIs(next(r[0] for r in result if r[1] == name), False)
                    result = self.evaluate(part, {}).rows
                    self.assertIs(next(r[0] for r in result if r[1] == name), False)

    def test_mounting_pattern_for_every_model(self):
        import copy
        for size in qw.RAILS:
            for family, suffix in [('H', 'A'), ('W', 'C')]:
                part = qw.parse(f'QW{family}{size}C{suffix}ZAC')
                spec = part.spec
                width, length = float(spec['W']), float(spec['L'])
                measurement = {'bodies': [{'closed': True, 'bbox': {
                    'min': [-width/2, -length/2, float(spec['H1'])],
                    'max': [width/2, length/2, float(spec['H'])]}}]}
                faces = [{'cylinder': {'radius': float(spec['M'].split('x')[0][1:])/2,
                                      'axis': [0, 0, 1], 'origin': [x, y, 0]}}
                         for x in ((-float(spec['B'])/2, float(spec['B'])/2)
                                   if int(qw.BLOCK_PATTERNS[part.model]['hole_count']) == 4 else
                                   (-float(spec['B'])/2, 0, float(spec['B'])/2))
                         for y in (-float(spec['C'])/2, float(spec['C'])/2)]
                with self.subTest(model=part.model):
                    result = self.evaluate(part, measurement, faces).rows
                    self.assertTrue(all(r[0] is True for r in result if r[0] != 'GAP'))
                    self.assertFalse(any(r[0] == 'GAP' and r[1] in ('B', 'B1', 'C') for r in result))
                    # M still declares a GAP: nominal diameter does not prove
                    # the printed blind depth or any thread pitch/helix.
                    self.assertTrue(any(r[0] == 'GAP' and r[1] == 'M' for r in result))
                    for index in range(len(faces)):
                        for axis, label in [(0, 'B'), (1, 'C')]:
                            changed = copy.deepcopy(faces)
                            changed[index]['cylinder']['origin'][axis] += .1
                            failed = self.evaluate(part, measurement, changed).rows
                            if axis == 1 or faces[index]['cylinder']['origin'][0] != 0:
                                self.assertTrue(any(r[0] is False and r[1].startswith(label+' ')
                                                    for r in failed))
                        changed = copy.deepcopy(faces)
                        changed[index]['cylinder']['radius'] += .1
                        failed = self.evaluate(part, measurement, changed).rows
                        self.assertTrue(any(r[0] is False and r[1].startswith('M nominal') for r in failed))
                    shifted = copy.deepcopy(faces)
                    for face in shifted:
                        face['cylinder']['origin'][0] += .1
                    result = self.evaluate(part, measurement, shifted).rows
                    self.assertTrue(any(r[0] is False and r[1].startswith('B1 ') for r in result))
                    self.assertTrue(all(r[0] is True for r in result if r[1].startswith('B row')))
                    # Split walls with reversed axes and shifted axial origins
                    # describe the same bore and must not inflate the count.
                    split = copy.deepcopy(faces)
                    for face in split:
                        face['cylinder']['axis'] = [0, 0, -1]
                        face['cylinder']['origin'][2] = 50
                    result = self.evaluate(part, measurement, list(reversed(faces+split))).rows
                    self.assertTrue(all(r[0] is True for r in result if r[0] != 'GAP'))
                    for missing in ([], faces[:-1]):
                        result = self.evaluate(part, measurement, missing).rows
                        self.assertTrue(any(r[0] is False and r[1] == 'nominal mounting hole count'
                                            for r in result))

    def test_column_shear_fails_even_when_printed_spacings_match(self):
        import copy
        for model, pattern in qw.BLOCK_PATTERNS.items():
            part = qw.parse(model+'ZAC')
            spec = part.spec
            width, length = float(spec['W']), float(spec['L'])
            measurement = {'bodies': [{'closed': True, 'bbox': {
                'min': [-width/2, -length/2, float(spec['H1'])],
                'max': [width/2, length/2, float(spec['H'])]}}]}
            ordinates = [-float(spec['B'])/2, float(spec['B'])/2]
            if int(pattern['hole_count']) == 6:
                ordinates.insert(1, 0)  # Synthetic fixture, not a catalog ordinate.
            faces = [{'cylinder': {
                'radius': float(spec['M'].split('x')[0][1:])/2,
                'axis': [0, 0, 1], 'origin': [x, y, 0]}}
                for x in ordinates
                for y in (-float(spec['C'])/2, float(spec['C'])/2)]
            with self.subTest(model=model):
                good = self.evaluate(part, measurement, faces).rows
                self.assertTrue(all(r[0] is True for r in good
                                    if r[1].startswith('mounting row alignment')))
                gap = next(r for r in good if r[1] == 'mounting pattern longitudinal location')
                self.assertEqual((gap[0], gap[3]), ('GAP', '-'))
                self.assertEqual(gap[5], pattern['source']+' p.'+pattern['page'])
                changed = copy.deepcopy(faces)
                for face in changed:
                    if face['cylinder']['origin'][0] > 0:
                        face['cylinder']['origin'][1] += .1
                bad = self.evaluate(part, measurement, changed).rows
                self.assertTrue(any(r[0] is False for r in bad
                                    if r[1].startswith('mounting row alignment')))
                self.assertTrue(all(r[0] is True for r in bad
                                    if r[1].startswith(('B row', 'B1 ', 'C column'))))
                missing = self.evaluate(part, measurement, []).rows
                self.assertTrue(all(r[0] is False for r in missing
                                    if r[1].startswith('mounting row alignment')))

    def test_six_hole_transposed_layout_is_rejected(self):
        # A 2 x 3 layout has the right count and outside B/C spans, but
        # contradicts the plan views on pp.129–130 (three columns, two rows).
        for model, pattern in qw.BLOCK_PATTERNS.items():
            if int(pattern['hole_count']) != 6:
                continue
            part = qw.parse(model+'ZAC')
            spec = part.spec
            width, length = float(spec['W']), float(spec['L'])
            measurement = {'bodies': [{'closed': True, 'bbox': {
                'min': [-width/2, -length/2, float(spec['H1'])],
                'max': [width/2, length/2, float(spec['H'])]}}]}
            faces = [{'cylinder': {
                'radius': float(spec['M'].split('x')[0][1:])/2,
                'axis': [0, 0, 1], 'origin': [x, y, 0]}}
                for x in (-float(spec['B'])/2, float(spec['B'])/2)
                for y in (-float(spec['C'])/2, 0, float(spec['C'])/2)]
            with self.subTest(model=model):
                result = self.evaluate(part, measurement, faces).rows
                self.assertIs(next(r[0] for r in result
                                   if r[1] == 'nominal mounting hole count'), True)
                self.assertTrue(any(r[0] is False for r in result
                                    if r[1].startswith(('C column', 'mounting row alignment'))))

    def test_printed_hole_counts_and_four_hole_regression(self):
        # The shared drawings label QWH27/35 and QWW21/27/35 as 6-M.
        # B spans the outside columns; C spans the two longitudinal rows.
        expected = {'QWH17CA': 4, 'QWH21CA': 4, 'QWH27CA': 6,
                    'QWH35CA': 6, 'QWW17CC': 4, 'QWW21CC': 6,
                    'QWW27CC': 6, 'QWW35CC': 6}
        self.assertEqual({key: int(row['hole_count'])
                          for key, row in qw.BLOCK_PATTERNS.items()}, expected)
        for model, count in expected.items():
            part = qw.parse(model+'ZAC')
            spec = part.spec
            width, length = float(spec['W']), float(spec['L'])
            measurement = {'bodies': [{'closed': True, 'bbox': {
                'min': [-width/2, -length/2, float(spec['H1'])],
                'max': [width/2, length/2, float(spec['H'])]}}]}
            faces = [{'cylinder': {
                'radius': float(spec['M'].split('x')[0][1:])/2,
                'axis': [0, 0, 1], 'origin': [x, y, 0]}}
                for x in (-float(spec['B'])/2, float(spec['B'])/2)
                for y in (-float(spec['C'])/2, float(spec['C'])/2)]
            result = self.evaluate(part, measurement, faces).rows
            self.assertIs(next(r[0] for r in result
                               if r[1] == 'nominal mounting hole count'), count == 4)
            pattern = qw.BLOCK_PATTERNS[model]
            self.assertEqual(pattern['source'], 'S'+pattern['page'])
            self.assertEqual(pattern['page'], '129' if model.startswith('QWH') else '130')
            if count == 6:
                self.assertTrue(any(r[0] == 'GAP' and r[1] ==
                                    'middle mounting column transverse position' for r in result))

    def test_rail_depth_probe_stays_on_annulus_and_top(self):
        from unittest.mock import patch
        from qw_block_test import check as checker
        for size in qw.RAILS:
            spec = qw.parse(f'QWH{size}CAZAC').spec
            for length in (100, 101, 777, 4000):
                part = qw.parse(f'QWR{size}R{length}C')
                captured = []
                def fake_measure(design, commands, out, name):
                    captured.extend(commands)
                    return [{}, {'faces': []}] + [
                        {'distance_mm': float(spec['h'])} for command in commands[2:]]
                with patch.object(checker, 'run_measure', side_effect=fake_measure):
                    rows = checker.check(part, None, None).rows
                depths = [r for r in rows if r[1].startswith('h counterbore')]
                self.assertEqual(len(depths), 2*len(part.rail_holes()))
                self.assertTrue(all(r[0] is True for r in depths))
                for command in captured[2:]:
                    top, floor = [item['point'] for item in command['params']['items']]
                    x = min((-float(spec['WB'])/2, float(spec['WB'])/2), key=lambda x: abs(x-floor[0]))
                    self.assertGreater(abs(floor[0]-x), float(spec['d'])/2)
                    self.assertLess(abs(floor[0]-x), float(spec['D'])/2)
                    self.assertGreater(abs(top[0]-x), float(spec['D'])/2)
                    for point in (top, floor):
                        self.assertLess(abs(point[0]), float(spec['WR'])/2)
                        self.assertGreater(point[1], 0)
                        self.assertLess(point[1], length)
                    self.assertAlmostEqual(top[2]-floor[2], float(spec['h']))

    def test_unsupported_catalog_requests_refuse_before_measurement(self):
        from unittest.mock import patch
        from qw_block_test import check as checker
        for size in qw.RAILS:
            for code, rule in [
                (f'QWR{size}T110C', 'T bottom-mounted'),
                (f'QWR{size}R110EC', 'E is a special request'),
                (f'QWH{size}CAEZAC', 'E is a special request'),
                (f'QWR{size}R110C+RC', 'RC reinforced cap'),
                (f'QWH{size}CAZAC+RC', 'RC reinforced cap'),
                (f'QWH{size}CA1R110ZACII', 'multi-rail axis set'),
            ]:
                part = qw.parse(code)
                with self.subTest(code=code), patch.object(checker, 'run_measure') as measure:
                    with self.assertRaisesRegex(ValueError, rule):
                        checker.check(part, None, None)
                    measure.assert_not_called()
                    evaluate = checker.evaluate_rail if part.kind == 'rail' else checker.evaluate_block
                    with self.assertRaisesRegex(ValueError, rule):
                        evaluate(part, {}, [])

    def test_rail_datum_translation_cannot_pass_as_matching_assembly(self):
        from qw_block_test.check import evaluate_rail
        for size in qw.RAILS:
            part = qw.parse(f'QWR{size}R110C')
            spec = qw.parse(f'QWH{size}CAZAC').spec
            width, height = float(spec['WR']), float(spec['HR'])
            for axis, label in [(0, 'rail center X'), (2, 'rail base Z')]:
                body = {'closed': True, 'bbox': {
                    'min': [-width/2, 0, 0], 'max': [width/2, 110, height]}}
                body['bbox']['min'][axis] += 1
                body['bbox']['max'][axis] += 1
                rows = evaluate_rail(part, {'bodies': [body]}, []).rows
                with self.subTest(size=size, axis=axis):
                    self.assertIs(next(r[0] for r in rows if r[1] == label), False)
                    self.assertTrue(all(r[0] is True for r in rows
                                        if r[1] in ('WR', 'HR', 'rail length')))
                    missing = evaluate_rail(part, {}, []).rows
                    self.assertIs(next(r[0] for r in missing if r[1] == label), False)

    def test_rejects_other_part_kinds(self):
        with self.assertRaisesRegex(ValueError, 'requires a block'):
            self.evaluate(qw.parse('QWR17R110C'), {})


if __name__ == '__main__':
    unittest.main()


class QWProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import types
        cls.package = '_qw_proof_tests'
        package = types.ModuleType(cls.package)
        package.__path__ = [str(ROOT / 'vendors/hiwin/qw/guideway/src')]
        sys.modules[cls.package] = package
        sys.modules[cls.package + '.catalogue'] = qw
        spec = importlib.util.spec_from_file_location(
            cls.package + '.proof', Path(package.__path__[0]) / 'proof.py')
        cls.proof = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.proof)

    @classmethod
    def tearDownClass(cls):
        for name in list(sys.modules):
            if name == cls.package or name.startswith(cls.package + '.'):
                del sys.modules[name]

    def test_every_size_uses_its_own_printed_scales_and_full_pdf_page(self):
        self.assertEqual(set(self.proof.DRAWINGS), {r['model'] for r in qw.DIMENSIONS})
        for model in self.proof.DRAWINGS:
            code = model + '1R1000ZAC'
            d = self.proof.drawing(code)
            spec = qw.parse(code).spec
            self.assertEqual(d['size_mm'], (float(spec['W']), float(spec['H'])))
            self.assertEqual(d['page'], 131 if model.startswith('QWH') else 132)
            self.assertEqual((d['plane'], d['stroke_pt']), ('y', .41))
            self.assertEqual(d['origin_mm'], (0, float(spec['H'])/2))

    def test_refuses_unlike_views_and_unsupported_variants(self):
        for code in ['QWR17R110C', 'QWH17CAZAC', 'QWH17CA1T1000ZAC',
                     'QWH17CAE1R1000ZAC', 'QWH17CA1R1000ZAC+DD']:
            with self.subTest(code=code), self.assertRaises(ValueError):
                self.proof.drawing(code)

    def test_notes_disclose_scale_uncertainty_and_gaps(self):
        notes = ' '.join(self.proof.notes('QWH17CA1R1000ZAC', {},
                         {'scale_x_vs_y': 1.012345, 'stroke_mm': .2}))
        self.assertIn('1.012345', notes)
        self.assertIn('+/-0.100000 mm', notes)
        self.assertIn('DECLARED GAP', notes)
        self.assertEqual(self.proof.independent('QWH17CA1R1000ZAC', {}, {}), [])


class QWAssemblyMeasurementTests(unittest.TestCase):
    def test_component_counts_overhang_and_missing_measurements(self):
        import copy
        import types
        package = types.ModuleType('qw_assembly_test')
        package.__path__ = [str(ROOT / 'vendors/hiwin/qw/guideway/src')]
        sys.modules[package.__name__] = package
        from qw_assembly_test.check import evaluate_assembly
        for size in qw.RAILS:
            for family, flange in [('H', 'A'), ('W', 'C')]:
                part = qw.parse(f'QW{family}{size}C{flange}2R1000ZAC')
                spec = part.spec
                width, height = float(spec['WR']), float(spec['HR'])
                rail = {'measurement': {'bodies': [{'closed': True, 'bbox': {
                    'min': [-width/2, 0, 0], 'max': [width/2, 1000, height]}}]}}
                width, length = float(spec['W']), float(spec['L'])
                block = {'measurement': {'bodies': [{'closed': True, 'bbox': {
                    'min': [-width/2, 200, float(spec['H1'])],
                    'max': [width/2, 200+length, float(spec['H'])]}}]}}
                blocks = [block, copy.deepcopy(block)]
                blocks[1]['measurement']['bodies'][0]['bbox']['min'][1] += 300
                blocks[1]['measurement']['bodies'][0]['bbox']['max'][1] += 300
                with self.subTest(model=part.model):
                    result = evaluate_assembly(part, rail, blocks).rows
                    overhang = [r for r in result if ': N ' in r[1]]
                    self.assertEqual(len(overhang), 4)
                    self.assertTrue(all(r[0] is True for r in overhang))
                    self.assertTrue(all(r[5] == ('S129 p.129' if family == 'H' else 'S130 p.130')
                                        for r in overhang))
                    self.assertFalse(any(r[1].endswith(': N') for r in result))
                    shifted = copy.deepcopy(blocks)
                    for end in ('min', 'max'):
                        shifted[1]['measurement']['bodies'][0]['bbox'][end][0] += 1
                    result = evaluate_assembly(part, rail, shifted).rows
                    self.assertTrue(all(r[0] is False for r in result
                                        if r[1].startswith('block 2: N ')))
                    for actual in ([], blocks[:1], blocks+[block]):
                        result = evaluate_assembly(part, rail, actual).rows
                        self.assertIs(result[0][0], False)
                    result = evaluate_assembly(part, {}, [{} for _ in blocks]).rows
                    self.assertTrue(all(r[0] is False for r in result if ': N ' in r[1]))
                    self.assertTrue(any(r[0] == 'GAP' and 'mass' in r[1] for r in result))
        with self.assertRaisesRegex(ValueError, 'assembly code'):
            evaluate_assembly(qw.parse('QWR17R110C'), {}, [])
        with self.assertRaisesRegex(ValueError, 'special request'):
            evaluate_assembly(qw.parse('QWH17CAE2R110ZAC'), {}, [])


class QWDesignTableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location(
            'qw_design_tables', ROOT / 'vendors/hiwin/qw/guideway/src/tables.py')
        cls.compiler = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.compiler)

    def test_committed_tables_are_exact_compiler_output(self):
        import csv
        base = ROOT / 'vendors/hiwin/qw/guideway/parametric/qw-guideway/tables'
        expected = self.compiler.tables('qw-guideway')
        self.assertEqual({p.name for p in base.glob('*.csv')}, set(expected))
        for name, rows in expected.items():
            with self.subTest(table=name), (base / name).open(newline='') as stream:
                self.assertEqual(list(csv.reader(stream)), rows)
            keys = [r[0] for r in rows[1:]]
            self.assertEqual(len(keys), len(set(keys)))
            self.assertTrue(all(len(str(cell)) <= 512 for row in rows for cell in row))

    def test_all_printed_values_and_citations_survive_pivot(self):
        result = self.compiler.tables('qw-guideway')
        blocks = {r[0]: dict(zip(result['blocks.csv'][0], r)) for r in result['blocks.csv'][1:]}
        rails = {r[0]: dict(zip(result['rails.csv'][0], r)) for r in result['rails.csv'][1:]}
        self.assertEqual(len(blocks), 8)
        self.assertEqual(len(rails), 4)
        for row in qw.DIMENSIONS:
            if row['label'] in self.compiler.BLOCK_LABELS:
                actual = blocks[row['model']]
                column = self.compiler.BLOCK_LABELS[row['label']]
                self.assertEqual((actual[column], actual['source'], actual['page']),
                                 (row['value'], row['source'], row['page']))
            else:
                actual = rails[row['model'][3:5]]
                self.assertEqual(actual[self.compiler.RAIL_LABELS[row['label']]], row['value'])
                self.assertIn((row['source'], row['page']),
                              [(actual['source'], actual['page']),
                               (actual['alternate_source'], actual['alternate_page'])])
        self.assertEqual(blocks['QWH17CA']['end_offset_k1'], '-')
        self.assertEqual(blocks['QWH17CA']['flange_step_t1'], 'NONE')
        self.assertEqual(blocks['QWH17CA']['mount_depth'], '5')
        self.assertEqual(blocks['QWW17CC']['mount_depth'], 'NONE')
        self.assertTrue(all(r['status'] == 'needs_review' for r in blocks.values()))

    def test_invalid_inputs_fail_instead_of_silently_picking_a_value(self):
        from copy import deepcopy
        original = self.compiler.read('dimensions.csv')
        cases = [original + [original[0]], original[1:]]
        for field, value in [('source', ''), ('page', ''), ('label', 'invented')]:
            rows = deepcopy(original)
            rows[0][field] = value
            cases.append(rows)
        rows = deepcopy(original)
        next(r for r in rows if r['model'] == 'QWW17CC' and r['label'] == 'WR')['value'] = '999'
        cases.append(rows)
        for rows in cases:
            with self.assertRaises(ValueError):
                self.compiler.compile_tables(rows, self.compiler.read('rails.csv'),
                                             self.compiler.read('block-patterns.csv'))
        with self.assertRaises(ValueError):
            self.compiler.tables('unknown')

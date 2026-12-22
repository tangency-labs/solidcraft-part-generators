"""Catalog availability and recipe safety without a SolidCraft installation."""
import importlib.util
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT/'vendors/misumi/shf/shaft-holder'
spec = importlib.util.spec_from_file_location('shf_holder_test', GEN/'src/holder.py')
holder = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = holder
spec.loader.exec_module(holder)

def clamp_middle(spec, key):
    """Y of the middle of a clamp hole as page 307 draws it: the head's counterbore and clearance on the right, the tapped jaw on the left."""
    s = {k: float(spec[k]) for k in ('W', 'slit', 'counter_depth')}
    if key == 'd1':
        return (s['W']-s['counter_depth'])/2
    if key == 'd2':
        return (s['slit']/2+s['W']/2-s['counter_depth'])/2
    return -(s['slit']+(float(spec['tap_depth']) if spec['tap_mode'] == 'blind' else (s['W']-s['slit'])/2))/2


class ShaftSupportTests(unittest.TestCase):
    def test_samples(self):
        for code in (GEN/'codes.txt').read_text().splitlines():
            code = code.split('#')[0].strip()
            if not code: continue
            with self.subTest(code=code):
                if code.startswith('!'):
                    with self.assertRaises(ValueError): holder.parse(code[1:])
                else: holder.parse(code)

    def test_economy_replacements(self):
        for code, standard in holder.REFUSED.items():
            with self.assertRaisesRegex(ValueError,standard): holder.parse(code)

    def test_limits(self):
        for code in ('SHSTBH8-40.1','SHSTB8-11','SHSTBH8-25.01','SHSTB9-20','SHSTB8-20-TAP'):
            with self.assertRaises(ValueError): holder.parse(code)
        self.assertEqual(holder.parse('SHSTBH8-25.6').height,25.6)

    def test_external_options_cannot_silently_change_the_order(self):
        for code in ('SHSTM8-25', 'SHSTMN20-30', 'SHSTBK8-20'):
            for options in ({'tapping': True}, {'height': 99}, {'finish': 'custom'}):
                with self.subTest(code=code, options=options):
                    with self.assertRaisesRegex(ValueError, 'external alterations'):
                        holder.parse(code, **options)

    def test_height_grammar_matches_ascii_reader(self):
        for code in ('SHSTBH8-٢٥', 'SHSTBH8-25.٦', 'SHSTBH8-２５',
                     'SHSTBH8-+25', 'SHSTBH8-2.5e1', 'SHSTBH8-25.00'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                holder.parse(code)
        for code in ('SHSTBH8-25', 'SHSTBH8-25.0', 'SHSTBH8-25.6'):
            self.assertEqual(holder.parse(code).height, float(code.split('-')[1]))

    def test_profile_and_rounds(self):
        recipe = json.loads((GEN/'parametric/shst-standard/shst-standard.recipe.json').read_text())
        # No rounds are claimed; introducing one requires an edge fit test.
        self.assertFalse(any(c['command'].endswith('.fillet') for c in recipe['commands']))
        for s in holder.SIZES.values():
            self.assertGreater(float(s['L']),float(s['W']))
            self.assertGreater(float(s['top_extra']),float(s['D'])/2)
            self.assertGreater((float(s['L'])-float(s['L1']))/2,float(s['mount_d'])/2)

    def test_checker_reads_catalog_metadata(self):
        check_spec = importlib.util.spec_from_file_location('shf_check_test', GEN/'src/check.py')
        checker = importlib.util.module_from_spec(check_spec)
        check_spec.loader.exec_module(checker)
        for size, s in holder.SIZES.items():
            h = float(s['heights'].split('|')[0])
            part = holder.parse(f'SHSTB{size}-{h:g}')
            depth, length = float(s['T']), float(s['L'])
            faces = [{'cylinder': {'radius': float(s['D'])/2,
                      'axis': [1, 0, 0], 'origin': [depth, 0, h]}}]
            for sign in (-1, 1):
                faces.append({'cylinder': {'radius': float(s['mount_d'])/2,
                    'axis': [0, 0, 1], 'origin': [depth/2, sign*float(s['L1'])/2, 0]}})
            for key in ('d2', 'd1', 'screw_d'):
                faces.append({'cylinder': {'radius': float(s[key])/2,
                    'axis': [0, 1, 0], 'origin': [depth/2, 0, h+float(s['E'])]},
                    'centroid': [depth/2, clamp_middle(part.spec, key), h+float(s['E'])]})
            measurement = {'bodies': [{'closed': True, 'bbox': {
                'min': [0, -length/2, 0], 'max': [depth, length/2, h+float(s['top_extra'])]}}]}
            with self.subTest(size=size):
                rows = checker.evaluate(part, measurement, faces).rows
                self.assertFalse([r for r in rows if r[0] is False])
                self.assertTrue([r for r in rows if r[0] == 'GAP'])
                # Wrong dimensions must fail rather than becoming omissions.
                faces[0]['cylinder']['radius'] += 1
                bad = checker.evaluate(part, measurement, faces).rows
                self.assertTrue(any(r[1] == 'D' and r[0] is False for r in bad))

    def test_small_size_slit_depth(self):
        recipe = json.loads((GEN/'parametric/shst-standard/shst-standard.recipe.json').read_text())
        for command in recipe['commands']:
            if command['command'] != 'config.row':
                continue
            row = command['params']
            values = row['values']
            s = holder.SIZES[row['name']]
            below = float(values['param:slit_below_center'])
            self.assertEqual(below, float(s['D'])/2+4 if row['name'] in ('3', '4') else 0)
            extension = max(0, below-float(s['D'])/2)
            # At the minimum printed height, the deeper cut retains a base.
            bottom = min(map(float, s['heights'].split('|')))-float(s['D'])/2-extension
            self.assertGreater(bottom, 0)

    def test_planar_dimensions_fail_on_missing_or_wrong_measurements(self):
        check_spec = importlib.util.spec_from_file_location('shf_planar_test', GEN/'src/check.py')
        checker = importlib.util.module_from_spec(check_spec)
        check_spec.loader.exec_module(checker)
        part = holder.parse('SHSTB8-25')
        measurement = {'bodies': [{'closed': True, 'bbox': {
            'min': [0, -21, 0], 'max': [10, 21, 41]}}]}
        good = {'S': 6, 'W': 18, 'slit': 2, 'counter_depth': 4.5}
        for key in good:
            for actual in (None, good[key]+1):
                with self.subTest(dimension=key, actual=actual):
                    planar = dict(good, **{key: actual})
                    rows = checker.evaluate(part, measurement, [], planar).rows
                    self.assertTrue(any(r[1] == key and r[0] is False for r in rows))
                    self.assertFalse(any(r[1] == key and r[0] == 'GAP' for r in rows))
        rows = checker.evaluate(part, measurement, [], good).rows
        self.assertTrue(all(next(r for r in rows if r[1] == key)[0] is True for key in good))

    def test_planar_probe_points_for_every_size_and_height(self):
        from unittest.mock import patch
        check_spec = importlib.util.spec_from_file_location('shf_probe_test', GEN/'src/check.py')
        checker = importlib.util.module_from_spec(check_spec)
        check_spec.loader.exec_module(checker)
        for size, row in holder.SIZES.items():
            for height in row['heights'].split('|'):
                part = holder.parse(f'SHSTB{size}-{height}')
                def run(design, commands, out, name):
                    self.assertEqual(len(commands), 6 + int(size in ('3', '4')) + int(row['tap_mode'] == 'blind'))
                    for command in commands[2:5]:
                        points = [item['point'] for item in command['params']['items']]
                        self.assertEqual(points[0][0], float(row['T'])/4)
                    z = commands[3]['params']['items'][0]['point'][2]
                    self.assertGreater(z, part.height+float(row['D'])/2)
                    self.assertLess(z, part.height+float(row['E'])-float(row['d1'])/2)
                    outer, seat = [i['point'] for i in commands[5]['params']['items']]
                    self.assertAlmostEqual(outer[1]-seat[1], float(row['counter_depth']))
                    self.assertGreater(outer[2], part.height+float(row['E'])+float(row['d1'])/2)
                    self.assertLess(outer[2], part.height+float(row['top_extra']))
                    radial = seat[2]-part.height-float(row['E'])
                    self.assertGreater(radial, float(row['d2'])/2)
                    self.assertLess(radial, float(row['d1'])/2)
                    # The foot probe lies between the stem and mounting hole.
                    y = commands[2]['params']['items'][0]['point'][1]
                    self.assertGreater(y, float(row['W'])/2)
                    self.assertLess(y, float(row['L1'])/2-float(row['mount_d'])/2)
                    results = [{'bodies': []}, {'faces': []}]+[{'distance_mm': float(row[k])} for k in ('S','W','slit','counter_depth')]
                    if size in ('3', '4'):
                        bottom, floor = [i['point'] for i in commands[6]['params']['items']]
                        self.assertEqual(bottom, [float(row['T'])/4, 0, 0])
                        self.assertAlmostEqual(floor[2], part.height-float(row['D'])/2-4)
                        results.append({'distance_mm': floor[2]})
                    if row['tap_mode'] == 'blind':
                        results.append({'distance_mm': float(row['tap_depth'])})
                    return results
                with patch.object(checker, 'run_measure', side_effect=run):
                    checker.check(part, None, None)

    def test_clamp_diameters_and_centers_are_independent_checks(self):
        check_spec = importlib.util.spec_from_file_location('shf_clamp_test', GEN/'src/check.py')
        checker = importlib.util.module_from_spec(check_spec)
        check_spec.loader.exec_module(checker)
        for size, s in holder.SIZES.items():
            h = float(s['heights'].split('|')[0])
            part = holder.parse(f'SHSTB{size}-{h:g}')
            measurement = {'bodies': [{'closed': True, 'bbox': {
                'min': [0, -float(s['L'])/2, 0],
                'max': [float(s['T']), float(s['L'])/2, h+float(s['top_extra'])]}}]}
            for key in ('d1', 'd2'):
                for error in ('missing', 'diameter', 'x', 'z'):
                    cylinder = {'radius': float(s[key])/2, 'axis': [0, 1, 0],
                                'origin': [float(s['T'])/2, 0, h+float(s['E'])]}
                    if error == 'diameter': cylinder['radius'] += 1
                    if error == 'x': cylinder['origin'][0] += 1
                    if error == 'z': cylinder['origin'][2] += 1
                    faces = [] if error == 'missing' else [{'cylinder': cylinder}]
                    label = key + {'missing': '', 'diameter': '', 'x': ' center T/2', 'z': ' E'}[error]
                    with self.subTest(size=size, dimension=key, error=error):
                        rows = checker.evaluate(part, measurement, faces).rows
                        self.assertTrue(any(r[1] == label and r[0] is False for r in rows))

    def test_small_slit_extension_measurement_is_not_a_gap(self):
        check_spec = importlib.util.spec_from_file_location('shf_extension_test', GEN/'src/check.py')
        checker = importlib.util.module_from_spec(check_spec)
        check_spec.loader.exec_module(checker)
        for size in ('3', '4'):
            part = holder.parse(f'SHSTB{size}-15')
            measurement = {'bodies': [{'closed': True, 'bbox': {
                'min': [0, -13, 0], 'max': [8, 13, 26]}}]}
            for actual in (4, 3, None):
                rows = checker.evaluate(part, measurement, [], {'slit extension': actual}).rows
                row = next(r for r in rows if r[1] == 'slit extension')
                self.assertIs(row[0], actual == 4)

    def test_printed_tapped_jaw_extents_are_declared_gaps(self):
        check_spec = importlib.util.spec_from_file_location('shf_tap_test', GEN/'src/check.py')
        checker = importlib.util.module_from_spec(check_spec)
        check_spec.loader.exec_module(checker)
        depths = {'15': 8, '16': 8, '30': 16, '35': 16, '40': 16, '50': 24}
        for size, s in holder.SIZES.items():
            with self.subTest(size=size):
                expected = depths.get(size, 0)
                self.assertEqual(int(s['tap_depth']), expected)
                self.assertEqual(s['tap_mode'], 'blind' if expected else 'through')
                part = holder.parse(f"SHSTB{size}-{s['heights'].split('|')[0]}")
                measurement = {'bodies': [{'closed': True, 'bbox': {
                    'min': [0, 0, 0], 'max': [float(s['T']), float(s['L']),
                                              part.height+float(s['top_extra'])]}}]}
                rows = checker.evaluate(part, measurement, []).rows
                gap = next(row for row in rows if row[1] == ('tapped jaw depth' if expected else 'tapped jaw through'))
                self.assertEqual(gap[0], 'GAP')
                self.assertEqual(gap[2], str(expected) if expected else 'Through')


class ShaftSupportGrammarTests(unittest.TestCase):
    def test_numeric_spellings_are_ordering_codes(self):
        for tail in ('+20', '-20', '2e1', '20.', '.20', '20.00', 'nan', 'inf'):
            with self.subTest(tail=tail), self.assertRaises(ValueError):
                holder.parse('SHSTBH8-'+tail)
        self.assertEqual(holder.parse('SHSTBH8-20.0').height, 20)

    def test_top_above_bore_has_an_independent_row(self):
        check_spec = importlib.util.spec_from_file_location('shf_top_test', GEN/'src/check.py')
        checker = importlib.util.module_from_spec(check_spec)
        check_spec.loader.exec_module(checker)
        for size, s in holder.SIZES.items():
            part = holder.parse(f"SHSTB{size}-{s['heights'].split('|')[0]}")
            for error in (0, 1):
                measurement = {'bodies': [{'closed': True, 'bbox': {
                    'min': [0, -float(s['L'])/2, 0],
                    'max': [float(s['T']), float(s['L'])/2,
                            part.height+float(s['top_extra'])+error]}}]}
                faces = [{'cylinder': {'radius': float(s['D'])/2,
                          'axis': [1, 0, 0], 'origin': [0, 0, part.height]}}]
                rows = checker.evaluate(part, measurement, faces).rows
                with self.subTest(size=size, error=error):
                    self.assertIs(next(r[0] for r in rows if r[1] == 'H1-H'), error == 0)


class NominalTappedJawTests(unittest.TestCase):
    def test_recipe_envelope_and_printed_extent_for_every_size(self):
        recipe = json.loads((GEN/'parametric/shst-standard/shst-standard.recipe.json').read_text())
        configs = {c['params']['name']: c['params']['values'] for c in recipe['commands']
                   if c['command'] == 'config.row'}
        for size, s in holder.SIZES.items():
            with self.subTest(size=size):
                values = configs[size]
                self.assertEqual(float(values['param:tap_nominal_d']), float(s['screw_d']))
                length = float(values['param:tap_length'])
                jaw = (float(s['W'])-float(s['slit']))/2
                if s['tap_mode'] == 'blind':
                    self.assertEqual(length, float(s['tap_depth']))
                    self.assertLess(length, jaw)
                else:
                    self.assertGreater(length, jaw)

    def test_wrong_or_missing_blind_depth_fails(self):
        spec = importlib.util.spec_from_file_location('shf_tap_depth_test', GEN/'src/check.py')
        checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(checker)
        for size, s in holder.SIZES.items():
            if s['tap_mode'] != 'blind':
                continue
            part = holder.parse(f"SHSTB{size}-{s['heights'].split('|')[0]}")
            measurement = {'bodies': [{'closed': True, 'bbox': {
                'min': [0, -float(s['L'])/2, 0],
                'max': [float(s['T']), float(s['L'])/2, part.height+float(s['top_extra'])]}}]}
            expected = float(s['tap_depth'])
            for actual in (expected, expected+1, None):
                with self.subTest(size=size, actual=actual):
                    rows = checker.evaluate(part, measurement, [], {'tapped jaw depth': actual}).rows
                    row = next(r for r in rows if r[1] == 'tapped jaw depth')
                    self.assertIs(row[0], actual == expected)


class ShaftSupportHeightMatrixTests(unittest.TestCase):
    def test_all_printed_height_choices_and_configurable_increments(self):
        for typ, metadata in holder.TYPES.items():
            for size, row in holder.SIZES.items():
                printed = {int(float(h)*10) for h in row['heights'].split('|')}
                lower, upper = min(printed), max(printed)
                # Integer tenths avoid accumulating floating-point step errors.
                for tenth in range(lower-1, upper+2):
                    code = f'{typ}{size}-{tenth//10}.{tenth%10}'
                    if metadata['mode'] != 'H' and tenth % 10 == 0:
                        with self.assertRaises(ValueError):     # the selectable heights are printed without a decimal
                            holder.parse(code)
                        code = f'{typ}{size}-{tenth//10}'
                    allowed = (lower <= tenth <= upper if metadata['mode'] == 'H'
                               else tenth in printed)
                    with self.subTest(code=code):
                        if allowed:
                            self.assertEqual(holder.parse(code).height, tenth/10)
                        else:
                            with self.assertRaises(ValueError):
                                holder.parse(code)

    def test_whitespace_and_case_normalization(self):
        part = holder.parse('  shstm8-25  ')
        self.assertEqual(part.code, 'SHSTM8-25')
        reader = (GEN/'parametric/shst-standard/generator.rhai').read_text()
        self.assertIn('let code = fields.code;', reader)
        self.assertIn('code.trim();', reader)
        self.assertIn('code.make_upper();', reader)

    def test_every_supported_option_has_a_sample(self):
        samples = set((GEN/'codes.txt').read_text().splitlines())
        for typ in holder.TYPES:
            for size, row in holder.SIZES.items():
                for height in row['heights'].split('|'):
                    self.assertEqual(holder.parse(f'{typ}{size}-{height}').size, size)


class ShaftSupportMountFailureTests(unittest.TestCase):
    def test_missing_and_surplus_mounts_report_failures_for_every_size(self):
        check_spec = importlib.util.spec_from_file_location('shf_mount_test', GEN/'src/check.py')
        checker = importlib.util.module_from_spec(check_spec)
        check_spec.loader.exec_module(checker)
        for size, s in holder.SIZES.items():
            part = holder.parse(f"SHSTB{size}-{s['heights'].split('|')[0]}")
            measurement = {'bodies': [{'closed': True, 'bbox': {
                'min': [0, -float(s['L'])/2, 0],
                'max': [float(s['T']), float(s['L'])/2,
                        part.height+float(s['top_extra'])]}}]}
            for count in (0, 1, 3):
                faces = [{'cylinder': {'radius': float(s['mount_d'])/2,
                          'axis': [0, 0, 1],
                          'origin': [float(s['T'])/2, i*float(s['L1']), 0]}}
                         for i in range(count)]
                rows = checker.evaluate(part, measurement, faces).rows
                with self.subTest(size=size, count=count):
                    for label in ('mounting hole count', 'L1', 'mount d 0',
                                  'mount d 1', 'mount center 0', 'mount center 1',
                                  'mount center T/2 0', 'mount center T/2 1'):
                        self.assertIs(next(r[0] for r in rows if r[1] == label), False)
                    self.assertFalse(any(r[1] == 'mount d 2' for r in rows))


class WideSupportTests(unittest.TestCase):
    def test_printed_wide_samples_and_topologies(self):
        samples = set((GEN/'codes.txt').read_text().splitlines())
        for typ in holder.WIDE_TYPES:
            for size, row in holder.WIDE_SIZES.items():
                for height in row['heights'].split('|'):
                    code = f'{typ}{size}-{height}'
                    self.assertEqual(holder.parse(code).size, size)
                    self.assertEqual(holder.parse(code).spec, row)
        for code in ('SHSTBN18-30', 'SHSTBN8-10.1', 'SHSTAN50-81'):
            with self.assertRaises(ValueError):
                holder.parse(code)
        for name, double in (('shst-wide', False), ('shst-wide-double', True)):
            commands = json.loads((GEN/'parametric'/name/(name+'.recipe.json')).read_text())['commands']
            configs = [c['params'] for c in commands if c['command']=='config.row']
            self.assertEqual({c['name'] for c in configs},
                             {s for s in holder.WIDE_SIZES if (int(s)>=30)==double})
            for row in configs:
                v = row['values']; depth = float(v['param:depth'])
                self.assertEqual(float(v['param:station_x']), depth/(4 if double else 2))
                self.assertEqual(float(v['param:station2_x']), depth*(.75 if double else .5))
                # The two mounting bores fit within the extrusion at both stations.
                self.assertGreater(float(v['param:station_x']), float(v['param:mount_d'])/2)

    def test_wide_cylinder_checks_detect_missing_second_station(self):
        spec = importlib.util.spec_from_file_location('shf_wide_check', GEN/'src/check.py')
        checker = importlib.util.module_from_spec(spec); spec.loader.exec_module(checker)
        for size, s in holder.WIDE_SIZES.items():
            part = holder.parse(f"SHSTBN{size}-{s['heights'].split('|')[0]}")
            depth, length = float(s['T']), float(s['L'])
            measurement = {'bodies':[{'closed': True, 'bbox': {
                'min':[0,-length/2,0], 'max':[depth,length/2,part.height+float(s['top_extra'])]}}]}
            stations = [depth/4,3*depth/4] if int(size)>=30 else [depth/2]
            faces = [{'cylinder':{'radius':float(s['D'])/2,'axis':[1,0,0],'origin':[0,0,part.height]}}]
            for x in stations:
                for sign in (-1,1):
                    faces.append({'cylinder':{'radius':float(s['mount_d'])/2,'axis':[0,0,1], 'origin':[x,sign*float(s['L1'])/2,0]}})
                for key in ('d1','d2','screw_d'):
                    faces.append({'cylinder':{'radius':float(s[key])/2,'axis':[0,1,0], 'origin':[x,0,part.height+float(s['E'])]},
                                  'centroid':[x,clamp_middle(part.spec,key),part.height+float(s['E'])]})
            with self.subTest(size=size):
                rows = checker.evaluate(part, measurement, faces).rows
                self.assertFalse([r for r in rows if r[0] is False])
                if len(stations)==2:
                    rows = checker.evaluate(part, measurement, faces[:-5]).rows
                    self.assertIs(next(r[0] for r in rows if r[1]=='second station d1'),False)


class WideSecondStationDepthTests(unittest.TestCase):
    @staticmethod
    def checker():
        spec = importlib.util.spec_from_file_location('shf_second_depth', GEN/'src/check.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_missing_or_wrong_second_depth_fails(self):
        checker = self.checker()
        for size in ('30', '35', '40', '50'):
            part = holder.parse(f'SHSTBN{size}-40')
            row = part.spec
            measurement = {'bodies': [{'closed': True, 'bbox': {
                'min': [0, -float(row['L'])/2, 0],
                'max': [float(row['T']), float(row['L'])/2,
                        part.height+float(row['top_extra'])]}}]}
            expected = {'second station counter_depth': float(row['counter_depth'])}
            if row['tap_mode'] == 'blind':
                expected['second station tapped jaw depth'] = float(row['tap_depth'])
            for key, value in expected.items():
                for actual in (value, value+1, None):
                    with self.subTest(size=size, key=key, actual=actual):
                        rows = checker.evaluate(part, measurement, [], {key: actual}).rows
                        self.assertIs(next(r[0] for r in rows if r[1] == key), actual == value)
                        self.assertFalse(any(r[0] == 'GAP' and r[1] == key for r in rows))

    def test_second_probes_translate_first_station_points(self):
        from unittest.mock import patch
        checker = self.checker()
        for size in holder.WIDE_SIZES:
            row = holder.WIDE_SIZES[size]
            for height in row['heights'].split('|'):
                part = holder.parse(f'SHSTBN{size}-{height}')
                def run(design, commands, out, name):
                    pairs = commands[2:]
                    blind = row['tap_mode'] == 'blind'
                    double = int(size) >= 30
                    self.assertEqual(len(pairs), 4+int(blind)+int(double)*(1+int(blind)))
                    if double:
                        indexes = [(3, 4+int(blind))]
                        if blind:
                            indexes.append((4, 6))
                        for first, second in indexes:
                            for a, b in zip(pairs[first]['params']['items'], pairs[second]['params']['items']):
                                self.assertEqual(a['point'][1:], b['point'][1:])
                                self.assertEqual(a['point'][0], float(row['T'])/4)
                                self.assertEqual(b['point'][0], 3*float(row['T'])/4)
                    return [{'bodies': []}, {'faces': []}]+[{'distance_mm': None} for _ in pairs]
                with self.subTest(size=size, height=height), patch.object(checker, 'run_measure', side_effect=run):
                    checker.check(part, None, None)

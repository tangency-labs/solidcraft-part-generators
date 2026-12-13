"""Clean-room CG table and ordering-rule regressions; no PDF dependency."""
import importlib.util
import sys
import unittest
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / 'vendors/hiwin/cg/guideway/src/guideway.py'
spec = importlib.util.spec_from_file_location('hiwin_cg_rules', PATH)
cg = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cg
spec.loader.exec_module(cg)


class CGRules(unittest.TestCase):
    def test_published_rows(self):
        self.assertEqual(len(cg.BLOCKS), 42)
        for name, row in cg.BLOCKS.items():
            self.assertEqual(row['source'], 'S'+row['page'])
            self.assertAlmostEqual(float(row['W']), float(row['WR'])+2*float(row['N']))
            self.assertAlmostEqual(float(row['W']), float(row['B'])+2*float(row['B1']))
            self.assertGreater(float(row['D']),float(row['d']))
            self.assertLess(float(row['h']),float(row['HR']))
            self.assertGreater(float(row['L']),float(row['L1']))

    def test_all_blocks(self):
        for model in cg.BLOCKS:
            self.assertEqual(cg.parse(model+'Z0C').model, model)
            self.assertEqual(cg.parse(model+'1R'+('570' if '45' in model else '280')+'ZBP').kind,'assembly')

    def test_rails(self):
        for size in cg.SIZES:
            length=570 if size==45 else 280
            for mounting in ('R','T'):
                p=cg.parse(f'CGR{size}{mounting}{length}P')
                pitch,end,n=cg.rail_pattern(size,p.length)
                self.assertEqual((n-1)*pitch+2*end,length)

    def test_refusals(self):
        for code in ('CGL20CAZ0C','CGH15HAZ0C','CGH25CAZBC','CGH25CAZ0SP','CGR25R281P','CGR25R4060C','CGH25CA0R280Z0C','CGH25CAZ0C+RC','CGR25R280P+DD'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError,'p\\.|pp\\.'):
                cg.parse(code)

    def test_ordering_matrix_for_every_published_block(self):
        for model in cg.BLOCKS:
            for preload in ('Z0', 'ZA'):
                for accuracy in ('C', 'H', 'P'):
                    for option in ('', '+DD'):
                        code = model + preload + accuracy + option
                        with self.subTest(code=code):
                            part = cg.parse(code)
                            self.assertEqual((part.kind, part.model, part.preload, part.accuracy),
                                             ('block', model, preload, accuracy))
            length = 570 if '45' in model else 280
            for mounting in ('R', 'T'):
                for preload in ('Z0', 'ZA', 'ZB'):
                    for accuracy in ('C', 'H', 'P', 'SP', 'UP'):
                        for matched in ('', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX'):
                            code = f'{model}1{mounting}{length}{preload}{accuracy}{matched}'
                            with self.subTest(code=code):
                                part = cg.parse(code)
                                self.assertEqual(part.kind, 'assembly')
                                self.assertEqual(part.matched_set, matched or None)
                                self.assertEqual(part.mounting, mounting)

    def test_decimal_fields_use_ascii_digits_like_the_design_reader(self):
        for code in ('CGR25R٢٨٠C', 'CGR25R２８０C',
                     'CGH25CA١R280Z0C', 'CGH25CA1R٢٨٠Z0C'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'ASCII decimal digits'):
                cg.parse(code)

    def test_all_standard_lengths_and_neighbors(self):
        for size, row in cg.LENGTHS.items():
            pitch, end, maximum = (float(row[k]) for k in ('P', 'E', 'max_length'))
            for length in range(int(2*end), int(maximum)+1, int(pitch)):
                for mounting in ('R', 'T'):
                    code = f'CGR{size}{mounting}{length}C'
                    with self.subTest(code=code):
                        self.assertEqual(cg.parse(code).length, length)
                        for delta in (-1, 1):
                            with self.assertRaisesRegex(ValueError, 'p.144'):
                                cg.parse(f'CGR{size}{mounting}{length+delta}C')


class CGChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('hiwin_cg_check', PATH.with_name('check.py'))
        cls.checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.checker)

    def test_all_printed_block_labels_have_rows(self):
        for model, source in cg.BLOCKS.items():
            part = cg.parse(model+'Z0C')
            requirements = list(self.checker.requirements(part))
            self.assertEqual({name for name, _, _ in requirements},
                             {'block.'+k for k in self.checker.BLOCK_LABELS if source.get(k)})
            self.assertTrue(all('p.'+source['page'] in citation for _, _, citation in requirements))

    def test_missing_measurements_fail_and_mass_is_gap(self):
        from runtime.check import GAP
        for code in ('CGH25CAZ0C', 'CGR25R280P', 'CGW25CC1T280ZAP'):
            part = cg.parse(code)
            rows = self.checker.evaluate(part, {}).rows
            self.assertTrue(all(row[0] is False for row in rows if row[0] != GAP))
            self.assertEqual(sum(row[0] == GAP for row in rows), 2 if part.kind == 'assembly' else 1)

    def test_supplied_measurement_changes_result(self):
        part = cg.parse('CGH25CAZ0C')
        rows = self.checker.evaluate(part, {'block.W': -1}).rows
        width = next(row for row in rows if row[1] == 'block.W')
        self.assertIs(width[0], False)
        self.assertEqual(width[3], '-1.0000')

    def test_double_seal_lengths_use_accessory_table(self):
        expected = {15: (63.8, None), 20: (80.5, 96.5),
                    25: (89, 106.4), 30: (103.8, 126.3),
                    35: (117.8, 142.2), 45: (145.6, 182)}
        for model in cg.BLOCKS:
            part = cg.parse(model+'Z0C+DD')
            length = expected[part.size][model[-2] == 'H']
            requirements = {name: (value, source) for name, value, source
                            in self.checker.requirements(part)}
            self.assertEqual(requirements['block.L'], (length, 'S141 p.141'))
            rows = self.checker.evaluate(part, {'block.L': float(cg.BLOCKS[model]['L'])}).rows
            self.assertIs(next(r for r in rows if r[1] == 'block.L')[0], False)
            rows = self.checker.evaluate(part, {'block.L': length}).rows
            self.assertIs(next(r for r in rows if r[1] == 'block.L')[0], True)

    def test_seal_table_standard_lengths_match_all_block_families(self):
        for model, row in cg.BLOCKS.items():
            part = cg.parse(model+'Z0C')
            seal = self.checker.SEALS[f'CG{part.size}{model[-2]}']
            self.assertEqual(float(seal['SS']), float(row['L']))
            self.assertEqual(seal['source'], 'S141')
            self.assertEqual(seal['page'], '141')

    def test_standard_bolt_caps_every_size_and_applicability(self):
        expected = {15: (7.65, 1.1), 20: (9.65, 2.5), 25: (11.15, 2.5),
                    30: (14.20, 3.5), 35: (14.20, 3.5), 45: (20.25, 4.5)}
        for size, dimensions in expected.items():
            length = 570 if size == 45 else 280
            for prefix in (f'CGR{size}R{length}C', f'CGH{size}CA1R{length}Z0C'):
                with self.subTest(code=prefix):
                    part = cg.parse(prefix)
                    specs = {n: (v, s) for n, v, s in self.checker.requirements(part)}
                    for label, value in zip(('D', 'H'), dimensions):
                        self.assertEqual(specs['bolt_cap.'+label], (value, 'S141 p.141'))
                    rows = [r for r in self.checker.evaluate(part, {}).rows
                            if r[1].startswith('bolt_cap.')]
                    self.assertEqual(len(rows), 2)
                    self.assertTrue(all(r[0] is False for r in rows))
            for code in (f'CGH{size}CAZ0C', f'CGR{size}T{length}C',
                         f'CGR{size}R{length}C+CS', f'CGR{size}R{length}C+RC'):
                self.assertFalse(any(n.startswith('bolt_cap.') for n, _, _
                                     in self.checker.requirements(cg.parse(code))))

    def test_bottom_rail_uses_page_149(self):
        part = cg.parse('CGR25T280P')
        specs = {name: (value, source) for name, value, source in self.checker.requirements(part)}
        self.assertEqual(specs['rail.depth'], (12, 'S149 p.149'))
        self.assertNotIn('rail.D', specs)

    def test_length_maxima_and_unknown_size(self):
        for size, maximum in ((15,4000),(20,4000),(25,4000),(30,3960),(35,3960),(45,3930)):
            cg.rail_pattern(size, maximum)
            with self.assertRaises(ValueError):
                cg.rail_pattern(size, maximum+float(cg.LENGTHS[size]['P']))
        with self.assertRaisesRegex(ValueError, 'p.144'):
            cg.rail_pattern(12, 280)

    def test_matched_set_is_preserved(self):
        part = cg.parse('CGH25CA2R280ZAPII+CS')
        self.assertEqual(part.matched_set, 'II')
        self.assertEqual(part.options, ('CS',))
        self.assertEqual(part.count, 2)

    def test_special_parts_explain_drawing_requirement(self):
        for code in ('CGH25CAE2R1600EZAPII+DD+CS', 'CGH25CAEZAP+DD', 'CGR25R1200EP+CS'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'special E.*drawing'):
                cg.parse(code)


class CGRailMeasurements(unittest.TestCase):
    setUpClass = classmethod(CGChecks.setUpClass.__func__)

    def fixture(self, mounting='R'):
        # Independent synthetic body: translated from the origin; five holes.
        body = {'bodies': [{'closed': True, 'bbox': {
            'min': [10, 100, 4], 'max': [33, 380, 28.25]}}]}
        faces = []
        for y in (120, 180, 240, 300, 360):
            for radius in ((3, 5.5) if mounting == 'R' else (3,)):
                faces.append({'cylinder': {'radius': radius,
                              'origin': [21.5, y, 10], 'axis': [0, 0, -1]}})
        return body, faces

    def test_extracts_translated_body_without_design_tables(self):
        body, faces = self.fixture()
        measured, stations = self.checker.rail_measurements(body, faces, 'R')
        self.assertEqual(measured, {'rail.WR': 23, 'rail.HR': 24.25,
                         'rail.L': 280, 'rail.d': 6, 'rail.D': 11,
                         'rail.E': 20, 'rail.P': 60})
        self.assertEqual(stations, [(20, 0), (80, 0), (140, 0), (200, 0), (260, 0)])

    def test_each_station_detects_missing_and_displaced_holes(self):
        part = cg.parse('CGR25R280P')
        for fault in ('missing', 'displaced', 'counterbore', 'diameter', 'off_axis'):
            with self.subTest(fault=fault):
                body, faces = self.fixture()
                if fault == 'missing':
                    del faces[4:6]
                elif fault == 'displaced':
                    faces[4]['cylinder']['origin'][1] += 1
                elif fault == 'counterbore':
                    faces[5]['cylinder']['origin'][1] += 1
                elif fault == 'diameter':
                    faces[4]['cylinder']['radius'] += .1
                else:
                    faces[4]['cylinder']['origin'][0] += 1
                rows = self.checker.evaluate_rail(part, body, faces).rows
                pattern = [r for r in rows if 'hole ' in r[1] or 'counterbore ' in r[1]
                           or 'station count' in r[1]]
                self.assertTrue(any(r[0] is False for r in pattern))

    def test_split_cylinder_faces_are_deduplicated(self):
        body, faces = self.fixture()
        extra = {'cylinder': {'radius': 3, 'origin': [21.5,120,20], 'axis': [0,0,1]}}
        measured, stations = self.checker.rail_measurements(body, faces+[extra], 'R')
        self.assertEqual(len(stations), 5)
        self.assertEqual(measured['rail.d'], 6)

    def test_depth_and_thread_pitch_never_inferred(self):
        body, faces = self.fixture('T')
        rows = self.checker.evaluate_rail(cg.parse('CGR25T280P'), body, faces).rows
        for name in ('rail.depth', 'rail.thread_pitch'):
            self.assertIs(next(r for r in rows if r[1] == name)[0], False)
        self.assertIs(next(r for r in rows if r[1] == 'rail.thread_d')[0], True)

    def test_missing_or_multiple_bodies_fail(self):
        body, faces = self.fixture()
        for bad in ({}, {'bodies': body['bodies']*2}, {'bodies': [{'closed': False}]}):
            self.assertEqual(self.checker.rail_measurements(bad, faces, 'R'), ({}, []))


class CGRailDepths(unittest.TestCase):
    setUpClass = classmethod(CGChecks.setUpClass.__func__)

    def test_one_station_pitch_is_a_gap_and_missing_axes_still_fail(self):
        from dataclasses import replace
        from runtime.check import GAP
        for size in cg.SIZES:
            for mounting in ('R', 'T'):
                with self.subTest(size=size, mounting=mounting):
                    part, body, faces, edges = self.fixture(size, mounting)
                    row = self.checker.BOTTOM[str(size)]
                    length = 2*float(row['E'])
                    part = replace(part, length=length)
                    body['bodies'][0]['bbox']['max'][1] = 100+length
                    faces = faces[:1 if mounting == 'T' else 2]
                    edges = edges[:2]
                    if mounting == 'R':
                        cylinder = faces[0]['cylinder']
                        x, y, _ = cylinder['origin']
                        bottom = body['bodies'][0]['bbox']['min'][2]
                        edges.extend(self.circle(x, y, z, cylinder['radius'])
                                     for z in (bottom, edges[0]['start'][2]))
                    rows = self.checker.evaluate_rail(part, body, faces, edges).rows
                    pitch = next(r for r in rows if r[1] == 'rail.P')
                    self.assertEqual(pitch[0], GAP)
                    self.assertEqual(pitch[3], '-')
                    self.assertFalse(any(r[0] is False for r in rows
                                         if r[1].startswith('rail.') and r[1] != 'rail.thread_pitch'), rows)
                    broken = self.checker.evaluate_rail(part, body, [], []).rows
                    self.assertIs(next(r for r in broken if r[1] == 'rail.P')[0], False)
                    self.assertIs(next(r for r in broken if r[1] == 'rail mounting station count')[0], False)

    @staticmethod
    def circle(x, y, z, radius):
        import math
        return {'start': [x+radius, y, z], 'mid': [x-radius, y, z],
                'end': [x+radius, y, z], 'length': 2*math.pi*radius}

    def fixture(self, size, mounting):
        row = self.checker.BOTTOM[str(size)] if mounting == 'T' else cg.BLOCKS[f'CGH{size}CA']
        pitch, end = float(row['P']), float(row['E'])
        length = 2*end+2*pitch
        width, height = float(row['WR']), float(row['HR'])
        body = {'bodies': [{'closed': True, 'bbox': {
            'min': [10, 100, 4], 'max': [10+width, 100+length, 4+height]}}]}
        x = 10+width/2
        faces, edges = [], []
        for station in range(3):
            y = 100+end+station*pitch
            radii = [float(row['thread_d'])/2] if mounting == 'T' else [float(row['d'])/2, float(row['D'])/2]
            for radius in radii:
                faces.append({'cylinder': {'radius': radius, 'origin': [x,y,9], 'axis': [0,0,1]}})
            radius = radii[-1]
            levels = (4, 4+float(row['depth'])) if mounting == 'T' else (4+height-float(row['h']), 4+height)
            edges.extend(self.circle(x,y,z,radius) for z in levels)
        part = cg.parse(f'CGR{size}{mounting}{int(length)}P')
        return part, body, faces, edges

    def test_every_size_and_mounting_depth(self):
        for size in cg.SIZES:
            for mounting in ('R', 'T'):
                with self.subTest(size=size, mounting=mounting):
                    part, body, faces, edges = self.fixture(size, mounting)
                    rows = self.checker.evaluate_rail(part, body, faces, edges).rows
                    depth_rows = [r for r in rows if r[1] in ('rail.h', 'rail.depth') or r[1].startswith('rail depth')]
                    self.assertEqual(len(depth_rows), 8)
                    self.assertTrue(all(r[0] is True for r in depth_rows), depth_rows)
                    # Boundary duplication must not create another depth level.
                    self.assertEqual(self.checker.rail_depths(body, faces, edges, mounting),
                                     self.checker.rail_depths(body, faces, edges*2, mounting))

    def test_corrupt_boundary_cannot_pass(self):
        for mounting in ('R', 'T'):
            for fault in ('missing', 'depth', 'axis', 'length', 'tilted', 'extra'):
                with self.subTest(mounting=mounting, fault=fault):
                    part, body, faces, edges = self.fixture(25, mounting)
                    if fault == 'missing':
                        del edges[2]
                    elif fault == 'length':
                        edges[2]['length'] += .1
                    elif fault == 'tilted':
                        edges[2]['mid'][2] += .1
                    elif fault == 'extra':
                        e = edges[2]
                        edges.append(self.circle(21.5,e['start'][1],12,faces[0]['cylinder']['radius'] if mounting == 'T' else 5.5))
                    else:
                        axis = 2 if fault == 'depth' else 0
                        for key in ('start','mid','end'):
                            edges[2][key][axis] += .1
                    rows = self.checker.evaluate_rail(part, body, faces, edges).rows
                    self.assertTrue(any(r[0] is False for r in rows if r[1] == 'rail depth 2'))

    def test_top_rail_bores_must_open_into_counterbores(self):
        import copy
        for size in cg.SIZES:
            part, body, faces, edges = self.fixture(size, 'R')
            bottom = body['bodies'][0]['bbox']['min'][2]
            top = body['bodies'][0]['bbox']['max'][2]
            depth = float(cg.BLOCKS[f'CGH{size}CA']['h'])
            small = min(f['cylinder']['radius'] for f in faces)
            for face in faces:
                cylinder = face['cylinder']
                if cylinder['radius'] == small:
                    x, y, _ = cylinder['origin']
                    edges.extend(self.circle(x, y, z, small) for z in (bottom, top-depth))
            rows = self.checker.evaluate_rail(part, body, faces, edges).rows
            bores = [r for r in rows if r[1].startswith('rail bore ')]
            self.assertEqual(len(bores), 3)
            self.assertTrue(all(r[0] is True for r in bores), bores)
            for fault in ('missing', 'blind', 'disconnected'):
                bad = copy.deepcopy(edges)
                if fault == 'missing':
                    bad.pop()
                else:
                    index = -2 if fault == 'blind' else -1
                    for key in ('start', 'mid', 'end'):
                        bad[index][key][2] += .1
                rows = self.checker.evaluate_rail(part, body, faces, bad).rows
                self.assertIs(next(r for r in rows if r[1] ==
                                   'rail bore 3 opens from bottom to counterbore')[0], False)

    def test_opening_requires_a_unique_coaxial_counterbore(self):
        import copy
        for size in cg.SIZES:
            part, body, faces, edges = self.fixture(size, 'R')
            lo, hi = (body['bodies'][0]['bbox'][k] for k in ('min', 'max'))
            small = min(f['cylinder']['radius'] for f in faces)
            depth = float(cg.BLOCKS[f'CGH{size}CA']['h'])
            for face in faces:
                cylinder = face['cylinder']
                if cylinder['radius'] == small:
                    x, y, _ = cylinder['origin']
                    edges.extend(self.circle(x, y, z, small)
                                 for z in (lo[2], hi[2]-depth))
            for fault in ('displaced', 'missing'):
                bad = copy.deepcopy(faces)
                index = next(i for i, f in enumerate(bad)
                             if f['cylinder']['radius'] > small)
                if fault == 'displaced':
                    bad[index]['cylinder']['origin'][0] += .1
                else:
                    del bad[index]
                with self.subTest(size=size, fault=fault):
                    rows = self.checker.evaluate_rail(part, body, bad, edges).rows
                    self.assertIs(next(r for r in rows if r[1] ==
                                       'rail bore 1 opens from bottom to counterbore')[0], False)

    def test_malformed_boundary_is_unmeasurable(self):
        import copy
        corruptions = [None, [], {}, {'start': 3}, {'length': '1'}]
        _, _, _, edges = self.fixture(25, 'R')
        for field in ('start', 'mid', 'end'):
            for value in (None, 3, [], [1, 2], [1, 2, 3, 4],
                          [True, 0, 0], [float('nan'), 0, 0],
                          [0, float('inf'), 0], ['0', 0, 0]):
                bad = copy.deepcopy(edges[0])
                bad[field] = value
                corruptions.append(bad)
        for value in (None, True, '1', 0, -1, float('nan'), float('inf')):
            bad = copy.deepcopy(edges[0])
            bad['length'] = value
            corruptions.append(bad)
        for bad in corruptions:
            with self.subTest(edge=bad):
                self.assertEqual(self.checker.circular_boundaries([bad]), [])
                for mounting in ('R', 'T'):
                    part, body, faces, boundaries = self.fixture(25, mounting)
                    boundaries[2] = bad
                    rows = self.checker.evaluate_rail(part, body, faces, boundaries).rows
                    self.assertIs(next(r for r in rows if r[1] == 'rail depth 2')[0], False)

    def test_straight_edges_do_not_measure_depth(self):
        part, body, faces, edges = self.fixture(25, 'R')
        for edge in edges:
            edge['end'] = edge['mid'][:]
            edge['length'] /= 3.141592653589793
        self.assertEqual(self.checker.circular_boundaries(edges), [])


class CGBlockMeasurements(unittest.TestCase):
    setUpClass = classmethod(CGChecks.setUpClass.__func__)

    @staticmethod
    def fixture(model):
        row = cg.BLOCKS[model]
        w, length, b, c, diameter = (float(row[k]) for k in ('W', 'L', 'B', 'C', 'M'))
        body = {'bodies': [{'closed': True, 'bbox': {
            'min': [10, 100, 7], 'max': [10+w, 100+length, 50]}}]}
        faces = [{'cylinder': {'radius': diameter/2,
                  'origin': [10+x, 100+y, 9], 'axis': [0, 0, 1]}}
                 for x in ((w-b)/2, (w+b)/2)
                 for y in ((length-c)/2, (length+c)/2)]
        return body, faces

    def test_dd_total_does_not_establish_longitudinal_hole_datum(self):
        from runtime.check import GAP
        body, faces = self.fixture('CGH25CA')
        body['bodies'][0]['bbox']['max'][1] = 189
        rows = self.checker.evaluate_block(cg.parse('CGH25CAZ0C+DD'), body, faces).rows
        self.assertIs(next(r for r in rows if r[1] == 'block.L')[0], True)
        for i in range(1, 5):
            self.assertEqual(next(r for r in rows if r[1] == f'block hole {i} Y')[0], GAP)
        # The transverse datum and measured grid spans remain independent.
        for name in ('block.B', 'block.C', 'block.B1', 'block hole 1 X'):
            self.assertIs(next(r for r in rows if r[1] == name)[0], True)

    def test_every_envelope_and_a_grid(self):
        for model in cg.BLOCKS:
            with self.subTest(model=model):
                body, faces = self.fixture(model)
                rows = self.checker.evaluate_block(cg.parse(model+'Z0C'), body, faces).rows
                names = {'block.W', 'block.L'}
                if model.endswith('A'):
                    names |= {'block.B', 'block.C', 'block.B1', 'block.M'}
                    names |= {f'block hole {i} {label}' for i in range(1, 5)
                              for label in ('X', 'Y', 'diameter')}
                for row in rows:
                    if row[1] in names:
                        self.assertIs(row[0], True, row)
                # H is measured from the rail bottom, never block thickness.
                self.assertIs(next(r for r in rows if r[1] == 'block.H')[0], False)
                if model.endswith('C'):
                    for label in ('B', 'C', 'C1', 'M'):
                        self.assertIs(next(r for r in rows if r[1] == 'block.'+label)[0], False)

    def test_block_height_difference_all_rows_and_translations(self):
        import copy
        for model, spec in cg.BLOCKS.items():
            part = cg.parse(model+'Z0C')
            body, faces = self.fixture(model)
            height = float(spec['H'])-float(spec['H1'])
            for offset in (-150, 0, 207):
                valid = copy.deepcopy(body)
                box = valid['bodies'][0]['bbox']
                box['min'][2] = offset
                box['max'][2] = offset+height
                for fault in (None, 'short', 'tall', 'missing', 'open'):
                    bad = copy.deepcopy(valid)
                    if fault == 'missing':
                        bad['bodies'] = []
                    elif fault == 'open':
                        bad['bodies'][0]['closed'] = False
                    elif fault:
                        bad['bodies'][0]['bbox']['max'][2] += .1 if fault == 'tall' else -.1
                    with self.subTest(model=model, offset=offset, fault=fault):
                        rows = self.checker.evaluate_block(part, bad, faces).rows
                        row = next(r for r in rows if r[1] == 'block height H-H1')
                        self.assertIs(row[0], fault is None)
                        self.assertIn(spec['source']+' p.'+spec['page'], row[5])
                        # A translated thickness must never supply the rail datum.
                        for label in ('block.H', 'block.H1'):
                            self.assertIs(next(r for r in rows if r[1] == label)[0], False)

    def test_six_hole_flanges_every_size(self):
        for model, spec in cg.BLOCKS.items():
            if not model.endswith('C'):
                continue
            with self.subTest(model=model):
                body, faces = self.fixture(model)
                width, length, c1, diameter = (float(spec[k]) for k in ('W', 'L', 'C1', 'M'))
                faces.extend({'cylinder': {'radius': diameter/2,
                              'origin': [10+width/2, 100+y, 9], 'axis': [0, 0, 1]}}
                             for y in ((length-c1)/2, (length+c1)/2))
                part = cg.parse(model+'Z0C')
                rows = self.checker.evaluate_block(part, body, faces).rows
                selected = [r for r in rows if r[1] in
                            {'block.B', 'block.B1', 'block.C', 'block.C1', 'block.M',
                             'block mounting hole count'} or r[1].startswith('block hole ')]
                self.assertEqual(len(selected), 24)
                self.assertTrue(all(r[0] is True for r in selected), selected)
                for defect in ('missing', 'shift', 'diameter', 'extra'):
                    import copy
                    bad = copy.deepcopy(faces)
                    if defect == 'missing':
                        bad.pop()
                    elif defect == 'shift':
                        bad[-1]['cylinder']['origin'][1] += 1
                    elif defect == 'diameter':
                        bad[-1]['cylinder']['radius'] += .2
                    else:
                        bad.append({'cylinder': {'radius': diameter/2,
                                   'origin': [10+width/2, 100+length/2, 9], 'axis': [0, 0, 1]}})
                    failed = self.checker.evaluate_block(part, body, bad).rows
                    self.assertTrue(any(r[0] is False for r in failed if
                                    r[1].startswith('block hole ') or
                                    r[1] == 'block mounting hole count'), defect)

    def test_flange_hole_spans_every_published_cc_hc(self):
        import copy
        for model, spec in cg.BLOCKS.items():
            if not model.endswith('C'):
                continue
            with self.subTest(model=model):
                body, faces = self.fixture(model)
                width, length, c1, diameter = (float(spec[k]) for k in ('W', 'L', 'C1', 'M'))
                faces.extend({'cylinder': {'radius': diameter/2,
                              'origin': [10+width/2, 100+y, 9], 'axis': [0, 0, 1]}}
                             for y in ((length-c1)/2, (length+c1)/2))
                edges = []
                for face in faces[:4]:
                    x, y, _ = face['cylinder']['origin']
                    for z in (50, 50-float(spec['T1'])):
                        edges.append(CGRailDepths.circle(x, y, z, diameter/2))
                part = cg.parse(model+'Z0C')
                rows = self.checker.evaluate_block(part, body, faces, edges).rows
                selected = [r for r in rows if r[1].startswith('block flange ')]
                self.assertEqual(len(selected), 5)
                self.assertTrue(all(r[0] is True for r in selected), selected)
                # A matching nominal diameter or a first matching hole cannot
                # hide an incorrect thickness at another opening.
                for fault in ('missing', 'deep', 'no_top', 'extra_level'):
                    bad = copy.deepcopy(edges)
                    if fault == 'missing':
                        bad.pop()
                    elif fault == 'extra_level':
                        x, y, _ = faces[3]['cylinder']['origin']
                        bad.append(CGRailDepths.circle(x, y, 49, diameter/2))
                    else:
                        edge = bad[-1 if fault == 'deep' else -2]
                        for key in ('start', 'mid', 'end'):
                            edge[key][2] -= .1
                    failed = self.checker.evaluate_block(part, body, faces, bad).rows
                    self.assertTrue(any(r[0] is False for r in failed
                                        if r[1].startswith('block flange opening ')), fault)
                # Thread engagement cannot be inferred from smooth openings.
                for label in ('block.T', 'block.T1'):
                    self.assertIs(next(r for r in rows if r[1] == label)[0], False)

    def test_grid_defects_fail(self):
        for defect in ('missing', 'extra', 'shift_x', 'shift_y', 'diameter', 'tilted'):
            with self.subTest(defect=defect):
                body, faces = self.fixture('CGH25CA')
                if defect == 'missing':
                    faces.pop()
                elif defect == 'extra':
                    faces.append({'cylinder': {'radius': 3, 'origin': [12, 102, 9], 'axis': [0,0,1]}})
                elif defect.startswith('shift'):
                    # Moving the entire grid preserves B/C but breaks placement.
                    for face in faces:
                        face['cylinder']['origin'][0 if defect == 'shift_x' else 1] += 1
                elif defect == 'diameter':
                    faces[0]['cylinder']['radius'] += .2
                else:
                    faces[0]['cylinder']['axis'] = [0, 1, 0]
                rows = self.checker.evaluate_block(cg.parse('CGH25CAZ0C'), body, faces).rows
                self.assertTrue(any(r[0] is False for r in rows
                                    if r[1].startswith('block hole ') or r[1] == 'block mounting hole count'))

    def test_split_walls_and_non_mounting_axes(self):
        body, faces = self.fixture('CGH25CA')
        extra = {'cylinder': dict(faces[0]['cylinder'], axis=[0,0,-1])}
        grease = {'cylinder': {'radius': 2, 'origin': [20,100,30], 'axis': [0,1,0]}}
        self.assertEqual(self.checker.block_measurements(body, faces),
                         self.checker.block_measurements(body, faces+[extra, grease]))

    def test_invalid_bodies_and_component_routing(self):
        body, faces = self.fixture('CGH25CA')
        for bad in ({}, {'bodies': body['bodies']*2}, {'bodies': [{'closed': False}]}):
            self.assertEqual(self.checker.block_measurements(bad, faces), ({}, []))
        with self.assertRaisesRegex(ValueError, 'block-only'):
            self.checker.evaluate_block(cg.parse('CGR25R280P'), body, faces)

    def test_blind_depths_every_labelled_block(self):
        for model, row in cg.BLOCKS.items():
            if not row.get('l'):
                continue
            with self.subTest(model=model):
                body, faces = self.fixture(model)
                edges = []
                for face in faces:
                    x, y, _ = face['cylinder']['origin']
                    for z in (50, 50-float(row['l'])):
                        edges.append(CGRailDepths.circle(x, y, z, face['cylinder']['radius']))
                part = cg.parse(model+'Z0C')
                rows = self.checker.evaluate_block(part, body, faces, edges).rows
                selected = [r for r in rows if r[1] == 'block.l' or r[1].startswith('block blind hole ')]
                self.assertEqual(len(selected), 13)
                self.assertTrue(all(r[0] is True for r in selected), selected)
                edges[-1]['start'][2] += 1
                bad = self.checker.evaluate_block(part, body, faces, edges).rows
                self.assertIs(next(r for r in bad if r[1] == 'block.l')[0], False)
                self.assertTrue(any(r[0] is False for r in bad if r[1].startswith('block blind hole ')))


class CGAssemblyChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('hiwin_cg_assembly_check', PATH.with_name('check.py'))
        cls.checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.checker)

    def assembly(self, model, shift=(0, 0, 0)):
        part = cg.parse(model+'2R'+('570' if '45' in model else '280')+'ZAP')
        r = cg.BLOCKS[model]
        width, height, length = (float(r[k]) for k in ('W', 'H', 'L'))
        wr, hr, h1 = (float(r[k]) for k in ('WR', 'HR', 'H1'))
        def body(lo, hi):
            return {'closed': True, 'bbox': {
                'min': [a+b for a, b in zip(lo, shift)],
                'max': [a+b for a, b in zip(hi, shift)]}}
        rail = body((-wr/2, 0, 0), (wr/2, part.length, hr))
        blocks = [body((-width/2, y, h1), (width/2, y+length, height))
                  for y in (0, part.length-length)]
        return part, {'bodies': [blocks[1], rail, blocks[0]]}

    def datum_rows(self, rows):
        return [r for r in rows.rows if r[1].startswith('assembly ')]

    def test_every_model_and_translation(self):
        for model in cg.BLOCKS:
            for shift in ((0, 0, 0), (123, -321, 87)):
                with self.subTest(model=model, shift=shift):
                    part, measurement = self.assembly(model, shift)
                    rows = self.checker.evaluate_assembly(part, measurement)
                    self.assertTrue(all(r[0] is True for r in self.datum_rows(rows)))
                    # Unsupported dimensions still fail; bounds are not a full proof.
                    self.assertIs(next(r for r in rows.rows if r[1] == 'block.B')[0], False)

    def test_each_block_displacement_fails(self):
        for model in cg.BLOCKS:
            for index in (0, 2):
                for axis in (0, 1, 2):
                    with self.subTest(model=model, index=index, axis=axis):
                        part, measurement = self.assembly(model)
                        body = measurement['bodies'][index]
                        # Move the end block outwards along Y; X/Z alter datums.
                        delta = 1 if index == 0 or axis != 1 else -1
                        for key in ('min', 'max'):
                            body['bbox'][key][axis] += delta
                        rows = self.checker.evaluate_assembly(part, measurement)
                        self.assertTrue(any(r[0] is False for r in self.datum_rows(rows)))

    def test_missing_extra_open_and_ambiguous_bodies_fail(self):
        import copy
        part, original = self.assembly('CGH25CA')
        for defect in ('missing', 'extra', 'open', 'ambiguous', 'nan', 'zero'):
            measurement = copy.deepcopy(original)
            bodies = measurement['bodies']
            if defect == 'missing': bodies.pop()
            if defect == 'extra': bodies.append(copy.deepcopy(bodies[0]))
            if defect == 'open': bodies[0]['closed'] = False
            if defect == 'ambiguous': bodies[0]['bbox']['min'][2] = 0
            if defect == 'nan': bodies[0]['bbox']['max'][0] = float('nan')
            if defect == 'zero': bodies[0]['bbox']['max'][0] = bodies[0]['bbox']['min'][0]
            with self.subTest(defect=defect):
                rows = self.checker.evaluate_assembly(part, measurement)
                self.assertTrue(any(r[0] is False for r in self.datum_rows(rows)))

    def test_overlap_fails(self):
        part, measurement = self.assembly('CGH25CA')
        measurement['bodies'][0]['bbox'] = dict(measurement['bodies'][2]['bbox'])
        rows = self.checker.evaluate_assembly(part, measurement)
        self.assertIs(next(r for r in rows.rows if 'do not overlap' in r[1])[0], False)

    def test_component_codes_are_refused(self):
        for code in ('CGH25CAZ0C', 'CGR25R280P'):
            with self.assertRaisesRegex(ValueError, 'assembly'):
                self.checker.evaluate_assembly(cg.parse(code), {})


class CGInvalidComponentBounds(unittest.TestCase):
    setUpClass = classmethod(CGChecks.setUpClass.__func__)

    def test_invalid_bounds_cannot_supply_dimensions_or_depths(self):
        import copy
        valid = {'closed': True, 'bbox': {'min': [0, 0, 0], 'max': [23, 280, 24.25]}}
        bad = [None, {}, {'closed': True, 'bbox': None}]
        for closed in (False, 1, 'true', None):
            body = copy.deepcopy(valid)
            body['closed'] = closed
            bad.append(body)
        for point in ('min', 'max'):
            for value in (None, [], [0, 1], [0, 1, 2, 3], 'xyz'):
                body = copy.deepcopy(valid)
                body['bbox'][point] = value
                bad.append(body)
            for axis in range(3):
                for value in (float('nan'), float('inf'), -float('inf'), True, '1', None):
                    body = copy.deepcopy(valid)
                    body['bbox'][point][axis] = value
                    bad.append(body)
        for axis in range(3):
            for value in (0, -1):
                body = copy.deepcopy(valid)
                body['bbox']['max'][axis] = value
                bad.append(body)
        for body in bad:
            with self.subTest(body=body):
                measurement = {'bodies': [body]}
                self.assertEqual(self.checker.rail_measurements(measurement, [], 'R'), ({}, []))
                self.assertEqual(self.checker.block_measurements(measurement, []), ({}, []))
                self.assertEqual(self.checker.rail_depths(measurement, [], [], 'R'), [])
                self.assertEqual(self.checker.block_depths(measurement, [], []), [])
                self.assertEqual(self.checker.assembly_bounds({'bodies': [valid, body]}), (None, []))
                for code, adapter in (('CGR25R280P', self.checker.evaluate_rail),
                                      ('CGH25CAZ0C', self.checker.evaluate_block)):
                    rows = adapter(cg.parse(code), measurement, []).rows
                    for row in rows:
                        if row[1] in ('rail.WR', 'rail.HR', 'rail.L', 'block.W', 'block.L'):
                            self.assertIs(row[0], False)

    def test_invalid_body_collections(self):
        for bodies in (None, {}, 'body', 1):
            measurement = {'bodies': bodies}
            self.assertIsNone(self.checker.single_body_bounds(measurement))
            self.assertEqual(self.checker.assembly_bounds(measurement), (None, []))


class CGCoverStrip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('hiwin_cg_cover_check', PATH.with_name('check.py'))
        cls.checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.checker)

    def test_page_149_inventory(self):
        self.assertEqual(len(self.checker.COVER_JIGS), 12)
        for row in self.checker.COVER_JIGS.values():
            self.assertEqual((row['source'], row['page']), ('S149', '149'))
            self.assertAlmostEqual(float(row['H3']), float(row['HC'])+float(row['H2']))
            self.assertAlmostEqual(float(row['N']), float(row['N1'])+float(row['N2']))
            self.assertAlmostEqual(float(row['HC']), float(cg.BLOCKS['CGH'+row['size']+'CA']['HR'])+0.2)

    def test_standard_plastic_jig_rows_for_every_size_and_mounting(self):
        for size in cg.SIZES:
            length = 570 if size == 45 else 280
            for mounting in ('R', 'T'):
                for code in (f'CGR{size}{mounting}{length}P+CS',
                             f'CGH{size}CA1{mounting}{length}ZAP+CS'):
                    with self.subTest(code=code):
                        part = cg.parse(code)
                        requirements = {n: (v, s) for n,v,s in self.checker.requirements(part)}
                        for label in self.checker.COVER_LABELS:
                            expected = float(self.checker.COVER_JIGS['plastic'+str(size)][label])
                            self.assertEqual(requirements['cover_jig.'+label], (expected, 'S149 p.149'))
                        rows = self.checker.evaluate(part, {}).rows
                        jig_rows = [r for r in rows if r[1].startswith('cover_jig.')]
                        self.assertEqual(len(jig_rows), 8)
                        self.assertTrue(all(r[0] is False for r in jig_rows))

    def test_other_protection_does_not_claim_cover_dimensions(self):
        for suffix in ('', '+RC'):
            part = cg.parse('CGR25R280P'+suffix)
            self.assertFalse(any(n.startswith('cover_jig.') for n,_,_ in self.checker.requirements(part)))


class CGAssemblyInterfaces(unittest.TestCase):
    setUpClass = classmethod(CGAssemblyChecks.setUpClass.__func__)
    assembly = CGAssemblyChecks.assembly

    def test_every_blocks_pattern_is_checked_separately(self):
        import copy
        for model, spec in cg.BLOCKS.items():
            part, measurement = self.assembly(model, (41, -13, 71))
            rail, blocks = self.checker.assembly_bounds(measurement)
            components = []
            for lo, hi in blocks:
                b, c, diameter = (float(spec[k]) for k in ('B', 'C', 'M'))
                pairs = [(x, y) for x in ((lo[0]+hi[0]-b)/2, (lo[0]+hi[0]+b)/2)
                         for y in ((lo[1]+hi[1]-c)/2, (lo[1]+hi[1]+c)/2)]
                if model.endswith('C'):
                    c1 = float(spec['C1'])
                    pairs.extend(((lo[0]+hi[0])/2, y)
                                 for y in ((lo[1]+hi[1]-c1)/2, (lo[1]+hi[1]+c1)/2))
                faces = [{'cylinder': {'radius': diameter/2, 'origin': [x, y, 0],
                                      'axis': [0, 0, 1]}} for x, y in pairs]
                components.append(({'bodies': [{'closed': True, 'bbox': {'min': lo, 'max': hi}}]}, faces, []))
            for defect in (None, 'second diameter', 'duplicate', 'missing'):
                replies = copy.deepcopy(components)
                if defect == 'second diameter':
                    for face in replies[1][1]:
                        face['cylinder']['radius'] += .5
                elif defect == 'duplicate':
                    replies.append(copy.deepcopy(replies[1]))
                elif defect == 'missing':
                    replies.pop()
                rows = self.checker.evaluate_assembly(part, measurement, replies).rows
                for index in (1, 2):
                    row = next(r for r in rows if r[1] == f'component block {index} block.M')
                    self.assertIs(row[0], index == 1 or defect is None, (model, defect, index))

    def test_no_faces_never_establishes_assembly_holes(self):
        part, measurement = self.assembly('CGH25CA')
        rows = self.checker.evaluate_assembly(part, measurement).rows
        for name in ('component rail rail.d', 'component block 1 block.M', 'component block 2 block.M'):
            self.assertIs(next(r for r in rows if r[1] == name)[0], False)


class CGCircularCoverage(unittest.TestCase):
    setUpClass = classmethod(CGChecks.setUpClass.__func__)

    @staticmethod
    def arc(start, sweep, radius=3):
        import math
        def point(angle):
            return [10+radius*math.cos(angle), 20+radius*math.sin(angle), 7]
        return dict(start=point(start), mid=point(start+sweep/2),
                    end=point(start+sweep), length=radius*abs(sweep))

    def test_complete_split_circles_in_both_directions(self):
        import math
        for radius in (2.25, 3, 7, 10):
            for direction in (-1, 1):
                arcs = [self.arc(.3+direction*i*math.pi/2,
                                 direction*math.pi/2, radius) for i in range(4)]
                circles = self.checker.circular_boundaries(arcs)
                self.assertEqual(len(circles), 1)
                for got, expected in zip(circles[0], (10, 20, radius, 7)):
                    self.assertAlmostEqual(got, expected)
                self.assertEqual(self.checker.circular_boundaries(arcs[:-1]), [])

    def test_duplicate_arcs_do_not_complete_a_circle(self):
        import math
        half = self.arc(0, math.pi)
        self.assertEqual(self.checker.circular_boundaries([half]*4), [])
        self.assertEqual(self.checker.circular_boundaries(
            [half, self.arc(math.pi/2, math.pi)]), [])

    def test_split_arcs_on_different_levels_cannot_join(self):
        import math
        a, b = self.arc(0, math.pi), self.arc(math.pi, math.pi)
        for point in ('start', 'mid', 'end'):
            b[point][2] += .1
        self.assertEqual(self.checker.circular_boundaries([a, b]), [])

"""US shaft-support availability and truthful missing-measurement checks."""
import importlib
import unittest
from test_sth_set_screws import tap_faces

BASE = 'vendors.misumi.sth.flanged-shaft-support.src.'
s = importlib.import_module(BASE+'support')
c = importlib.import_module(BASE+'check')

class STH(unittest.TestCase):
    def test_economy_refusals_name_standard_equivalent(self):
        for code, standard in s.REFUSED.items():
            with self.assertRaisesRegex(ValueError, 'US standard code: '+standard):
                s.parse(code)
        with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
            s.parse('C-STHRB12')

    def test_long_sleeves_only_starred_sizes(self):
        for typ in s.TYPES:
            for size, row in s.SIZES.items():
                if typ in ('ATHR', 'BTHR') and size in ('8M', '10M'):
                    with self.assertRaisesRegex(ValueError, 'aluminum not available'):
                        s.parse(typ+size)
                elif typ.endswith('L') and float(row['long_length']) == 0:
                    with self.assertRaisesRegex(ValueError, 'starred sizes'):
                        s.parse(typ+size)
                elif typ.endswith('T') and size not in s.MOUNTING_TAPS:
                    with self.assertRaisesRegex(ValueError, 'tapped mounting holes only for starred sizes'):
                        s.parse(typ+size)
                elif size not in s.AVAILABILITY[typ]:
                    with self.assertRaisesRegex(ValueError, 'Available Types table'):
                        s.parse(typ+size)
                else:
                    self.assertEqual(s.parse(typ+size).spec, row)

    def test_missing_geometry_fails_and_gaps_remain_gaps(self):
        rows = c.evaluate(s.parse('STHRB12'), {}, []).rows
        self.assertTrue(any(row[0] is False for row in rows))
        self.assertEqual(sum(row[0] == 'GAP' for row in rows), 6)

    def test_round_flange_holes_fit_all_sizes(self):
        # No fillets are used. Hole edges must fit inside the round flange.
        for row in s.SIZES.values():
            self.assertLess(float(row['pitch'])+float(row['hole_d']),float(row['flange_d']))
            self.assertEqual((float(row['sleeve_d'])-float(row['key'].rstrip('M')))/2,float(row['wall']))

    def test_outer_cylinders_are_not_extra_bores(self):
        faces = [dict(cylinder=dict(radius=r, axis=[1,0,0], origin=[0,0,0]))
                 for r in (6, 8, 18)]
        faces += [dict(cylinder=dict(radius=2.25, axis=[1,0,0], origin=[0,y,z]))
                  for y,z in ((13,0),(-13,0),(0,13),(0,-13))]
        measurement = dict(bodies=[dict(closed=True, bbox=dict(min=[0,-18,-18], max=[24,18,18]))])
        rows = c.evaluate(s.parse('STHRB12'), measurement, faces, 6).rows
        self.assertFalse([row for row in rows if row[0] is False and not row[1].startswith('set-screw')])
        # A missing sleeve must not be accepted as a measured wall thickness.
        rows = c.evaluate(s.parse('STHRB12'), measurement, faces[1:]).rows
        self.assertTrue(any(row[0] is False for row in rows))

    def test_known_types_are_explicit_catalog_entries(self):
        for typ in s.KNOWN_TYPES - s.TYPES.keys() - s.THICK_TYPES.keys() - s.SQUARE_TYPES.keys() - s.THICK_SQUARE_TYPES.keys():
            with self.assertRaisesRegex(ValueError, 'valid type, not modeled'):
                s.parse(typ+'12')
        for typ in ('STHINVENTED', 'SSTHRBL', 'BTHS', 'NONSENSE'):
            with self.assertRaisesRegex(ValueError, 'unknown shaft-support type'):
                s.parse(typ+'12')

    def test_only_active_sleeve_position_has_gap(self):
        for code, active, absent in [('STHRB12', 'set-screw axial station l', 'set-screw axial station l1'),
                                     ('STHRBL12', 'set-screw axial station l1', 'set-screw axial station l')]:
            gaps = {row[1] for row in c.evaluate(s.parse(code), {}, []).rows
                    if row[0] is False}
            self.assertIn(active, gaps)
            self.assertNotIn(absent, gaps)

    def test_malformed_and_unsupported_options_are_refused(self):
        for code in ('STHRB012', 'STHRB12M', 'STHRB12-XX', 'STHRB12.0',
                     'STHRB', '12', 'STHRB12T'):
            with self.assertRaises(ValueError):
                s.parse(code)

    def test_flange_probe_lies_on_both_faces_for_every_size(self):
        from math import hypot
        for size, spec in s.SIZES.items():
            part = s.parse('STHRB'+size)
            points = [item['point'] for item in c.thickness_probe(part)['params']['items']]
            self.assertEqual([point[0] for point in points], [0, float(spec['flange_t'])])
            for _, y, z in points:
                self.assertGreater(hypot(y, z), float(spec['sleeve_d'])/2)
                self.assertLess(hypot(y, z), float(spec['flange_d'])/2)
                for hy, hz in ((1,0),(-1,0),(0,1),(0,-1)):
                    self.assertGreater(hypot(y-hy*float(spec['pitch'])/2,
                                             z-hz*float(spec['pitch'])/2),
                                       float(spec['hole_d'])/2)

    def test_flange_thickness_is_measured_and_missing_probe_fails(self):
        part = s.parse('STHRB12')
        for actual, success in ((6, True), (5, False), (None, False)):
            rows = c.evaluate(part, {}, [], actual).rows
            row = next(row for row in rows if row[1] == 'flange thickness T')
            self.assertIs(row[0], success)
            self.assertNotIn('flange_t', {r[1] for r in rows if r[0] == 'GAP'})

    def test_checker_passes_actual_face_distance_to_evaluator(self):
        from unittest.mock import patch
        results = [{}, {'faces': []}, {'distance_mm': 5.75},
                   {'distance_mm': 18}, {'distance_mm': 24}]
        with patch.object(c, 'run_measure', return_value=results) as measure:
            rows = c.check(s.parse('STHRB12'), 'design', 'out').rows
        self.assertEqual(len(measure.call_args.args[1]), 5)
        row = next(row for row in rows if row[1] == 'flange thickness T')
        self.assertIs(row[0], False)

    def test_all_catalog_sizes_and_lengths_have_independent_rows(self):
        for typ, type_row in s.TYPES.items():
            for size, spec in s.SIZES.items():
                try:
                    part = s.parse(typ+size)
                except ValueError:
                    continue
                bore = float(size.rstrip('M'))/2
                sleeve = float(spec['sleeve_d'])/2
                flange = float(spec['flange_d'])/2
                pitch = float(spec['pitch'])/2
                length = float(spec['long_length' if type_row['long_sleeve'] == 'true' else 'length'])
                faces = [dict(cylinder=dict(radius=r, axis=[1,0,0], origin=[0,0,0]))
                         for r in (bore, sleeve, flange)]
                faces += [dict(cylinder=dict(radius=part.mounting_d/2,
                                            axis=[1,0,0], origin=[0,y,z]))
                          for y,z in ((pitch,0),(-pitch,0),(0,pitch),(0,-pitch))]
                faces += tap_faces(part)
                measurement = dict(bodies=[dict(closed=True, bbox=dict(
                    min=[0,-flange,-flange], max=[length,flange,flange]))])
                with self.subTest(code=part.code):
                    rows = c.evaluate(part, measurement, faces, float(spec['flange_t'])).rows
                    self.assertFalse([row for row in rows if row[0] is False])
                    # A translated mounting datum must fail even at the same envelope size.
                    measurement['bodies'][0]['bbox']['min'][0] = 1
                    measurement['bodies'][0]['bbox']['max'][0] += 1
                    rows = c.evaluate(part, measurement, faces, float(spec['flange_t'])).rows
                    datum = next(row for row in rows if row[1] == 'mounting face X')
                    self.assertIs(datum[0], False)

    def test_available_types_table_restricts_aluminum_finishes(self):
        # Independent transcription of p.294 availability, rather than the
        # dimension table (which also covers other materials and finishes).
        expected = {
            'ATHR': {'6','8','10','12','13','15','16','18','20','25','30','35','40','50'},
            'BTHR': {'6','8','10','12','15','16','20','25','35','40'},
        }
        for typ, allowed in expected.items():
            self.assertEqual(s.AVAILABILITY[typ], allowed)
            for size in s.SIZES:
                with self.subTest(code=typ+size):
                    if size in allowed:
                        self.assertEqual(s.parse(typ+size).size, size)
                    else:
                        with self.assertRaises(ValueError):
                            s.parse(typ+size)

    def test_sample_codes_obey_catalog_availability(self):
        from pathlib import Path
        codes = (Path(s.__file__).parent.parent/'codes.txt').read_text().splitlines()
        accepted = set()
        for code in codes:
            if not code or code.startswith('#'):
                continue
            if code.startswith('!'):
                with self.assertRaises(ValueError):
                    s.parse(code[1:])
            else:
                accepted.add(s.parse(code).code)
        self.assertLessEqual(len(accepted), 200)
        self.assertTrue(accepted)

    def test_mb_accessory_catalog_rules(self):
        from dataclasses import replace
        for typ, sizes in s.AVAILABILITY.items():
            for size in sizes:
                base = s.parse(typ+size)
                part = s.parse(typ+size+'-MB')
                self.assertEqual(replace(part, code=base.code, accessory='NONE'), base)
                self.assertIsNone(base.screws)
                gaps = [r for r in c.evaluate(part, {}, []).rows if r[0] == 'GAP' and r[1].startswith('MB ')]
                self.assertEqual(len(gaps), 5)
                self.assertTrue(all(r[5] == 'S295 p.295' for r in gaps))
                expected = (3,3) if size in ('3','4','5','6','8','10') else (4,3) if size in ('8M','10M','12','13','15','16') else (5,4) if size in ('18','20','25') else (6,5)
                self.assertEqual((part.screws['thread_d'], part.screws['length']), expected)
                self.assertEqual(part.screws['count'], 4 if typ.endswith('L') else 2)
                self.assertEqual(part.screws['material'], '4137 Alloy Steel' if typ in ('STHRB','STHRBL','BTHR','STHRBT') else 'Stainless Steel')
        for code in ('STHRB12-MB-MB', 'STHRB12-', 'STHRB12-X', 'ATHR3-MB'):
            with self.assertRaises(ValueError):
                s.parse(code)

    def test_reader_lookup_tables_are_packaged(self):
        # Python accessory metadata alone does not exercise the Rhai lookup.
        import csv
        import io
        import re
        from pathlib import Path
        tables = importlib.import_module(BASE+'tables').tables('sth-round')
        package = Path(s.__file__).parent.parent/'parametric/sth-round'
        referenced = set(re.findall(r'table\("([^"\n]+)"',
                                    (package/'generator.rhai').read_text()))
        self.assertEqual(referenced, {name.removesuffix('.csv') for name in tables})
        rows = {row['key']: row for row in csv.DictReader(
            io.StringIO((package/'tables/accessories.csv').read_text()))}
        self.assertEqual(rows, s.ACCESSORIES)
        for typ, sizes in s.AVAILABILITY.items():
            for size in sizes:
                accessory = s.parse(typ+size+'-MB').screws
                self.assertEqual(int(rows[size]['thread_d']), accessory['thread_d'])
                self.assertEqual(int(rows[size]['length']), accessory['length'])

    def test_registered_pattern_routes_all_accepted_samples(self):
        import re
        import tomllib
        from pathlib import Path
        root = Path(s.__file__).parent.parent
        manifest = tomllib.loads((root/'generator.toml').read_text())
        patterns = [re.compile(row['pattern'], re.I)
                    for row in manifest['declares']['matches']]
        for line in (root/'codes.txt').read_text().splitlines():
            if not line or line.startswith(('#', '!')):
                continue
            with self.subTest(code=line):
                self.assertEqual(sum(bool(p.fullmatch(line)) for p in patterns), 1)
        for invented in ('SSTHRB12', 'SSTHRBL12'):
            self.assertFalse(any(p.fullmatch(invented) for p in patterns))

    def test_tapped_mounting_catalog_and_recipe_rows(self):
        import json
        from pathlib import Path
        expected = {'8M':4, '10M':4, '12':4, '15':4, '16':4, '20':5, '25':5, '30':6}
        root = Path(s.__file__).parent.parent
        commands = json.loads((root/'parametric/sth-round/sth-round.recipe.json').read_text())['commands']
        rows = {cmd['params']['name']: cmd['params']['values'] for cmd in commands if cmd['command'] == 'config.row'}
        for typ in ('STHRBT', 'STHRT', 'SSTHRT'):
            self.assertEqual(s.AVAILABILITY[typ], set(expected))
            for size, diameter in expected.items():
                part = s.parse(typ+size)
                self.assertEqual(part.mounting_d, diameter)
                self.assertEqual(float(rows[size+'T']['param:hole_d']), diameter)
                self.assertEqual(rows[size+'T']['param:length'], s.SIZES[size]['length'])
                gaps = {row[1] for row in c.evaluate(part, {}, []).rows if row[0] == 'GAP'}
                self.assertIn('mounting thread M1 detail', gaps)
        # A through hole at d1 must fail the tapped nominal diameter test.
        faces = [dict(cylinder=dict(radius=2.25, axis=[1,0,0], origin=[0,y,z]))
                 for y,z in ((13,0),(-13,0),(0,13),(0,-13))]
        rows = c.evaluate(s.parse('STHRBT12'), {}, faces).rows
        self.assertTrue(all(row[0] is False for row in rows if row[1] in
                            {'mounting hole '+str(i) for i in range(1,5)}))

    def test_proof_has_front_face_overlay_for_every_size_without_pdf_dependency(self):
        from unittest.mock import patch
        import sys
        # Keep the optional dependency unavailable for the entire import/use.
        with patch.dict(sys.modules, {'pypdf': None}):
            proof = importlib.import_module(BASE+'proof')
            self.assertEqual(set(proof.DRAWINGS), set(s.SIZES))
            for typ, sizes in s.AVAILABILITY.items():
                for size in sizes:
                    code = typ+size
                    spec = proof.drawing(code)
                    self.assertEqual((spec['plane'], spec['at']), ('x', 0))
                    diameter = float(s.SIZES[size]['flange_d'])
                    self.assertEqual(spec['size_mm'], (diameter, diameter))
                    rows = proof.dimensions(code, {'bbox': [-diameter/2, diameter/2,
                                                            -diameter/2, diameter/2]}, {})
                    self.assertTrue(all(row['ours'] == row['printed'] for row in rows[:6]))
                    self.assertTrue(all(row['ours'] is None for row in rows[6:]))
                    self.assertTrue(any('DECLARED GAP' in note for note in proof.notes(code, {}, {})))
                    self.assertEqual(proof.independent(code, {}, {}), [])

    def test_thick_sleeve_catalog_rows_and_routing(self):
        import json
        from pathlib import Path
        root = Path(s.__file__).parent.parent
        commands = json.loads((root/'parametric/sth-thick-round/sth-thick-round.recipe.json').read_text())['commands']
        rows = {cmd['params']['name']:cmd['params']['values'] for cmd in commands if cmd['command']=='config.row'}
        proof = importlib.import_module(BASE+'proof')
        for typ, sizes in s.THICK_AVAILABILITY.items():
            for size in sizes:
                if typ in (s.THICK_TYPES | s.THICK_SQUARE_TYPES) and size in ('10', '12', '13'):
                    continue
                part = s.parse(typ+size)
                spec = part.spec
                long = part.type_spec['long_sleeve'] == 'true'
                config = rows[size+('L' if long else '')]
                self.assertEqual(float(config['param:length']), float(spec['long_length' if long else 'length']))
                self.assertEqual(float(spec['sleeve_d'])-int(size), 2*float(spec['wall']))
                self.assertLess(float(spec['pitch'])+part.mounting_d,float(spec['flange_d']))
                self.assertEqual(proof.drawing(part.code)['stroke_pt'], .608)
                bore, sleeve, flange = [float(v)/2 for v in (size, spec['sleeve_d'], spec['flange_d'])]
                pitch = float(spec['pitch'])/2
                faces = [dict(cylinder=dict(radius=radius, axis=[1,0,0], origin=[0,0,0]))
                         for radius in (bore, sleeve, flange)]
                faces += [dict(cylinder=dict(radius=part.mounting_d/2, axis=[1,0,0], origin=[0,y,z]))
                          for y,z in ((pitch,0),(-pitch,0),(0,pitch),(0,-pitch))]
                faces += tap_faces(part)
                length = float(spec['long_length' if long else 'length'])
                measurement = dict(bodies=[dict(closed=True, bbox=dict(min=[0,-flange,-flange], max=[length,flange,flange]))])
                self.assertFalse([row for row in c.evaluate(part, measurement, faces, float(spec['flange_t'])).rows if row[0] is False])
                faces[1]['cylinder']['radius'] += 1
                self.assertTrue(any(row[0] is False for row in c.evaluate(part, measurement, faces, float(spec['flange_t'])).rows))
                gaps = [row for row in c.evaluate(part, {}, []).rows if row[0]=='GAP']
                self.assertEqual(len(gaps), 6 + (4 if not spec['hole_d'] else 0))
                self.assertTrue(all(row[5]=='S296 p.296' for row in gaps))
                screws = s.parse(part.code+'-MB').screws
                self.assertEqual(screws['thread_d'], int(spec['thread_d']))
                self.assertEqual(screws['length'], 6 if size in ('40','50') else 5 if size in ('30','35') else 4 if size in ('20','25') else 3)
        for code in ('STHRNA13','STHRND35','STHRBNL8','STHRBN8M','STHRBNT12'):
            with self.assertRaises(ValueError): s.parse(code)
        self.assertEqual(s.parse('STHRBN30').spec['long_length'], '57')
        self.assertEqual(s.parse('STHRBN40-MB').screws['thread_d'], 8)

    def test_manufacturing_requirements_stay_gaps_for_all_round_sizes(self):
        for line in (__import__('pathlib').Path(s.__file__).resolve().parents[1] / 'codes.txt').read_text().splitlines():
            code = line.strip()
            if not code or code.startswith(('!', '#')):
                continue
            part = s.parse(code)
            rows = {r[1]: r for r in c.evaluate(part, {}, []).rows}
            for label, expected in [('bore surface roughness', '1.6'),
                                    ('mounting face surface roughness', '1.6'),
                                    ('general surface roughness', '6.3'),
                                    ('bore perpendicularity diameter', '0.02')]:
                self.assertEqual(rows[label][0], 'GAP')
                self.assertEqual(rows[label][2], expected)
            count = 4 if part.type_spec['long_sleeve'] == 'true' and int(part.size.rstrip('M')) >= 16 else 2
            self.assertEqual(rows['set-screw tap count'][2], str(count))

    def test_h7_limits_are_asymmetric_for_every_catalog_size(self):
        for typ, sizes in (s.AVAILABILITY | s.THICK_AVAILABILITY | s.SQUARE_AVAILABILITY | s.THICK_SQUARE_AVAILABILITY).items():
            for size in sizes:
                if typ in (s.THICK_TYPES | s.THICK_SQUARE_TYPES) and size in ('10', '12', '13'):
                    continue
                part = s.parse(typ+size)
                nominal = float(size.rstrip('M'))
                upper = nominal + float(part.spec['bore_tol'])
                for diameter, passes in ((nominal, True), (upper, True),
                                         ((nominal+upper)/2, True),
                                         (nominal-1e-7, True), (nominal+1e-7, True),
                                         (upper-1e-7, True), (upper+1e-7, True),
                                         (nominal-2e-6, False), (upper+2e-6, False),
                                         (nominal-.001, False), (upper+.001, False)):
                    faces = [dict(cylinder=dict(radius=r, axis=[1,0,0], origin=[0,0,0]))
                             for r in (diameter/2, float(part.spec['sleeve_d'])/2,
                                       float(part.spec['flange_d'])/2)]
                    with self.subTest(code=part.code, diameter=diameter):
                        row = next(row for row in c.evaluate(part, {}, faces).rows
                                   if row[1] == 'H7 bore nominal')
                        self.assertIs(row[0], passes)

    def test_three_mm_h7_boundary_and_nonfinite_measurements(self):
        part = s.parse('STHRB3')
        for diameter, passes in ((2.9999999, True), (3.0000001, True),
                                 (3.0100001, True), (2.999998, False),
                                 (3.010002, False), (float('nan'), False),
                                 (float('inf'), False), (-float('inf'), False)):
            with self.subTest(diameter=diameter):
                # Inject an invalid measurement after cylinder collection too:
                # nonfinite values must never become an H7 pass.
                from unittest.mock import patch
                cylinders = [dict(radius=r, axis=[1,0,0], origin=[0,0,0])
                             for r in (diameter/2, 100, 200)]
                with patch.object(c, 'hole_cylinders', return_value=cylinders):
                    row = next(row for row in c.evaluate(part, {}, []).rows
                               if row[1] == 'H7 bore nominal')
                self.assertIs(row[0], passes)

    def test_long_sleeve_second_station_is_a_declared_gap(self):
        for typ, sizes in (s.AVAILABILITY | s.THICK_AVAILABILITY | s.SQUARE_AVAILABILITY | s.THICK_SQUARE_AVAILABILITY).items():
            for size in sizes:
                if typ in (s.THICK_TYPES | s.THICK_SQUARE_TYPES) and size in ('10', '12', '13'):
                    continue
                part = s.parse(typ+size)
                rows = {row[1]:row for row in c.evaluate(part, {}, []).rows}
                label = 'second set-screw axial station'
                active = part.type_spec['long_sleeve'] == 'true' and int(size.rstrip('M')) >= 16
                self.assertEqual(label in rows, active)
                if active:
                    self.assertIs(rows[label][0], False)
                    self.assertEqual(float(rows[label][2]), 2*float(part.spec['long_screw_at']))
                    self.assertLess(float(rows[label][2]), float(part.spec['long_length']))
                    self.assertEqual(rows[label][5], 'S296 p.296' if part.thick else 'S294 p.294')

    def test_tilted_mounting_holes_fail_for_every_supported_size(self):
        from math import sin, cos, radians
        for typ, sizes in (s.AVAILABILITY | s.THICK_AVAILABILITY | s.SQUARE_AVAILABILITY | s.THICK_SQUARE_AVAILABILITY).items():
            for size in sizes:
                if typ in (s.THICK_TYPES | s.THICK_SQUARE_TYPES) and size in ('10', '12', '13'):
                    continue
                part = s.parse(typ+size)
                pitch = float(part.spec['pitch'])/2
                for degrees, passes in ((0, True), (1, False), (2, False)):
                    angle = radians(degrees)
                    faces = [dict(cylinder=dict(radius=part.mounting_d/2,
                                axis=[cos(angle), sin(angle), 0], origin=[0,y,z]))
                             for y,z in ((pitch,0),(-pitch,0),(0,pitch),(0,-pitch))]
                    rows = c.evaluate(part, {}, faces).rows
                    count = next(row for row in rows if row[1] == 'mounting hole count')
                    with self.subTest(code=part.code, degrees=degrees):
                        self.assertIs(count[0], passes)

    def test_reversed_axes_and_split_walls_remain_valid(self):
        # The same physical cylinders can be reported with either direction
        # and with origins shifted along the axis, including split faces.
        part = s.parse('STHRB12')
        faces = []
        for y,z in ((13,0),(-13,0),(0,13),(0,-13)):
            for direction, x in ((1,0),(-1,6)):
                faces.append(dict(cylinder=dict(radius=part.mounting_d/2,
                    axis=[direction,0,0], origin=[x,y,z])))
        rows = c.evaluate(part, {}, faces).rows
        self.assertTrue(next(row[0] for row in rows if row[1] == 'mounting hole count'))
        self.assertTrue(all(row[0] for row in rows if row[1].startswith('mounting hole ')))

    def test_flange_wall_diameter_is_independent_of_envelope(self):
        for typ, sizes in (s.AVAILABILITY | s.THICK_AVAILABILITY | s.SQUARE_AVAILABILITY | s.THICK_SQUARE_AVAILABILITY).items():
            for size in sizes:
                if typ in (s.THICK_TYPES | s.THICK_SQUARE_TYPES) and size in ('10', '12', '13'):
                    continue
                part = s.parse(typ+size)
                spec = part.spec
                flange_r = float(spec['flange_d'])/2
                for offset in (0, -0.1, 0.1):
                    faces = [dict(cylinder=dict(radius=radius, axis=[1,0,0],
                                                origin=[0,0,0]))
                             for radius in (float(size.rstrip('M'))/2,
                                            float(spec['sleeve_d'])/2,
                                            flange_r+offset)]
                    rows = c.evaluate(part, {}, faces).rows
                    row = next(r for r in rows if r[1] == 'flange cylindrical diameter H')
                    with self.subTest(code=part.code, offset=offset):
                        self.assertIs(row[0], offset == 0)
                rows = c.evaluate(part, {}, []).rows
                row = next(r for r in rows if r[1] == 'flange cylindrical diameter H')
                self.assertIs(row[0], False)
                angle = next(r for r in rows if r[1] == 'set-screw angular separation')
                self.assertIs(angle[0], False)
                self.assertEqual(float(angle[2]), 90)

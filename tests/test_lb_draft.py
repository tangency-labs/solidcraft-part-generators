"""Catalog range and refusal coverage for the incomplete straight-bushing draft."""
import math
import unittest
from runtime import registry


class LinearBushingDraft(unittest.TestCase):
    def test_sample_codes_and_sizes(self):
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        hook = gen.module('bushing')
        for line in [l.split('#')[0].strip() for l in (gen.dir / 'codes.txt').read_text().splitlines()]:
            if line.startswith('!'):
                with self.assertRaises(ValueError, msg=line):
                    hook.parse(line[1:])
            else:
                part = hook.parse(line)
                self.assertGreater(float(part.spec['outer_d']), float(part.spec['shaft_d']))

    def test_economy_refusal(self):
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        for code in ('E-LB12DUU', 'C-LBF20UU'):
            with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
                gen.module('bushing').parse(code)

    def test_economy_codes_reach_explicit_recipe_refusal(self):
        import tomllib
        from runtime.fieldtemplate import Template
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        design = gen.dir / 'parametric' / 'straight'
        manifest = tomllib.loads((design / 'generator.toml').read_text())
        templates = [Template.parse(row['pattern'], choices={k: v['values'] for k, v in manifest['parameters'].items() if v['type'] == 'choice'}, parameters=manifest['parameters'])
                     for row in manifest['template'] if 'economy' in row['pattern'] or 'c_type' in row['pattern'] or 'c_more' in row['pattern']]
        self.assertEqual(len(templates), 3)          # E-, and this series' own C- names in two lists
        # All supplied Economy samples must reach the refusal resolver, without
        # accidentally accepting a US standard ordering code in these templates.
        codes = [line[1:] for line in [l.split('#')[0].strip() for l in (gen.dir / 'codes.txt').read_text().splitlines()]
                 if line.startswith(('!E-', '!C-'))]
        self.assertTrue(codes)
        for code in codes:
            with self.subTest(code=code):
                self.assertTrue(any(t.match(code) is not None for t in templates))
                with self.assertRaisesRegex(ValueError,
                        r'^not sold on MISUMI US \(2019 US catalog\)$'):
                    gen.module('bushing').parse(code)
        for code in ('LMU12', 'SLMUW30H', 'LHFR12', 'GARBAGE12'):
            self.assertFalse(any(t.match(code) is not None for t in templates))
        reader = (design / 'generator.rhai').read_text()
        refusal = reader.index('not sold on MISUMI US (2019 US catalog)')
        self.assertLess(refusal, reader.index('fields.part_type'))
        self.assertLess(refusal, reader.index('table('))

    def test_unmodelled_types_are_distinct_from_invalid_codes(self):
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        parse = gen.module('bushing').parse
        for code in ('LHFRD12', 'LHICD12'):
            with self.assertRaisesRegex(ValueError, '^valid type, not modeled$'):
                parse(code)
        for code in ('GARBAGE12', 'LMU', 'LHUNKNOWN12'):
            with self.assertRaisesRegex(ValueError, 'invalid US'):
                parse(code)

    def test_pending_type_inventory_and_recipe_reader_agree(self):
        import re
        from runtime.fieldtemplate import Template
        import tomllib
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        mod = gen.module('bushing')
        design = gen.dir / 'parametric' / 'straight'
        reader = (design / 'generator.rhai').read_text()
        pending = re.search(r'let pending = \[(.*?)\];', reader).group(1)
        self.assertEqual(set(re.findall(r'"([A-Z-]+)"', pending)), set(mod.UNMODELLED))
        manifest = tomllib.loads((design / 'generator.toml').read_text())
        templates = Template.parse(manifest['template'][0]['pattern'],
                                   choices={k: v['values'] for k, v in manifest['parameters'].items() if v['type'] == 'choice'}, parameters=manifest['parameters'])
        for typ in mod.UNMODELLED:
            code = typ + '12'
            with self.subTest(code=code):
                with self.assertRaisesRegex(ValueError, r'^valid type, not modeled( \(misumi\.lhrk\.flanged-bushing makes it\))?$'):
                    mod.parse(code)
                self.assertIsNotNone(templates.match(code))
        self.assertNotIn('LMST', mod.UNMODELLED)  # Shaft accessory reference.

    def test_ordering_options_and_unpadded_sizes(self):
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        parse = gen.module('bushing').parse
        for code in ('LMU012', 'LMU12X', 'LMU12LG', 'LMU12-30', 'LMU12-TAP'):
            with self.assertRaisesRegex(ValueError, 'ordering rule'):
                parse(code)
        for suffix in ('', 'L', 'G', 'H'):
            part = parse('lmu12' + suffix.lower())
            self.assertEqual(part.code, 'LMU12' + suffix)
            self.assertEqual(part.grease, suffix or 'NONE')

    def test_all_printed_sizes_and_material_limits(self):
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        mod = gen.module('bushing')
        for typ, record in mod.TYPES.items():
            for row in mod.SIZES.values():
                if not row['key'].startswith(record['shape']):
                    continue
                code = typ + row['shaft_d']
                if typ == 'LMUWR' and int(row['shaft_d']) < 5:
                    with self.assertRaisesRegex(ValueError, 'page 374'):
                        mod.parse(code)
                elif int(row['shaft_d']) <= int(record['max_size']):
                    self.assertEqual(mod.parse(code).size, row['key'])
                else:
                    with self.assertRaisesRegex(ValueError, 'size not in type table'):
                        mod.parse(code)


class LinearBushingCheck(unittest.TestCase):
    def measure(self, code='LMU12', bore=6, split=False, eccentric=False, root=True, distances=None, volume_delta=0, axial_shift=0, bore_axis=None, bore_origin=None, edges=None):
        from unittest.mock import patch
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        part = gen.module('bushing').parse(code)
        spec = part.spec
        outer = float(spec['outer_d']) / 2
        faces = [dict(cylinder=dict(radius=outer, axis=[1, 0, 0], origin=[0, 0, 0]))]
        if bore is not None:
            faces.append(dict(cylinder=dict(radius=bore, axis=bore_axis or [1, 0, 0],
                                           origin=bore_origin or [0, 1 if eccentric else 0, 0])))
            if split:
                faces.append(dict(cylinder=dict(radius=bore, axis=[-1, 0, 0], origin=[7, 0, 0])))
        if root and float(spec['groove_w']):
            faces.append(dict(cylinder=dict(radius=float(spec['groove_d'])/2,
                                           axis=[1, 0, 0], origin=[0, 0, 0])))
        checker = gen.module('check')
        result = [dict(bodies=[dict(closed=True, volume_mm3=checker.sleeve_volume(spec)+volume_delta,
                       bbox=dict(min=[axial_shift, -outer, -outer],
                                 max=[float(spec['length'])+axial_shift, outer, outer]))]), dict(faces=faces), dict(edges=edges or [])]
        if float(spec['groove_w']):
            if distances is None:
                land = (float(spec['length'])-float(spec['groove_span']))/2-float(spec['groove_w'])
                # Shortest distance between the bounded end face and groove wall (radial gap when the round is deeper than the groove).
                gap = max(0.0, float(spec['groove_d'])/2-(float(spec['outer_d'])/2-float(spec['end_r'])))
                distances = [float(spec['groove_w'])] * 2 + [float(spec['groove_span']), math.hypot(land, gap)]
            result.extend(dict(distance_mm=d) for d in distances)
        checker = gen.module('check')
        with patch.object(checker, 'run_measure', return_value=result):
            return checker.check(part, None, None).rows

    def test_end_rounds_are_measured_separately(self):
        import math
        def seam(at, radius, direction):
            return dict(start=[at, 10.5-radius, 0],
                        mid=[at+direction*radius*(1-1/math.sqrt(2)),
                             10.5-radius+radius/math.sqrt(2), 0],
                        end=[at+direction*radius, 10.5, 0],
                        length=math.pi*radius/2)
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        spec = gen.parse('LMU12').spec
        radius, length = float(spec['end_r']), float(spec['length'])
        first, last = seam(0, radius, 1), seam(length, radius, -1)
        rows = {row[1]: row for row in self.measure(edges=[first, last])}
        self.assertIs(rows['end_r first'][0], True)
        self.assertIs(rows['end_r last'][0], True)
        self.assertIs(rows['end_r'][0], True)
        rows = {row[1]: row for row in self.measure(edges=[seam(0, radius*2, 1), last])}
        self.assertIs(rows['end_r first'][0], False)
        self.assertIs(rows['end_r last'][0], True)
        for edges in ([first], [dict(first, length=1)],
                      [first, seam(0, radius*2, 1), last]):
            rows = {row[1]: row for row in self.measure(edges=edges)}
            self.assertEqual(rows['end_r'][0], 'GAP')

    def test_every_sample_has_independent_dimension_rows(self):
        gen = next(g for g in registry.generators()
                   if g.id == 'misumi.lb.linear-bushing')
        reader = gen.module('bushing')
        for code in [l.split('#')[0].strip() for l in (gen.dir / 'codes.txt').read_text().splitlines()]:
            if not code or code.startswith(('!', '#')):
                continue
            part = reader.parse(code)
            if part.design_name != 'straight':
                continue  # Short topology has its own independent checker tests.
            with self.subTest(code=code):
                rows = self.measure(code, bore=float(part.spec['shaft_d'])/2)
                self.assertFalse([r for r in rows if r[0] is False])
                indexed = {r[1]: r for r in rows}
                for field in ('length0', 'outer_d1', 'outer_d2', 'shaft bore'):
                    self.assertIs(indexed[field][0], True)
                if float(part.spec['groove_w']):
                    for field in ('groove_d', 'groove_w first',
                                  'groove_w last', 'groove_span'):
                        self.assertIs(indexed[field][0], True)
                for field in ('end_r', 'mass_g'):
                    row = indexed[field]
                    self.assertEqual(row[0], 'GAP')
                    self.assertEqual(float(row[2]), float(part.spec[field]))
                    self.assertEqual(row[5], 'S1 p.375')
                for table, fields in (
                        ('ratings', ('dynamic_n', 'static_n', 'static_moment_nm')),
                        ('accuracy', ('eccentricity_max', 'ball_rows'))):
                    source_row = next(r for r in reader.read(table)
                                      if r['key'] == part.size)
                    for field in fields:
                        if not source_row[field]:
                            continue
                        row = indexed[field]
                        self.assertEqual(row[0], 'GAP')
                        self.assertEqual(float(row[2]), float(source_row[field]))
                        self.assertEqual(row[5], 'S1 p.375')
                self.assertIn('density', indexed['mass_g'][6])
                self.assertIn('rounds', indexed['end_r'][6])
                self.assertNotIn('density', indexed['end_r'][6])

    def test_displaced_outer_envelope_fails_transverse_datum(self):
        from unittest.mock import patch
        gen = next(g for g in registry.generators()
                   if g.id == 'misumi.lb.linear-bushing')
        checker = gen.module('check')
        part = gen.module('bushing').parse('LMU3')
        for axis in (1, 2):
            for shift in (-.1, .1):
                lo, hi = [0, -3.5, -3.5], [10, 3.5, 3.5]
                lo[axis] += shift
                hi[axis] += shift
                result = [dict(bodies=[dict(closed=True,
                    volume_mm3=checker.sleeve_volume(part.spec),
                    bbox=dict(min=lo, max=hi))]), dict(faces=[]), dict(edges=[])]
                with self.subTest(axis=axis, shift=shift):
                    with patch.object(checker, 'run_measure', return_value=result):
                        rows = checker.check(part, None, None).rows
                    label = 'outside center ' + ('Y' if axis == 1 else 'Z')
                    self.assertIs(next(r[0] for r in rows if r[1] == label), False)
                    self.assertTrue(all(r[0] for r in rows
                        if r[1] in ('outer_d1', 'outer_d2', 'simplified sleeve volume')))

    def test_hidden_cavities_and_extra_material_fail_volume(self):
        for delta in (-1, 1):
            rows = self.measure(volume_delta=delta)
            self.assertFalse(next(r[0] for r in rows
                                  if r[1] == 'simplified sleeve volume'))

    def test_translated_sleeve_fails_axial_datum(self):
        for shift in (-1, 1):
            rows = self.measure(axial_shift=shift)
            self.assertFalse(next(r[0] for r in rows
                                  if r[1] == 'first end axial datum'))
            self.assertTrue(next(r[0] for r in rows if r[1] == 'length0'))

    def test_volume_uses_independent_data_for_every_size(self):
        import math
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        checker = gen.module('check')
        for key, spec in gen.module('bushing').SIZES.items():
            # Independently sum the central land, two end lands and roots.
            outside, bore, length, span, width, root = (
                float(spec[k]) for k in ('outer_d', 'shaft_d', 'length',
                                         'groove_span', 'groove_w', 'groove_d'))
            annulus = math.pi*(outside**2-bore**2)/4
            if width:
                expected = annulus * span
                expected += annulus * (length-span-2*width)
                expected += math.pi*(root**2-bore**2)/4 * 2*width
            else:
                expected = annulus*length
            # Independent midpoint integration of the two rounded ends.
            radius = float(spec['end_r'])
            steps = 20000
            dx = radius / steps
            removed = 0
            for i in range(steps):
                x = (i + .5)*dx
                wall = outside/2-radius + math.sqrt(radius**2-(x-radius)**2)
                removed += 2*math.pi*((outside/2)**2-wall**2)*dx
            with self.subTest(size=key):
                self.assertAlmostEqual(checker.sleeve_volume(spec), expected-removed, delta=.0002)

    def test_bore_ignores_outer_and_groups_split_surfaces(self):
        for split in (False, True):
            rows = self.measure(split=split)
            self.assertTrue(next(r[0] for r in rows if r[1] == 'shaft bore'))
            self.assertFalse(any(r[0] is False for r in rows))

    def test_wrong_missing_and_eccentric_bores_fail(self):
        for args in (dict(bore=6.2), dict(bore=None), dict(eccentric=True)):
            rows = self.measure(**args)
            self.assertFalse(next(r[0] for r in rows if r[1] == 'shaft bore'))

    def test_tilted_bore_fails_even_with_nominal_diameter_and_volume(self):
        import math
        # Unit axes within the former .999 X-direction filter still put the
        # bore well off center at the far end. Test both signs and planes.
        for dy, dz in ((.01, 0), (-.01, 0), (0, .01), (0, -.01)):
            with self.subTest(dy=dy, dz=dz):
                rows = self.measure(bore_axis=[math.sqrt(1-dy*dy-dz*dz), dy, dz])
                self.assertFalse(next(r[0] for r in rows if r[1] == 'shaft bore'))

    def test_axis_origin_may_be_anywhere_on_same_line(self):
        rows = self.measure(bore_axis=[-1, 0, 0], bore_origin=[100, 0, 0])
        self.assertTrue(next(r[0] for r in rows if r[1] == 'shaft bore'))

    def test_omissions_are_gaps_without_invented_measurements(self):
        gaps = [r for r in self.measure() if r[0] == 'GAP']
        self.assertEqual({r[1] for r in gaps},
                         {'end_r', 'mass_g', 'dynamic_n', 'static_n', 'eccentricity_max', 'ball_rows'} |
                         ({'outer_material', 'hardness_min_hrc', 'balls_material', 'retainer_material',
                           'ambient_min_c', 'ambient_max_c', 'seal_material', 'seal_min_c', 'seal_max_c'}))
        self.assertTrue(all(r[3] == '-' for r in gaps))

    def test_wrong_or_missing_groove_measurements_fail(self):
        for distances in ([1.4, 1.3, 20.4], [1.3, 1.4, 20.4],
                          [1.3, 1.3, 20.5], [1.3, 1.3, 19.9], [None, None, None], []):
            with self.subTest(distances=distances):
                rows = self.measure(distances=distances)
                self.assertTrue(any(r[0] is False and r[1].startswith('groove_')
                                    for r in rows))

    def test_shifted_groove_pair_fails_even_with_correct_widths_and_spacing(self):
        for end_land in (None, 2.3, 4.3):
            with self.subTest(end_land=end_land):
                rows = self.measure(distances=[1.3, 1.3, 20.4, end_land])
                self.assertFalse(next(r[0] for r in rows if r[1] == 'groove_first_end_land'))
                self.assertTrue(all(r[0] for r in rows
                                    if r[1] in ('groove_w first', 'groove_w last', 'groove_span')))

    def test_absent_grooves_have_no_dimension_rows(self):
        rows = self.measure(code='LMU3', bore=1.5)
        self.assertFalse(any(r[1].startswith('groove_') for r in rows))

    def test_missing_groove_roots_fail(self):
        rows = self.measure(root=False)
        self.assertFalse(next(r[0] for r in rows if r[1] == 'groove_d'))


class LinearBushingLands(unittest.TestCase):
    def test_groove_spacing_matches_the_printed_page(self):
        """Page 375, column B, top to bottom; one merged cell covers dr 12 and 13 in both tables."""
        import tomllib
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        printed = {
            'single': [8, 11.3, 15.3, 19.4, 20.4, 20.4, 23.3, 27.3, 37.3, 40.8, 45.3, 56.3, 68.8],
            'double': [18.2, 24.8, 32.8, 41.4, 43.4, 43.4, 49.8, 57.8, 78.3, 85.3, 94.8, 116.8, 142.8],
        }
        cited = {r['item']: r['value'] for r in
                 tomllib.loads((gen.dir / 'sources.toml').read_text())['dimension']}
        sizes = gen.module('bushing').SIZES
        for shape, spans in printed.items():
            for size, span in zip((5, 6, 8, 10, 12, 13, 16, 20, 25, 30, 35, 40, 50), spans, strict=True):
                key = f'{shape}{size}'
                with self.subTest(size=key):
                    self.assertEqual(float(sizes[key]['groove_span']), span)
                    self.assertEqual(cited[key + ' groove_span'], span)
                    land = (float(sizes[key]['length']) - span)/2 - float(sizes[key]['groove_w'])
                    self.assertAlmostEqual(cited[key + ' groove_first_end_land'], land)

    def test_every_size_has_positive_lands_and_clearance_for_end_rounds(self):
        import json
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        recipe = json.loads((gen.dir / 'parametric/straight/straight.recipe.json').read_text())
        configurations = {r['params']['name']: r['params']['values']
                          for r in recipe['commands'] if r['command'] == 'config.row'}
        for key, spec in gen.module('bushing').SIZES.items():
            with self.subTest(size=key):
                values = configurations[key]
                length = float(spec['length'])
                span = float(values['param:groove_span'])
                width = float(values['param:groove_w'])
                end_land = (length-span)/2-width
                self.assertGreater(span, 0)
                radius = float(spec['end_r'])
                self.assertEqual(float(values['param:end_r']), radius)
                # A 90-degree round consumes r on each adjacent edge.
                self.assertGreater(end_land, radius)
                self.assertGreater((float(spec['outer_d'])-float(spec['shaft_d']))/2, radius)
                self.assertGreater(float(values['param:groove_d']), float(spec['shaft_d']))
                if width:
                    self.assertEqual(span, float(spec['groove_span']))
                    self.assertEqual(width, float(spec['groove_w']))
                    self.assertLess(float(values['param:groove_d']), float(spec['outer_d']))
                else:
                    self.assertEqual(float(values['param:groove_d']), float(spec['outer_d']))


class LinearBushingToleranceBands(unittest.TestCase):
    def test_every_printed_tolerance_boundary_and_outside(self):
        from runtime.check import Rows
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        mod, checker = gen.module('bushing'), gen.module('check')
        self.assertEqual(set(checker.TOLERANCES), set(mod.SIZES))
        self.assertEqual(set(checker.RATINGS), set(mod.SIZES))
        for size, spec in mod.SIZES.items():
            part = mod.parse(('LMUW' if size.startswith('double') else 'LMU') + spec['shaft_d'])
            for key in ('shaft_d', 'outer_d', 'length', 'groove_span'):
                minus = checker.TOLERANCES[size][key+'_minus']
                if not minus:
                    continue
                nominal, minus = float(spec[key]), float(minus)
                # The model is built at the printed nominal; the band is documented, not tested.
                for actual, expected in ((nominal, True), (nominal+.0049, True), (nominal-.0049, True),
                                         (nominal+.0051, False), (nominal-.0051, False),
                                         (nominal-minus, minus <= .005), (None, False)):
                    with self.subTest(size=size, key=key, actual=actual):
                        rows = Rows()
                        checker.dimension(rows, part, key, key, actual)
                        self.assertIs(rows.rows[0][0], expected)

    def test_only_double_types_have_printed_static_moments(self):
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        for key, row in gen.module('check').RATINGS.items():
            self.assertEqual(bool(row['static_moment_nm']), key.startswith('double'))


class LinearBushingAccuracy(unittest.TestCase):
    def test_accuracy_rows_cover_sizes_and_have_individual_citations(self):
        import tomllib
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        accuracy = gen.module('check').ACCURACY
        self.assertEqual(set(accuracy), set(gen.module('bushing').SIZES))
        citations = {r['item']: r for r in tomllib.loads(
            (gen.dir / 'sources.toml').read_text())['dimension']}
        for size, row in accuracy.items():
            self.assertEqual(row['source'], 'S1')
            self.assertEqual(row['page'], '375')
            for field in ('eccentricity_max', 'ball_rows'):
                cite = citations[size + ' ' + field]
                self.assertEqual(float(row[field]), cite['value'])
                self.assertEqual(cite['source'], ['S1'])
                self.assertEqual(cite['page'], '375')

    def test_accuracy_group_boundaries_from_single_and_double_tables(self):
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        accuracy = gen.module('check').ACCURACY
        for shape, limits in (('single', (.008, .012, .015, .020)),
                              ('double', (.010, .015, .020, .025))):
            for sizes, expected in (((3, 4, 5), limits[0]),
                                    ((6, 8, 10, 12, 13, 16), limits[1]),
                                    ((20, 25, 30), limits[2]),
                                    ((35, 40, 50), limits[3])):
                for size in sizes:
                    self.assertEqual(float(accuracy[shape+str(size)]['eccentricity_max']), expected)
            for size, count in ((16, 4), (20, 5), (25, 6), (50, 6)):
                self.assertEqual(int(accuracy[shape+str(size)]['ball_rows']), count)


class LinearBushingMaterials(unittest.TestCase):
    def test_material_properties_have_individual_catalog_citations(self):
        import tomllib
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        materials = gen.module('check').MATERIALS
        self.assertEqual(set(materials), set(gen.module('bushing').TYPES))
        citations = {r['item']: r for r in tomllib.loads(
            (gen.dir / 'sources.toml').read_text())['dimension']}
        for typ, row in materials.items():
            self.assertEqual(row['outer_material'], gen.module('bushing').TYPES[typ]['material'])
            self.assertEqual(row['hardness_min_hrc'], '56' if typ.startswith('S') else '58')
            for field, value in row.items():
                if field in ('key', 'source', 'page', 'status') or not value:
                    continue
                citation = citations[typ + ' ' + field]
                self.assertEqual(str(citation['value']), value)
                self.assertEqual(citation['source'], ['S1'])
                self.assertEqual(citation['page'], '375')


class LinearBushingProof(unittest.TestCase):
    def test_every_size_has_center_land_overlay(self):
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        proof = gen.module('proof')
        reader = gen.module('bushing')
        self.assertEqual(set(proof.DRAWINGS), set(reader.SIZES))
        for key, row in reader.SIZES.items():
            code = ('LMUW' if key.startswith('double') else 'LMU') + row['shaft_d']
            drawing = proof.drawing(code)
            self.assertEqual((drawing['plane'], drawing['at']), ('x', float(row['length'])/2))
            self.assertEqual(drawing['size_mm'], (float(row['outer_d']),)*2)
            self.assertEqual(proof.independent(code, {}, {}), [])
            notes = ' '.join(proof.notes(code, {}, {}))
            self.assertIn('density', notes)
            self.assertIn('not a full', notes)

class LinearBushingRetainerOptions(unittest.TestCase):
    def test_catalog_material_matrix_and_size_limits(self):
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        mod = gen.module('bushing')
        materials = {r['key']: r for r in mod.read('materials')}
        expected = {
            'LMU-N': ('single', False, False, '80'),
            'LMUF-N': ('single', True, False, '110'),
            'LMUF': ('single', True, True, '110'),
            'LMUW-N': ('double', False, False, '80'),
            'LMUWF': ('double', True, True, '110'),
            'SLMUS': ('single', True, True, '120'),
            'SLMUWS': ('double', True, True, '120'),
        }
        for typ, (shape, metal, seals, temperature) in expected.items():
            for size in (3, 4, 5, 6, 8, 10, 12, 13, 16, 20, 25, 30):
                for grease in ('', 'L', 'G', 'H'):
                    with self.subTest(typ=typ, size=size, grease=grease):
                        part = mod.parse(typ + str(size) + grease)
                        self.assertEqual(part.size, shape + str(size))
                        self.assertEqual(part.grease, grease or 'NONE')
            for size in (7, 35, 40, 50):
                with self.assertRaisesRegex(ValueError, 'size not in type table'):
                    mod.parse(typ + str(size))
            mat = materials[typ]
            self.assertEqual(mat['ambient_max_c'], temperature)
            self.assertEqual('Stainless steel' in mat['retainer_material'], metal)
            self.assertEqual(mat['seal_material'] != 'NONE', seals)
            for bad in ('012', '12X', '12LG', '12-TAP', '12-30'):
                with self.assertRaisesRegex(ValueError, 'ordering rule'):
                    mod.parse(typ + bad)

class LinearBushingSurfaceTreatmentOptions(unittest.TestCase):
    def test_treated_materials_sizes_and_diameter_tolerance(self):
        from runtime.check import Rows
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        mod, checker = gen.module('bushing'), gen.module('check')
        for typ, shape, limit, metal in (
                ('LMUR', 'single', 30, False), ('LMUWR', 'double', 30, False),
                ('LMUM', 'single', 50, False), ('LMUMF', 'single', 30, True),
                ('LMUWM', 'double', 50, False), ('LMUWMF', 'double', 30, True)):
            material = checker.MATERIALS[typ]
            self.assertEqual(material['balls_material'], '440C stainless steel equivalent')
            self.assertEqual('Stainless steel' in material['retainer_material'], metal)
            self.assertEqual(mod.TYPES[typ]['finish'],
                             'Low temperature black chrome plating' if typ in ('LMUR', 'LMUWR')
                             else 'Electroless nickel plating')
            for size in (3, 4, 5, 6, 8, 10, 12, 13, 16, 20, 25, 30, 35, 40, 50):
                if typ == 'LMUWR' and size < 5:
                    with self.assertRaisesRegex(ValueError, 'page 374'):
                        mod.parse(typ + str(size))
                    continue
                if size > limit:
                    with self.assertRaisesRegex(ValueError, 'size not in type table'):
                        mod.parse(typ + str(size))
                    continue
                for grease in ('', 'L', 'G', 'H'):
                    self.assertEqual(mod.parse(typ + str(size) + grease).size, shape + str(size))
                part = mod.parse(typ + str(size))
                band = .015 if size <= 5 else .018 if size <= 8 else .021 if size <= 16 else .025 if size <= 30 else .030
                nominal = float(part.spec['outer_d'])
                for actual, accepted in ((nominal, True), (nominal-.0049, True),
                                          (nominal-.0051, False), (nominal+.0051, False)):
                    rows = Rows()
                    checker.dimension(rows, part, 'treated outside', 'outer_d', actual)
                    self.assertIs(rows.rows[0][0], accepted)
                # The treated band is not a model tolerance: a model at the band's edge fails.
                rows = Rows()
                checker.dimension(rows, part, 'treated outside', 'outer_d', nominal-band)
                self.assertIs(rows.rows[0][0], False)


class LinearBushingSingleFlangeInventory(unittest.TestCase):
    def test_printed_sizes_and_missing_compact_flat(self):
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        rows = gen.module('bushing').read('flange_single_sizes')
        self.assertEqual([int(r['shaft_d']) for r in rows],
                         [3, 4, 5, 6, 8, 10, 12, 13, 16, 20, 25, 30, 35, 40, 50])
        for row in rows:
            self.assertEqual(row['compact_f'] == '', int(row['shaft_d']) < 16)
            self.assertGreater(float(row['counterbore_d']), float(row['mounting_d']))
            self.assertLess(float(row['counterbore_depth']), float(row['flange_t']))
            self.assertEqual((row['source'], row['page'], row['status']),
                             ('S10', '379', 'needs_review'))

    def test_every_inventory_value_has_an_individual_citation(self):
        import tomllib
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        sources = tomllib.loads((gen.dir / 'sources.toml').read_text())
        source = next(s for s in sources['source'] if s['id'] == 'S10')
        self.assertEqual(source['pages'], '379')
        self.assertTrue(source['url'].endswith('/2019_US_0378.pdf'))
        dimensions = {d['item']: d for d in sources['dimension']}
        for row in gen.module('bushing').read('flange_single_sizes'):
            for field, value in row.items():
                if field in ('key', 'source', 'page', 'status'):
                    continue
                name = row['key'] + ' ' + field
                if not value:
                    self.assertNotIn(name, dimensions)
                    continue
                cited = dimensions[name]
                self.assertEqual(float(value), cited['value'])
                self.assertEqual((cited['source'], cited['page'], cited['status']),
                                 (['S10'], '379', 'labelled'))

    def test_inventory_does_not_claim_insertion_coverage(self):
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        for typ in ('LHFC', 'SLHFC'):
            with self.assertRaisesRegex(ValueError, 'valid type, not modeled'):
                gen.module('bushing').parse(typ + '12')

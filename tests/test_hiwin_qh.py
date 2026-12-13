"""Offline catalogue transcription and ordering grammar regression checks."""
import importlib.util
from pathlib import Path
import sys
import unittest

PATH = Path(__file__).resolve().parents[1] / 'vendors/hiwin/qh/guideway/src/catalogue.py'
SPEC = importlib.util.spec_from_file_location('qh_catalogue', PATH)
qh = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = qh
SPEC.loader.exec_module(qh)


class CatalogueTests(unittest.TestCase):
    def test_table_coverage(self):
        self.assertEqual(len(qh.BLOCKS), 44)
        self.assertEqual(len(qh.RAILS), 6)
        for key, row in qh.BLOCKS.items():
            self.assertEqual(row['source'], 'S'+row['page'])
            self.assertAlmostEqual(float(row['W']), float(qh.RAILS[row['size']]['WR'])+2*float(row['N']))
            self.assertAlmostEqual(float(row['W']), float(row['B'])+2*float(row['B1']))

    def test_each_block(self):
        for typ in qh.BLOCKS:
            with self.subTest(typ=typ):
                self.assertEqual(qh.catalogue(typ+'ZAH').block, typ)

    def test_assembly_and_rail(self):
        for size in qh.RAILS:
            self.assertEqual(qh.catalogue('HGR'+size+'R1600H').length, 1600)
            p = qh.catalogue('QHW'+size+'CA2R1600ZAP')
            self.assertEqual((p.kind, p.count), ('assembly', 2))

    def test_refusals_name_rules(self):
        for code in ('QHW15HAZAH', 'QHH25CBZAH', 'QHW25CAZBP', 'QHW35CAZAHM',
                     'QHW25CAZAH+KK/DD', 'HGR25R1600H+E2', 'QHW25CAZAH+RC'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'p[p]?\\.'):
                qh.catalogue(code)

    def test_no_proof_dependency(self):
        self.assertNotIn('pypdf', qh.__dict__)


class GrammarRegressionTests(unittest.TestCase):
    def test_printed_examples(self):
        p = qh.catalogue('QHW25CAE2R1600EZAPMII+KK/E2+RC')
        self.assertEqual(p.options, 'KK/E2+RC')
        self.assertEqual((p.axes, p.special, p.material), ('II', True, 'M'))
        self.assertEqual(qh.catalogue('QHW25CAEZAPM+KK/E2').options, 'KK/E2')
        self.assertEqual(qh.catalogue('HGR25R1600EPM+RC').options, 'RC')

    def test_accessory_group_refusals(self):
        for suffix in ('+', '+RC+RC', '+KK/RC', '+KK+E2', '+KK/E2+RC+RC'):
            with self.subTest(suffix=suffix), self.assertRaisesRegex(ValueError, 'p.94'):
                qh.catalogue('QHW25CA2R1600ZAP'+suffix)
        for code in ('QHW25CAZAH+KK/E2+RC', 'HGR25R1600H+KK+RC'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'p.94'):
                qh.catalogue(code)

    def test_length_bounds(self):
        for length in (100, 4000):
            self.assertEqual(qh.catalogue(f'HGR25R{length}H').length, length)
        for length in (99, 4001):
            for code in (f'HGR25R{length}H', f'QHW25CA2R{length}ZAP'):
                with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'p.95'):
                    qh.catalogue(code)

    def test_additional_table_coverage(self):
        import tomllib
        source = tomllib.loads((PATH.parent.parent/'sources.toml').read_text())
        dimensions = {r['key']: r for r in source['dimension']}
        for name, count in [('lubrication', 6), ('installation', 6), ('seals', 6), ('accessory-lengths', 11)]:
            rows = qh.read(name+'.csv')
            self.assertEqual(len(rows), count)
            for key, row in rows.items():
                for field, value in row.items():
                    if field in ('key', 'source', 'page', 'status'):
                        continue
                    self.assertGreater(float(value), 0)
                    citation = dimensions[f'{name}-{key}-{field}']
                    self.assertEqual((citation['source'], citation['page']), ([row['source']], row['page']))
            if name == 'accessory-lengths':
                for row in rows.values():
                    for option in ('SS', 'ZZ', 'DD', 'KK'):
                        self.assertGreaterEqual(float(row[option+'_max']), float(row[option]))

    def test_codes_file(self):
        for line in (PATH.parent.parent/'codes.txt').read_text().splitlines():
            code = line.strip()
            if not code or code.startswith('#'):
                continue
            with self.subTest(code=code):
                if code.startswith('!'):
                    with self.assertRaises(ValueError):
                        qh.catalogue(code[1:])
                else:
                    qh.catalogue(code)


class IndependentCheckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import types
        package = types.ModuleType('qh_check_package')
        package.__path__ = [str(PATH.parent)]
        sys.modules[package.__name__] = package
        import importlib
        cls.check = importlib.import_module('qh_check_package.check')

    def test_every_numeric_cell_has_a_spec(self):
        for key in qh.BLOCKS:
            part = qh.catalogue(key+'ZAH')
            specs = self.check.specifications(part)
            expected = {k for k, v in qh.BLOCKS[key].items()
                        if k not in ('key', 'size', 'source', 'page', 'status') and v != 'NONE'}
            self.assertEqual({s.label for s in specs}, expected)
        for size in qh.RAILS:
            specs = self.check.specifications(qh.catalogue('HGR'+size+'R1600H'))
            self.assertEqual({s.label for s in specs}, {'WR', 'HR', 'D', 'h', 'd', 'P', 'E', 'rail_kg_m'})

    def test_missing_geometry_fails_and_density_is_gap(self):
        for code in ('QHW25CAZAH', 'HGR25R1600H', 'QHW25CA2R1600ZAP'):
            rows = self.check.evaluate(qh.catalogue(code), {}, []).rows
            masses = [r for r in rows if r[1].endswith(('_kg', '_kg_m'))]
            self.assertTrue(masses)
            self.assertTrue(all(r[0] == 'GAP' and r[3] == '-' for r in masses))
            self.assertTrue(all(r[0] is False for r in rows if r not in masses))

    def test_bounds_are_measured_not_returned_from_catalogue(self):
        part = qh.catalogue('HGR25R1600H')
        model = {'bodies': [dict(closed=True, bbox=dict(min=[0, -12, 0], max=[1599, 12, 21]))]}
        rows = self.check.evaluate(part, model, []).rows
        by_name = {r[1]: r for r in rows}
        for name, actual in [('rail WR', '24.0000'), ('rail HR', '21.0000'),
                             ('rail ordered length', '1599.0000')]:
            self.assertIs(by_name[name][0], False)
            self.assertEqual(by_name[name][3], actual)
        self.assertEqual(self.check.rail_measurements({'bodies': model['bodies']*2}, []), {})

    def test_counterbore_pattern_and_split_faces(self):
        model = {'bodies': [dict(closed=True, bbox=dict(min=[0, -11.5, 0], max=[160, 11.5, 22]))]}
        faces = []
        for x in (20, 80, 140):
            for radius in (3.5, 5.5):
                for z, direction in ((0, 1), (22, -1)):
                    faces.append(dict(cylinder=dict(radius=radius, origin=[x, 0, z], axis=[0, 0, direction])))
        measured = self.check.rail_measurements(model, faces)
        self.assertEqual({k: measured[k] for k in ('WR', 'HR', 'd', 'D', 'P', 'E')},
                         dict(WR=23, HR=22, d=7, D=11, P=60, E=20))
        self.assertNotIn('h', measured)
        # Remove a bore at the middle station: coaxial matching must fail.
        missing = [f for f in faces if not (f['cylinder']['origin'][0] == 80 and f['cylinder']['radius'] == 3.5)]
        self.assertNotIn('P', self.check.rail_measurements(model, missing))
        # One wrong station must not be hidden by an average pitch.
        for face in faces:
            if face['cylinder']['origin'][0] == 80:
                face['cylinder']['origin'][0] = 81
        self.assertNotIn('P', self.check.rail_measurements(model, faces))
        # A misplaced hole cannot certify a centreline mounting pattern.
        faces[0]['cylinder']['origin'][1] = 1
        self.assertNotIn('d', self.check.rail_measurements(model, faces))


    def test_split_rims_require_complete_nonoverlapping_coverage(self):
        import math
        def arc(start, stop, x=30, y=5, z=22.7, radius=5.5):
            def point(t):
                return [x+radius*math.cos(t), y+radius*math.sin(t), z]
            return dict(start=point(start), mid=point((start+stop)/2),
                        end=point(stop), length=radius*abs(stop-start))
        for n in (2, 3, 7):
            arcs = [arc(.2+i*2*math.pi/n, .2+(i+1)*2*math.pi/n)
                    for i in range(n)]
            with self.subTest(pieces=n):
                rims = self.check.circular_rims(arcs)
                self.assertEqual(len(rims), 1)
                for actual, expected in zip(rims[0], (30, 5, 22.7, 5.5)):
                    self.assertAlmostEqual(actual, expected)
                self.assertEqual(self.check.circular_rims(arcs[:-1]), [])
                self.assertEqual(self.check.circular_rims(arcs+[arcs[0]]), [])
        # Two identical semicircles have the right total length, but no ring.
        half = arc(0, math.pi)
        self.assertEqual(self.check.circular_rims([half, half]), [])
        # Reversing individual arcs preserves the observed coverage.
        halves = [arc(0, math.pi), arc(2*math.pi, math.pi)]
        self.assertEqual(len(self.check.circular_rims(halves)), 1)
        halves[0]['length'] += .1
        self.assertEqual(self.check.circular_rims(halves), [])

    def test_split_rims_establish_counterbore_and_mounting_depth(self):
        import math
        def ring(x, y, z, radius):
            def point(t):
                return [x+radius*math.cos(t), y+radius*math.sin(t), z]
            return [dict(start=point(i*math.pi), mid=point((i+.5)*math.pi),
                         end=point((i+1)*math.pi), length=radius*math.pi)
                    for i in range(2)]
        edges = [e for x in (30, 90, 150)
                 for r, zs in ((3.5, (7, 22.7)), (5.5, (22.7, 29)))
                 for z in zs for e in ring(x, 5, z, r)]
        self.assertAlmostEqual(self.check.counterbore_depth(
            edges, [30, 90, 150], [7, 11], 7, 29, 5), 6.3)
        points = [(x, y) for x in (30, 90) for y in (-25, 25)]
        edges = [e for x, y in points for z in (31, 37)
                 for e in ring(x, y, z, 2.5)]
        self.assertAlmostEqual(self.check.mounting_depth(edges, points, 5, 7, 37), 6)

    def test_depth_from_boundary_rings_not_axis_origins(self):
        import copy
        import math
        model = {'bodies': [dict(closed=True, bbox=dict(
            min=[10, -6.5, 7], max=[170, 16.5, 29]))]}
        faces, edges = [], []
        for x in (30, 90, 150):
            for radius, levels in ((3.5, (7, 22.7)), (5.5, (22.7, 29))):
                faces.append(dict(cylinder=dict(radius=radius,
                    origin=[x, 5, -1234], axis=[0, 0, -1])))
                for z in levels:
                    edges.append(dict(start=[x+radius, 5, z],
                        end=[x+radius, 5, z], mid=[x-radius, 5, z],
                        length=2*math.pi*radius))
        part = qh.catalogue('HGR25R160H')
        measured = self.check.rail_measurements(model, faces, edges)
        self.assertAlmostEqual(measured['h'], 6.3)
        rows = {r[1]: r for r in self.check.evaluate(part, model, faces, edges).rows}
        self.assertEqual(rows['rail h'][3], '6.3000')
        self.assertIs(rows['rail h'][0], False)  # Printed 9, not synthetic 6.3.
        for reason in ('missing rim', 'wrong shoulder', 'unequal depth', 'incomplete ring', 'extra rim'):
            changed = copy.deepcopy(edges)
            if reason == 'missing rim':
                changed.pop()
            elif reason == 'extra rim':
                changed.append(copy.deepcopy(changed[-1]))
            elif reason == 'incomplete ring':
                changed[0]['length'] /= 2
            else:
                for i in ([1] if reason == 'wrong shoulder' else [1, 2]):
                    for key in ('start', 'end', 'mid'):
                        changed[i][key][2] -= 1
            with self.subTest(reason=reason):
                self.assertNotIn('h', self.check.rail_measurements(model, faces, changed))
        self.assertNotIn('h', self.check.rail_measurements(model, faces))

    def test_invalid_counterbores_cannot_certify_diameters(self):
        model = {'bodies': [dict(closed=True, bbox=dict(
            min=[0, -11.5, 0], max=[160, 11.5, 22]))]}
        cases = {
            'orphan bore': [(20, 3.5), (20, 5.5), (80, 5.5)],
            'different axes': [(20, 3.5), (21, 5.5)],
            'open at end': [(4, 3.5), (4, 5.5)],
            'open at sides': [(20, 3.5), (20, 12)],
            'overlapping stations': [(x, r) for x in (20, 25)
                                     for r in (3.5, 5.5)],
        }
        for reason, cylinders in cases.items():
            with self.subTest(reason=reason):
                faces = [dict(cylinder=dict(radius=r, origin=[x, 0, 0],
                                            axis=[0, 0, 1]))
                         for x, r in cylinders]
                observed = self.check.rail_measurements(model, faces)
                for label in ('d', 'D', 'P', 'E'):
                    self.assertNotIn(label, observed)
                self.assertEqual(observed['length'], 160)

    def test_single_station_measures_ends_but_not_pitch(self):
        model = {'bodies': [dict(closed=True, bbox=dict(
            min=[0, -11.5, 0], max=[40, 11.5, 22]))]}
        faces = [dict(cylinder=dict(radius=r, origin=[20, 0, 0],
                                    axis=[0, 0, 1])) for r in (3.5, 5.5)]
        observed = self.check.rail_measurements(model, faces)
        self.assertEqual(observed['E'], 20)
        self.assertEqual(observed['d'], 7)
        self.assertEqual(observed['D'], 11)
        self.assertNotIn('P', observed)

    def test_block_envelope_does_not_certify_assembly_height(self):
        part = qh.catalogue('QHW25CAZAH')
        model = {'bodies': [dict(closed=True, bbox=dict(
            min=[10, -40, 7], max=[110, 40, 43]))]}
        measured = self.check.block_measurements(model)
        self.assertEqual(measured, dict(L=100, W=80))
        rows = {r[1]: r for r in self.check.evaluate(part, model, []).rows}
        self.assertEqual(rows['block L'][3], '100.0000')
        self.assertEqual(rows['block W'][3], '80.0000')
        self.assertIs(rows['block H'][0], False)
        self.assertEqual(rows['block H'][3], '-')
        for bodies in ([], model['bodies']*2, [dict(closed=False)]):
            self.assertEqual(self.check.block_measurements(dict(bodies=bodies)), {})

    def test_tilted_holes_cannot_certify_nominal_diameters(self):
        model = {'bodies': [dict(closed=True, bbox=dict(
            min=[0, -11.5, 0], max=[160, 11.5, 22]))]}
        faces = [dict(cylinder=dict(radius=r, origin=[x, 0, 0], axis=[.01, 0, 1]))
                 for x in (20, 80, 140) for r in (3.5, 5.5)]
        observed = self.check.rail_measurements(model, faces)
        self.assertNotIn('d', observed)
        self.assertNotIn('P', observed)

    def test_bore_diameters_are_not_rounded(self):
        model = {'bodies': [dict(closed=True, bbox=dict(
            min=[0, -11.5, 0], max=[160, 11.5, 22]))]}
        faces = [dict(cylinder=dict(radius=r, origin=[x, 0, 0], axis=[0, 0, 1]))
                 for x in (20, 80, 140) for r in (3.500000123, 5.500000123)]
        observed = self.check.rail_measurements(model, faces)
        self.assertEqual(observed['d'], 7.000000246)
        self.assertEqual(observed['D'], 11.000000246)
        self.assertEqual(observed['P'], 60)


    def test_block_mounting_pattern_for_every_printed_variant(self):
        for key, row in qh.BLOCKS.items():
            with self.subTest(block=key):
                width, length = float(row['W']), float(row['L'])
                transverse, longitudinal = float(row['B']), float(row['C'])
                radius = float(row['nominal_hole'])/2
                model = {'bodies': [dict(closed=True, bbox=dict(
                    min=[0, -width/2, 0], max=[length, width/2, 30]))]}
                faces = [dict(cylinder=dict(radius=radius,
                         origin=[length/2+x, y, z], axis=[0, 0, direction]))
                         for x in (-longitudinal/2, longitudinal/2)
                         for y in (-transverse/2, transverse/2)
                         for z, direction in ((0, 1), (30, -1))]
                observed = self.check.block_measurements(model, faces)
                for label in ('B', 'B1', 'C', 'nominal_hole'):
                    self.assertAlmostEqual(observed[label], float(row[label]))
                self.assertNotIn('thread_depth', observed)
                # Losing one wall must not leave a certifiable rectangle.
                self.assertNotIn('B', self.check.block_measurements(model, faces[2:]))

    def test_every_printed_nominal_depth_has_an_independent_observation(self):
        import math
        for key, row in qh.BLOCKS.items():
            if row['thread_depth'] == 'NONE':
                continue
            with self.subTest(block=key):
                width, length = float(row['W']), float(row['L'])
                depth, radius = float(row['thread_depth']), float(row['nominal_hole'])/2
                top = depth+20
                model = dict(bodies=[dict(closed=True, bbox=dict(
                    min=[0, -width/2, 3], max=[length, width/2, top]))])
                points = [(length/2+x, y)
                          for x in (-float(row['C'])/2, float(row['C'])/2)
                          for y in (-float(row['B'])/2, float(row['B'])/2)]
                faces = [dict(cylinder=dict(radius=radius, origin=[x, y, -99],
                                           axis=[0, 0, -1])) for x, y in points]
                edges = [dict(start=[x+radius, y, z], end=[x+radius, y, z],
                              mid=[x-radius, y, z], length=2*math.pi*radius)
                         for x, y in points for z in (top-depth, top)]
                observed = self.check.block_measurements(model, faces, edges)
                self.assertAlmostEqual(observed['thread_depth'], depth)
                rows = {r[1]: r for r in self.check.evaluate(
                    qh.catalogue(key+'ZAC'), model, faces, edges).rows}
                self.assertIs(rows['block thread_depth'][0], True)

    def test_nominal_mounting_depth_uses_rims_not_axis_origins(self):
        import math
        model = {'bodies': [dict(closed=True, bbox=dict(
            min=[10, -40, 7], max=[110, 40, 37]))]}
        points = [(x, y) for x in (30, 90) for y in (-25, 25)]
        faces = [dict(cylinder=dict(radius=2.5, origin=[x, y, -1000],
                                   axis=[0, 0, 1])) for x, y in points]
        def rims(depth):
            return [dict(start=[x+2.5, y, z], end=[x+2.5, y, z],
                         mid=[x-2.5, y, z], length=5*math.pi)
                    for x, y in points for z in (37-depth, 37)]
        for depth in (6, 8.125):
            edges = rims(depth)
            observed = self.check.block_measurements(model, faces, edges)
            self.assertEqual(observed['thread_depth'], depth)
        # Printed QHH20CA depth is 6 mm; an observed 8.125 must fail.
        rows = {r[1]: r for r in self.check.evaluate(
            qh.catalogue('QHH20CAZAC'), model, faces, rims(8.125)).rows}
        self.assertIs(rows['block thread_depth'][0], False)
        self.assertEqual(rows['block thread_depth'][3], '8.1250')
        missing = rims(6)[1:]
        duplicate = rims(6)+[rims(6)[0]]
        partial = rims(6)
        partial[0]['length'] /= 2
        unequal = rims(6)
        for key in ('start', 'end', 'mid'):
            unequal[0][key][2] += 1
        for invalid in ([], missing, duplicate, partial, unequal, rims(30)):
            with self.subTest(edges=len(invalid)):
                self.assertNotIn('thread_depth', self.check.block_measurements(
                    model, faces, invalid))

    def test_block_pattern_observes_errors_without_catalogue_selection(self):
        model = {'bodies': [dict(closed=True, bbox=dict(
            min=[0, -40, 0], max=[100, 40, 30]))]}
        faces = [dict(cylinder=dict(radius=3.123456,
                 origin=[x, y, 0], axis=[0, 0, 1]))
                 for x in (20, 70) for y in (-25, 26)]
        observed = self.check.block_measurements(model, faces)
        self.assertEqual(observed['B'], 51)
        self.assertEqual(observed['C'], 50)
        self.assertEqual(observed['nominal_hole'], 6.246912)
        self.assertNotIn('B1', observed)
        faces[0]['cylinder']['origin'][0] += 1
        self.assertNotIn('B', self.check.block_measurements(model, faces))

    def test_intersecting_blocks_cannot_certify_assembly_dimensions(self):
        def body(lo, hi):
            return dict(closed=True, bbox=dict(min=lo, max=hi))
        rail = body([0, -11.5, 0], [400, 11.5, 22])
        first = body([20, -35, 6], [120, 35, 40])
        part = qh.catalogue('QHW25CA2R400ZAP')
        for start in (20, 21, 100, 119.999):
            second = body([start, -35, 6], [start+100, 35, 40])
            for bodies in ([rail, first, second], [second, rail, first]):
                with self.subTest(start=start, order=bodies):
                    model = dict(bodies=bodies)
                    self.assertIsNone(self.check.assembly_measurements(model, 2))
                    rows = self.check.evaluate(part, model, []).rows
                    dimensions = [r for r in rows if r[1] in
                                  ('block 1 H', 'block 2 H', 'rail ordered length')]
                    self.assertEqual(len(dimensions), 3)
                    self.assertTrue(all(r[0] is False for r in dimensions))
        # Touching end faces and separated blocks do not intersect.
        for start in (120, 120.001, 200):
            second = body([start, -35, 6], [start+100, 35, 40])
            self.assertIsNotNone(self.check.assembly_measurements(
                dict(bodies=[second, rail, first]), 2))

    def test_assembly_datums_and_each_block_are_independent(self):
        def body(lo, hi):
            return dict(closed=True, bbox=dict(min=lo, max=hi))
        rail = body([10, -11.5, 7], [170, 11.5, 29])
        first = body([20, -35, 13], [80, 35, 43])
        second = body([90, -35, 13], [150, 35, 44])
        model = dict(bodies=[second, rail, first])
        observed = self.check.assembly_measurements(model, 2)
        self.assertEqual(observed[0]['length'], 160)
        self.assertEqual(observed[1][0], dict(L=60, W=70, H=36, H1=6, N=23.5))
        self.assertEqual(observed[1][1]['H'], 37)
        part = qh.catalogue('QHW25CA2R160ZAP')
        rows = {r[1]: r for r in self.check.evaluate(part, model, []).rows}
        self.assertEqual(rows['block 1 H'][3], '36.0000')
        self.assertEqual(rows['block 2 H'][3], '37.0000')
        self.assertEqual(rows['rail ordered length'][3], '160.0000')
        self.assertIs(rows['rail h'][0], False)
        self.assertEqual(rows['block 1 block_kg'][0], 'GAP')
        self.assertEqual(rows['block 2 block_kg'][0], 'GAP')
        # Off-center geometry cannot establish a symmetric N dimension.
        second['bbox']['max'][1] += 1
        self.assertNotIn('N', self.check.assembly_measurements(model, 2)[1][1])
        for invalid in ([rail, first], [rail, first, first, second],
                        [first, second], [rail, rail, first]):
            self.assertIsNone(self.check.assembly_measurements(dict(bodies=invalid), 2))
        # A block outside the rail cannot supply assembled datum observations.
        second['bbox']['min'][0] = -1
        self.assertIsNone(self.check.assembly_measurements(model, 2))

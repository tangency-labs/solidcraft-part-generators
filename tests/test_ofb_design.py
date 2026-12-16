"""Straight design data and independent-check regressions without SolidCraft."""
import csv
import importlib.util
import io
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'vendors/misumi/ofb/oil-free-bushing'
SPEC = importlib.util.spec_from_file_location('ofb_design_src', ROOT / 'src/__init__.py',
                                            submodule_search_locations=[str(ROOT / 'src')])
PACKAGE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = PACKAGE
SPEC.loader.exec_module(PACKAGE)
from ofb_design_src.check import evaluate
from ofb_design_src.straight import SIZES
from ofb_design_src.tables import tables


class StraightDesign(unittest.TestCase):
    def test_recipe_configurations_cover_catalog_rows(self):
        commands = json.loads((ROOT / 'parametric/ofb-straight/ofb-straight.recipe.json').read_text())['commands']
        configurations = {c['params']['name']: c['params']['values'] for c in commands
                          if c['command'] == 'config.row'}
        self.assertEqual(set(configurations), {kind+size for kind, size in SIZES})
        for (kind, size), spec in SIZES.items():
            self.assertEqual(configurations[kind+size], {
                'param:bore_d': f"{float(spec['bore_mm'])+(float(spec['bore_lower_mm'])+float(spec['bore_upper_mm']))/2:.4f}",
                'param:outer_d': f"{float(spec['outer_mm'])+(float(spec['outer_lower_mm'])+float(spec['outer_upper_mm']))/2:.4f}",
                'param:guide_d': str(float(spec['outer_mm'])-.04) if kind == 'MPBZU' else f"{float(spec['outer_mm'])+(float(spec['outer_lower_mm'])+float(spec['outer_upper_mm']))/2:.4f}"})
        envelope = next(c['params'] for c in commands
                        if c['command'] == 'solid.cylinder' and c['params']['name'] == 'OutsideEnvelope')
        self.assertEqual(envelope['height'], 'length-0.2-0.5')
        # There are no rounds; no fillet pair can collide at any size/length.
        self.assertFalse(any('fillet' in c['command'] for c in commands))

    def test_tables_are_generated_and_cells_fit(self):
        for name, rows in tables('ofb-straight').items():
            stream = io.StringIO()
            csv.writer(stream, lineterminator='\n').writerows(rows)
            self.assertEqual((ROOT / 'parametric/ofb-straight/tables' / name).read_text(), stream.getvalue())
            self.assertTrue(all(len(str(cell)) <= 512 for row in rows for cell in row))

    def test_missing_geometry_fails_real_dimensions_and_keeps_gaps(self):
        rows = evaluate('MPBZ5-8', {}, []).rows
        self.assertTrue(any(r[0] is False and r[1] == 'd bore diameter' for r in rows))
        gaps = [r for r in rows if r[0] == 'GAP']
        self.assertEqual(len(gaps), 7)
        self.assertTrue(all(r[0] is not False for r in gaps))

    def test_measurements_drive_rows_including_missing_bore(self):
        measurement = {'bodies': [{'closed': True, 'bbox': {'min': [0, -4.50525, -4.50525], 'max': [7.8, 4.50525, 4.50525]}}]}
        faces = [{'cylinder': {'axis': [1, 0, 0], 'origin': [0, 0, 0], 'radius': r}} for r in (2.508, 4.50525)]
        rows = evaluate('MPBZ5-8', measurement, faces).rows
        self.assertFalse(any(r[0] is False for r in rows))
        faces[0]['cylinder']['radius'] = 2.7
        rows = evaluate('MPBZ5-8', measurement, faces).rows
        self.assertTrue(any(r[0] is False and r[1] == 'd bore diameter' for r in rows))

    def test_nominal_dimensions_are_outside_printed_fit_bands(self):
        measurement = {'bodies': [{'closed': True, 'bbox': {
            'min': [0, -4.5, -4.5], 'max': [8, 4.5, 4.5]}}]}
        faces = [{'cylinder': {'axis': [1, 0, 0], 'origin': [0, 0, 0], 'radius': r}}
                 for r in (2.5, 4.5)]
        rows = evaluate('MPBZ5-8', measurement, faces).rows
        failed = {r[1] for r in rows if r[0] is False}
        self.assertTrue({'L overall length', 'd bore diameter',
                         'D outside diameter axis 1', 'D outside diameter axis 2'} <= failed)

    def test_every_size_at_fit_midpoints(self):
        for (kind, size), spec in SIZES.items():
            with self.subTest(kind=kind, size=size):
                code = kind + size + '-' + spec['lengths_mm'].split('|')[0]
                bore = float(spec['bore_mm']) + (float(spec['bore_lower_mm']) + float(spec['bore_upper_mm']))/2
                outer = float(spec['outer_mm']) + (float(spec['outer_lower_mm']) + float(spec['outer_upper_mm']))/2
                length = float(spec['lengths_mm'].split('|')[0]) - .2
                measurement = {'bodies': [{'closed': True, 'bbox': {
                    'min': [0, -outer/2, -outer/2], 'max': [length, outer/2, outer/2]}}]}
                faces = [{'cylinder': {'axis': [1, 0, 0], 'origin': [0, 0, 0], 'radius': r}}
                         for r in (bore/2, outer/2)]
                if kind == 'MPBZU':
                    faces.append({'cylinder': {'axis': [1, 0, 0], 'origin': [length-.5, 0, 0],
                                               'radius': (float(spec['outer_mm'])-.04)/2}})
                self.assertFalse(any(r[0] is False for r in evaluate(code, measurement, faces).rows))

    def test_fit_table_boundary_examples(self):
        # Distinct printed cells on pp.442–443, including A variants and
        # thin-wall sizes that fall in different outside-fit groups.
        expected = {
            ('MPBZ', '5'): ('.010', '.022', '.006', '.015'),
            ('MPBZ', '20A'): ('.020', '.041', '.008', '.021'),
            ('MPBZ', '25A'): ('.020', '.041', '.009', '.025'),
            ('MPBZ', '100'): ('.036', '.071', '.013', '.035'),
            ('MPBZU', '10'): ('.013', '.028', '.007', '.018'),
            ('MPBZU', '50'): ('.025', '.050', '.011', '.030'),
        }
        for key, values in expected.items():
            with self.subTest(key=key):
                self.assertEqual(tuple(float(SIZES[key][field]) for field in (
                    'bore_lower_mm', 'bore_upper_mm', 'outer_lower_mm', 'outer_upper_mm')),
                    tuple(map(float, values)))

    def test_printed_end_details_stay_gaps_for_every_size(self):
        from ofb_design_src.end_details import details
        for kind, size in SIZES:
            spec = SIZES[kind, size]
            rows = evaluate(kind + size + '-' + spec['lengths_mm'].split('|')[0], {}, []).rows
            expected = details(kind)
            self.assertEqual(len(expected), 6 if kind == 'MPBZ' else 3)
            for detail in expected:
                matches = [r for r in rows if r[1] == detail['dimension']]
                self.assertEqual(len(matches), 1)
                self.assertEqual(matches[0][0], False if detail['dimension'] ==
                                 'inlet guide diameter deviation from nominal D' else 'GAP')
                self.assertIn('p.' + spec['page'], matches[0][5])
                self.assertLessEqual(float(detail['lower']), float(detail['upper']))

    def test_end_detail_labels_match_printed_ranges(self):
        from ofb_design_src.end_details import details
        expected = {
            'MPBZ': [(0.3, 0.5, 'mm'), (1, 3, 'mm'), (15, 15, 'deg'),
                     (1, 3, 'mm'), (10, 10, 'deg'), (0, 4, 'mm')],
            'MPBZU': [(0.2, 0.3, 'mm'), (0.5, 1, 'mm'), (-0.05, -0.03, 'mm')],
        }
        for kind, printed in expected.items():
            self.assertEqual([(float(r['lower']), float(r['upper']), r['unit'])
                              for r in details(kind)], printed)

    def test_off_axis_bore_cannot_substitute_for_missing_geometry(self):
        measurement = {'bodies': [{'closed': True, 'bbox': {
            'min': [0, -4.50525, -4.50525], 'max': [7.8, 4.50525, 4.50525]}}]}
        for radii in ((2.508,), (2.508, 4.50525)):
            faces = [{'cylinder': {'axis': [1, 0, 0],
                      'origin': [0, 1 if r == 2.508 else 0, 0], 'radius': r}}
                     for r in radii]
            failed = {r[1] for r in evaluate('MPBZ5-8', measurement, faces).rows
                      if r[0] is False}
            self.assertTrue({'d bore diameter', 'D cylindrical outside diameter',
                             'N radial wall'} <= failed)

    def test_bounds_cannot_substitute_for_incorrect_outer_cylinder(self):
        measurement = {'bodies': [{'closed': True, 'bbox': {
            'min': [0, -4.50525, -4.50525], 'max': [7.8, 4.50525, 4.50525]}}]}
        faces = [{'cylinder': {'axis': [-1, 0, 0], 'origin': [3, 0, 0], 'radius': r}}
                 for r in (2.508, 4.4)]
        failed = {r[1] for r in evaluate('MPBZ5-8', measurement, faces).rows
                  if r[0] is False}
        self.assertIn('D cylindrical outside diameter', failed)
        self.assertIn('N radial wall', failed)


class BronzeDesign(unittest.TestCase):
    def test_bronze_rows_and_tables_cover_each_size_once(self):
        import tomllib
        from ofb_design_src.bronze import SIZES, COPPER_SIZES
        bronze_sizes = dict(SIZES)
        bronze_sizes.update(COPPER_SIZES)
        owners = {}
        for design, kinds in [('ofb-bronze-straight', ('SHBZ', 'SHBR')),
                              ('ofb-bronze-shoulder', ('SHFZ', 'MPGZ'))]:
            folder = ROOT / 'parametric' / design
            manifest = tomllib.loads((folder / 'generator.toml').read_text())
            commands = json.loads((folder / (design + '.recipe.json')).read_text())['commands']
            configurations = {c['params']['name']: c['params']['values'] for c in commands
                              if c['command'] == 'config.row'}
            expected = {kind+size for kind, size in bronze_sizes if kind in kinds}
            self.assertEqual(set(configurations), expected)
            self.assertEqual(set(manifest['rows']), expected)
            for name, rows in tables(design).items():
                stream = io.StringIO()
                csv.writer(stream, lineterminator='\n').writerows(rows)
                self.assertEqual((folder / 'tables' / name).read_text(), stream.getvalue())
                self.assertTrue(all(len(str(c)) <= 512 for row in rows for c in row))
            for key in configurations:
                owners.setdefault(key, []).append(design)
            for (kind, size), spec in bronze_sizes.items():
                if kind not in kinds:
                    continue
                config = configurations[kind+size]
                for param, field in [('bore_d', 'bore'), ('outer_d', 'outer')]:
                    value = float(config['param:'+param])
                    lo = float(spec[field+'_mm']) + float(spec[field+'_lower_mm'])
                    hi = float(spec[field+'_mm']) + float(spec[field+'_upper_mm'])
                    self.assertAlmostEqual(value, (lo+hi)/2)
                if kind in ('SHFZ', 'MPGZ'):
                    self.assertEqual(float(config['param:flange_d']), float(spec['flange_d_mm']))
                    thickness = float(config['param:flange_t'])
                    self.assertAlmostEqual(thickness, float(spec['flange_t_mm']) +
                                           (float(spec['flange_t_lower_mm']) +
                                            float(spec['flange_t_upper_mm']))/2)
                    self.assertGreater(float(config['param:flange_d']), float(config['param:outer_d']))
                    for length in spec['lengths_mm'].split('|'):
                        self.assertLess(thickness, float(length)-.2)
                for length in spec['lengths_mm'].split('|'):
                    self.assertGreater(float(length)-.2, 0)
            cylinders = [c['params'] for c in commands if c['command'] == 'solid.cylinder']
            self.assertEqual([c['name'] for c in cylinders],
                             ['Barrel', 'Shoulder', 'ThroughBore'] if 'SHFZ' in kinds
                             else [])
            if cylinders:
                self.assertEqual(cylinders[-1]['operation'], 'cut')
                self.assertEqual(cylinders[-1]['height'], 'length+2')
            else:
                self.assertEqual(sum(c['command'] == 'solid.revolve' for c in commands), 1)
            if 'SHFZ' in kinds:
                self.assertEqual(cylinders[1]['operation'], 'add')
                self.assertEqual(cylinders[1]['base'], [0, 0, 0])
            # End rounds are in the half-section, without separate fillet features.
            self.assertFalse(any('fillet' in c['command'] for c in commands))
        self.assertEqual(len(owners), len(bronze_sizes))
        self.assertTrue(all(len(value) == 1 for value in owners.values()))


class RoundFlangeDesign(unittest.TestCase):
    def test_all_round_sizes_have_one_reader_and_cited_parameters(self):
        from ofb_design_src.flange import SIZES as original_sizes
        from ofb_design_src.bronze_flange import SIZES as bronze_sizes
        from ofb_design_src.g6_flange import SIZES as g6_sizes
        flange_sizes = dict(original_sizes)
        flange_sizes.update(g6_sizes)
        flange_sizes.update({("SHTZ", size): row for size, row in bronze_sizes.items()})
        owners = set()
        for count in (2, 4):
            name = f'ofb-round-{count}'
            folder = ROOT / 'parametric' / name
            commands = json.loads((folder / (name+'.recipe.json')).read_text())['commands']
            configs = {c['params']['name']: c['params']['values'] for c in commands
                       if c['command'] == 'config.row'}
            expected = {kind+size: r for (kind, size), r in flange_sizes.items()
                        if kind in ('MPTZ', 'SHTZ', 'MPKZ', 'MPTP') and int(r['hole_count']) == count}
            self.assertEqual(configs.keys(), expected.keys())
            self.assertFalse(owners.intersection(configs))
            owners.update(configs)
            for key, row in expected.items():
                values = configs[key]
                for param, field in [('flange_d', 'flange_d_mm'), ('mount_d', 'hole_d_mm'),
                                     ('recess_d', 'counterbore_d_mm'),
                                     ('recess_depth', 'counterbore_depth_mm'), ('mount_pcd', 'pcd_mm')]:
                    self.assertEqual(float(values['param:'+param]), float(row[field]))
                for param, nominal, prefix in [('bore_d', row['size'], 'bore'),
                                               ('outer_d', row['outer_mm'], 'outer'),
                                               ('flange_t', row['flange_t_mm'], 'flange_t')]:
                    self.assertAlmostEqual(float(values['param:'+param]), float(nominal) +
                                           (float(row[prefix+'_lower_mm'])+float(row[prefix+'_upper_mm']))/2)
                # Independent fit/spacing checks over every length: counterbores
                # clear the central bore, each other and the flange perimeter.
                pitch = float(row['pcd_mm'])
                recess = float(row['counterbore_d_mm'])
                bore_max = float(row['size'])+float(row['bore_upper_mm'])
                self.assertGreater(pitch-recess, bore_max)
                self.assertLess(pitch+recess, float(row['flange_d_mm']))
                self.assertLess(recess, pitch/(2**.5) if count == 4 else pitch)
                self.assertLess(float(row['counterbore_depth_mm']), float(values['param:flange_t']))
                for length in row['lengths_mm'].split('|'):
                    self.assertLess(float(values['param:flange_t']), float(length)-.2)
            cylinders = [c['params'] for c in commands if c['command'] == 'solid.cylinder']
            holes = [c for c in cylinders if c['name'].startswith('Clearance')]
            recesses = [c for c in cylinders if c['name'].startswith('Counterbore')]
            self.assertEqual(len(holes), count)
            self.assertEqual(len(recesses), count)
            self.assertTrue(all(c['operation'] == 'cut' and c['axis'] == 'X' for c in holes+recesses))
            self.assertEqual([c['base'][1:] for c in holes],
                             [[0, 'mount_pcd/2'], [0, '-mount_pcd/2']] +
                             ([['mount_pcd/2', 0], ['-mount_pcd/2', 0]] if count == 4 else []))
            # No fillets exist, so there are no adjacent rounds that can collide.
            self.assertFalse(any('fillet' in c['command'] for c in commands))
            for filename, rows in tables(name).items():
                stream = io.StringIO()
                csv.writer(stream, lineterminator='\n').writerows(rows)
                self.assertEqual((folder / 'tables' / filename).read_text(), stream.getvalue())
                self.assertTrue(all(len(str(cell)) <= 512 for row in rows for cell in row))
        self.assertEqual(len(owners), 42)

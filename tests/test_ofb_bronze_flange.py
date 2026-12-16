"""SHTZ ordering limits and independent geometry requirements, US p.450."""
from test_ofb_flange import guide_edges
import unittest
from runtime import registry


class BronzeFlange(unittest.TestCase):
    def test_catalog_conflicts_refused_without_losing_printed_values(self):
        from runtime.fieldtemplate import Refusal
        gen = registry.find('SHTNZ16-25')
        module = gen.module('bronze_flange')
        for code in ('SHTNZ8-25', 'SHTNZ25-60', 'SHTNZ30-70'):
            with self.subTest(code=code):
                with self.assertRaises(Refusal) as caught:
                    gen.parse(code)
                self.assertEqual(caught.exception.kind, 'not_modelled')
                self.assertEqual(str(caught.exception), module.CONFLICT_MESSAGE)
                size, length = code[5:].split('-')
                self.assertIn(length, module.COMPACT[size]['lengths_mm'].split('|'))
        # Each compact topology uses the same diagnostic as the independent checker.
        for count in (2, 4):
            reader = (gen.dir / 'parametric' / f'ofb-compact-{count}' / 'generator.rhai').read_text()
            self.assertIn('refuse("not_modelled", "' + module.CONFLICT_MESSAGE + '")', reader)
        for code in module.samples():
            gen.parse(code)
        for code in ('SHTZ8-25', 'SHTZ25-60', 'SHTZ30-70',
                     'SHTNZ8-20', 'SHTNZ25-50', 'SHTNZ30-60'):
            gen.parse(code)

    def test_all_printed_sizes_and_lengths(self):
        gen = registry.find('SHTZ16-25')
        module = gen.module('bronze_flange')
        expected = {'6': '15', '8': '20|25', '10': '25|30', '12': '25|30',
                    '16': '25|30|35|40', '20': '30|35|40|50',
                    '25': '30|35|40|50|60', '30': '35|40|50|60|70'}
        self.assertEqual({k: v['lengths_mm'] for k, v in module.SIZES.items()}, expected)
        for code in module.samples():
            if code.startswith('SHTNZ'):
                continue
            with self.subTest(code=code):
                part = gen.parse(code)
                self.assertEqual(part.spec['source'], 'S450')
                self.assertEqual(part.spec['page'], '450')
                self.assertEqual(part.spec['type'], 'SHTZ')
                rows = gen.module('round_check').evaluate(code, {}, []).rows
                self.assertTrue(any(row[0] is False for row in rows))
                gaps = [row for row in rows if row[0] == 'GAP']
                self.assertEqual({row[1] for row in gaps},
                                 {'flange-back undercut'})
                self.assertTrue(all(row[5] == 'S450 2019 US p.450' for row in rows))

    def test_no_invented_sizes_lengths_or_options(self):
        gen = registry.find('SHTZ16-25')
        for code in ('SHTZ6-20', 'SHTZ13-25', 'SHTZ30-30', 'SHTZ16-25-T'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, '2019 US p.450'):
                gen.parse(code)
        with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
            gen.parse('E-SHTZ16-25')

    def test_compact_every_size_and_missing_measurements(self):
        gen = registry.find('SHTNZ16-25')
        module = gen.module('bronze_flange')
        self.assertEqual(set(module.COMPACT), {'6', '8', '10', '12', '16', '20', '25', '30'})
        for code in module.samples():
            if not code.startswith(('SHTNZ', 'MPTNZ')):
                continue
            with self.subTest(code=code):
                spec = gen.parse(code).spec
                checker = gen.module('round_check')
                points = checker.positions(spec)
                self.assertEqual(len(points), int(spec['hole_count']))
                self.assertEqual(max(z for y, z in points)*2, float(spec['compact_height_mm']))
                if spec['flat_spacing_mm']:
                    self.assertEqual(max(y for y, z in points)*2, float(spec['flat_spacing_mm']))
                rows = checker.evaluate(code, {}, []).rows
                self.assertTrue(any(row[0] is False and row[1] == 'D+6 compact flange width' for row in rows))
                self.assertEqual(sum(row[0] == 'GAP' for row in rows), 1)
        for code in ('SHTNZ6-20', 'SHTNZ13-25', 'SHTNZ16-25-T'):
            with self.assertRaisesRegex(ValueError, '2019 US p.450'):
                gen.parse(code)

    def test_compact_measurements_reject_wrong_mounting_pattern(self):
        gen = registry.find('SHTNZ16-25')
        checker = gen.module('round_check')
        for code in gen.module('bronze_flange').samples() + [
                c for c in gen.module('flange').samples() if c.startswith('MPTNZ')]:
            if not code.startswith(('SHTNZ', 'MPTNZ')):
                continue
            spec = gen.parse(code).spec
            def midpoint(field, prefix):
                return float(spec[field]) + (float(spec[prefix+'_lower_mm']) +
                                             float(spec[prefix+'_upper_mm']))/2
            radii = [midpoint('size', 'bore')/2, midpoint('outer_mm', 'outer')/2,
                     float(spec['flange_d_mm'])/2]
            faces = [{'cylinder': {'axis': [1, 0, 0], 'origin': [0, 0, 0], 'radius': r}}
                     for r in radii]
            for y, z in checker.positions(spec):
                for field in ('hole_d_mm', 'counterbore_d_mm'):
                    faces.append({'cylinder': {'axis': [1, 0, 0], 'origin': [0, y, z],
                                               'radius': float(spec[field])/2}})
            half_width = (float(spec['outer_mm'])+6)/2
            half_height = float(spec['flange_d_mm'])/2
            measurement = {'bodies': [{'closed': True, 'bbox': {
                'min': [0, -half_width, -half_height],
                'max': [midpoint('length_mm', 'length'), half_width, half_height]}}]}
            depths = [float(spec['counterbore_depth_mm'])]*int(spec['hole_count'])
            with self.subTest(code=code):
                rows = checker.evaluate(code, measurement, faces,
                                        midpoint('flange_t_mm', 'flange_t'), depths,
                                        edges=guide_edges(midpoint('length_mm', 'length'),
                                                          midpoint('outer_mm', 'outer')/2,
                                                          1.75 if spec['type']=='SHTNZ' else 2, spec=spec)).rows
                self.assertFalse(any(row[0] is False for row in rows))
                faces[-1]['cylinder']['origin'][1] += 1
                rows = checker.evaluate(code, measurement, faces,
                                        midpoint('flange_t_mm', 'flange_t'), depths,
                                        edges=guide_edges(midpoint('length_mm', 'length'),
                                                          midpoint('outer_mm', 'outer')/2,
                                                          1.75 if spec['type']=='SHTNZ' else 2, spec=spec)).rows
                self.assertTrue(any(row[0] is False for row in rows))

    def test_compact_recipes_cover_catalog_and_clear_mounts(self):
        import json
        import math
        gen = registry.find('SHTNZ16-25')
        specs = {'SHTNZ'+s: r for s, r in gen.module('bronze_flange').COMPACT.items()}
        specs.update({k+s: r for (k, s), r in gen.module('flange').SIZES.items() if k == 'MPTNZ'})
        specs.update({k+s: r for (k, s), r in gen.module('g6_flange').SIZES.items() if k == 'MPTNP'})
        owners = set()
        for count in (2, 4):
            folder = gen.dir / 'parametric' / ('ofb-compact-'+str(count))
            commands = json.loads((folder / (folder.name+'.recipe.json')).read_text())['commands']
            configs = {c['params']['name']: c['params']['values'] for c in commands
                       if c['command'] == 'config.row'}
            expected = {s for s, r in specs.items() if int(r['hole_count']) == count}
            self.assertEqual(set(configs), expected)
            self.assertFalse(owners.intersection(configs))
            owners.update(configs)
            self.assertFalse(any('fillet' in c['command'] for c in commands))
            for key, values in configs.items():
                row = specs[key]
                self.assertEqual(float(values['param:flat_width']), float(row['outer_mm'])+6)
                self.assertEqual(float(values['param:mount_a']), float(row['compact_height_mm']))
                self.assertEqual(float(values['param:mount_f']), float(row['flat_spacing_mm'] or 0))
                points = gen.module('round_check').positions(row)
                radius = float(row['counterbore_d_mm'])/2
                for y, z in points:
                    self.assertLess(abs(y)+radius, float(values['param:flat_width'])/2)
                    self.assertLess(math.hypot(y, z)+radius, float(row['flange_d_mm'])/2)
                    self.assertGreater(math.hypot(y, z)-radius,
                                       (float(row['size'])+float(row['bore_upper_mm']))/2)
                for i, a in enumerate(points):
                    for b in points[i+1:]:
                        self.assertGreater(math.dist(a, b), 2*radius)
        self.assertEqual(len(owners), 29)

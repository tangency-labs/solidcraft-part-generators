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

class ShaftSupportTests(unittest.TestCase):
    def test_samples(self):
        for code in (GEN/'codes.txt').read_text().splitlines():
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
            extension = float(values['param:slit_extension'])
            self.assertEqual(extension, 4 if row['name'] in ('3', '4') else 0)
            s = holder.SIZES[row['name']]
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
        good = {'S': 6, 'W': 18, 'slit': 2}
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
                    self.assertEqual(len(commands), 5)
                    for command in commands[2:]:
                        points = [item['point'] for item in command['params']['items']]
                        self.assertEqual(points[0][0], float(row['T'])/4)
                    # The foot probe lies between the stem and mounting hole.
                    y = commands[2]['params']['items'][0]['point'][1]
                    self.assertGreater(y, float(row['W'])/2)
                    self.assertLess(y, float(row['L1'])/2-float(row['mount_d'])/2)
                    return [{'bodies': []}, {'faces': []}]+[{'distance_mm': float(row[k])} for k in ('S','W','slit')]
                with patch.object(checker, 'run_measure', side_effect=run):
                    checker.check(part, None, None)

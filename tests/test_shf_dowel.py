"""Dowel topology, catalog restrictions and independent probe regressions."""
import importlib.util
import json
import unittest
from test_shf import GEN, holder


class DowelTests(unittest.TestCase):
    def test_every_height_and_material(self):
        for size, row in holder.DOWEL_SIZES.items():
            for typ in holder.DOWEL_TYPES:
                for height in row['heights'].split('|'):
                    part = holder.parse(f'{typ}{size}-{height}')
                    self.assertEqual(part.spec, row)
                    self.assertEqual(float(row['dowel_d']), 4 if int(size) <= 16 else 5)
                    self.assertEqual(float(row['dowel_depth']), 5 if int(size) <= 16 else 7)
                    # The blind floor stays beneath the shaft bore.
                    self.assertLess(float(row['dowel_depth']), part.height-float(row['D'])/2)

    def test_parenthesized_heights_refused(self):
        for size in ('8', '10', '12', '13', '15', '16', '25', '35'):
            height = holder.SIZES[size]['heights'].split('|')[0]
            for typ in holder.DOWEL_TYPES:
                with self.assertRaisesRegex(ValueError, 'selectable height'):
                    holder.parse(f'{typ}{size}-{height}')

    def test_named_feature_and_configuration(self):
        recipe = json.loads((GEN/'parametric/shst-dowel/shst-dowel.recipe.json').read_text())
        commands = recipe['commands']
        hole = next(c['params'] for c in commands if c['params'].get('name') == 'LocatingDowelHole')
        self.assertEqual(hole['base'], ['depth/2', 0, -1])
        self.assertEqual(hole['height'], 'dowel_depth+1')
        self.assertEqual(hole['axis'], 'Z')
        rows = {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}
        self.assertEqual(set(rows), set(holder.DOWEL_SIZES))
        for size, row in holder.DOWEL_SIZES.items():
            for key in ('dowel_d', 'dowel_depth'):
                self.assertEqual(float(rows[size]['param:'+key]), float(row[key]))
        self.assertFalse(any(c['command'].endswith('.fillet') for c in commands))

    def test_independent_dowel_checks_and_probe(self):
        spec = importlib.util.spec_from_file_location('dowel_check', GEN/'src/check.py')
        checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(checker)
        for size, row in holder.DOWEL_SIZES.items():
            part = holder.parse(f'SHSTBK{size}-'+row['heights'].split('|')[0])
            depth, length = float(row['T']), float(row['L'])
            measurement = {'bodies': [{'closed': True, 'bbox': {'min': [0, -length/2, 0],
                'max': [depth, length/2, part.height+float(row['top_extra'])]}}]}
            face = {'cylinder': {'radius': float(row['dowel_d'])/2, 'axis': [0, 0, 1], 'origin': [depth/2, 0, 0]}}
            for faces, planar, expected in [([face], {'dowel depth': float(row['dowel_depth'])}, True),
                                             ([], {}, False), ([face], {'dowel depth': 999}, False)]:
                rows = checker.evaluate(part, measurement, faces, planar).rows
                selected = [r for r in rows if r[1] in ('Q', 'dowel depth', 'dowel hole count', 'dowel center T/2', 'dowel center L/2')]
                self.assertEqual(len(selected), 5)
                self.assertEqual(all(r[0] is True for r in selected), expected)
            captured = []
            def measure(design, commands, out, name):
                captured.extend(commands)
                return [measurement, {'faces': [face]}]+[{'distance_mm': None}]*(len(commands)-2)
            checker.run_measure = measure
            checker.check(part, 'unused', 'unused')
            points = captured[-1]['params']['items']
            self.assertEqual(points[1]['point'], [depth/2, 0, float(row['dowel_depth'])])

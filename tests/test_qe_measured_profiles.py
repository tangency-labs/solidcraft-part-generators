"""Measured catalog paths remain separate from dimension assertions."""
import importlib
import unittest

proof = importlib.import_module('vendors.hiwin.qe.guideway.src.proof')


class MeasuredProfiles(unittest.TestCase):
    def test_curve_control_points_and_size_scaling(self):
        for shape in ('QEH', 'QEW'):
            reference = proof.measured_cap_segments(shape + '30CA')
            self.assertTrue(reference)
            self.assertTrue(any(kind == 'c' for kind, _ in reference))
            for kind, points in reference:
                self.assertEqual(len(points), 4 if kind == 'c' else 2)
            for size in (15, 20, 25, 35):
                model = f'{shape}{size}CA'
                scaled = proof.measured_cap_segments(model)
                self.assertEqual(len(reference), len(scaled))
                for (_, original), (_, actual) in zip(reference, scaled):
                    for a, b in zip(original, actual):
                        for axis, dimension in enumerate(('W', 'H')):
                            factor = float(proof.BLOCKS[model][dimension]) / float(proof.BLOCKS[shape+'30CA'][dimension])
                            self.assertAlmostEqual(b[axis], a[axis] * factor)

    def test_rail_sketches_use_the_measured_points(self):
        import json
        from pathlib import Path
        root = Path(__file__).resolve().parents[1] / 'vendors/hiwin/qe/guideway'
        reference = proof.measured_rail_points('QEH30CA')
        self.assertGreater(len(reference), 30)
        for path in (root / 'parametric').glob('*/*.recipe.json'):
            self.assertLess(path.stat().st_size, 200 * 1024)
            commands = json.loads(path.read_text())['commands']
            sketches = [i for i, c in enumerate(commands)
                        if c['command'] == 'sketch.create'
                        and c['params']['name'] == 'Rail measured profile']
            if path.parent.name == 'qe-guideway':
                self.assertFalse(sketches)
                continue
            self.assertEqual(len(sketches), 1)
            points = commands[sketches[0]+1]['params']['points']
            self.assertEqual(len(points), len(reference))
            for size in (15, 20, 25, 30, 35):
                row = proof.BLOCKS[f'QEH{size}CA']
                values = dict(rail_width=float(row['WR']), rail_height=float(row['HR']))
                actual = [(-eval(x, {'__builtins__': {}}, values),
                            eval(z, {'__builtins__': {}}, values)) for x, z in points]
                for a, b in zip(actual, proof.measured_rail_points(f'QEH{size}CA')):
                    for x, y in zip(a, b):
                        self.assertAlmostEqual(x, y)
                self.assertAlmostEqual(max(x for x, z in actual)-min(x for x, z in actual), values['rail_width'])
                self.assertAlmostEqual(max(z for x, z in actual), values['rail_height'])
                self.assertAlmostEqual(min(z for x, z in actual), 0)

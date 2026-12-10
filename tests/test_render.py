"""Render script arguments, setup and resource refusals with a fake CLI."""
import json
import unittest
from visualrepo import VisualRepo


class Render(VisualRepo, unittest.TestCase):
    def test_defaults_and_setup(self):
        r = self.script('render', 'PART 1')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('OK    PART 1  part-1-render.png  1280x800, 128 samples', r.stdout)
        self.assertTrue((self.root / 'vendors/example/shots/part-1-render.png').exists())
        setup = json.loads((self.root / 'out/render/part-1.sc').read_text())
        self.assertEqual(setup, [
            {'command': 'render.settings.set', 'params': {'name': 'parts-render', 'set': {
                'width': 1280, 'height': 800, 'camera': {'eye': [1, 2, 3], 'fov': 0.6}, 'exposure_ev': 0.3,
                'job': {'method': 'cpu_raytrace', 'options': {'budget': 'studio', 'shadows': True,
                    'path': {'max_depth': 3}, 'progressive': {'samples_per_pixel': 128}}}}}},
            {'command': 'render.library.environment.apply', 'params': {'id': 'HDR-002', 'name': 'parts-render'}},
            {'command': 'render.stage.ground', 'params': {'name': 'parts-render'}}])
        self.assertEqual(self.calls()[0][1][-7:], ['--setup', 'parts-render', '--out', str(self.root / 'vendors/example/shots/part-1-render.png'), '--overwrite', '--timeout', '3600'])

    def test_budget_cap_retry_and_custom_paths(self):
        r = self.script('render', 'PART 1', '--budget', 'compact', '--width', '1024', '--height', '1024',
                     '--samples', '32', '--out-dir', 'images', '--work', 'work', '--timeout', '12',
                     '--max-depth', '5', '--exposure', '1.5', responses=[(1, 'LimitExceeded'), (0, '')])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('using 16', r.stdout)
        self.assertIn('retrying with 8', r.stdout)
        setup = json.loads((self.root / 'work/part-1.sc').read_text())[0]['params']['set']
        self.assertEqual(setup['job']['options']['progressive'], {'samples_per_pixel': 8})
        self.assertEqual(setup['job']['options']['path'], {'max_depth': 5})
        self.assertEqual(setup['exposure_ev'], 1.5)
        self.assertTrue((self.root / 'images/part-1-render.png').exists())
        self.assertEqual(self.calls()[-1][1][-1], '12')

    def test_failure_continues_and_one_sample_stops_retry(self):
        r = self.script('render', 'PART 1', 'PART 2', '--samples', '1', responses=[(1, 'LimitExceeded'), (0, '')])
        self.assertEqual(r.returncode, 1)
        self.assertIn('FAIL  PART 1: LimitExceeded', r.stdout)
        self.assertIn('OK    PART 2', r.stdout)
        self.assertEqual(len(self.calls()), 2)
        r = self.script('render', 'PART 1', responses=[(1, 'bad scene')])
        self.assertEqual(r.returncode, 1)
        self.assertIn('FAIL  PART 1: bad scene', r.stdout)
        self.assertEqual(len(self.calls()), 1)

    def test_argument_refusals(self):
        for args, message in [((), 'required: codes'), (('PART 1', '--budget', 'tiny'), 'invalid choice'),
                              (('PART 1', '--samples', 'many'), 'invalid int value'),
                              (('UNKNOWN',), 'unknown ordering code: UNKNOWN')]:
            r = self.script('render', *args)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn(message, r.stderr)

"""Preview script contract without a CLI installation."""
import json
from pathlib import Path
import unittest
from visualrepo import VisualRepo


class Preview(VisualRepo, unittest.TestCase):
    def test_defaults_and_first_view(self):
        r = self.script('preview')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, 'wrote vendors/example/preview.png from PART 1\n')
        self.assertEqual((self.root / 'vendors/example/preview.png').read_text(), 'image')
        args = self.calls()[0][1]
        self.assertEqual(args[:2], ['fake-cli', 'snapshot'])
        self.assertEqual(args[6:10], ['--width', '640', '--height', '400'])
        self.assertEqual(json.loads(args[-1]), {'eye': [1, 2, 3]})
        self.assertFalse(Path(args[3]).exists())

    def test_selection_size_and_unknown_directory(self):
        r = self.script('preview', 'vendors/absent')
        self.assertEqual((r.returncode, r.stdout, self.calls()), (0, '', []))
        r = self.script('preview', str(self.root / 'vendors/example'), '--width', '32', '--height', '24')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.calls()[0][1][6:10], ['--width', '32', '--height', '24'])

    def test_snapshot_failure_and_arguments(self):
        r = self.script('preview', responses=[(1, 'snapshot refused')])
        self.assertEqual(r.returncode, 1)
        self.assertIn('example.part: snapshot failed: snapshot refused', r.stderr)
        for args, message in [(('--width', 'bad'), 'invalid int value'), (('--unknown',), 'unrecognized arguments')]:
            r = self.script('preview', *args)
            self.assertEqual(r.returncode, 2)
            self.assertIn(message, r.stderr)

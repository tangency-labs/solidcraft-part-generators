"""Desktop screenshot script exercised with fake processes and control replies."""
import unittest
from visualrepo import VisualRepo


class Shots(VisualRepo, unittest.TestCase):
    def test_default_names_languages_views_and_cleanup(self):
        r = self.script('shots', 'PART 1')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(sorted(p.name for p in (self.root / 'vendors/example/shots').iterdir()),
                         ['part-1-de.png', 'part-1-en.png', 'part-1-side-de.png', 'part-1-side-en.png'])
        calls = self.calls()
        self.assertEqual([c[1]['language'] for c in calls if c[0] == 'ui.prefs'], ['en', 'de'])
        self.assertEqual([c[1] for c in calls if c[0] == 'ui.camera'],
                         [{'eye': [1, 2, 3]}, {'eye': [3, 2, 1]}] * 2)
        self.assertEqual([c[1] for c in calls if c[0] == 'start'],
                         [['Xvfb', ':281', '-screen', '0', '1280x800x24', '-nolisten', 'tcp'],
                          ['dbus-run-session', '--', 'fake-app', '--control', '47381', '--new-instance']])
        self.assertEqual(calls[-1], ['terminate'])
        self.assertEqual(r.stdout.count('prefs ok'), 2)

    def test_all_custom_output_and_language_fallback(self):
        r = self.script('shots', '--all', '--out-dir', 'pictures', '--langs', 'fr')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(sorted(p.name for p in (self.root / 'pictures').iterdir()),
                         ['part-1-fr.png', 'part-1-side-fr.png'])
        prefs = [c[1] for c in self.calls() if c[0] == 'ui.prefs']
        self.assertEqual(prefs, [{'language': 'en', 'show_donate_button': False, 'show_discord_button': False}])

    def test_argument_and_code_refusals(self):
        for args, message in [((), 'give codes or --all'), (('--unknown',), 'unrecognized arguments'),
                              (('UNKNOWN',), 'unknown ordering code: UNKNOWN')]:
            r = self.script('shots', *args)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn(message, r.stderr)
            if args == ('UNKNOWN',):
                self.assertEqual(self.calls()[-1], ['terminate'])
            else:
                self.assertEqual(self.calls(), [])

    def test_capture_failure_cleans_up(self):
        r = self.script('shots', 'PART 1', FAIL_CAPTURE='1')
        self.assertEqual(r.returncode, 1)
        self.assertIn('CalledProcessError', r.stderr)
        self.assertEqual(self.calls()[-1], ['terminate'])
        self.assertEqual(list((self.root / 'vendors/example/shots').iterdir()), [])

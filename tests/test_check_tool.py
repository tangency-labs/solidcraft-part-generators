"""Exercise check's script boundary and result files using a fake CLI."""
import unittest
from toolrepo import ReaderToolRepo, write


class CheckTool(ReaderToolRepo, unittest.TestCase):
    def check(self, *args, **extra):
        return self.run_reader_tool('check', self.gen, '--out', 'scratch', *args, **extra)

    def result(self, name):
        return self.root / self.gen / 'checks/0.57.0' / name

    def test_valid_codes_before_invalid_and_result_files(self):
        r = self.check()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLess(r.stdout.index('PASS  A'), r.stdout.index('PASS  !BAD'))
        self.assertIn('PASS  B optional', r.stdout)
        self.assertTrue(r.stdout.endswith('all codes pass\n'))
        for name, code in [('A.txt', 'A'), ('B-optional.txt', 'B')]:
            text = self.result(name).read_text()
            self.assertTrue(text.startswith('== ' + code + '\nPASS'))
            self.assertIn('spec        12', text)
            self.assertIn('got    12.0000', text)
            self.assertTrue(text.endswith('1/1 passed\n'))
        self.assertEqual(self.result('_invalid.txt').read_text(), 'BAD\tunsupported code\n')
        self.assertEqual(sorted(p.name for p in self.result('A.txt').parent.iterdir()),
                         ['A.txt', 'B-optional.txt', '_invalid.txt'])
        self.assertTrue((self.root / 'scratch/A.sc').exists())
        self.assertTrue(list((self.root / 'scratch').glob('*.measure.res.json')))

    def test_default_discovery_and_unknown_code_selection(self):
        r = self.run_reader_tool('check', '--out', 'scratch', '--code', 'A')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(self.result('A.txt').exists())
        self.assertFalse(self.result('B-optional.txt').exists())
        r = self.check('--code', 'absent')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, '## t.s.g\nall codes pass\n')

    def test_measurement_failure_written_and_echoed(self):
        self.length = 14
        r = self.check('--code', 'A')
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn('FAIL  A', r.stdout)
        self.assertIn('      FAIL', r.stdout)
        self.assertIn('0/1 passed', self.result('A.txt').read_text())
        self.assertTrue(r.stdout.endswith('1 failure(s)\n'))
        self.assertFalse(self.result('B-optional.txt').exists())
        self.assertFalse(self.result('_invalid.txt').exists())

    def test_only_invalid_code_can_be_checked_without_valid_reader_run(self):
        r = self.check('--code', 'BAD')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('PASS  !BAD: refused (unsupported code)', r.stdout)
        self.assertFalse(self.result('_invalid.txt').exists())
        self.assertFalse((self.root / 'scratch').exists())

    def test_invalid_acceptance_and_script_failure_are_not_refusals(self):
        for reply, message in [
            (self.replies['A'], 'SolidCraft accepted it, but it is listed as invalid'),
            ({'ok': False, 'message': 'Syntax error'}, 'the code reader itself failed, which is not a refusal'),
            ({'ok': False, 'message': 'script failed: line 5, column 9: refuse() takes "invalid" or "not_modelled"'},
             'the code reader itself failed, which is not a refusal'),
        ]:
            with self.subTest(reply=reply):
                self.replies['BAD'] = reply
                r = self.check('--code', 'BAD')
                self.assertEqual(r.returncode, 1)
                self.assertIn(message, r.stdout)
                self.assertFalse(self.result('_invalid.txt').exists())

    def test_checker_accepts_invalid_code(self):
        write(self.root, self.gen + '/codes.txt', '!A\n')
        self.replies['A'] = {'ok': False, 'message': 'refused'}
        r = self.check('--code', 'A')
        self.assertEqual(r.returncode, 1)
        self.assertIn("the checker's reading accepts it, but SolidCraft refused it", r.stdout)

    def test_reader_must_accept_a_valid_code_before_refusals_count(self):
        write(self.root, self.gen + '/codes.txt', '!BAD\n')
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertIn('no valid code was accepted, so the reader may not run at all', r.stdout)

    def test_version_mismatch_and_missing_recipe(self):
        r = self.check('--ver', '0.56.0')
        self.assertEqual(r.returncode, 1)
        self.assertIn('results would be filed under checks/0.56.0', r.stdout)
        self.assertIn('set SC_VER=0.57.0', r.stdout)
        self.assertFalse((self.root / 'scratch').exists())
        (self.root / self.gen / 'parametric/one/one.recipe.json').unlink()
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertIn('no recipe', r.stdout)

    def test_an_unknown_directory_is_refused(self):
        r = self.run_reader_tool('check', 'absent')
        self.assertEqual(r.returncode, 1)
        self.assertIn('no generator folder matches absent', r.stderr)
        self.assertFalse((self.root / self.gen / 'checks').exists())

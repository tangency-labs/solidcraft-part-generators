"""Run the parity script with recorded reader replies; no SolidCraft required."""
import json
import unittest
from toolrepo import ReaderToolRepo


class ParityTool(ReaderToolRepo, unittest.TestCase):
    def parity(self, *args, **extra):
        return self.run_reader_tool('parity', self.gen, '--out', 'reports', *args, **extra)

    def results(self):
        return json.loads((self.root / 'reports/parity.json').read_text())

    def test_agreement_and_refusal_write_both_reports(self):
        r = self.parity('--n', '0')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([(x['code'], x['verdict']) for x in self.results()],
                         [('A', 'agree'), ('B', 'agree'), ('BAD', 'both-refuse')])
        report = (self.root / 'reports/parity.md').read_text()
        self.assertEqual(r.stdout, report + '\n')
        self.assertIn('Reader parity: t.s.g (SolidCraft 0.57.0)', report)
        self.assertIn('| agree | 2 |', report)
        self.assertIn('| both-refuse | 1 |', report)

    def test_filter_and_differing_refusal_text_are_nonfatal(self):
        self.replies['BAD']['message'] = 'wrong code'
        r = self.parity('--only', 'invalid')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([x['verdict'] for x in self.results()], ['both-refuse-text-differs'])
        self.assertIn('python: unsupported code', r.stdout)

    def test_disagreements_and_reader_errors_fail_and_are_recorded(self):
        for reply, verdict in [
            ({'configuration': 'other', 'parameters': {'length': 12}, 'properties': {}}, 'params-differ'),
            ({'ok': False, 'message': 'unsupported code'}, 'python-accepts-rhai-refuses'),
            ({'ok': False, 'message': 'Syntax error'}, 'reader-failed'),
            (42, 'reader-failed'),
        ]:
            with self.subTest(verdict=verdict):
                self.replies['A'] = reply
                r = self.parity('--only', 'valid')
                self.assertEqual(r.returncode, 1, r.stderr)
                self.assertEqual(self.results()[0]['verdict'], verdict)
                self.assertIn(verdict, r.stdout)

    def test_rhai_accepts_invalid_code(self):
        self.replies['BAD'] = self.replies['A']
        r = self.parity('--only', 'invalid')
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.results()[0]['verdict'], 'rhai-accepts-python-refuses')

    def test_input_errors_do_not_write_reports(self):
        for args, message in [
            (('--n', '-1'), '--n must be non-negative'),
            (('--only', 'absent'), 'no codes selected for parity'),
        ]:
            with self.subTest(args=args):
                r = self.parity(*args)
                self.assertEqual(r.returncode, 2)
                self.assertIn(message, r.stderr)
                self.assertFalse((self.root / 'reports').exists())
        r = self.run_reader_tool('parity', 'absent')
        self.assertEqual(r.returncode, 1)
        self.assertIn('no generator folder matches absent', r.stderr)
        r = self.parity(SC_CLI=str(self.root / 'missing-cli'))
        self.assertEqual(r.returncode, 1)
        self.assertIn('not found: set SC_CLI', r.stderr)

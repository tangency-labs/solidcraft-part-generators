import tempfile
import unittest
from pathlib import Path
from runtime.check_summary import report


class CheckSummaryTests(unittest.TestCase):
    def setUp(self):
        scratch = Path(__file__).resolve().parents[1] / '.lane'
        scratch.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=scratch)
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def record(self, version, code, fail=False, name='length'):
        path = self.root / f'spec-checks-sc-{version}/vendor/series/family/checks/{version}/{code}.txt'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'== {code}\n' +
                        f'{"FAIL" if fail else "PASS"}      {name}  spec 12  got 13  +-0.01 [catalog p. 7]\n' +
                        ('0/1 passed\n' if fail else '1/1 passed\n'))
        return path

    def test_counts_and_shared_failures(self):
        for ver in ('0.55.0', '0.64.0'):
            self.record(ver, 'A', True)
            path = self.record(ver, 'B')
            (path.parent / '_invalid.txt').write_text('BAD\trefused\n')
        out = report(self.root)
        self.assertIn('| vendor.series.family | 0.55.0 | 2 | 1 |', out)
        self.assertEqual(out.count('### vendor.series.family: length'), 1)
        self.assertIn('(all versions)', out)
        self.assertIn('expected 12; measured 13; source page [catalog p. 7]', out)
        self.assertIn('Codes: A', out)

    def test_version_specific_and_errors(self):
        self.record('0.55.0', 'A', True)
        self.record('0.64.0', 'A')
        log = self.root / 'spec-checks-sc-0.55.0/job.log'
        log.write_text('## vendor.series.family\nFAIL  C: insertion failed\nFAIL  D: insertion failed\n')
        out = report(self.root)
        self.assertIn('length (0.55.0)', out)
        self.assertEqual(out.count('### vendor.series.family: insertion failed'), 1)
        self.assertIn('C (SC 0.55.0), D (SC 0.55.0)', out)

    def test_log_of_one_part_counts_for_its_version(self):
        self.record('0.55.0', 'A')
        log = self.root / 'spec-checks-sc-0.55.0-part2/job.log'
        log.parent.mkdir(parents=True)
        log.write_text('## vendor.series.family\nFAIL  C: insertion failed\n')
        self.assertIn('C (SC 0.55.0)', report(self.root))

    def test_cap_and_full(self):
        for i in range(45):
            self.record('0.64.0', str(i), True, name=f'check {i}')
        out = report(self.root)
        self.assertEqual(len(out.splitlines()), 150)
        self.assertIn('--full', out)
        self.assertGreater(len(report(self.root, full=True).splitlines()), 150)

    def test_incomplete_and_empty(self):
        self.assertIn('No check records found', report(self.root))
        self.record('0.64.0', 'A').write_text('== A\n')
        with self.assertRaisesRegex(ValueError, 'incomplete check record'):
            report(self.root)

    def test_markdown_escaping(self):
        self.record('0.64.0', 'A', True, name='<length|x>')
        self.assertIn('&lt;length&#124;x&gt;', report(self.root))

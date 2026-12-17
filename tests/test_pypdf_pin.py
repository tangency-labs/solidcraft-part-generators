"""The table check reads pypdf text positions, so CI and local runs must use one exact pypdf."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PypdfPin(unittest.TestCase):
    def test_table_check_ci_runs_the_required_pypdf(self):
        required = re.findall(r'^pypdf==(\S+)', (ROOT / 'requirements-proof.txt').read_text(), re.M)
        self.assertEqual(len(required), 1, 'requirements-proof.txt pins pypdf exactly once')
        workflow = (ROOT / '.github/workflows/table-check.yml').read_text()
        installed = re.findall(r'pip install[^\n]*\bpypdf([=<>!~]=?[^\s#]*)?', workflow)
        self.assertEqual(installed, ['==' + required[0]])


if __name__ == '__main__':
    unittest.main()

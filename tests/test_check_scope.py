"""The spec check's two scopes that the merge of the p.2689 shapes got wrong (CI round 4): the polar-moment conflict row is the free
sections' only (the 2525 keeps main's 1 % row), and a tapped bore is the cylinder nearest the printed pilot, not a boss about the same axis."""
from pathlib import Path
import re
import unittest

SRC = (Path(__file__).resolve().parent.parent / "vendors/misumi/hfs/extrusion/src/check.py").read_text()


class CheckScope(unittest.TestCase):
    def test_polar_conflict_is_for_free_sections_only(self):
        self.assertRegex(SRC, r'if sp\.free and \(sp\.key, "moments"\) in pr\.CONFLICTS:')

    def test_tapped_bore_is_nearest_the_pilot(self):
        self.assertRegex(SRC, r"dia\.sort\(key=lambda x: abs\(x - d\)\)")


if __name__ == "__main__":
    unittest.main()

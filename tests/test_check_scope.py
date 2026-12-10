"""The spec check's two scopes that the merge of the p.2689 shapes got wrong (CI round 4): the polar-moment conflict row is the free
sections' only (the 2525 keeps main's 1 % row), and a tapped bore is the innermost cylinder about its axis (not a boss around it)."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from vendors.misumi.hfs.extrusion.src import check

AXIS = (1.0, 0.0, 0.0)


class CheckScope(unittest.TestCase):
    def test_polar_conflict_is_for_free_sections_only(self):
        src = (ROOT / "vendors/misumi/hfs/extrusion/src/check.py").read_text()
        self.assertIn('elif sp.free and (sp.key, "moments") in pr.CONFLICTS:', src)
        self.assertIn('elif sp.free and (pr.moment_conflict(sp.key, "smaller") or pr.moment_conflict(sp.key, "larger")):', src)

    def test_bore_is_the_innermost_cylinder(self):
        for boss in (3.99, 4.5):
            g = {2.1: [((0, 0, 0), AXIS)], boss: [((0, 0, 0), AXIS)], 8.0: [((0, 0, 0), AXIS)]}
            self.assertAlmostEqual(check.bore_diameter(g, 0, 0), 4.2)

    def test_a_wrong_sized_bore_is_returned_as_it_is(self):
        g = {2.5: [((0, 0, 0), AXIS)], 4.5: [((0, 0, 0), AXIS)]}
        self.assertAlmostEqual(check.bore_diameter(g, 0, 0), 5.0)      # not 4.2: the check then fails

    def test_other_axes_and_missing_bore(self):
        g = {2.1: [((0, 6.5, -1.74), AXIS)]}
        self.assertIsNone(check.bore_diameter(g, 0, 0))
        self.assertAlmostEqual(check.bore_diameter(g, 6.5, -1.74), 4.2)


if __name__ == "__main__":
    unittest.main()

"""runtime.proof.page: indep_status() and spec_label(). Pure functions; the page's heavier imports are not exercised."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from runtime.proof.status import indep_status, spec_label, CONFLICT


def row(ours, published=100.0, tol_pct=1.0, **kw):
    return dict(ours=ours, published=published, tol_pct=tol_pct, **kw)


class IndepStatus(unittest.TestCase):
    def test_match(self):
        pct, st = indep_status(row(100.5))
        self.assertAlmostEqual(pct, 0.5)
        self.assertEqual(st, "match")

    def test_edge_is_a_match(self):
        self.assertEqual(indep_status(row(101.0))[1], "match")
        self.assertEqual(indep_status(row(99.0))[1], "match")

    def test_outside(self):
        pct, st = indep_status(row(103.0))
        self.assertAlmostEqual(pct, 3.0)
        self.assertEqual(st, "OUTSIDE")

    def test_outside_below(self):
        pct, st = indep_status(row(97.0))
        self.assertAlmostEqual(pct, -3.0)
        self.assertEqual(st, "OUTSIDE")

    def test_conflict_when_outside_and_declared(self):
        self.assertEqual(indep_status(row(103.0, conflict="printed values disagree"))[1], CONFLICT)

    def test_stale_conflict_when_inside_and_declared(self):
        self.assertEqual(indep_status(row(100.5, conflict="printed values disagree"))[1], "STALE CONFLICT")

    def test_empty_conflict_text_is_not_a_declaration(self):
        self.assertEqual(indep_status(row(103.0, conflict=""))[1], "OUTSIDE")


class SpecLabel(unittest.TestCase):
    def test_labels(self):
        self.assertEqual(spec_label(True), "PASS")
        self.assertEqual(spec_label(False), "FAIL")
        self.assertEqual(spec_label(CONFLICT), "CONFLICT")

    def test_agrees_with_the_checker(self):
        from runtime.check import label
        for v in (True, False, CONFLICT):
            self.assertEqual(spec_label(v), label(v))


if __name__ == "__main__":
    unittest.main()

"""runtime.proof.page: indep_status() and spec_label(). Pure functions; the page's heavier imports are not exercised."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from runtime.proof.status import indep_status, spec_label, CONFLICT


def row(ours, published=100.0, tol_pct=1.0, **kw):
    return dict(ours=ours, published=published, tol_pct=tol_pct, **kw)


class IndepStatus(unittest.TestCase):
    def test_missing_mass_is_an_explicit_gap(self):
        self.assertEqual(indep_status(row(None, gap="No cited density")), (None, "GAP"))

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
        for v in (True, False, CONFLICT, "GAP"):
            self.assertEqual(spec_label(v), label(v))


if __name__ == "__main__":
    unittest.main()


class BeyondRounding(unittest.TestCase):
    def test_rows(self):
        from runtime.proof.status import beyond_rounding, verdict_beyond
        r = {"published": 270000.0, "ours": 271526.0, "tol_pct": 1.0, "rounding": 500.0}
        self.assertTrue(beyond_rounding(r))
        self.assertFalse(beyond_rounding(dict(r, ours=270400.0)))
        self.assertFalse(beyond_rounding({"published": 1.0, "ours": 2.0, "tol_pct": 1.0}))   # no rounding recorded
        self.assertEqual(verdict_beyond([]), "")
        self.assertIn("(+0.57 %, printed to +-500)", verdict_beyond([("Iy", 0.5652, 500.0)]))


class DeclaredGap(unittest.TestCase):
    def test_independent_gap_is_neither_match_nor_conflict(self):
        for ours in (100, 125):
            pct, status = indep_status(row(ours, gap="unmodelled reliefs"))
            self.assertEqual(status, "GAP")
            self.assertAlmostEqual(pct, ours-100)
        self.assertEqual(indep_status(row(125, gap=""))[1], "OUTSIDE")

    def test_spec_gap_is_excluded_from_passes_and_retains_values(self):
        import contextlib
        import io
        from runtime.check import Rows
        r = Rows()
        r.num("leg", 28, 28, .005, "S1")
        r.gap("mass", 13, 16.206339, "S1", "unmodelled reliefs; expected heavier")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertTrue(r.print())
        self.assertIn("1/1 passed, 1 declared gap", out.getvalue())
        self.assertIn("16.2063", out.getvalue())
        self.assertIn("spec        13", out.getvalue())
        self.assertIn("expected heavier", out.getvalue())
        self.assertEqual(r.rows[-1][0], "GAP")

    def test_gap_needs_measurement_and_reason(self):
        from runtime.check import Rows
        r = Rows()
        r.gap("mass", 13, None, "S1", "reliefs omitted")
        self.assertIs(r.rows[-1][0], False)
        with self.assertRaises(ValueError):
            r.gap("mass", 13, 16, "S1", "")

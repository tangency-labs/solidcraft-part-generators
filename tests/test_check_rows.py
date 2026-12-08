"""runtime.check.Rows: the result rows of a generator's spec check. No SolidCraft needed."""
import contextlib, io, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from runtime.check import Rows, CONFLICT, label


def printed(rows):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ok = rows.print()
    return ok, buf.getvalue()


class RowKinds(unittest.TestCase):
    def test_label(self):
        self.assertEqual(label(True), "PASS")
        self.assertEqual(label(False), "FAIL")
        self.assertEqual(label(CONFLICT), "CONFLICT")

    def test_num_within_and_outside_tolerance(self):
        r = Rows()
        r.num("in", 10.0, 10.04, 0.05, "s1")
        r.num("edge", 10.0, 10.5, 0.5, "s1")
        r.num("out", 10.0, 10.2, 0.05, "s1")
        self.assertEqual([x[0] for x in r.rows], [True, True, False])
        self.assertEqual(r.rows[0][2:5], ("10", "10.0400", "+-0.05"))

    def test_num_none_fails(self):
        r = Rows()
        r.num("missing", 10.0, None, 0.05, "s1")
        self.assertIs(r.rows[0][0], False)
        self.assertEqual(r.rows[0][3], "-")

    def test_num_float_error_on_the_edge_passes(self):
        r = Rows()
        r.num("edge", 10.0, 10.05, 0.05, "s1")      # 10.05 - 10.0 is 0.05000000000000071 in floats
        r.num("past", 10.0, 10.0501, 0.05, "s1")
        self.assertEqual([x[0] for x in r.rows], [True, False])

    def test_at_least_none_fails(self):
        r = Rows()
        r.at_least("missing", 3, None, "s1")
        self.assertIs(r.rows[0][0], False)
        self.assertEqual(r.rows[0][3], "-")

    def test_true(self):
        r = Rows()
        r.true("yes", 1, "s1")
        r.true("no", [], "s1")
        self.assertEqual([x[0] for x in r.rows], [True, False])
        self.assertEqual([x[3] for x in r.rows], ["yes", "no"])

    def test_eq(self):
        r = Rows()
        r.eq("same", 4, 4, "s1")
        r.eq("diff", 4, 5, "s1")
        self.assertEqual([x[0] for x in r.rows], [True, False])

    def test_at_least(self):
        r = Rows()
        r.at_least("equal", 3, 3, "s1")
        r.at_least("more", 3, 4, "s1")
        r.at_least("less", 3, 2, "s1")
        self.assertEqual([x[0] for x in r.rows], [True, True, False])

    def test_note_and_source_kept(self):
        r = Rows()
        r.num("n", 1, 1, 0.1, "p.12", "a note")
        self.assertEqual(r.rows[0][5:], ("p.12", "a note"))


class Conflict(unittest.TestCase):
    def test_outside_band_is_conflict(self):
        r = Rows()
        r.conflict("area", 100.0, 110.0, 1.0, "s1", "printed values disagree")
        status, _, _, _, _, _, note = r.rows[0]
        self.assertEqual(status, CONFLICT)
        self.assertTrue(note.startswith("SOURCE CONFLICT: "))
        self.assertIn("printed values disagree", note)

    def test_inside_band_fails_as_stale(self):
        r = Rows()
        r.conflict("area", 100.0, 100.5, 1.0, "s1", "printed values disagree")
        status, *_, note = r.rows[0]
        self.assertIs(status, False)
        self.assertIn("no longer holds", note)

    def test_on_the_band_edge_is_stale(self):
        r = Rows()
        r.conflict("area", 100.0, 101.0, 1.0, "s1", "why")
        r.conflict("float edge", 10.0, 10.05, 0.05, "s1", "why")   # the same comparison as num
        self.assertEqual([x[0] for x in r.rows], [False, False])

    def test_none_measurement_is_conflict(self):
        r = Rows()
        r.conflict("area", 100.0, None, 1.0, "s1", "why")
        self.assertEqual(r.rows[0][0], CONFLICT)
        self.assertEqual(r.rows[0][3], "-")


class Print(unittest.TestCase):
    def test_all_pass(self):
        r = Rows()
        r.num("a", 1, 1, 0.1, "s")
        r.true("b", True, "s")
        ok, out = printed(r)
        self.assertTrue(ok)
        self.assertIn("2/2 passed", out)
        self.assertNotIn("CONFLICT", out)

    def test_a_fail_returns_false(self):
        r = Rows()
        r.num("a", 1, 1, 0.1, "s")
        r.num("b", 1, 2, 0.1, "s")
        ok, out = printed(r)
        self.assertFalse(ok)
        self.assertIn("1/2 passed", out)
        self.assertEqual(sum(1 for l in out.splitlines() if l.startswith("FAIL")), 1)

    def test_conflicts_are_excluded_from_the_count(self):
        r = Rows()
        r.num("a", 1, 1, 0.1, "s")
        r.conflict("c", 100.0, 110.0, 1.0, "s", "why")
        ok, out = printed(r)
        self.assertTrue(ok)                       # PASS and CONFLICT rows only: the code does not fail
        self.assertIn("1/1 passed, 1 declared source conflict (CONFLICT rows", out)
        self.assertNotIn("conflicts (", out)      # singular for one
        self.assertTrue(any(l.startswith("CONFLICT") for l in out.splitlines()))

    def test_two_conflicts_pluralise(self):
        r = Rows()
        r.num("a", 1, 1, 0.1, "s")
        r.conflict("c1", 100.0, 110.0, 1.0, "s", "why")
        r.conflict("c2", 100.0, 110.0, 1.0, "s", "why")
        ok, out = printed(r)
        self.assertTrue(ok)
        self.assertIn("1/1 passed, 2 declared source conflicts", out)

    def test_stale_conflict_fails_the_code(self):
        r = Rows()
        r.conflict("c", 100.0, 100.0, 1.0, "s", "why")
        ok, out = printed(r)
        self.assertFalse(ok)
        self.assertIn("0/1 passed", out)
        self.assertIn("FAIL", out)
        self.assertIn("no longer holds", out)

    def test_only_conflicts(self):
        r = Rows()
        r.conflict("c", 100.0, 110.0, 1.0, "s", "why")
        ok, out = printed(r)
        self.assertTrue(ok)
        self.assertIn("0/0 passed, 1 declared source conflict", out)


if __name__ == "__main__":
    unittest.main()

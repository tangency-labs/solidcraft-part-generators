"""runtime.provenance.results() and badge() on a temporary generator folder. No SolidCraft needed."""
import os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from runtime import provenance
from runtime.registry import Generator

CONFLICT_LINE = ("CONFLICT  area  spec 100  got 110.0000  +-1  [s1] SOURCE CONFLICT: printed values disagree")


def make(tmp, codes="AA-1\nBB-2\n", checks=None, ver="0.57.0"):
    """A generator folder with codes.txt and checks/<ver>/<name>.txt for each entry of `checks` (name -> text)."""
    d = Path(tmp)
    (d / "codes.txt").write_text(codes)
    (d / "sources.toml").write_text("")
    (d / "data").mkdir(exist_ok=True)
    for name, text in (checks or {}).items():
        p = d / "checks" / ver
        p.mkdir(parents=True, exist_ok=True)
        (p / f"{name}.txt").write_text(text)
    g = Generator.__new__(Generator)     # Generator.__init__ wants a folder under the repository; only .dir is needed here
    g.dir = d
    return g


class Results(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = self._t.name
        self.addCleanup(self._t.cleanup)

    def test_pass(self):
        g = make(self.tmp, checks={"AA-1": "PASS  x\n2/2 passed\n", "BB-2": "PASS  x\n1/1 passed\n"})
        res = provenance.results(g, "0.57.0")
        self.assertEqual([(r["code"], r["passed"], r["total"], r["fails"], r["missing"]) for r in res],
                         [("AA-1", 2, 2, 0, False), ("BB-2", 1, 1, 0, False)])

    def test_missing_file(self):
        g = make(self.tmp, checks={"AA-1": "PASS  x\n1/1 passed\n"})
        res = provenance.results(g, "0.57.0")
        self.assertFalse(res[0]["missing"])
        self.assertTrue(res[1]["missing"])

    def test_invalid_codes_are_skipped(self):
        g = make(self.tmp, codes="AA-1\n!BAD  # must be rejected\n", checks={"AA-1": "1/1 passed\n"})
        self.assertEqual([r["code"] for r in provenance.results(g, "0.57.0")], ["AA-1"])

    def test_no_summary_line_is_missing(self):
        g = make(self.tmp, codes="AA-1\n", checks={"AA-1": "PASS  x\n"})
        self.assertTrue(provenance.results(g, "0.57.0")[0]["missing"])

    def test_conflict_counted_as_conflict_not_fail(self):
        g = make(self.tmp, codes="AA-1\n",
                 checks={"AA-1": "PASS  x\n" + CONFLICT_LINE + "\n1/1 passed, 1 declared source conflict (CONFLICT rows: shown, not counted)\n"})
        r = provenance.results(g, "0.57.0")[0]
        self.assertEqual(r["fails"], 0)
        self.assertEqual(r["conflicts"], [CONFLICT_LINE])
        self.assertEqual((r["passed"], r["total"]), (1, 1))

    def test_fail_line_counted(self):
        g = make(self.tmp, codes="AA-1\n", checks={"AA-1": "FAIL  x\nPASS  y\n1/2 passed\n"})
        r = provenance.results(g, "0.57.0")[0]
        self.assertEqual(r["fails"], 1)
        self.assertEqual(r["conflicts"], [])

    def test_options_are_part_of_the_file_name(self):
        g = make(self.tmp, codes="AA-1 flip\n", checks={"AA-1-flip": "1/1 passed\n"})
        self.assertFalse(provenance.results(g, "0.57.0")[0]["missing"])


class Badge(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = self._t.name
        self.addCleanup(self._t.cleanup)

    def test_no_checks_folder(self):
        level, why = provenance.badge(make(self.tmp))
        self.assertIsNone(level)
        self.assertIn("no checks/", why)

    def test_checked(self):
        g = make(self.tmp, checks={"AA-1": "1/1 passed\n", "BB-2": "3/3 passed\n"})
        self.assertEqual(provenance.badge(g), ("Checked", ""))

    def test_conflicts_do_not_stop_checked(self):
        txt = "PASS  x\n" + CONFLICT_LINE + "\n1/1 passed, 1 declared source conflict (CONFLICT rows: shown, not counted)\n"
        g = make(self.tmp, checks={"AA-1": txt, "BB-2": txt})
        self.assertEqual(provenance.badge(g)[0], "Checked")

    def test_a_fail_line_gives_no_level(self):
        g = make(self.tmp, checks={"AA-1": "1/1 passed\n", "BB-2": "FAIL  x\nPASS  y\n1/2 passed\n"})
        level, why = provenance.badge(g)
        self.assertIsNone(level)
        self.assertIn("BB-2", why)
        self.assertNotIn("AA-1", why)

    def test_a_fail_line_with_a_full_count_still_gives_no_level(self):
        g = make(self.tmp, checks={"AA-1": "1/1 passed\n", "BB-2": "FAIL  x\n1/1 passed\n"})
        self.assertIsNone(provenance.badge(g)[0])

    def test_missing_result_gives_no_level(self):
        g = make(self.tmp, checks={"AA-1": "1/1 passed\n"})
        level, why = provenance.badge(g)
        self.assertIsNone(level)
        self.assertIn("BB-2", why)

    def test_only_the_newest_version_counts(self):
        g = make(self.tmp, checks={"AA-1": "FAIL  x\n0/1 passed\n", "BB-2": "FAIL  x\n0/1 passed\n"}, ver="0.9.0")
        make(self.tmp, codes="AA-1\nBB-2\n", checks={"AA-1": "1/1 passed\n", "BB-2": "1/1 passed\n"}, ver="0.10.0")
        self.assertEqual(provenance.check_versions(g), ["0.9.0", "0.10.0"])      # numeric, not alphabetical
        self.assertEqual(provenance.badge(g)[0], "Checked")

    def test_no_valid_code(self):
        g = make(self.tmp, codes="!BAD\n", checks={"x": "1/1 passed\n"})
        level, why = provenance.badge(g)
        self.assertIsNone(level)
        self.assertIn("no valid code", why)


if __name__ == "__main__":
    unittest.main()

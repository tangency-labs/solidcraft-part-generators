"""runtime.provenance.results() and badge() on a temporary generator folder. No SolidCraft needed."""
import os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from runtime import provenance
from runtime.registry import Generator
import toolrepo
from toolrepo import run_tool, write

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


class ProvenanceTool(unittest.TestCase):
    """Exercise the script with its ROOT isolated from the working repository."""
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        toolrepo.copy_tools(self.root, ["provenance"], runtime=True)

    def gen(self, name="g", checked=True):
        d = f"vendors/t/s/{name}"
        write(self.root, f"{d}/generator.toml", f'id = "t.s.{name}"\nversion = "1.2.3"\n')
        write(self.root, f"{d}/sources.toml", "")
        write(self.root, f"{d}/codes.txt", "AB-1\n!BAD # rejected\n")
        write(self.root, f"{d}/data/a.csv", "length\n10\n")
        write(self.root, f"{d}/parametric/main/generator.toml",
              'format = 1\n[[template]]\npattern = "AB-{n:int 1..9}"\n')
        if checked:
            write(self.root, f"{d}/checks/0.9.0/AB-1.txt", "1/1 passed\n")
        return d

    def run_(self, *args):
        return run_tool(self.root, "provenance", *args)

    def test_write_and_check(self):
        d = self.gen()
        r = self.run_()
        self.assertEqual((r.returncode, r.stdout, r.stderr),
                         (0, f"wrote {d}/PROVENANCE.md  level: Checked\n", ""))
        page = (self.root / d / "PROVENANCE.md").read_text()
        for expected in ("# Provenance: t.s.g 1.2.3", "**Guarantee level: Checked**",
                         "## Ordering codes",
                         '- `main`: `AB-{n:int 1..9}`; prefixes: `AB`.',
                         "SolidCraft 0.9.0: 1 of 1 dimension rows match, over 1 codes.",
                         "| `AB-1` | - | 1/1 | `checks/0.9.0/AB-1.txt` |",
                         "- `data/a.csv`: 1 rows", "Invalid codes that must be rejected with a message (`!` lines in codes.txt): 1."):
            self.assertIn(expected, page)
        r = self.run_("--check")
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def test_designs_templates_and_prefix_limits(self):
        d = self.gen()
        values = ", ".join(f'"V{i:02}"' for i in range(66))
        write(self.root, f"{d}/parametric/main/generator.toml",
              'format = 1\n[[template]]\npattern = "AB-{n:int 1..9}"\n'
              '[[template]]\npattern = "{kind}-{n:int 1..9}"\n'
              f'[parameters.kind]\ntype = "choice"\nvalues = [{values}]\n')
        write(self.root, f"{d}/parametric/second/generator.toml",
              'format = 1\n[[template]]\npattern = "{n:int 1..9}"\n'
              '[[template]]\npattern = "X{side:L=left, R=right}"\n')
        r = self.run_()
        self.assertEqual(r.returncode, 0, r.stderr)
        section = (self.root / d / "PROVENANCE.md").read_text().split("## Ordering codes\n")[1].split("## Based on")[0]
        self.assertIn('`main`: `AB-{n:int 1..9}`; prefixes: `AB`.', section)
        self.assertIn('`V00`, `V01`', section)
        self.assertIn('`V63` (first 64 of 66 choices)', section)
        self.assertNotIn('`V64`', section)
        self.assertNotIn('`V65`', section)
        self.assertIn('`second`: `{n:int 1..9}`; prefixes: none.', section)
        self.assertIn('prefixes: `XL`, `XR`.', section)
        self.assertEqual(self.run_("--check").returncode, 0)

    def test_check_missing_and_stale_never_writes(self):
        d = self.gen()
        p = self.root / d / "PROVENANCE.md"
        for contents in (None, "outdated\n"):
            with self.subTest(contents=contents):
                if contents is not None:
                    p.write_text(contents)
                r = self.run_("--check")
                self.assertEqual((r.returncode, r.stdout), (1, f"STALE  {d}/PROVENANCE.md\n"))
                self.assertEqual(p.read_text() if p.exists() else None, contents)

    def test_directory_selection_leaves_other_generator_alone(self):
        d = self.gen()
        other = self.gen("h")
        self.assertEqual(self.run_(str(self.root / d)).returncode, 0)
        self.assertTrue((self.root / d / "PROVENANCE.md").exists())
        self.assertFalse((self.root / other / "PROVENANCE.md").exists())
        self.assertEqual(self.run_(d, "--check").returncode, 0)
        self.assertEqual(self.run_("--check").stdout, f"STALE  {other}/PROVENANCE.md\n")

    def test_missing_checks_are_reported_without_refusing_page(self):
        d = self.gen(checked=False)
        r = self.run_()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, f"wrote {d}/PROVENANCE.md  level: none (no checks/<solidcraft version>/ results)\n")
        self.assertIn("NOT PUBLISHABLE (no checks/<solidcraft version>/ results)",
                      (self.root / d / "PROVENANCE.md").read_text())

    def test_newer_empty_checks_folder_invalidates_old_page(self):
        d = self.gen()
        self.assertEqual(self.run_().returncode, 0)
        (self.root / d / "checks/0.10.0").mkdir()
        self.assertEqual(self.run_("--check").returncode, 1)
        r = self.run_()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("spec check not passing / missing on 0.10.0 for: AB-1", r.stdout)
        page = (self.root / d / "PROVENANCE.md").read_text()
        self.assertIn("| `AB-1` | - | 0/0 | `checks/0.10.0/AB-1.txt` |", page)

    def test_unknown_option_is_rejected(self):
        r = self.run_("--unknown")
        self.assertEqual(r.returncode, 2)
        self.assertIn("unrecognized arguments: --unknown", r.stderr)


if __name__ == "__main__":
    unittest.main()

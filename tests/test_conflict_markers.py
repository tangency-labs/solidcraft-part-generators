"""Merge conflict markers fail tools/lint. Markers are assembled from parts so that this file itself passes tools/lint."""
import tempfile, unittest
from pathlib import Path
import toolrepo
from toolrepo import run_tool, write
from runtime import conflict_markers

OURS, MID, THEIRS, BASE = "<" * 7, "=" * 7, ">" * 7, "|" * 7
D = "vendors/t/s/g"


class ConflictMarkerScan(unittest.TestCase):
    def test_each_marker_line_is_found(self):
        text = f"a\n{OURS} HEAD\nb\n{BASE} base\nc\n{MID}\nd\n{THEIRS} origin/main\ne\n"
        self.assertEqual(conflict_markers.scan(text.encode()), [2, 4, 6, 8])

    def test_bare_markers_and_crlf_are_found(self):
        self.assertEqual(conflict_markers.scan(f"{OURS}\r\nx\r\n{MID}\r\n{THEIRS}\r\n".encode()), [1, 3, 4])

    def test_near_misses_are_not_markers(self):
        text = ("Heading\n" + "=" * 8 + "\n" + "<" * 8 + " x\n" + f" {OURS} indented\n"
                + f"{OURS}x\n" + f"text {MID}\n" + "a = 1  # " + THEIRS + "\n")
        self.assertEqual(conflict_markers.scan(text.encode()), [])

    def test_binary_data_is_skipped(self):
        self.assertEqual(conflict_markers.scan(b"\x89PNG\0\n" + OURS.encode() + b" x\n"), [])


class LintRefusesConflictMarkers(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        toolrepo.copy_tools(self.root, ["lint"], runtime=True)

    def lint(self):
        r = run_tool(self.root, "lint", GIT_CEILING_DIRECTORIES=str(self.root.parent))
        return [l for l in r.stdout.splitlines() if "conflict marker" in l]

    def test_marker_in_code_fails_lint(self):
        write(self.root, "runtime/merged.py", f"x = 1\n{OURS} HEAD\ny = 2\n{MID}\ny = 3\n{THEIRS} origin/main\n")
        found = self.lint()
        self.assertEqual(len(found), 1, found)
        self.assertIn("runtime/merged.py: unresolved merge conflict marker on line(s) 2, 4, 6", found[0])

    def test_marker_in_data_fails_lint(self):
        write(self.root, f"{D}/data/rows.csv", f"key,source\n{OURS} HEAD\na,S1\n{MID}\na,S2\n{THEIRS} b\n")
        self.assertEqual(len(self.lint()), 1)

    def test_clean_tree_has_no_marker_finding(self):
        write(self.root, "docs/a.md", "Title\n" + "=" * 7 + "x\n\nbody\n")
        self.assertEqual(self.lint(), [])

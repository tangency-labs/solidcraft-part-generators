"""runtime.registry: codes.txt parsing and pattern matching on a temporary generator folder. No SolidCraft needed."""
import os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from runtime.registry import Generator


def gen(tmp, codes, matches=None):
    d = Path(tmp)
    (d / "codes.txt").write_text(codes)
    g = Generator.__new__(Generator)            # __init__ wants a folder under the repository
    g.dir = d
    g.manifest = {"declares": {"matches": matches or []}}
    return g


class Codes(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = t.name

    def parse(self, text):
        return gen(self.tmp, text).codes()

    def test_plain_valid_code(self):
        (c,) = self.parse("AB-100\n")
        self.assertEqual((c.code, c.valid, c.opts, c.note), ("AB-100", True, {}, ""))

    def test_bang_marks_a_code_that_must_be_rejected(self):
        a, b = self.parse("!BAD-1  # why not\nGOOD-1\n")
        self.assertEqual((a.code, a.valid, a.note), ("BAD-1", False, "why not"))
        self.assertTrue(b.valid)

    def test_options_become_true_flags(self):
        (c,) = self.parse("AB-100 left  right\n")
        self.assertEqual(c.code, "AB-100")
        self.assertEqual(c.opts, {"left": True, "right": True})

    def test_options_on_a_rejected_code(self):
        (c,) = self.parse("!AB-100 left\n")
        self.assertFalse(c.valid)
        self.assertEqual(c.opts, {"left": True})

    def test_quoted_option_or_code_with_spaces(self):
        (c,) = self.parse('"AB 100" opt\n')
        self.assertEqual((c.code, c.opts), ("AB 100", {"opt": True}))

    def test_comment_and_blank_lines_are_skipped(self):
        cs = self.parse("# a comment\n\n   \n   # indented comment\nAA-1\n\t\nBB-2 # tail\n")
        self.assertEqual([c.code for c in cs], ["AA-1", "BB-2"])
        self.assertEqual(cs[1].note, "tail")

    def test_hash_inside_a_code_is_not_a_comment(self):
        (c,) = self.parse("SCREW#4-40 opt # real note\n")
        self.assertEqual(c.code, "SCREW#4-40")
        self.assertEqual(c.opts, {"opt": True})
        self.assertEqual(c.note, "real note")

    def test_bang_with_surrounding_space(self):
        (c,) = self.parse("   !X-1\n")
        self.assertEqual((c.code, c.valid), ("X-1", False))

    def test_no_trailing_newline_and_crlf(self):
        self.assertEqual([c.code for c in self.parse("A-1\r\nB-2")], ["A-1", "B-2"])

    def test_name_includes_true_options_only(self):
        from runtime.registry import CodeLine
        self.assertTrue(CodeLine("AB-100", True, {"left": True}).name.endswith("-left"))
        self.assertEqual(CodeLine("AB-100", True, {"x": False}).name, CodeLine("AB-100", True).name)
        n = CodeLine("AB-100", True, {"z": True, "a": True}).name
        self.assertTrue(n.endswith("-a-z"))

    def test_matches(self):
        g = gen(self.tmp, "", [{"id": "p1", "pattern": r"^AB-(\d+)$"}, {"id": "p2", "pattern": "^cd", "flags": "i"}])
        self.assertEqual([m["id"] for m in g.matches("AB-12")], ["p1"])
        self.assertEqual([m["id"] for m in g.matches("  AB-12  ")], ["p1"])        # the code is stripped
        self.assertEqual([m["id"] for m in g.matches("CD-1")], ["p2"])             # flag i
        self.assertEqual(g.matches("ab-12"), [])                                    # no flag: case sensitive
        self.assertEqual(g.matches("XX"), [])


if __name__ == "__main__":
    unittest.main()

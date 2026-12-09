"""SolidCraft refuses a Rhai expression nested more than 16 deep inside a function (32 at the top level): the reader of a generator must stay under it.
runtime/rhai_depth.py estimates the nesting offline; CI found the limit the hard way (every code failed to parse) when a per-series table
lookup was written as five nested calls."""
import glob, os, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from runtime import rhai_depth as R

TOO_DEEP = '''fn known(typ) {
    let k = pylist(sorted_list(nonempty(split_bar(param("types5"))) + nonempty(split_bar(param("types6"))) + other));
    k
}
'''
OK = '''fn known(typ) {
    let all = plist("types5");
    all += plist("types6");
    let k = pylist(sorted_list(all));   // pylist(sorted_list(split_bar(param("x")))) is the deepest the readers use
    k
}
'''

class Depth(unittest.TestCase):
    def test_a_too_deep_sample_is_flagged(self):
        self.assertEqual([ln for ln, *_ in R.too_deep(TOO_DEEP)], [2])

    def test_a_shallow_sample_and_comments_and_strings_are_not(self):
        self.assertEqual(R.too_deep(OK), [])
        self.assertEqual(R.too_deep('fn f() {\n    let s = "((((((((((((";\n    s // ((((((((((\n}\n'), [])

    def test_the_refused_old_line_pattern_is_flagged_and_the_accepted_one_is_not(self):
        self.assertTrue(R.too_deep('fn f() {\n let a = pylist(sorted_list(nonempty(split_bar(param("t")))));\n}\n'))
        self.assertFalse(R.too_deep('fn f() {\n let a = pylist(sorted_list(split_bar(param("t")) + other));\n}\n'))

    def test_every_reader_is_under_the_limit(self):
        files = glob.glob(os.path.join(ROOT, "vendors", "**", "*.rhai"), recursive=True)
        self.assertTrue(files)
        for f in files:
            with self.subTest(f=os.path.relpath(f, ROOT)):
                self.assertEqual(R.too_deep(open(f).read()), [])

if __name__ == "__main__":
    unittest.main()

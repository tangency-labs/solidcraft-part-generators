"""codes.txt: a code is listed once, and never both as valid and as a `!` negative (a stale negative from before a profile was modelled made
SolidCraft's reader and the checker disagree on CI)."""
import glob, os, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def entries(text):
    return [l.split("#")[0].strip() for l in text.splitlines() if l.split("#")[0].strip()]

class Codes(unittest.TestCase):
    def test_no_duplicate_and_no_contradiction(self):
        files = glob.glob(os.path.join(ROOT, "vendors", "**", "codes.txt"), recursive=True)
        self.assertTrue(files)
        for f in files:
            with open(f) as fh:
                e = entries(fh.read())
            with self.subTest(f=os.path.relpath(f, ROOT)):
                self.assertEqual([c for c in set(e) if e.count(c) > 1], [])
                valid = {c for c in e if not c.startswith("!")}
                self.assertEqual([c for c in e if c.startswith("!") and c[1:] in valid], [])

    def test_the_check_flags_a_contradiction(self):
        e = entries("A-1\n!A-1  # stale\nB-2\nB-2\n")
        self.assertEqual([c for c in set(e) if e.count(c) > 1], ["B-2"])
        self.assertEqual([c for c in e if c.startswith("!") and c[1:] in {x for x in e if not x.startswith("!")}], ["!A-1"])

if __name__ == "__main__":
    unittest.main()

"""A Rhai template string (backticks) has no escape for a backtick: `\\`${x}\\`` ends at the first \\` and the next ${ no longer parses.
Fails on any backslash-escaped backtick inside a backtick string in a generator.rhai."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parent.parent

class RhaiStrings(unittest.TestCase):
    def test_no_escaped_backtick(self):
        files = sorted(ROOT.glob("vendors/**/generator.rhai"))
        self.assertTrue(files)
        for f in files:
            for n, line in enumerate(f.read_text().splitlines(), 1):
                code = line.split("//")[0] if "`" not in line.split("//")[0] or True else line
                with self.subTest(file=str(f.relative_to(ROOT)), line=n):
                    self.assertIsNone(re.search(r"\\`", code), "an escaped backtick: build the text with + concatenation")

if __name__ == "__main__":
    unittest.main()

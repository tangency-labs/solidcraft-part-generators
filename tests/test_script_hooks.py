"""SolidCraft calls `resolve(fields)` and `describe(parameters)` of a code reader itself, by name and with one argument.

A helper of our own must not be a one-argument `describe`: SolidCraft would hand it all inputs of the part in place of the part number.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ScriptHooks(unittest.TestCase):
    def test_no_helper_takes_the_name_of_a_hook(self):
        scripts = sorted(ROOT.glob('vendors/*/*/*/parametric/*/generator.rhai'))
        self.assertTrue(scripts)
        self.assertEqual([str(p.relative_to(ROOT)) for p in scripts if re.search(r'(?m)^\s*(private\s+)?fn describe\(\s*\w+\s*\)', p.read_text())], [])


if __name__ == '__main__':
    unittest.main()

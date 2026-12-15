"""Duplicate test cases use code spelling, options, and template semantics."""
import tempfile
import unittest
from pathlib import Path

from runtime.code_duplicates import duplicates
from runtime.registry import Generator


class DuplicateCodes(unittest.TestCase):
    def check_codes(self, text, pattern=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "codes.txt").write_text(text)
            if pattern:
                design = root / "parametric" / "part"
                design.mkdir(parents=True)
                (design / "generator.toml").write_text(
                    "[[template]]\npattern = '" + pattern + "'\n")
            generator = Generator.__new__(Generator)
            generator.dir = root
            return duplicates(generator)

    def test_case_separators_and_later_line(self):
        for separator in "-_ /.":
            with self.subTest(separator=separator):
                result = self.check_codes('AB12\n"ab' + separator + '12"\n')
                self.assertEqual(len(result), 1)
                self.assertIn("codes.txt:2: duplicate", result[0])
                self.assertIn("line 1", result[0])

    def test_contradiction(self):
        result = self.check_codes("!AB-12\nab12\n")
        self.assertIn("both valid and ! invalid", result[0])

    def test_options_are_included_and_order_independent(self):
        self.assertEqual(self.check_codes("AB-12 left\nAB12 right\n"), [])
        self.assertEqual(len(self.check_codes("AB12 left right\nab12 right left\n")), 1)

    def test_comments_hash_and_quoted_spaces(self):
        result = self.check_codes('# header\n\n"SCREW#4 40" # note\nscrew#4-40\n')
        self.assertEqual(len(result), 1)
        self.assertIn("codes.txt:4:", result[0])

    def test_optional_separators(self):
        self.assertEqual(len(self.check_codes("AB-12\nab12\n", "AB-{n:int 0..100}")), 1)

    def test_required_separator_changes_acceptance(self):
        self.assertEqual(self.check_codes("AB-12\nAB12\n", r"AB\-{n:int 0..100}"), [])

    def test_separator_changes_fields(self):
        self.assertEqual(self.check_codes("AB1-2\nAB12\n", "AB{n:int 0..100}"), [])

    def test_sign_changes_numeric_value(self):
        self.assertEqual(self.check_codes("AB-12\nAB12\n", "AB{n:int -100..100}"), [])

    def test_repository(self):
        from runtime.registry import generators
        for generator in generators():
            with self.subTest(generator=generator.id):
                self.assertEqual(duplicates(generator), [])

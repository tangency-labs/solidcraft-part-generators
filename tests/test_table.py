"""Catalogue CSV reading and explicit numeric conversion."""
import math
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from runtime.table import num, read_csv



class Numbers(unittest.TestCase):
    def test_empty_and_non_numeric(self):
        for raw, expected in [(None, None), ("", None), ("M12", "M12"),
                              (" ", " "), ("1.2.3", "1.2.3"), ("1,000", "1,000")]:
            with self.subTest(raw=raw):
                self.assertEqual(num(raw), expected)

    def test_numeric_spelling_controls_type(self):
        for raw, expected, kind in [("12", 12, int), ("-7", -7, int),
                                    ("0012", 12, int), ("12.0", 12.0, float),
                                    ("2e3", 2000.0, float), ("-2E-2", -0.02, float)]:
            with self.subTest(raw=raw):
                value = num(raw)
                self.assertEqual(value, expected)
                self.assertIs(type(value), kind)

    def test_non_finite(self):
        self.assertTrue(math.isnan(num("NaN")))
        self.assertEqual(num("inf"), math.inf)
        self.assertEqual(num("-Infinity"), -math.inf)


class Tables(unittest.TestCase):
    def read(self, contents):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "table.csv"
            path.write_text(contents)
            return read_csv(path)

    def test_empty_and_header_only(self):
        self.assertEqual(self.read(""), [])
        self.assertEqual(self.read("code,size\n"), [])

    def test_strings_empty_cells_and_blank_lines(self):
        self.assertEqual(self.read("code,size,note\n\nA,0012,\n"),
                         [{"code": "A", "size": "0012", "note": ""}])

    def test_quoting_embedded_newline_and_crlf(self):
        self.assertEqual(self.read('code,note\r\nA,"a,b\r\n""quoted"""\r\n'),
                         [{"code": "A", "note": 'a,b\r\n"quoted"'}])

    def test_missing_and_extra_columns(self):
        self.assertEqual(self.read("code,size\nA\nB,12,extra\n"),
                         [{"code": "A", "size": None},
                          {"code": "B", "size": "12", None: ["extra"]}])

    def test_unclosed_quote_uses_csv_permissive_mode(self):
        self.assertEqual(self.read('code,note\nA,"unfinished\n'),
                         [{"code": "A", "note": "unfinished\n"}])

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(FileNotFoundError):
                read_csv(Path(directory) / "absent.csv")


if __name__ == "__main__":
    unittest.main()

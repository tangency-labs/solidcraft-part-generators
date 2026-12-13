"""Guard the reader failure reported by the insertion CI run."""
import re
import unittest

from test_shf import GEN, holder


class ReaderRegressionTests(unittest.TestCase):
    def test_mutating_string_methods_are_statements_in_every_reader(self):
        readers = list(GEN.glob('parametric/*/generator.rhai'))
        self.assertEqual(len(readers), 6)
        methods = r'(?:trim|make_upper|make_lower|pad|truncate|clear)'
        for path in readers:
            source = path.read_text()
            with self.subTest(design=path.parent.name):
                self.assertRegex(source, r'let code = fields\.code;\s*code\.trim\(\);\s*code\.make_upper\(\);')
                # These methods return unit. Their result cannot be chained,
                # assigned or returned as a normalized ordering code.
                self.assertIsNone(re.search(r'\.' + methods + r'\([^;\n]*\)\s*\.', source))
                self.assertIsNone(re.search(r'(?:=|return)\s*[^;\n]*\.' + methods + r'\(', source))

    def test_unsupported_type_refusals_identify_the_requested_code(self):
        for code in ('SHA10', 'SHWTBN30-40', 'SHF10'):
            with self.subTest(code=code):
                with self.assertRaisesRegex(ValueError, code + ': valid type, not modeled'):
                    holder.parse(code)
        for path in GEN.glob('parametric/*/generator.rhai'):
            with self.subTest(design=path.parent.name):
                self.assertIn('refuse("unsupported", code + ": valid type, not modeled")', path.read_text())

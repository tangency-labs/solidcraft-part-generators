"""Static guards for QE reader constructs rejected by the bounded Rhai parser.

These checks enforce shallow source forms; CI still must compile the reader.
They do not claim to reproduce Rhai's internal expression-depth accounting.
"""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def hazards(source):
    # Ignore strings and comments so punctuation in a refusal is harmless.
    source = re.sub(r'//[^\n]*|"(?:\\.|[^"\\])*"', ' STRING ', source)
    patterns = {
        'call inside returned array': r'(?:return\s*)?\[[^\]\n]*\w+\s*\(',
        'nested method argument': r'\w+\.\w+\([^;\n]*\w+\.\w+\(',
        'method on indexed value': r'\w+\[[^\]]+\]\.\w+\(',
        'method on array literal': r'\[[^\]\n]*\]\.\w+\(',
        'binary chain': r'\+[^;\n]*\+[^;\n]*\+',
    }
    return [name for name, pattern in patterns.items() if re.search(pattern, source)]


class ReaderDepth(unittest.TestCase):
    def test_every_qe_reader_uses_shallow_forms(self):
        readers = list((ROOT / 'vendors/hiwin/qe/guideway/parametric').rglob('*.rhai'))
        self.assertTrue(readers)
        for reader in readers:
            with self.subTest(reader=reader.name):
                self.assertEqual(hazards(reader.read_text()), [])

    def test_reported_failure_is_detected(self):
        self.assertIn('nested method argument',
                      hazards('return [choice, text.sub_string(choice.len())];'))
        self.assertIn('call inside returned array',
                      hazards('[value, text.sub_string(count)]'))
        self.assertEqual(hazards('let n = choice.len(); let rest = text.sub_string(n); return [choice, rest];'), [])

    def test_refusal_text_is_not_code(self):
        self.assertEqual(hazards('refuse("invalid", "a.b(c.d()) + + +"); // [a.b()]'), [])

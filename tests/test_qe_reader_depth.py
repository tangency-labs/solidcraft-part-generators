"""Static guards for QE reader constructs rejected by the bounded Rhai parser.

These checks enforce shallow source forms; CI still must compile the reader.
They do not claim to reproduce Rhai's internal expression-depth accounting.
"""
import importlib.util
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

DEPTH_PATH = ROOT / 'vendors/hiwin/qe/guideway/src/reader_depth.py'
SPEC = importlib.util.spec_from_file_location('qe_reader_depth', DEPTH_PATH)
DEPTH = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(DEPTH)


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

    def test_numeric_budget_for_every_reader(self):
        readers = list((ROOT / 'vendors/hiwin/qe/guideway/parametric').rglob('*.rhai'))
        self.assertTrue(readers)
        for reader in readers:
            with self.subTest(reader=reader.name):
                self.assertEqual(DEPTH.violations(reader.read_text()), [])

    def test_numeric_budget_rejects_ci_failure(self):
        old = 'fn take_prefix() {\n return [choice, text.sub_string(choice.len())];\n}'
        self.assertEqual(DEPTH.violations(old), [(2, 18, 14)])
        fixed = ('fn take_prefix() {\n let n = choice.len();\n'
                 ' let rest = text.sub_string(n);\n return [choice, rest];\n}')
        self.assertEqual(DEPTH.violations(fixed), [])

    def test_multiline_expressions_and_top_level_budget(self):
        self.assertTrue(DEPTH.violations('let x = f(\n g(\n h(value)));'))
        self.assertEqual(DEPTH.violations('let x = f(g(value));'), [])
        self.assertEqual(DEPTH.violations('// (((((\nlet x = "((((((";'), [])

    def test_reported_failure_is_detected(self):
        self.assertIn('nested method argument',
                      hazards('return [choice, text.sub_string(choice.len())];'))
        self.assertIn('call inside returned array',
                      hazards('[value, text.sub_string(count)]'))
        self.assertEqual(hazards('let n = choice.len(); let rest = text.sub_string(n); return [choice, rest];'), [])

    def test_refusal_text_is_not_code(self):
        self.assertEqual(hazards('refuse("invalid", "a.b(c.d()) + + +"); // [a.b()]'), [])

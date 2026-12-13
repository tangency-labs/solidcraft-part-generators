"""Keep reader control flow comfortably below the embedded Rhai limits."""
import importlib
from pathlib import Path
import unittest

DEPTH = importlib.import_module('vendors.hiwin.hg.guideway.src.reader_depth')
READER = (Path(__file__).resolve().parents[1] /
          'vendors/hiwin/hg/guideway/parametric/hg-guideway/generator.rhai')


class ReaderDepthTests(unittest.TestCase):
    def test_reader_budget(self):
        for line, depth in DEPTH.depths(READER.read_text()):
            self.assertLessEqual(depth, 12, f'line {line}: extract a helper')

    def test_original_accessory_nesting_exceeds_budget(self):
        original = '''fn block_or_set(code) {
            if tail.starts_with("+") {
                for token in normalized.split("+") {
                    if ["ZZ", "KK", "DD"].contains(token) {
                        if dust { refuse("invalid", "dust seal"); }
                    }
                }
            }
        }'''
        self.assertGreater(max(d for _, d in DEPTH.depths(original)), 12)

    def test_else_if_requires_flattening(self):
        with self.assertRaisesRegex(ValueError, 'else-if'):
            DEPTH.depths('fn f() { if a {} else if b {} }')

    def test_strings_comments_and_separate_functions(self):
        source = '''// if { ( [
        fn a() { /* else if { */ let x = "else if { \\\""; }
        fn b() { if ok { f(); } }'''
        self.assertEqual(max(d for _, d in DEPTH.depths(source)), 8)

    def test_unbalanced_delimiters_are_rejected(self):
        for source in ('fn f() {', 'fn f() { ] }'):
            with self.assertRaises(ValueError):
                DEPTH.depths(source)

    def test_else_bodies_and_expression_delimiters_count(self):
        source = 'fn f() { if a {} else { while b { f([g(x)]); } } }'
        self.assertEqual(max(d for _, d in DEPTH.depths(source)), 19)

    def test_call_arguments_and_binary_chains_count(self):
        self.assertGreater(max(d for _, d in DEPTH.depths('fn f() { a(b(c(d()))); }')), 14)
        self.assertGreater(max(d for _, d in DEPTH.depths('fn f() { let x = '+ '+'.join(['a']*16) + '; }')), 14)

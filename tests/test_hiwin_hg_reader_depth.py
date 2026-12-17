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
            self.assertLessEqual(depth, 10, f'line {line}: extract a helper')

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
        self.assertEqual(max(d for _, d in DEPTH.depths(source)), 10)

    def test_unbalanced_delimiters_are_rejected(self):
        for source in ('fn f() {', 'fn f() { ] }'):
            with self.assertRaises(ValueError):
                DEPTH.depths(source)

    def test_else_bodies_and_expression_delimiters_count(self):
        source = 'fn f() { if a {} else { while b { f([g(x)]); } } }'
        self.assertEqual(max(d for _, d in DEPTH.depths(source)), 22)

    def test_call_arguments_and_binary_chains_count(self):
        self.assertGreater(max(d for _, d in DEPTH.depths('fn f() { a(b(c(d()))); }')), 14)
        self.assertGreater(max(d for _, d in DEPTH.depths('fn f() { let x = '+ '+'.join(['a']*16) + '; }')), 14)

    def test_ci_indexing_regression(self):
        source = """fn copy(params, rail_params) {
            for key in rail_params.keys() {
                if key != "ordering_code" {
                    params[prefix+key.sub_string(rail_prefix.len())] = rail_params[key];
                }
            }
        }"""
        self.assertGreater(max(d for _, d in DEPTH.depths(source)), 10)

    def test_index_and_loop_bodies_add_depth(self):
        simple = 'fn f() { let x = values[key]; }'
        loop = 'fn f() { for key in keys { let x = values[key]; } }'
        nested = 'fn f() { for key in keys { let x = values[indices[key]]; } }'
        maximum = lambda source: max(d for _, d in DEPTH.depths(source))
        self.assertEqual(maximum(loop) - maximum(simple), 4)
        self.assertEqual(maximum(nested) - maximum(loop), 4)

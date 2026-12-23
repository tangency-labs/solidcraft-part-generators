"""Offline reader budgets and unit-returning method misuse."""
import csv
import unittest
from pathlib import Path
from runtime import rhai_static as r


class RhaiStaticTests(unittest.TestCase):
    def test_top_boundary(self):
        for n, valid in ((5, True), (6, False)):
            source = 'f(' * n + 'x' + ')' * n + ';'
            self.assertEqual(not r.check(source), valid)
            self.assertEqual(r.budgets(source)[0][1], 2 + 2*n)

    def test_collection_and_operator_boundaries(self):
        for opening, closing in (('[', ']'), ('#{x:', '}'), ('s.method(', ')')):
            for n, valid in ((5, True), (6, False)):
                with self.subTest(opening=opening, n=n):
                    self.assertEqual(not r.check(opening*n + 'x' + closing*n + ';'), valid)
        for n, valid in ((10, True), (11, False)):
            self.assertEqual(not r.check('+'.join(['x']*(n+1)) + ';'), valid)

    def test_function_boundary(self):
        for n, valid in ((5, True), (6, False)):
            source = 'fn f() { ' + 'g(' * n + 'x' + ')' * n + '; }'
            self.assertEqual(not r.check(source), valid)
            self.assertEqual(r.budgets(source)[1][1], 4 + 2*n)

    def test_blocks_weigh_more_than_calls(self):
        """SolidCraft 0.69.1 refused this shape although the budget of 14 allows it."""
        inner = 'if place < count { let fits = good; if !fits { code.problem = unread("invalid", usage(typ)); return code; } }'
        refused = 'fn split_code(typ) { for part in rest { ' + inner + ' } }'
        self.assertEqual(r.nesting(refused), [('split_code', 17, 16)])
        self.assertIn('nesting 17', r.check(refused)[0])
        self.assertEqual(r.check('fn split_code(typ) { ' + inner + ' }'), [])

    def test_return_array_and_method_arguments_count_as_the_parser_counts_them(self):
        """misumi.atp.timing-pulley line 49: SolidCraft 0.55.0 to 0.69.1 refused it with 17 levels."""
        refused = 'fn f(t) { for s in ["H"] { if t.starts_with(s) { return [s, t.sub_string(s.len())]; } } }'
        self.assertEqual(r.nesting(refused), [('f', 17, 16)])
        read = 'fn f(t) { for s in ["H"] { if t.starts_with(s) { let v = t.sub_string(s.len()); return [s, v]; } } }'
        self.assertEqual(r.check(read), [])

    def test_collections_methods_and_blocks(self):
        for source in ('f(g(x))', 's.method(g(x))', '[[x]]', '#{x: #{y: x}}',
                       'if x { if y { x; } }'):
            with self.subTest(source=source):
                self.assertEqual(r.measure(source), 6)
        self.assertEqual(r.measure('if x { y; } else if z { if w { y; } }'), 6)

    def test_binary_chains_and_siblings(self):
        self.assertEqual(r.measure('a+b+c'), 4)
        self.assertEqual(r.measure('f(a+b+c, x+y)'), 6)
        self.assertEqual(r.measure('f(a+b, c+d); f(e+f);'), 5)
        self.assertEqual(r.measure('x += y;'), 2)
        self.assertEqual(r.measure('a << b & c'), 4)

    def test_comments_strings_and_templates(self):
        for source in ('/* f(((( /* nested */ */ x;', '// (((\nx;',
                       '"escaped \\" (((";', "'(';", '`literal (((`;'):
            self.assertFalse(r.check(source))
            self.assertLessEqual(r.measure(source), 2)
        self.assertTrue(r.check('`${' + 'f('*6 + 'x' + ')'*6 + '}`'))
        self.assertTrue(r.mutation_errors('`${s.trim()}`'))

    def test_mutators(self):
        for method in r.MUTATORS:
            for source in (f'let x = s.{method}();', f's.{method}().len();',
                           f'f(s.{method}());', f'return s.{method}();',
                           f's.len().{method}();', f'if s.{method}() {{ }}'):
                with self.subTest(source=source):
                    self.assertTrue(r.mutation_errors(source))
            self.assertFalse(r.mutation_errors(f's.{method}();'))
            self.assertFalse(r.mutation_errors(f'if x {{ s.{method}(); }}'))
        self.assertFalse(r.mutation_errors('let x = s.to_upper().to_string();'))
        self.assertFalse(r.mutation_errors('// s.trim().len()\n"s.trim()";'))

    def test_function_separation_and_unbalanced_body(self):
        source = 'fn a() { f(x); } fn b() { g(x); } f(x);'
        self.assertEqual(r.budgets(source), [('top level', 4, 12), ('a', 6, 14), ('b', 6, 14)])
        self.assertTrue(r.check('fn bad() {'))

    def test_refusal_kinds(self):
        self.assertFalse(r.refusal_errors('refuse("invalid", "x"); refuse("not_modelled", "y"); refuse(kind, "z");'))
        self.assertFalse(r.refusal_errors('// refuse("unsupported", "x")'))
        for kind in ('unsupported', 'not_modeled'):
            errors = r.refusal_errors(f'let a = 1;\nrefuse("{kind}", "x");')
            self.assertEqual(len(errors), 1)
            self.assertTrue(errors[0].startswith('line 2: '))
            self.assertIn(repr(kind), errors[0])

    def test_design_ids(self):
        """SolidCraft reads `id` as 3 to 64 lower-case letters, digits and dashes and refuses the whole package otherwise."""
        import re
        root = Path(__file__).resolve().parent.parent
        files = sorted(root.glob('vendors/*/*/*/parametric/*/generator.toml'))
        self.assertTrue(files)
        for path in files:
            found = re.search(r'^id = "([^"]*)"', path.read_text(), re.M)
            with self.subTest(path=str(path.relative_to(root))):
                self.assertTrue(found and re.fullmatch(r'[a-z0-9-]{3,64}', found[1]), found and found[1])

    def test_design_table_cells(self):
        """SolidCraft refuses the whole package: "table `offered`: a cell has more than 512 characters"."""
        root = Path(__file__).resolve().parents[1]
        long = [f'{path.relative_to(root)} row {row[0]}' for path in sorted(root.glob('vendors/**/parametric/*/tables/*.csv'))
                for row in csv.reader(path.open(newline='')) if any(len(cell) > 512 for cell in row)]
        self.assertEqual(long, [])

    def test_all_packages(self):
        root = Path(__file__).resolve().parents[1]
        paths = list(root.glob('vendors/**/parametric/*/generator.rhai'))
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(package=path.parent.name):
                self.assertEqual(r.check(path.read_text()), [])

"""Guard the reader failure reported by the insertion CI run."""
import re
import unittest

from test_shf import GEN, holder


class ReaderRegressionTests(unittest.TestCase):
    def test_mutating_string_methods_are_statements_in_every_reader(self):
        readers = list(GEN.glob('parametric/*/generator.rhai'))
        self.assertEqual(len(readers), 7)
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
        for code in ('SHA10', 'SHF10'):
            with self.subTest(code=code):
                with self.assertRaisesRegex(ValueError, code + ': valid type, not modeled'):
                    holder.parse(code)
        for path in GEN.glob('parametric/*/generator.rhai'):
            with self.subTest(design=path.parent.name):
                self.assertIn('refuse("not_modelled", code + ": valid type, not modeled (2019 US p." + page + ")")', path.read_text())

    def test_every_side_sample_uses_runtime_body_translation(self):
        import importlib
        from unittest.mock import patch
        from runtime.model import spec_check, subst
        from test_shf_proof import load, PACKAGE

        load()
        checker = importlib.import_module(PACKAGE + '.check')
        side = importlib.import_module(PACKAGE + '.side_check')
        sentinel = object()
        class Generator:
            manifest = {'entry': {'check': 'check:check'}}
            def module(self, name):
                return checker
            def check(self, part, design, out):
                return checker.check(part, design, out)

        samples = [line for line in (GEN/'codes.txt').read_text().splitlines()
                   if line.startswith('SHWT')]
        self.assertTrue(samples)
        for code in samples:
            part = holder.parse(code)
            calls = []
            def measure(design, commands, out, name):
                calls.append(commands)
                # Every body reference, including planar probes, must have
                # passed through the runtime adapter before execution.
                self.assertEqual(commands, subst(commands, code, 'ShaftSupport'))
                self.assertEqual(commands[1]['params']['body'], 'ShaftSupport')
                return [{'bodies': []}, {'faces': []}] + [{'distance_mm': None}]*(len(commands)-2)
            with self.subTest(code=code), patch.object(checker, 'run_measure', measure), \
                    patch.object(side, 'evaluate', return_value=sentinel):
                self.assertIs(spec_check(Generator(), part, 'model.sc', '.',
                                         'ShaftSupport', code), sentinel)
                self.assertEqual(len(calls), 1)
                self.assertIs(checker.run_measure, measure)

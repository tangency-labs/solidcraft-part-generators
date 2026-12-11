"""Catalogue data preservation and rail-length arithmetic for the MG port."""
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT/'vendors/hiwin/mg/rail-set'
spec = importlib.util.spec_from_file_location('hiwin_mg_catalogue', GEN/'src/catalogue.py')
mg = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mg
spec.loader.exec_module(mg)

class HiwinMG(unittest.TestCase):
    def test_length_equation_for_every_size(self):
        for size, rail in mg.RAILS.items():
            for length in range(int(2*rail['Es']), int(rail['max_len'])+1):
                n, end = mg.holes_for(length, rail['P'], rail['Es'])
                self.assertGreaterEqual(n, 1)
                self.assertGreaterEqual(end, rail['Es'])
                self.assertAlmostEqual(length, (n-1)*rail['P']+2*end)

    def test_original_refusals(self):
        for code in ('MGN12H2R3000', 'MGN7C1R700'):
            with self.assertRaisesRegex(ValueError, 'max single length'):
                mg.parse(code)

    def test_no_unjustified_special_geometry(self):
        for code in ('MGN12HE2R300Z0C', 'MGN12H2R300EZ0C', 'MGN12H2R300Z0C+EL'):
            with self.assertRaisesRegex(ValueError, 'p.78'):
                mg.parse(code)

    def test_recipe_rounds_fit(self):
        # No rounds are presently modelled: verify that this stays explicit.
        import json
        recipe = json.loads((GEN/'parametric/mg-set/mg-set.recipe.json').read_text())
        self.assertFalse(any(c['command'] in ('sketch.fillet', 'solid.fillet') for c in recipe['commands']))

    def test_standard_suffix_combinations(self):
        for preload in ('', 'ZF', 'Z0', 'Z1'):
            for precision in ('', 'C', 'H', 'P'):
                for material in ('', 'M', 'HC', 'NC'):
                    for rails in ('', 'I'):
                        part = mg.parse('MGN12H2R300'+preload+precision+material+rails)
                        self.assertEqual(part.rails_per_axis, 1)

    def test_blocks_must_fit(self):
        with self.assertRaisesRegex(ValueError, 'fit'):
            mg.parse('MGN12H4R100')

    def test_proof_definitions_without_pdf_dependency(self):
        import types
        from unittest.mock import patch
        package = types.ModuleType('hiwin_proof_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_proof_test':package, 'pypdf':None}):
            import importlib
            proof = importlib.import_module('hiwin_proof_test.proof')
            for size in ('7','9','12','15'):
                drawing = proof.drawing('MGN'+size+'C1R100')
                self.assertEqual(drawing['plane'], 'x')
                self.assertEqual(drawing['page'], 91)
                self.assertEqual(drawing['stroke_pt'], .46)
                self.assertGreater(drawing['at'], 0)

    def test_missing_measurements_cannot_pass(self):
        import types
        import importlib
        from unittest.mock import patch
        package = types.ModuleType('hiwin_check_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_check_test':package}):
            checker = importlib.import_module('hiwin_check_test.check')
            part = mg.parse('MGN12H2R300')
            result = [{'bodies':[]}, {'faces':[]}, {'faces':[]}, {'faces':[]}]
            with patch.object(checker, 'run_measure', return_value=result):
                rows = checker.check(part,None,None)
            # The row API serialises all missing geometry as failed or GAP.
            self.assertTrue(rows.rows)
            self.assertFalse(any(r[0] is True for r in rows.rows if 'mass' in r[1]))

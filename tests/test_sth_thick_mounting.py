"""Blank merged d1 cells must refuse geometry, including MB alterations."""
import importlib
import unittest

support = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.support')
checker = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.check')


class ThickMounting(unittest.TestCase):
    def test_printed_cells_and_refusals(self):
        for types in (support.THICK_AVAILABILITY, support.THICK_SQUARE_AVAILABILITY):
            for typ, sizes in types.items():
                for size in sizes:
                    for suffix in ('', '-MB'):
                        code = typ+size+suffix
                        with self.subTest(code=code):
                            if size in ('10', '12', '13'):
                                with self.assertRaises(ValueError) as caught:
                                    support.parse(code)
                                self.assertEqual(str(caught.exception), support.D1_GAP)
                                continue
                            part = support.parse(code)
                            self.assertEqual(part.mounting_d, float(part.spec['hole_d']))
                            rows = checker.evaluate(part, {}, []).rows
                            diameters = [r for r in rows if r[1] in [f'mounting hole {i}' for i in range(1, 5)]]
                            self.assertEqual(len(diameters), 4)
                            self.assertTrue(all(r[0] is False for r in diameters))

    def test_reader_and_recipe_exclude_the_gap(self):
        import json
        from pathlib import Path
        root = Path(support.__file__).parents[1]
        for family in ('round', 'square'):
            design = root / 'parametric' / ('sth-thick-'+family)
            reader = (design / 'generator.rhai').read_text()
            self.assertIn('refuse("not_modelled", "'+support.D1_GAP+'")', reader)
            commands = json.loads(next(design.glob('*.recipe.json')).read_text())['commands']
            rows = {c['params']['name'] for c in commands if c['command'] == 'config.row'}
            self.assertTrue({'8', '15'} <= rows)
            self.assertFalse({'10', '12', '12L', '13'} & rows)

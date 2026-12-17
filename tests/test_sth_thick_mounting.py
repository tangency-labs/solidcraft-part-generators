"""Blank thick-family d1 cells cannot become catalog diameter claims."""
import importlib
import unittest

BASE = 'vendors.misumi.sth.flanged-shaft-support.src.'
support = importlib.import_module(BASE+'support')
checker = importlib.import_module(BASE+'check')
proof = importlib.import_module(BASE+'proof')


class ThickMounting(unittest.TestCase):
    def test_printed_cells_and_check_rows(self):
        for types in (support.THICK_AVAILABILITY, support.THICK_SQUARE_AVAILABILITY):
            for typ, sizes in types.items():
                for size in sizes:
                    part = support.parse(typ+size)
                    with self.subTest(code=part.code):
                        self.assertEqual(not part.spec['hole_d'], size in ('10', '12', '13'))
                        rows = checker.evaluate(part, {}, []).rows
                        diameters = [r for r in rows if r[1] in [f'mounting hole {i}' for i in range(1, 5)]]
                        self.assertEqual(len(diameters), 4)
                        self.assertTrue(all(r[0] == ('GAP' if not part.spec['hole_d'] else False) for r in diameters))
                        section = dict(bbox=[0, 0, 0, 0], loops=[[]])
                        dimensions = proof.dimensions(part.code, section, {})
                        names = [r['item'] for r in dimensions]
                        for i in range(1, 5):
                            self.assertEqual(f'Mounting hole {i} diameter' in names, bool(part.spec['hole_d']))

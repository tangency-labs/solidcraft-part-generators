"""Exercise every available size and accessory, and their ordering refusals."""
import importlib
from pathlib import Path
import unittest

support = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.support')


class GrammarCoverage(unittest.TestCase):
    def families(self):
        return ((support.AVAILABILITY, '295'),
                (support.SQUARE_AVAILABILITY, '295'),
                (support.THICK_AVAILABILITY, '297'),
                (support.THICK_SQUARE_AVAILABILITY, '297'))

    def test_every_orderable_size_and_accessory_has_a_public_sample(self):
        samples = Path(support.__file__).parents[1].joinpath('codes.txt').read_text().splitlines()
        for availability, page in self.families():
            for typ, sizes in availability.items():
                for size in sizes:
                    for option in ('', '-MB'):
                        code = typ+size+option
                        with self.subTest(code=code):
                            self.assertEqual(samples.count(code), 1)
                            part = support.parse(code)
                            self.assertEqual(part.accessory, 'MB' if option else 'NONE')

    def test_unavailable_alterations_name_the_correct_catalog_rule(self):
        for availability, page in self.families():
            for typ, sizes in availability.items():
                for size in sizes:
                    for option in ('-', '-XX', '-MB-MB', '-MB-XX'):
                        with self.subTest(code=typ+size+option):
                            with self.assertRaises(ValueError) as caught:
                                support.parse(typ+size+option)
                            self.assertEqual(str(caught.exception),
                                'ordering rule: only one MB accessory alteration is available (US p.'+page+')')

    def test_every_economy_refusal_retains_the_standard_equivalent(self):
        for code, standard in support.REFUSED.items():
            with self.subTest(code=code):
                with self.assertRaises(ValueError) as caught:
                    support.parse(code)
                expected = 'not sold on MISUMI US (2019 US catalogue)'
                if standard:
                    expected += '; US standard code: '+standard
                self.assertEqual(str(caught.exception), expected)

"""Registered OFB routing must preserve independent ordering rules."""
import unittest
from runtime import registry


class Registration(unittest.TestCase):
    def test_all_listed_codes(self):
        generator = registry.find('SHBZ10-12')
        self.assertEqual(generator.id, 'misumi.ofb.oil-free-bushing')
        for line in generator.codes():
            with self.subTest(code=line.code):
                if line.valid:
                    part = generator.parse(line.code)
                    self.assertEqual(part.code, line.code)
                    self.assertEqual(registry.find(line.code).id, generator.id)
                    self.assertTrue(generator.module('shots').views(part))
                else:
                    with self.assertRaises(ValueError):
                        generator.parse(line.code)

    def test_unsupported_geometries_are_explicit(self):
        generator = registry.find('MPTSZ10-20')
        for code in ('MPTSZ10-20', 'MPTNZ10-20', 'MDZB10-20'):
            with self.subTest(code=code):
                with self.assertRaisesRegex(ValueError, 'valid type, not modelled'):
                    generator.parse(code)

    def test_no_alterations(self):
        with self.assertRaisesRegex(ValueError, 'no ordering alterations'):
            registry.find('SHBZ10-12').parse('SHBZ10-12', tapping=True)

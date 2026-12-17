"""The manifest's entry points resolve and every sample code is declared and read."""
import unittest

from runtime import registry


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.generator = next(g for g in registry.generators() if g.id == 'hiwin.hg.guideway')

    def test_entry_points_resolve(self):
        for key in ('parse', 'check'):
            with self.subTest(entry=key):
                self.assertTrue(callable(self.generator.entry(key)))

    def test_every_sample_code_is_declared_and_parsed_or_refused(self):
        for line in self.generator.codes():
            with self.subTest(code=line.code):
                if line.valid:
                    self.generator.parse(line.code)
                    self.assertTrue(self.generator.matches(line.code))
                else:
                    with self.assertRaises(ValueError):
                        self.generator.parse(line.code)


if __name__ == '__main__':
    unittest.main()

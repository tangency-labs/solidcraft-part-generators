"""Corrections from the MISUMI 2019 US catalog, printed p.375."""
import csv
import tomllib
import unittest
from runtime import registry


class CatalogRetainerCorrection(unittest.TestCase):
    def test_treated_plastic_retainers_use_printed_m90_grade(self):
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        with (gen.dir / 'data/materials.csv').open() as stream:
            materials = {row['key']: row for row in csv.DictReader(stream)}
        dimensions = {row['item']: row for row in
                      tomllib.loads((gen.dir / 'sources.toml').read_text())['dimension']}
        # The merged plastic-retainer cell covers both plated finish groups.
        for typ in ('LMUM', 'LMUWM', 'LMUR', 'LMUWR'):
            with self.subTest(part_type=typ):
                expected = 'Plastic (Duracon M90 equivalent)'
                self.assertEqual(materials[typ]['retainer_material'], expected)
                row = dimensions[typ + ' retainer_material']
                self.assertEqual(row['value'], expected)
                self.assertEqual(row['source'], ['S1'])
                self.assertEqual(row['page'], '375')

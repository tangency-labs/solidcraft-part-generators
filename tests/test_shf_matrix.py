"""Exhaustive offline reader-table mirror versus independent checker."""
import csv
import re
import unittest
from test_shf import GEN, holder
from runtime.fieldtemplate import load, prefixes


class OrderingMatrix(unittest.TestCase):
    def test_all_printed_orders_and_configurable_tenths(self):
        for manifest in sorted(GEN.glob('parametric/*/generator.toml')):
            design = manifest.parent
            def rows(name):
                with (design/'tables'/name).open(newline='') as stream:
                    return list(csv.DictReader(stream))
            types, sizes = rows('types.csv'), rows('sizes.csv')
            templates = load(design)
            for template in templates.templates:
                self.assertTrue(prefixes(template))
            for typ in types:
                for row in sizes:
                    heights = [round(float(h)*10) for h in row['heights'].split('|')]
                    tenths = range(min(heights), max(heights)+1) if typ['mode']=='H' else heights
                    for tenth in tenths:
                        code = f"{typ['key']}{row['key']}-{tenth/10:g}"
                        fields = templates.match(code)
                        self.assertIsNotNone(fields, code)
                        # Mirror the Rhai reader's type/size split and height lookup
                        # using generated tables, never the checker's data objects.
                        reconstructed = ('SHWT' if design.name.startswith('shwt') else 'SHST') + fields[1]['code']
                        head, height = reconstructed.split('-')
                        self.assertEqual(head, typ['key']+row['key'])
                        part = holder.parse(code)
                        self.assertEqual((part.part_type, part.size, part.height),
                                         (typ['key'], row['key'], float(height)))
                        self.assertEqual(part.spec, row)

    def test_unmodeled_types_are_refused(self):
        for typ in ('SHA', 'SHAT', 'SHAM', 'SHASS', 'SHAKD', 'SHAD',
                    'SHAN', 'SHATN', 'SHAMN', 'SHASSN', 'SHF', 'SHTB', 'SHPTB', 'SHSTBCL'):
            with self.subTest(typ=typ), self.assertRaisesRegex(ValueError, 'valid type, not modeled'):
                holder.parse(typ+'10')

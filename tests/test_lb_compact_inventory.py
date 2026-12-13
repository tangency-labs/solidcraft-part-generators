"""Compact catalog inventory stays separate from the standard sleeve."""
import tomllib
import unittest
from runtime import registry


class CompactInventory(unittest.TestCase):
    def test_citations_and_refusals(self):
        gen = next(g for g in registry.generators()
                   if g.id == 'misumi.lb.linear-bushing')
        reader = gen.module('bushing')
        rows = reader.read('compact_sizes')
        citations = {r['item']: r for r in
                     tomllib.loads((gen.dir / 'sources.toml').read_text())['dimension']}
        self.assertEqual(len(rows), 10)
        for shape, typ in (('single', 'LMK'), ('double', 'LMKW')):
            selected = [r for r in rows if r['key'].startswith('compact_' + shape)]
            self.assertEqual([int(r['shaft_d']) for r in selected], [6, 8, 10, 12, 16])
            for row in selected:
                self.assertEqual(row['source'], 'S3')
                self.assertEqual(row['page'], '376')
                self.assertEqual(row['status'], 'needs_review')
                self.assertEqual(bool(row['static_moment_nm']), shape == 'double')
                for key, value in row.items():
                    if key in ('key', 'source', 'page', 'status'):
                        continue
                    with self.subTest(size=row['key'], field=key):
                        if not value:
                            self.assertNotIn(row['key'] + ' ' + key, citations)
                            continue
                        citation = citations[row['key'] + ' ' + key]
                        self.assertEqual(citation['value'], float(value))
                        self.assertEqual(citation['source'], ['S3'])
                        self.assertEqual(citation['page'], '376')
                        self.assertEqual(citation['status'], 'labelled')
                for grease in ('', 'L', 'G', 'H'):
                    with self.assertRaisesRegex(ValueError, 'valid type, not modelled'):
                        reader.parse(typ + row['shaft_d'] + grease)

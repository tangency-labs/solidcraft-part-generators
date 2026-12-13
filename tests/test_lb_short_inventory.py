"""Keep pending short-type source data separate from supported geometry."""
import tomllib
import unittest
from runtime import registry


class ShortInventory(unittest.TestCase):
    def test_every_printed_field_has_its_own_citation(self):
        gen = next(g for g in registry.generators()
                   if g.id == 'misumi.lb.linear-bushing')
        reader = gen.module('bushing')
        inventory = reader.read('short_sizes')
        citations = {r['item']: r for r in
                     tomllib.loads((gen.dir / 'sources.toml').read_text())['dimension']}
        self.assertEqual([int(r['shaft_d']) for r in inventory], [6, 8, 10, 12, 13, 16, 20])
        for row in inventory:
            for key, value in row.items():
                if key in ('key', 'source', 'page', 'status'):
                    continue
                with self.subTest(size=row['key'], field=key):
                    citation = citations[row['key'] + ' ' + key]
                    self.assertEqual(float(value), citation['value'])
                    self.assertEqual(citation['source'], ['S2'])
                    self.assertEqual(citation['page'], '374')
                    self.assertEqual(citation['status'], 'labelled')
            # Source inventory must never accidentally route to the standard
            # sleeve: the printed R/f features need their own topology.
            for typ in ('LMUT', 'SLMUT'):
                for grease in ('', 'L', 'G', 'H'):
                    with self.assertRaisesRegex(ValueError, 'valid type, not modelled'):
                        reader.parse(typ + row['shaft_d'] + grease)

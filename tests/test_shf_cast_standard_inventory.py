"""Independent source inventory contracts for pending cast standard geometry."""
import csv
import tomllib
import unittest
from test_shf import GEN, holder


class CastStandardInventoryTests(unittest.TestCase):
    def test_inventory_preserves_ordering_tokens_and_citations(self):
        with (GEN / 'data/cast_standard_sizes.csv').open(newline='') as stream:
            rows = list(csv.DictReader(stream))
        dimensions = {d['item']: d for d in tomllib.loads(
            (GEN / 'sources.toml').read_text())['dimension']}
        self.assertEqual(len(rows), 25)
        self.assertEqual(len({r['key'] for r in rows}), 25)
        count = 0
        for row in rows:
            self.assertEqual(row['status'], 'not_modelled')
            self.assertEqual(row['source'], 'S303')
            self.assertEqual(row['page'], '2019 US p.303')
            for key, value in row.items():
                if key in ('key', 'types', 'source', 'page', 'status'):
                    continue
                citation = dimensions[f"SHA standard No.{row['key']} {key}"]
                self.assertEqual(float(citation['value']), float(value))
                self.assertEqual(citation['source'], ['S303'])
                self.assertEqual(citation['status'], 'labelled')
                count += 1
            for typ in row['types'].split('|'):
                with self.assertRaisesRegex(ValueError, 'valid type, not modeled'):
                    holder.parse(typ + row['key'])
        self.assertEqual(count, 450)
        by_key = {r['key']: r for r in rows}
        for alternate, size, height in (
            ('815', '8', '15'), ('1220', '12', '20'),
            ('1320', '13', '20'), ('1625', '16', '25'),
            ('2025', '20', '25'), ('2030', '20', '30'),
            ('2530', '25', '30'), ('3030', '30', '30')):
            self.assertEqual(by_key[alternate]['D'], size)
            self.assertEqual(by_key[alternate]['H'], height)
        self.assertEqual(by_key['18']['types'], 'SHA')
        self.assertIn('SHAT', by_key['6']['types'].split('|'))
        for size in ('3', '4', '5', '15', '35', '40', '50'):
            self.assertEqual(by_key[size]['types'], 'SHA|SHAKD')

"""Citation coverage for the pending US precision-cast wide supports."""
import csv
import tomllib
import unittest
from test_shf import GEN, holder


class CastInventoryTests(unittest.TestCase):
    def test_every_printed_cell_is_cited_without_claiming_a_model(self):
        with (GEN / 'data/cast_wide_sizes.csv').open(newline='') as stream:
            rows = list(csv.DictReader(stream))
        sources = tomllib.loads((GEN / 'sources.toml').read_text())
        source = next(s for s in sources['source'] if s['id'] == 'S303')
        self.assertEqual(source['pages'], '303')
        self.assertTrue(source['url'].endswith('/2019_US_0302.pdf'))
        dimensions = {d['item']: d for d in sources['dimension']}
        self.assertEqual([r['key'] for r in rows], ['10', '12', '16', '20', '25', '30'])
        count = 0
        for row in rows:
            self.assertEqual(row['status'], 'not_modelled')
            self.assertEqual(row['source'], 'S303')
            self.assertEqual(row['page'], '2019 US p.303')
            for key, value in row.items():
                if key in ('key', 'source', 'page', 'status') or value == 'NONE':
                    continue
                with self.subTest(size=row['D'], dimension=key):
                    d = dimensions[f"SHA wide D{row['D']} {key}"]
                    self.assertEqual(float(d['value']), float(value))
                    self.assertEqual(d['status'], 'labelled')
                    self.assertEqual(d['source'], ['S303'])
                    self.assertEqual(d['page'], row['page'])
                    count += 1
            # Absent T1 is not silently replaced with an invented spacing.
            self.assertEqual(row['T1'] == 'NONE', int(row['D']) <= 16)
            for typ in ('SHATN', 'SHAMN', 'SHASSN', 'SHAN'):
                with self.assertRaisesRegex(ValueError, 'valid type, not modeled'):
                    holder.parse(typ + row['D'])
        self.assertEqual(count, 105)

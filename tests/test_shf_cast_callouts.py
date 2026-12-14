"""Printed drawing callouts remain distinct from table dimensions and geometry."""
import csv
import tomllib
import unittest
from test_shf import GEN


class CastCallouts(unittest.TestCase):
    def test_all_sizes_keep_printed_callouts_and_citations(self):
        with (GEN / 'data/cast_callouts.csv').open(newline='') as stream:
            rows = list(csv.DictReader(stream))
        citations = {d['item']: d for d in tomllib.loads(
            (GEN / 'sources.toml').read_text())['dimension']}
        self.assertEqual(len(rows), 149)
        self.assertEqual(len({r['key'] for r in rows}), len(rows))
        for family in ('standard', 'wide'):
            with (GEN / f'data/cast_{family}_sizes.csv').open(newline='') as stream:
                sizes = {r['key'] for r in csv.DictReader(stream)}
            self.assertEqual({r['size'] for r in rows if r['family'] == family}, sizes)
            for size in sizes:
                group = [r for r in rows if r['family'] == family and r['size'] == size]
                expected = {'front top radius': ('1', '2'),
                            'side foot radius': ('1', '2'),
                            'side foot chamfer': ('1', '2'),
                            'shaft center height tolerance': ('0.02', '1')}
                if family == 'standard':
                    expected['A tolerance'] = ('0.05', '1')
                self.assertEqual({r['feature']: (r['value'], r['count']) for r in group}, expected)
                for row in group:
                    self.assertEqual(row['status'], 'not_modelled')
                    self.assertEqual(row['source'], 'S303')
                    self.assertEqual(row['unit'], 'mm')
                    citation = citations[f"SHA {family} {row['feature']}"]
                    self.assertEqual(citation['value'], float(row['value']))
                    self.assertEqual(citation['source'], ['S303'])
                    self.assertEqual(citation['page'], row['page'])
                    self.assertEqual(citation['status'], 'labelled')

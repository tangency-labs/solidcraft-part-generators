"""Catalog review must cover CSV records and keep unresolved evidence visible."""
import csv
import tomllib
import unittest
from runtime import provenance, registry


class CatalogReview(unittest.TestCase):
    def test_every_csv_record_has_a_review_verdict(self):
        generator = next(g for g in registry.generators() if g.id == 'misumi.scs.collar')
        evidence = tomllib.loads((generator.dir / 'sources.toml').read_text())
        review = tomllib.loads((generator.dir / 'review.toml').read_text())
        expected = set()
        for path in (generator.dir / 'data').glob('*.csv'):
            with path.open(newline='') as stream:
                expected.update(f'data/{path.name}:{i}'
                                for i, _ in enumerate(csv.DictReader(stream), 2))
        self.assertEqual({r['item'] for r in evidence['dimension']}, expected)
        self.assertEqual(len(evidence['dimension']), len(expected))
        verdicts = {r['id']: r for r in review['row']}
        self.assertEqual(set(verdicts), {r['id'] for r in evidence['dimension']})
        self.assertEqual(review['sources_hash'], provenance.sources_hash(generator))
        self.assertEqual(review['reviewer_kind'], 'ai')
        for row in evidence['dimension']:
            if row['item'].startswith('data/migration.csv:'):
                self.assertEqual(verdicts[row['id']]['verdict'], 'unreadable')
        self.assertTrue(provenance.review_problems(generator))

"""Cited type pages must fall inside their source's declared coverage."""
import csv
from pathlib import Path
import re
import tomllib
import unittest


class StandardSpreadCitation(unittest.TestCase):
    def test_known_type_pages_are_covered_by_sources(self):
        root = Path(__file__).resolve().parents[1]
        generator = root / 'vendors/misumi/sth/flanged-shaft-support'
        sources = tomllib.loads((generator / 'sources.toml').read_text())
        coverage = {}
        for source in sources['source']:
            match = re.match(r'(\d+)(?:-(\d+))?', source['pages'])
            if match:
                low = int(match[1])
                coverage[source['id']] = range(low, int(match[2] or low) + 1)
        with (generator / 'data/known-types.csv').open(newline='') as stream:
            for row in csv.DictReader(stream):
                with self.subTest(part_type=row['key'], source=row['source']):
                    pages = [int(page) for page in row['page'].split('-')]
                    self.assertTrue(all(page in coverage[row['source']] for page in pages))

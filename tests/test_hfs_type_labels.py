"""Catalog display labels must not replace material density identifiers."""
import csv
from pathlib import Path
import unittest

GEN = Path(__file__).resolve().parents[1] / 'vendors/misumi/hfs/extrusion'


class TypeLabels(unittest.TestCase):
    def test_labels_preserve_density_keys(self):
        with (GEN / 'data/materials.csv').open() as stream:
            materials = list(csv.DictReader(stream))
        with (GEN / 'data/types.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        for row in rows:
            with self.subTest(type=row['type'], profiles=row['profiles']):
                self.assertTrue(any(row['material'] in m.values() for m in materials))
                expected = row['material']
                if row['source'] in ('S31', 'S33', 'S41'):
                    expected += ' Aluminum Alloy'
                self.assertEqual(row['material_label'], expected)

    def test_caf5_conflict_names_both_printed_cells(self):
        with (GEN / 'data/conflicts.csv').open() as stream:
            conflict = next(r for r in csv.DictReader(stream) if r.get('model') == 'CAF5')
        self.assertEqual(conflict['item'], 'surface')
        self.assertEqual({conflict['printed'], conflict['other']}, {
            'Clear Coating (Anodize + Clear Paint)',
            'Clear Coating (Anodize + Clear Coating)'})
        self.assertEqual(conflict['source'], 'S1')
        self.assertIn('p.529', conflict['page'])
        self.assertIn('p.530', conflict['page'])

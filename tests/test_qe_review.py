"""Regress the independent vector-span re-read of the schematic end views."""
import csv
import unittest
from pathlib import Path


class EndViewReview(unittest.TestCase):
    def test_catalog_vector_spans(self):
        data = Path(__file__).resolve().parents[1] / 'vendors/hiwin/qe/guideway/data'
        with (data / 'endviews.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        # Stroke-path extrema within the cited clips, in top-left PDF points.
        spans = {'116': (65.7395, 46.0180),
                 '117': (91.3264, 42.6191),
                 '118': (90.9404, 42.4394)}
        self.assertEqual(len(rows), 30)
        for row in rows:
            with self.subTest(model=row['model']):
                x, y = spans[row['page']]
                self.assertAlmostEqual(float(row['span_x_pt']), x, places=7)
                self.assertAlmostEqual(float(row['span_y_pt']), y, places=7)

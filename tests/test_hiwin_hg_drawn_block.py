"""Drawn-only block readings follow the printed p.38 vertices, not a vertical-wall simplification."""
import csv
from pathlib import Path
import tomllib
import unittest

BASE = Path(__file__).resolve().parents[1] / 'vendors/hiwin/hg/guideway'


class DrawnBlockTests(unittest.TestCase):
    def test_top_recess_walls_slope_to_the_top_face(self):
        with (BASE / 'data/profile.csv').open() as stream:
            points = [(float(r['u']), float(r['w'])) for r in csv.DictReader(stream)
                      if r['outline'] == 'block-top-recess']
        right = [(13.5, 40), (13, 39.5), (5, 39.5), (4.5, 40)]
        self.assertEqual(points, right + [(-u, w) for u, w in reversed(right)])

    def test_side_recess_note_names_the_one_drawn_side(self):
        notes = [n['text'] for n in tomllib.loads((BASE / 'sources.toml').read_text())['note']]
        recess = [n for n in notes if n.startswith('Side recess')]
        self.assertEqual(len(recess), 1)
        self.assertIn('on one side only', recess[0])


if __name__ == '__main__':
    unittest.main()

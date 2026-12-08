"""Drawing geometry from hand-written vector paths."""
import importlib
import os
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# A fresh import: other tests import runtime.proof.drawing while runtime.proof.pdfvec is stubbed, and the package keeps that module as
# its attribute, so `from runtime.proof import drawing` could return it. import_module after dropping the cached modules cannot.
with patch.dict(sys.modules, {"pypdf": types.SimpleNamespace(PdfReader=None),
                              "pypdf.generic": types.SimpleNamespace(ContentStream=None)}):
    for _m in ("runtime.proof.drawing", "runtime.proof.pdfvec"):
        sys.modules.pop(_m, None)
    drawing = importlib.import_module("runtime.proof.drawing")


class Drawing(unittest.TestCase):
    def test_bezier_and_sampling(self):
        curve = [(0, 0), (0, 8), (8, 8), (8, 0)]
        self.assertEqual(drawing.bezier(curve, 0), (0, 0))
        self.assertEqual(drawing.bezier(curve, 1), (8, 0))
        self.assertEqual(drawing.bezier(curve, .5), (4, 6))
        self.assertEqual(drawing.sample([('l', [(2, 4), (6, 0)])], n=2), [(2, 4), (4, 2), (6, 0)])
        self.assertEqual(drawing.sample([('c', curve)], n=2), [(0, 0), (4, 6), (8, 0)])
        self.assertEqual(drawing.sample([]), [])

    def test_outline_scale_origin_and_clip(self):
        paths = [dict(op="stroke", width=2, items=[('l', (10, 20), (50, 40))]),
                 dict(op="fill", width=1, items=[('l', (20, 20), (30, 30))])]
        with patch.object(drawing, 'page_paths', return_value=paths):
            result = drawing.outline(Path('source.pdf'), 0, (0, 0, 60, 60), 2, (20, 10), (3, -1))
        self.assertEqual(result['pt_per_mm'], 2)
        self.assertEqual(result['scale_x_vs_y'], 1)
        self.assertEqual(result['centre_pt'], [30, 30])
        self.assertEqual(result['stroke_mm'], 1)
        self.assertEqual(result['segments'], [['l', [(-7, 4), (13, -6)]]])
        self.assertEqual(result['clip_mm'], [(-12, -16), (18, 14)])
        self.assertEqual(len(result['all_paths_mm']), 2)

    def test_missing_outline_error(self):
        with patch.object(drawing, 'page_paths', return_value=[]):
            with self.assertRaisesRegex(ValueError, 'no stroke of width 2 pt in the clip: run `tools/proof strokes`'):
                drawing.outline(Path('source.pdf'), 0, (0, 0, 10, 10), 2, (1, 1))

    def test_strokes_groups_widths_and_ignores_fill(self):
        paths = [dict(op=op, width=w, items=[('l', (1, 2), (5, 8))])
                 for op, w in [('stroke', 2), ('fillstroke', 2.0001), ('fill', 1), ('stroke', 1)]]
        with patch.object(drawing, 'page_paths', return_value=paths):
            self.assertEqual(drawing.strokes(Path('source.pdf'), 0, (0, 0, 10, 10)), [
                dict(width_pt=1, paths=1, segments=1, bbox_pt=[1, 2, 5, 8]),
                dict(width_pt=2, paths=2, segments=2, bbox_pt=[1, 2, 5, 8])])


if __name__ == '__main__':
    unittest.main()

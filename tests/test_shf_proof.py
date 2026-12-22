"""Proof metadata must be usable without the optional PDF dependencies."""
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT/'vendors/misumi/shf/shaft-holder/src'
PACKAGE = '_shf_proof_tests'
# runtime.proof.pdfvec imports pypdf; these tests never open a PDF, so a stand-in is enough where it is not installed.
PDF_STUB = {'pypdf': types.SimpleNamespace(PdfReader=None), 'pypdf.generic': types.SimpleNamespace(ContentStream=None)}


def load():
    if PACKAGE not in sys.modules:
        package = types.ModuleType(PACKAGE)
        package.__path__ = [str(SRC)]
        sys.modules[PACKAGE] = package
    return __import__(PACKAGE+'.proof', fromlist=['proof'])


class ProofTests(unittest.TestCase):
    def setUp(self):
        stub = patch.dict(sys.modules, PDF_STUB)
        stub.start()
        self.addCleanup(stub.stop)

    def test_every_size_and_height(self):
        proof = load()
        self.assertEqual(set(proof.DRAWINGS), set(proof.SIZES))
        for size, row in proof.SIZES.items():
            for height in row['heights'].split('|'):
                code = 'SHSTM'+size+'-'+height
                spec = proof.drawing(code)
                self.assertEqual((spec['plane'], spec['at']), ('x', 0))
                expected = float(height)+float(row['top_extra'])
                self.assertEqual(spec['size_mm'], (float(row['L']), expected))
                rows = proof.dimensions(code, {'bbox': [-float(row['L'])/2,
                    float(row['L'])/2, 0, expected]}, {})
                self.assertTrue(all(r['printed'] == r['ours'] for r in rows))
                notes = ' '.join(proof.notes(code, {},
                    {'scale_x_vs_y': 1.0, 'stroke_mm': .5}))
                self.assertIn('1.000000', notes)
                self.assertIn('0.250000', notes)

    def test_printed_width_registers_isotropically_on_base_and_bore_center_line(self):
        proof = load()
        spec = dict(clip=[0, 0, 100, 100], stroke_pt=.5,
                    datums=(10, 90, 90, 50, 50), size_mm=(40, 30), bore_mm=10)
        paths = [dict(op='stroke', width=.5, items=[
            ('l', (10, 90), (90, 90)),
            ('c', (40, 50), (40, 40), (60, 40), (60, 50))])]
        result = proof.register(paths, spec, 10)
        self.assertEqual(result['segments'][0][1], [(-20, 0), (20, 0)])
        self.assertEqual(result['segments'][1][1][0], (-5, 20))
        self.assertEqual(result['axis_pt_per_mm'], [2, 2])
        self.assertTrue(result['not_to_scale'])
        self.assertEqual(result['raster_transform'], [1, 0, 0, 1, 0, 0])

    def test_drawing_circle_stays_a_circle(self):
        import math
        proof = load()
        spec = dict(clip=[0, 0, 100, 100], stroke_pt=.5,
                    datums=(10, 90, 90, 50, 50), size_mm=(40, 30), bore_mm=10)
        # Four cubic quadrants, with the same fields as PDF vector paths.
        k = 10 * 4 * (math.sqrt(2) - 1) / 3
        paths = [dict(op='stroke', width=.5, items=[
            ('c', (60, 50), (60, 50+k), (50+k, 60), (50, 60)),
            ('c', (50, 60), (50-k, 60), (40, 50+k), (40, 50)),
            ('c', (40, 50), (40, 50-k), (50-k, 40), (50, 40)),
            ('c', (50, 40), (50+k, 40), (60, 50-k), (60, 50))])]
        result = proof.register(paths, spec, 10)
        from runtime.proof.drawing import sample
        points = sample(result['segments'])
        width = max(p[0] for p in points) - min(p[0] for p in points)
        height = max(p[1] for p in points) - min(p[1] for p in points)
        self.assertAlmostEqual(width, height)
        for x, y in points:
            # Cubic circle approximation error is below 0.002 mm here.
            self.assertAlmostEqual(math.hypot(x, y-20), 5, delta=.002)
        for _, _, segments in result['all_paths_mm']:
            self.assertEqual(segments, result['segments'])

    def test_filter_excludes_dimensions_leaders_fills_and_hidden_lines(self):
        proof = load()
        visible = dict(op='stroke', width=.539, items=[('l', (900, 150), (910, 150))])
        paths = [visible, dict(visible, width=.269), dict(visible, op='fill'),
                 dict(visible, items=[('l', (0, 0), (1, 1))])]
        self.assertEqual(proof.outline_paths(paths, proof.drawing('SHSTA10-10')), [visible])

    def test_every_wide_size_and_height_uses_wide_drawing(self):
        proof = load()
        self.assertEqual(set(proof.WIDE_DRAWINGS), set(proof.WIDE_SIZES))
        for size, row in proof.WIDE_SIZES.items():
            for height in row['heights'].split('|'):
                code = f'SHSTMN{size}-{height}'
                with self.subTest(code=code):
                    spec = proof.drawing(code)
                    self.assertEqual(spec['clip'], proof.WIDE_DRAWINGS[size]['clip'])
                    self.assertEqual((spec['plane'], spec['at']), ('x', 0))
                    length = float(row['L'])
                    total = float(height)+float(row['top_extra'])
                    self.assertEqual(spec['size_mm'], (length, total))
                    dims = proof.dimensions(code, {'bbox': [-length/2, length/2, 0, total]}, {})
                    self.assertEqual({r['item'] for r in dims}, {'L', 'H1'})
                    self.assertTrue(all(r['ours'] == r['printed'] for r in dims))

    def test_every_dowel_size_and_height_uses_dowel_view(self):
        proof = load()
        self.assertEqual(set(proof.DOWEL_DRAWINGS), set(proof.DOWEL_SIZES))
        for size, row in proof.DOWEL_SIZES.items():
            for height in row['heights'].split('|'):
                spec = proof.drawing(f'SHSTMK{size}-{height}')
                self.assertEqual(spec['clip'], proof.DOWEL_DRAWINGS[size]['clip'])
                self.assertEqual((spec['plane'], spec['at']), ('x', 0))
                self.assertEqual(spec['size_mm'], (float(row['L']), float(height)+float(row['top_extra'])))

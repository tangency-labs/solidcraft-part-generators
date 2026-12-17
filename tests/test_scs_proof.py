"""Proof hooks remain usable without importing optional PDF packages."""
import unittest
from unittest.mock import patch

from vendors.misumi.scs.collar.src import proof
from vendors.misumi.scs.collar.src.catalog import slit_samples, slit_selection, split_samples, split_selection, counterbored_samples, counterbored_selection



def body(x0, x1):
    """A build record whose one inserted body spans X from x0 to x1."""
    return {'properties': {'bodies': [{'bbox': {'min': [x0, -1, 0], 'max': [x1, 1, 1]}}]}}

class SlitProof(unittest.TestCase):
    def test_each_supported_size_has_its_own_scale(self):
        self.assertEqual(set(proof.DRAWINGS), set(slit_samples()) | set(split_samples()) | set(counterbored_samples()))
        for code in slit_samples():
            with self.subTest(code=code):
                spec = proof.drawing(code)
                diameter = float(slit_selection(code)['D1'])
                self.assertEqual(spec['size_mm'], (diameter, diameter))
                self.assertEqual((spec['plane'], spec['at']), ('z', 0))
                self.assertEqual(spec['page'], 0)
                self.assertIn('0332.pdf', spec['url'])
                self.assertGreater(spec['stroke_pt'], 0)
        first = proof.drawing('SCS10-10')
        first['size_mm'] = (0, 0)
        self.assertEqual(proof.drawing('SCS10-10')['size_mm'], (30, 30))

    def test_envelope_detects_mismatch_and_notes_keep_gaps(self):
        code = 'SCS10-10'
        for width in (30, 31):
            rows = proof.dimensions(code, {}, {}, build=body(-width/2, width/2))
            row = rows[0]
            self.assertEqual(row['ours'], width)
            self.assertEqual(abs(row['ours']-row['printed']) <= row['tol'], width == 30)
        notes = ' '.join(proof.notes(code, {}, {'pt_per_mm': 2, 'scale_x_vs_y': 1.1}))
        self.assertIn('0.14425', notes)
        self.assertIn('1.1', notes)
        self.assertIn('declared GAP', notes)
        self.assertEqual(proof.independent(code, {}, {}), [])

    def test_missing_family_has_explicit_refusal(self):
        with self.assertRaisesRegex(ValueError, 'not implemented for shoulder'):
            proof.drawing('SCSBN10-14')

    def test_hooks_import_with_pdf_unavailable(self):
        import importlib
        import sys
        with patch.dict(sys.modules, {'pypdf': None, 'pypdf.generic': None,
                                      'runtime.proof.drawing': None}):
            importlib.reload(proof)
            self.assertEqual(proof.drawing('SCS10-10')['plane'], 'z')
            self.assertEqual(proof.drawing('SCSP10-10')['plane'], 'z')


class SplitProof(unittest.TestCase):
    def test_all_split_sizes_have_cited_front_overlays(self):
        for code in split_samples():
            with self.subTest(code=code):
                spec = proof.drawing(code)
                diameter = float(split_selection(code)['D1'])
                self.assertEqual(spec['size_mm'], (diameter, diameter))
                self.assertEqual((spec['plane'], spec['at']), ('z', 0))
                self.assertIn('0334.pdf', spec['url'])
                self.assertEqual(spec['clip'], [349, 126, 403, 180])
                self.assertEqual(spec['stroke_pt'], .569)
                row = proof.dimensions(code, {}, {}, build=body(-diameter/2, diameter/2))[0]
                self.assertEqual(row['ours'], row['printed'])
                self.assertIn('US334', row['note'])
                row = proof.dimensions(code, {}, {}, build=body(0, diameter+1))[0]
                self.assertGreater(abs(row['ours']-row['printed']), row['tol'])
                notes = ' '.join(proof.notes(code, {}, {'pt_per_mm': 2, 'scale_x_vs_y': 1.02}))
                self.assertIn('0.14225', notes)
                self.assertIn('declared GAP', notes)
                self.assertIn('p.334', notes)
                self.assertEqual(proof.independent(code, {}, {}), [])


class CounterboredProof(unittest.TestCase):
    def test_every_size_selects_the_correct_hole_pattern(self):
        for code in counterbored_samples():
            with self.subTest(code=code):
                spec = proof.drawing(code)
                diameter = float(counterbored_selection(code)['D1'])
                self.assertEqual(spec['size_mm'], (diameter, diameter))
                self.assertEqual((spec['plane'], spec['at']), ('z', 0))
                self.assertIn('0336.pdf', spec['url'])
                self.assertEqual(spec['clip'], [905, 165, 957, 219] if 'GT' in code
                                 else [750, 165, 803, 219])
                self.assertEqual(spec['stroke_pt'], .567)
                row = proof.dimensions(code, {}, {}, build=body(0, diameter+1))[0]
                self.assertGreater(abs(row['ours']-row['printed']), row['tol'])
                notes = ' '.join(proof.notes(code, {}, {'pt_per_mm': 2}))
                self.assertIn('p.337', notes)
                self.assertIn('declared GAP', notes)
                self.assertIn('0.14175', notes)


class ChamferedEndFace(unittest.TestCase):
    def test_d1_comes_from_the_body_not_the_end_face(self):
        # SCS20-12: the end face sits inside its 0.5 mm chamfer (39 mm across); the body is 40 mm.
        row = proof.dimensions('SCS20-12', {'bbox': [-19.5, 19.5, -19.44, 19.5]}, {}, build=body(-20.0, 20.0))[0]
        self.assertEqual((row['printed'], row['ours']), (40.0, 40.0))
        self.assertIn('body envelope', row['item'])


if __name__ == "__main__":
    unittest.main()

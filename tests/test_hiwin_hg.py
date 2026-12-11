"""Offline contract checks for the HG draft port."""
import importlib
import json
from pathlib import Path
import unittest

HG = importlib.import_module('vendors.hiwin.hg.guideway.src.catalogue')
ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/hg/guideway'


class GuidewayTests(unittest.TestCase):
    def test_sample_acceptance_and_refusals(self):
        for line in (ROOT/'codes.txt').read_text().splitlines():
            code = line.split('#')[0].strip()
            if not code:
                continue
            with self.subTest(code=code):
                if code.startswith('!'):
                    with self.assertRaises(ValueError):
                        HG.parse(code[1:])
                else:
                    part = HG.parse(code)
                    if part.kind != 'block':
                        self.assertAlmostEqual(part.rail_length, (part.holes-1)*part.rail['P']+2*part.end_distance)

    def test_no_fillets_need_edge_clearance(self):
        recipe = json.loads((ROOT/'parametric/hg-guideway/hg-guideway.recipe.json').read_text())
        self.assertFalse(any(c['command'] in ('sketch.fillet', 'solid.fillet') for c in recipe['commands']))

    def test_proof_import_has_no_pdf_dependency(self):
        proof = importlib.import_module('vendors.hiwin.hg.guideway.src.proof')
        with self.assertRaisesRegex(ValueError, 'GAP'):
            proof.drawing('HGR20R1000')


class MountingMeasurementTests(unittest.TestCase):
    def test_missing_faces_fail(self):
        check = importlib.import_module('vendors.hiwin.hg.guideway.src.check')
        from runtime.check import Rows
        rows = Rows()
        check.mounting(rows, [], HG.parse('HGR20R1000'))
        self.assertTrue(rows.rows)
        self.assertTrue(all(row[0] is False for row in rows.rows))

    def test_measures_rail_axes_and_detects_pitch_error(self):
        check = importlib.import_module('vendors.hiwin.hg.guideway.src.check')
        from runtime.check import Rows
        part = HG.parse('HGR20R1000')
        faces = [dict(cylinder=dict(radius=d/2, axis=[0,0,1], origin=[20+i*60,0,0]))
                 for i in range(part.holes) for d in (6,9.5)]
        rows = Rows()
        check.mounting(rows, faces, part)
        self.assertTrue(all(r[0] is True for r in rows.rows))
        faces[2]['cylinder']['origin'][0] += 1
        rows = Rows()
        check.mounting(rows, faces, part)
        self.assertTrue(any(r[0] is False and 'P ' in r[1] for r in rows.rows))

    def test_nominal_holes_do_not_request_threads(self):
        recipe = json.loads((ROOT/'parametric/hg-guideway/hg-guideway.recipe.json').read_text())
        holes = [c['params'] for c in recipe['commands'] if c['command']=='solid.hole']
        self.assertTrue(holes)
        self.assertTrue(all('thread' not in h and 'diameter' in h for h in holes))

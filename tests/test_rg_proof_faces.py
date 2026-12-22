"""Proof sections replay actual steel and rail end edges, without a CLI."""
import json
from pathlib import Path
import unittest
from vendors.hiwin.rg.guideway.src import proof
from runtime.proof import section


class ProofFaces(unittest.TestCase):
    def test_real_planes_and_dimensions(self):
        records = json.loads((Path(__file__).parent/'fixtures/rg_proof_faces.json').read_text())
        for code, record in records.items():
            with self.subTest(code=code):
                d = proof.drawing(code)
                self.assertEqual(d['at'], -32.25 if code in ('RGH25CA', 'RGW25CC') else 0)
                props = section.properties(record['edges'], d['plane'], d['at'])
                box = record['bbox']
                for actual, expected in zip(props['bbox'], [box['min'][1], box['max'][1], box['min'][2], box['max'][2]]):
                    self.assertAlmostEqual(actual, expected)
                for row in proof.dimensions(code, props, {}):
                    self.assertAlmostEqual(row['printed'], row['ours'])

    def test_filter_keeps_base_and_channel_and_drops_nipple(self):
        paths = list(range(800))
        rail = proof.selected_paths(paths, 'RGR25R1000')
        self.assertTrue(set(range(771, 782)) <= set(rail))
        self.assertTrue({528, 554} <= set(rail))
        self.assertNotIn(573, rail)  # nipple circle
        self.assertFalse({715, 782, 783, 784, 785, 786, 787} & set(rail))  # end seal and hidden hole lines
        for code, channel, nipple in [('RGH25CA', 569, 573), ('RGW25CC', 89, 106)]:
            selected = proof.selected_paths(paths, code)
            self.assertIn(channel, selected)
            self.assertNotIn(nipple, selected)
            self.assertNotIn(0, selected)  # unrelated page content
        self.assertEqual(rail, proof.selected_paths(paths, 'RGW25CC2R640ZAH'))

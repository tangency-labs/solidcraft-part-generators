"""US p.308 side-slit grammar and recipe regression checks."""
import json
import unittest
from test_shf import GEN, holder


class SideSlitTests(unittest.TestCase):
    def test_catalog_sizes_and_height_modes(self):
        self.assertEqual(set(holder.SIDE_SIZES), {'8','10','12','13','16','20','25','30','35','40'})
        for typ in holder.SIDE_TYPES:
            for size, row in holder.SIDE_SIZES.items():
                for height in row['heights'].split('|'):
                    part = holder.parse(f'{typ}{size}-{height}')
                    self.assertEqual(part.spec['source'], 'S308_SIDE')
                if typ.endswith('H'):
                    low = float(row['heights'].split('|')[0])
                    self.assertEqual(holder.parse(f'{typ}{size}-{low+.1}').height, low+.1)
        for code in ('SHWTB15-20','SHWTB8-25.1','SHWTBH8-40.1','SHWTDH8-20','SHWTBH8-10.01'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                holder.parse(code)

    def test_named_side_slit_and_vertical_clamp(self):
        commands = json.loads((GEN/'parametric/shwt-standard/shwt-standard.recipe.json').read_text())['commands']
        features = {c['params'].get('name'): c['params'] for c in commands}
        slit = features['ClampingSlit']
        self.assertEqual(slit['height'], 'slit_width')
        self.assertEqual(slit['corner'][1], 0)
        for name in ('ClampClearance','ClampCounterbore','NominalTappedJaw'):
            self.assertEqual(features[name]['axis'], 'Z')
        # No fillets: the catalog's square machined profile has no adjacent
        # round pairs whose tangent lengths could consume an edge.
        self.assertFalse(any('fillet' in c['command'] for c in commands))

    def test_proof_metadata_for_each_side_size(self):
        from test_shf_proof import load
        proof = load()
        self.assertEqual(set(proof.SIDE_DRAWINGS), set(holder.SIDE_SIZES))
        for size in holder.SIDE_SIZES:
            spec = proof.drawing(f'SHWTM{size}-30')
            self.assertIn('0308.pdf',spec['url'])
            self.assertEqual((spec['plane'],spec['at']),('x',0))

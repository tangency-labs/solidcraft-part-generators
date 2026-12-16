"""Full recipe silhouette versus simple independently known silhouettes."""
import sys
import unittest
from test_hiwin_cg_proof import load_hooks, PACKAGE


class OutlineReference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import importlib
        cls.hooks = load_hooks()
        cls.reference = importlib.import_module(PACKAGE+'.outline_reference')

    def test_union_drops_stock_seams_and_keeps_notch(self):
        box = lambda x0,z0,x1,z1: [(x0,z0),(x1,z0),(x1,z1),(x0,z1)]
        ops = [('new',0,1,box(-2,0,2,4)),
               ('join',1,2,box(-3,2,3,4)),
               ('cut',0,2,box(-1,-1,1,1))]
        edges = self.reference.boundary(ops)
        self.assertTrue(edges)
        # Only exterior edges survive, including the open underside notch.
        self.assertTrue(any(abs(a[1]-1)<1e-8 and abs(b[1]-1)<1e-8 for a,b in edges))
        self.assertFalse(any(abs(a[0]-2)<1e-8 and abs(b[0]-2)<1e-8
                             and min(a[1],b[1])>=2 for a,b in edges))
        perimeter = sum(__import__('math').dist(a,b) for a,b in edges)
        self.assertAlmostEqual(perimeter,22)

    def test_reference_keeps_full_steel_wings_and_top(self):
        for code, bounds in [('CGH25CAZ0C',[6.1,40,-24,24]),
                             ('CGW25CAZ0C',[6.1,36,-35,35]),
                             ('CGR25R280P',[0,24.25,-11.5,11.5])]:
            p = self.hooks.reference(code,{})
            self.assertEqual(p['bbox'],bounds)
            self.assertGreater(p['area'],0)
            self.assertIn('not measured',p['reference_label'])
            self.assertEqual(len(p['loops']),1)

    def test_same_outline_ignores_longitudinal_seal_extension(self):
        a=self.hooks.reference('CGW25CAZ0C',{})
        b=self.hooks.reference('CGW25CAZ0C+DD',{})
        self.assertEqual(a['bbox'],b['bbox'])
        self.assertAlmostEqual(a['area'],b['area'])

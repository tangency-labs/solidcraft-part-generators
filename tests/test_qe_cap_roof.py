"""Cap roof is drawn below printed H; standalone N uses the rail datum."""
import unittest
from pathlib import Path
from qe_recipe import commands
from test_qe_positive_sizes import parameters, evaluate
from vendors.hiwin.qe.guideway.src.check import block_clearance_measurement
from vendors.hiwin.qe.guideway.src.guideway import parse
from vendors.hiwin.qe.guideway.src.proof import BLOCKS, view_metadata

ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/qe/guideway'

class CapRoof(unittest.TestCase):
    def test_roof_for_defaults_and_all_rows(self):
        for path in (ROOT/'parametric').glob('*/*.recipe.json'):
            cs = commands(path.read_text())
            for row in [{}]+[c['params']['values'] for c in cs if c['command']=='config.row']:
                v = parameters(cs, row)
                for c in cs:
                    if c['command']=='sketch.line' and 'cap_width' in str(c['params']):
                        top = max(evaluate(p[1],v) for p in c['params']['points'])
                        self.assertAlmostEqual(top,41/42*v['assembly_height'])
                        self.assertGreater(top,v['bottom_height'])

    def test_datum_and_borrowed_views(self):
        for model,r in BLOCKS.items():
            part=parse(model+'ZAC'); w=float(r['W'])
            box={'bodies':[{'closed':True,'bbox':{'min':[-w/2,0,0],'max':[w/2,1,1]}}]}
            self.assertAlmostEqual(block_clearance_measurement(part,box,None),float(r['N']))
            box['bodies'][0]['bbox']['max'][0]+=1
            self.assertAlmostEqual(block_clearance_measurement(part,box,[]),float(r['N'])+1)
            self.assertEqual(bool(view_metadata(model)),r['size']!='30')

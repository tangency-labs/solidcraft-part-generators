"""Check the recipe cavity against independent printed rail envelopes."""
import csv
import json
import math
from pathlib import Path
import unittest
from runtime.proof.compare import _Segs
from vendors.hiwin.rg.guideway.src.catalogue import parse, RAILS
from vendors.hiwin.rg.guideway.src.tables import block_configurations

ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/rg/guideway'


class BlockClearance(unittest.TestCase):
    def test_every_size_clearance_and_roof(self):
        commands = json.loads((ROOT/'parametric/rg-block-1/rg-block-1.recipe.json').read_text())['commands']
        i = next(i for i,c in enumerate(commands) if c['params'].get('name') == 'Block 1 rail channel drawn clearance')
        expressions = commands[i+1]['params']['points']
        with (ROOT/'data/profile.csv').open() as stream:
            profile = [(float(r['u']),float(r['w'])) for r in csv.DictReader(stream)]
        for size, rail in RAILS.items():
            env = dict(rail_width=rail['WR'],rail_height=rail['HR'],sqrt=math.sqrt)
            points = [[eval(q.replace('^','**'),{'__builtins__':{}},env) for q in p] for p in expressions]
            channel = _Segs([points+[points[0]]])
            outline = [(x*rail['WR']/23,z*rail['HR']/23.6) for x,z in profile]
            outline += [(-x,z) for x,z in reversed(outline)]
            for a,b in zip(outline,outline[1:]):
                for t in range(101):
                    q = [a[k]+(b[k]-a[k])*t/100 for k in (0,1)]
                    self.assertGreaterEqual(channel.dist(q), .3-1e-8, (size,q))
            self.assertAlmostEqual(max(p[1] for p in points),rail['HR']+.3)
        for code in block_configurations():
            part = parse(code)
            self.assertGreater(part.block['H']-part.block['H1']-part.rail['HR']-.3,0,code)
            # Outer mounting bores must be laterally separate even when their
            # blind floors are below the channel roof. RGW center bores are
            # intentionally open to the channel and are not these four bores.
            radius = float(part.block['M'][1:])/2
            self.assertTrue(part.block['B']/2-radius > part.rail['WR']/2+.3
                            or part.block['H']-part.block['M_depth'] > part.rail['HR']+.3,code)

    def test_recipe_budget(self):
        for path in (ROOT/'parametric').glob('*/*.recipe.json'):
            self.assertLess(path.stat().st_size,200*1024,path)

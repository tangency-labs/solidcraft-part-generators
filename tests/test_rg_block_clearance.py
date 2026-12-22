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
            self.assertLess(path.stat().st_size,190000,path)

class FlangeOutline(unittest.TestCase):
    def test_every_rgw_bore_breaks_through_slope(self):
        from test_hiwin_rg_land import evaluate
        for path in sorted((ROOT/'parametric').glob('*/*.recipe.json')):
            commands = json.loads(path.read_text())['commands']
            defaults = {}
            for c in commands:
                if c['command'] == 'parameters.add':
                    p = c['params']
                    defaults[p['name']] = evaluate(p['expression'], defaults)
            if 'flange_in' not in defaults:
                continue
            cases = [('defaults', {})] + [(c['params']['name'], c['params']['values'])
                     for c in commands if c['command'] == 'config.row']
            for name, overrides in cases:
                env = dict(defaults)
                env.update({k[6:]: float(v) for k, v in overrides.items()
                            if k.startswith('param:')})
                env['side_in'] = env['block_width']*.01
                if not env['flange_in']:
                    continue
                label = (path.name, name)
                h, w = env['block_height'], env['block_width']
                bottom = h-env['thread_depth']-3*env['flange_in']
                for side in ('left', 'right'):
                    i = next(i for i, c in enumerate(commands)
                             if c['params'].get('name') ==
                             'Block 1 '+side+' flange underside drawn slope')
                    pts = [[evaluate(q, env) for q in p]
                           for p in commands[i+1]['params']['points']]
                    self.assertAlmostEqual(abs(pts[0][0]), w/2)
                    self.assertAlmostEqual(pts[0][1], h-env['thread_depth'])
                    self.assertAlmostEqual(abs(pts[1][0]), w/2-env['flange_in'])
                    self.assertAlmostEqual(pts[1][1], pts[0][1])
                    self.assertAlmostEqual(pts[2][1], env['block_bottom'])
                    # The profile is constant along the bore pattern's X axis.
                    # Include inward/outward extrema as well as the full rim.
                    for j in range(361):
                        y = env['hole_b']/2+env['thread_d']/2*math.cos(j*math.pi/180)
                        if y >= w/2-env['side_in']:
                            underside = h-env['side_t']
                        elif y >= abs(pts[1][0]):
                            underside = pts[1][1]
                        elif y > abs(pts[2][0]):
                            t = (y-abs(pts[2][0]))/(abs(pts[1][0])-abs(pts[2][0]))
                            underside = pts[2][1]+t*(pts[1][1]-pts[2][1])
                        else:
                            underside = env['block_bottom']
                        self.assertGreater(underside, bottom, (label, side, j))

    def test_new_faces_select_printed_datums(self):
        from vendors.hiwin.rg.guideway.src.check import flange_depth, channel_overhangs
        for size, rail in RAILS.items():
            part = parse('RGW'+size+'CC')
            b = part.block
            box = dict(min=[-b['L1']/2,-b['W']/2,b['H1']],max=[b['L1']/2,b['W']/2,b['H']])
            with (ROOT/'data/supplement.csv').open() as stream:
                t = float(next(r for r in csv.DictReader(stream) if r['series']=='RGW' and r['size']==size)['T'])
            faces = []
            for side in (-1,1):
                faces += [dict(plane_normal=[0,side/math.sqrt(2),-1/math.sqrt(2)],centroid=[0,side*(b['W']/2-1),b['H']-t-1]),
                          dict(plane_normal=[0,-side,0],centroid=[0,side*(rail['WR']/2+.3),rail['HR']/2]),
                          dict(plane_normal=[0,-side*.6,-.8],centroid=[0,side*rail['WR']/3,rail['HR']*.8])]
                self.assertAlmostEqual(flange_depth(box,faces,side),t)
            margins = channel_overhangs(dict(bodies=[dict(name='Block 1',bbox=box)]),rail_width=rail['WR'])
            for margin in margins:
                self.assertAlmostEqual(margin,b['N'])


class DefaultParameters(unittest.TestCase):
    """The design's default parameters must give the same derived values as a
    configuration row: a 0 default once drew a zero-length line in CI."""

    def test_derived_defaults_follow_the_table_formula(self):
        for path in sorted((ROOT/'parametric').glob('*/*.recipe.json')):
            commands = json.loads(path.read_text())['commands']
            p = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
            if 'side_step' not in p:
                continue
            w = float(p['block_width'])
            fi = eval(str(p['flange_in']), {'__builtins__': {}}, {'block_width': w})
            self.assertAlmostEqual(float(p['side_step']), max(w*.01-fi, 0), 9, path.name)
            self.assertAlmostEqual(float(p['underside_pad']), max(1-fi, 0), 9, path.name)
            self.assertAlmostEqual(float(p['underside_run']), max(fi, .001), 9, path.name)
            self.assertGreater(float(p['underside_run']), 0, path.name)

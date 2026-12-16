"""WE schematic rail profile and channel construction contracts."""
import csv
import json
import unittest
from pathlib import Path
from vendors.hiwin.we.guideway.src.catalogue import BLOCKS
from vendors.hiwin.we.guideway.src.tables import block_values

ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/we/guideway'


class ProfileTests(unittest.TestCase):
    def test_citations_and_exact_envelope(self):
        with (ROOT / 'data/profile.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        rail = [(float(r['u']), float(r['w'])) for r in rows if r['outline'] == 'rail']
        self.assertAlmostEqual(max(x for x,y in rail)*2, 42, places=3)
        self.assertAlmostEqual(max(y for x,y in rail), 15, places=3)
        for row in rows:
            self.assertEqual(row['source'], 'S2')
            self.assertGreater(float(row['uncertainty']), 0)

    def test_roof_and_mounting_holes_for_every_model(self):
        for model,spec in BLOCKS.items():
            values = {k:float(v) for k,v in block_values(model).items()}
            roof = values['rail_h']+.3
            self.assertGreater(values['block_h']-values['under_h']-roof, 0, model)
            # Middle column blind bores must end above the channel roof.
            self.assertGreater(values['block_h']-values['thread_len']-values['lower_len'], roof, model)
            if model.startswith('WEW'):
                self.assertGreaterEqual(values['row_b']/2-values['thread_d']/2-values['steel_w']/2, .5)

    def test_compact_and_channel_clearance(self):
        for path in ROOT.glob('parametric/*/*.recipe.json'):
            self.assertLess(path.stat().st_size, 190000)
            commands = json.loads(path.read_text())['commands']
            names = [c['params']['name'] for c in commands if c['command']=='sketch.create']
            self.assertTrue({'RailBodySketch', 'RailEnvelopeSketch'} & set(names))
            for i,c in enumerate(commands):
                if c['command']=='sketch.create' and c['params']['name']=='RailChannelSketch':
                    points=commands[i+1]['params']['points']
                    self.assertTrue(any('rail_h+.3' in p[1] for p in points))
                    self.assertTrue(all(p[0].endswith(('+.3','-.3')) for p in points))

    def test_side_clearance_over_all_sizes(self):
        with (ROOT / 'data/profile.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        rail = [(float(r['u']), float(r['w'])) for r in rows if r['outline']=='rail']
        channel = [(float(r['u']), float(r['w'])) for r in rows if r['outline']=='channel']
        def width(points, y):
            return max(a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1])
                       for a,b in zip(points, points[1:]+points[:1])
                       if min(a[1],b[1]) <= y < max(a[1],b[1]))
        for model,spec in BLOCKS.items():
            wr,hr = float(spec['WR']),float(spec['HR'])
            rp=[(x*wr/42,y*hr/15) for x,y in rail]
            cp=[((x-(.3 if x>0 else -.3))*wr/42+(.3 if x>0 else -.3),
                 hr+.3 if y==15.3 else y*hr/15) for x,y in channel]
            floor=float(spec['H1'])
            for step in range(200):
                y=floor+(hr-floor)*step/200
                self.assertGreaterEqual(width(cp,y)-width(rp,y), .299, (model,y))


class TopReliefTests(unittest.TestCase):
    def test_reliefs_leave_printed_mounting_lands_intact(self):
        import tomllib
        with (ROOT / 'data/top-relief.csv').open() as stream:
            row = next(csv.DictReader(stream))
        depth = float(row['depth'])
        self.assertAlmostEqual(depth, .5, places=3)
        # A relief must stay between the center and outer mounting-hole columns.
        spec = BLOCKS[row['model']]
        a, b, c, d = [float(row[k]) for k in
                       ('left_start', 'left_floor_start', 'left_floor_end', 'left_end')]
        self.assertLess(-float(spec['B']) / 2 + 3, a)
        self.assertLess(a, b)
        self.assertLess(b, c)
        self.assertLess(c, d)
        self.assertLess(d, -3)
        self.assertGreater(float(spec['H']) - depth, float(spec['HR']))
        sources = tomllib.loads((ROOT / 'sources.toml').read_text())
        self.assertIn(row['source'], {s['id'] for s in sources['source']})

    def test_registration_includes_true_base_datum(self):
        from vendors.hiwin.we.guideway.src import proof
        view = proof.drawing('WEH27CAZAP')
        self.assertGreater(view['clip'][3], 590.3981)
        self.assertFalse(view.get('schematic'))
        self.assertFalse(view.get('borrowed_drawing'))
        notes = ' '.join(proof.notes('WEH27CAZAP', {}, {}))
        self.assertIn('relief floors at 26.50014', notes)
        self.assertIn('neither a source conflict', notes)

class LowerCornerTests(unittest.TestCase):
    def test_cited_bevels_only_apply_to_size_27(self):
        commands = json.loads((ROOT / 'parametric/we-carriage/we-carriage.recipe.json').read_text())['commands']
        for c in commands:
            if c['command'] == 'config.row':
                for side in ('Left', 'Right'):
                    self.assertEqual(c['params']['values']['suppress:LowerCorner'+side],
                                     not c['params']['name'].startswith(('WEH27', 'WEW27')))
        with (ROOT / 'data/corners.csv').open() as stream:
            for r in csv.DictReader(stream):
                self.assertEqual(r['source'], 'S2')
                self.assertGreater(float(r['height']), 0)
                self.assertLess(float(r['land']), float(r['end']))


class ShoulderTests(unittest.TestCase):
    def test_contour_and_clearance_for_every_row_and_defaults(self):
        commands = json.loads((ROOT / 'parametric/we-carriage/we-carriage.recipe.json').read_text())['commands']
        defaults = {c['params']['name']: c['params']['expression'] for c in commands
                    if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
        configs = {}
        for c in commands:
            if c['command'] == 'config.row':
                p = c['params']
                configs[p['name']] = dict(configs.get(p.get('from'), {}), **p['values'])
        for name, row in [('defaults', {})] + list(configs.items()):
            values = {k: float(v) for k, v in defaults.items()}
            values.update({k[6:]: float(v) for k, v in row.items() if k.startswith('param:')})
            ev = lambda s: eval(str(s), {'__builtins__': {}}, values)
            for c in commands:
                p = c['params']
                if c['command'] in ('solid.box', 'solid.extrude', 'solid.cylinder'):
                    for key in ('length', 'width', 'height', 'distance', 'diameter'):
                        if key in p:
                            self.assertGreater(ev(p[key]), 0, (name, p.get('name'), key))
            # Every resolved configuration and the unconfigured recipe:
            # side cuts end at H-T; the upper bevel changes only the top.
            for side in ('Left', 'Right'):
                cut = next(c['params'] for c in commands
                           if c['params'].get('name') == 'SideStep'+side)
                bottom = ev(cut['corner'][2]) + ev(cut['height'])
                self.assertAlmostEqual(bottom, values['block_h']-values['side_t'])
                top = values['block_h']
                if not row.get('suppress:UpperCorner'+side, False):
                    top -= .5
                centroid = (bottom+top)/2
                area = (top-bottom)*values['steel_l']
                self.assertAlmostEqual(values['block_h']-centroid+area/(2*values['steel_l']),
                                       values['side_t'])
                if name != 'defaults':
                    self.assertEqual(values['side_t'], float(BLOCKS[name.split('_')[0]]['T']))
            if name.startswith('WEW') or name == 'defaults':
                # Core separation still obeys steel_w. Added shoulder steel is
                # bored completely below the printed threaded flange thickness.
                self.assertGreaterEqual(values['row_b']-values['thread_d']-values['steel_w'], 1)
                for side in ('Left', 'Right'):
                    for end in ('Front', 'Back'):
                        feature = f'Mount{side}{end}HoleShoulderClearance'
                        self.assertFalse(row.get('suppress:'+feature, False))
                        cut = next(c['params'] for c in commands if c['params'].get('name') == feature)
                        self.assertLess(ev(cut['base'][2]), values['under_h'])
                        self.assertAlmostEqual(ev(cut['base'][2])+ev(cut['height']), values['block_h']-values['flange_t'])
                        self.assertEqual(cut['diameter'], 'thread_d')
                        self.assertGreater(values['row_b']/2-values['thread_d']/2, values['rail_w']/2+.3)

    def test_drawn_shoulder_is_cited_and_reaches_flange_datum(self):
        with (ROOT / 'data/shoulder.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertAlmostEqual(float(rows[-1]['z']), 17, places=3)
        self.assertAlmostEqual(float(rows[-1]['x']), 35.797073, places=5)
        self.assertTrue(all(r['source']=='S2' and r['page']=='74' for r in rows))
        self.assertGreater(len(rows), 16)

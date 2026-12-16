"""Appearance profile clearance and recipe size, without building geometry."""
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/hiwin/cg/guideway'
spec = importlib.util.spec_from_file_location('cg_profile_recipe', GEN / 'src/recipe.py')
recipe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recipe)


class Profiles(unittest.TestCase):
    def test_clearance(self):
        for model, row in recipe.blocks().items():
            values = dict(rail_width=float(row['WR']), rail_height=float(row['HR']),
                          bottom_height=float(row['H1']), profile_side_clearance=1.1,
                          profile_top_clearance=.3)
            import math
            for c in recipe.channel_parameters():
                p = c['params']
                values[p['name']] = eval(p['expression'],
                                        {'__builtins__': {}, 'sqrt': math.sqrt}, values)
            def points(kind):
                return [(eval(x, {'__builtins__': {}, 'sqrt': math.sqrt}, values),
                         eval(z, {'__builtins__': {}, 'sqrt': math.sqrt}, values))
                        for x, z in recipe.profile_points(kind)]
            rail, channel = points('rail'), points('channel')
            def width(poly, z):
                hits = [a[0]+(b[0]-a[0])*(z-a[1])/(b[1]-a[1])
                        for a, b in zip(poly, poly[1:])
                        if min(a[1], b[1]) <= z <= max(a[1], b[1]) and a[1] != b[1]]
                return max(hits) if hits else None
            # Piecewise linear separation reaches its minimum at a vertex level.
            levels = {z for _, z in rail+channel if values['bottom_height'] <= z <= values['rail_height']}
            for z in levels:
                a, b = width(rail, z), width(channel, z)
                if a is not None and b is not None:
                    self.assertGreater(b-a, 0, (model, z))
            self.assertAlmostEqual(max(z for _, z in channel), values['rail_height']+.3)

    def test_recipe_json_budget(self):
        for design in recipe.DESIGNS:
            text = recipe.recipe_text(design)
            json.loads(text)
            self.assertLess(len(text.encode()), 200*1024)

    def test_roof_remains_positive_for_every_size(self):
        for model, row in recipe.blocks().items():
            self.assertGreater(float(row['H'])-float(row['H1'])-
                               float(row['HR'])-.3, 0, model)

    def test_flange_cuts_and_through_holes(self):
        import sys
        sys.path.insert(0, str(ROOT / 'tests'))
        import cg_model

        def inside(point, poly):
            x, z = point
            result = False
            for (a,b), (c,d) in zip(poly, poly[1:]+poly[:1]):
                if (b > z) != (d > z) and x < a+(c-a)*(z-b)/(d-b):
                    result = not result
            return result

        def contains(point, operations):
            present = False
            for op, kind, data in operations:
                if kind == 'box':
                    hit = all(a < p < b for a,p,b in zip(data[0], point, data[1]))
                elif kind == 'profile':
                    poly, y0, y1 = data
                    hit = y0 < point[1] < y1 and inside((point[0], point[2]), poly)
                else:
                    continue
                if hit:
                    present = op != 'cut'
            return present

        for model, row in recipe.blocks().items():
            if not row['T1']:
                continue
            operations = cg_model.features(cg_model.rules_module.parse(model+'Z0C'))['Block']
            flange_cuts = [data for op, kind, data in operations
                           if op == 'cut' and kind == 'profile' and len(data[0]) == 5]
            self.assertEqual(len(flange_cuts), 2, model)
            holes = [data for op, kind, data in operations
                     if kind == 'cylinder' and data[1] == 2 and abs(data[0][0]) > 0]
            self.assertEqual(len(holes), 6 if row['C1'] else 4, model)
            for base, axis, radius, height in holes:
                # A single rectangular pocket contains the entire bore disk
                # and all stock below the entry, not just the sampled rays.
                self.assertTrue(any(
                    op == 'cut' and kind == 'box'
                    and data[0][0] <= base[0]-radius
                    and data[1][0] >= base[0]+radius
                    and data[0][1] <= base[1]-radius
                    and data[1][1] >= base[1]+radius
                    and data[0][2] < float(row['H1'])
                    and data[1][2] >= base[2]-1e-9
                    for op,kind,data in operations), (model,base))
                # Probe below the entry around the entire bore, with cylinders
                # excluded: the flange/pocket cuts alone must remove the steel.
                for dx, dy in ((0,0), (.99*radius,0), (-.99*radius,0),
                               (0,.99*radius), (0,-.99*radius)):
                    for fraction in (.01, .25, .5, .75, .99):
                        z = float(row['H1'])+(base[2]-float(row['H1']))*fraction
                        self.assertFalse(contains([base[0]+dx,base[1]+dy,z], operations),
                                         (model, base, dx, dy, z))

    def test_every_mounting_bore_stays_outside_channel(self):
        import math
        import sys
        sys.path.insert(0, str(ROOT / 'tests'))
        import cg_model
        for model, row in recipe.blocks().items():
            operations = cg_model.features(cg_model.rules_module.parse(model+'Z0C'))['Block']
            channel = next(data[0] for op,kind,data in operations if kind == 'profile')
            # Include extrema on each segment at the bore's low and high Z.
            for op,kind,data in operations:
                if kind != 'cylinder':
                    continue
                base,axis,radius,height = data
                if axis != 2 or abs(base[0]) < 1e-8:
                    continue
                low,high = base[2],base[2]+height
                points = [p for p in channel if low <= p[1] <= high]
                for a,b in zip(channel,channel[1:]+channel[:1]):
                    for z in (low,high):
                        if min(a[1],b[1]) < z < max(a[1],b[1]):
                            points.append((a[0]+(b[0]-a[0])*(z-a[1])/(b[1]-a[1]),z))
                if points:
                    self.assertGreater(abs(base[0])-radius-max(abs(x) for x,z in points),
                                       0, (model,base,radius))

    def test_offset_chords_are_point_three_from_rail(self):
        import math
        for model,row in recipe.blocks().items():
            values = dict(rail_width=float(row['WR']),rail_height=float(row['HR']),
                          rail_aspect=float(row['HR'])/float(row['WR']),
                          profile_top_clearance=.3)
            def poly(kind):
                return [(eval(x, {'sqrt': math.sqrt}, values),
                         eval(z, {'sqrt': math.sqrt}, values))
                        for x,z in recipe.profile_points(kind)]
            rail,channel = poly('rail'),poly('channel')
            n = len(recipe.rail_side())
            # Every interior offset vertex is 0.3 mm from both adjacent
            # rail chord lines, independently of the miter formula.
            for i in range(1,n-1):
                x,z=channel[i]
                for a,b in ((rail[i-1],rail[i]),(rail[i],rail[i+1])):
                    dx,dz=b[0]-a[0],b[1]-a[1]
                    distance=abs(dx*(z-a[1])-dz*(x-a[0]))/math.hypot(dx,dz)
                    self.assertAlmostEqual(distance,.3,places=6,msg=(model,i))

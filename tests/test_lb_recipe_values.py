"""Evaluate every sampled code on analytic native replies from recipe parameters.

These fixtures exercise checker arithmetic, not SolidCraft geometry generation.
Native builds and topology verification remain required in CI.
"""
import json
import math
import tomllib
import unittest
from unittest.mock import patch
from runtime import registry


class RecipeValues(unittest.TestCase):
    def test_package_ids(self):
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        for path in gen.dir.glob('parametric/*/generator.toml'):
            manifest = tomllib.loads(path.read_text())
            self.assertRegex(manifest['id'], r'^[a-z0-9-]{3,64}$')
            self.assertEqual(manifest['id'], path.parent.name)
            self.assertEqual(manifest['model'], path.parent.name+'.sc')

    def test_every_code_on_recipe_values(self):
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        configs = {}
        for path in gen.dir.glob('parametric/*/*.recipe.json'):
            configs[path.parent.name] = {c['params']['name']: {
                k.removeprefix('param:'): float(v) for k,v in c['params']['values'].items()}
                for c in json.loads(path.read_text())['commands'] if c['command']=='config.row'}
        count = 0
        for entry in gen.codes():
            if not entry.valid:
                with self.assertRaises(ValueError): gen.parse(entry.code)
                continue
            part = gen.parse(entry.code)
            s = configs[part.design_name][part.size]
            bands = ({r['key']: r for r in gen.module('bushing').read('tolerances')}
                     if part.design_name == 'straight' else
                     {r['key']: r for r in gen.module('bushing').read('flange_single_performance')}
                     if 'flange' in part.design_name else {part.size: part.spec})
            for key in ('outer_d', 'length'):
                self.assertAlmostEqual(s[key], float(part.spec[key])-
                    float(bands[part.size].get(key+'_minus') or 0)/2)
            d, bore, length = (s[k] for k in ('outer_d','shaft_d','length'))
            def face(radius, y=0, z=0):
                return {'cylinder': {'radius':radius, 'axis':[1,0,0], 'origin':[0,y,z]}}
            faces = [face(bore/2), face(d/2)]
            distances = []
            volume = math.pi/4*(d*d-bore*bore)*length
            extent = d/2
            if 'flange' in part.design_name:
                square = part.design_name == 'square-flange'
                extent = s['square_w' if square else 'flange_h']/2
                if not square: faces.append(face(extent))
                pitch = s['pitch_d']/2
                points = [(pitch,0),(-pitch,0),(0,pitch),(0,-pitch)]
                if square:
                    a=pitch/math.sqrt(2)
                    points=[(a,a),(a,-a),(-a,a),(-a,-a)]
                for y,z in points:
                    faces += [face(s['mounting_d']/2,y,z), face(s['counterbore_d']/2,y,z)]
                distances=[s['flange_t'],s['counterbore_depth']]
            elif part.design_name != 'short':
                w, span, root = (s[k] for k in ('groove_w','groove_span','groove_d'))
                if w:
                    faces.append(face(root/2))
                    volume -= math.pi/4*(d*d-root*root)*2*w
                    distances=[w,w,span,(length-span)/2-w]
                if 'end_r' in s:
                    r=s['end_r']
                    volume -= 4*math.pi*(d/2*r*r*(1-math.pi/4)-r**3*(5/6-math.pi/4))
                else:
                    c=s['end_c']
                    volume -= 2*math.pi*c*c*(d/2-c/3)
            result=[{'bodies':[{'closed':True,'volume_mm3':volume,
                'bbox':{'min':[0,-extent,-extent],'max':[length,extent,extent]}}]}, {'faces':faces}]
            if 'flange' not in part.design_name: result.append({'edges':[]})
            result += [{'distance_mm':v, 'delta':[v, 0, 0]} for v in distances]
            with self.subTest(code=entry.code), patch.object(gen.module('check'), 'run_measure', return_value=result):
                rows=gen.module('check').check(part,None,None).rows
                # Synthetic replies omit meridian edges. Real-reply tests cover them.
                missing = set()
                if part.design_name == 'straight':
                    missing = {'end_r first', 'end_r last', 'end_r'}
                elif part.design_name == 'short':
                    missing = {'end_r first', 'end_r last', 'printed_r', 'printed_f', 'groove axial center'}
                elif part.design_name == 'compact':
                    missing = {'end_c '+end+' '+leg for end in ('first', 'last')
                               for leg in ('axial', 'radial')}
                self.assertEqual({r[1] for r in rows if r[0] is False}, missing)
            count+=1
        self.assertGreater(count, 150)

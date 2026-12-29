"""Offline catalog/code parity and feature-side regression tests; no SolidCraft build."""
import copy
import csv
import json
import unittest
from pathlib import Path
from runtime import registry, recipe_static, rhai_static
from tests import rhai_reader

GEN=next(g for g in registry.generators() if g.id=='misumi.rfs.roller-follower-pin')
CAT=GEN.module('catalogue')
CHECK=GEN.module('check')
PKG=GEN.dir/'parametric'/'rfs-roller-follower-pin'
READER=rhai_reader.readers(GEN.dir)['rfs-roller-follower-pin']
PRINTED={'5': {'D': 5, 'low': 20, 'high': 44, 'd': 4, 'm': 0.7, 'M': 2, 'T': 2, 'H': 10, 'lower': -0.012, 'upper': -0.004}, '6': {'D': 6, 'low': 22, 'high': 46, 'd': 5, 'm': 0.7, 'M': 2, 'T': 2, 'H': 11, 'lower': -0.012, 'upper': -0.004}, '8': {'D': 8, 'low': 22, 'high': 47, 'd': 7, 'm': 0.9, 'M': 3, 'T': 3, 'H': 13, 'lower': -0.014, 'upper': -0.005}, '10': {'D': 10, 'low': 25, 'high': 48, 'd': 9.6, 'm': 1.15, 'M': 3, 'T': 3, 'H': 15, 'lower': -0.014, 'upper': -0.005}, '12': {'D': 12, 'low': 25, 'high': 48, 'd': 11.5, 'm': 1.15, 'M': 3, 'T': 4, 'H': 17, 'lower': -0.017, 'upper': -0.006}, '15': {'D': 15, 'low': 25, 'high': 52, 'd': 14.3, 'm': 1.15, 'M': 4, 'T': 4, 'H': 20, 'lower': -0.017, 'upper': -0.006}, '17': {'D': 17, 'low': 25, 'high': 58, 'd': 16.2, 'm': 1.15, 'M': 4, 'T': 4, 'H': 23, 'lower': -0.017, 'upper': -0.006}, '20': {'D': 20, 'low': 25, 'high': 68, 'd': 19, 'm': 1.35, 'M': 5, 'T': 5, 'H': 27, 'lower': -0.02, 'upper': -0.007}}
FIXTURE={'code': 'RFS5-40', 'bounds': ([0, -5, -5], [44, 5, 5]), 'rings': [(0, 5), (2, 5), (2, 2.496), (44, 2.496), (42, 2), (42.7, 2), (42, 2.496), (42.7, 2.496)], 'planes': [(0, 0), (0, 2), (0, 44), (0, 42), (0, 42.7)]}

def fixture():
    f=FIXTURE
    measurement={'bodies':[{'closed':True,'bbox':{'min':list(f['bounds'][0]),'max':list(f['bounds'][1])}}]}
    edges=[]
    faces=[]
    def rim(x,r,axis=0,center=(0,0,0)):
        radial=[i for i in range(3) if i!=axis][0]
        a,b=list(center),list(center)
        a[axis]=b[axis]=x
        a[radial]+=r; b[radial]-=r
        edges.append({'start':a,'mid':b,'end':a[:]})
    def flat(axis,x,center=None):
        c=list(center or (0,0,0)); c[axis]=x
        normal=[0,0,0]; normal[axis]=1
        faces.append({'surface_type':'plane','plane_normal':normal,'centroid':c})
    for x,r in f['rings']:rim(x,r)
    for axis,x in f['planes']:flat(axis,x)

    return measurement,faces,edges

class CatalogTests(unittest.TestCase):
    def test_ordered_40_has_overall_length_44_and_inner_groove_wall_2_from_end(self):
        part=GEN.parse(FIXTURE['code'])
        self.assertEqual(part.value,40)
        self.assertEqual(part.length,44)
        self.assertEqual(part.n('M'),2)
        rows=CHECK.evaluate(part,*fixture()).rows
        self.assertFalse([r for r in rows if r[0] is False])
        # The old overall-L solid and its groove station must fail independently.
        m,f,e=fixture()
        m['bodies'][0]['bbox']['max'][0]=40
        self.assertTrue(any(r[0] is False for r in CHECK.evaluate(part,m,f,e).rows))
        m,f,e=fixture()
        for edge in e:
            if edge['start'][0] in (42,42.7):
                for point in edge.values(): point[0] -= 4
        self.assertFalse(dict((r[1],r[0]) for r in CHECK.evaluate(part,m,f,e).rows)['right groove inboard d'])
        reply=READER.parse(FIXTURE['code'])[0]
        self.assertEqual(reply['parameters']['length'],40)
        commands=json.loads(next(PKG.glob('*.recipe.json')).read_text())['commands']
        values={c['params']['name']:float(c['params']['expression']) for c in commands
                if c['command']=='parameters.add' and c['params']['unit']=='mm'}
        row=next(c['params']['values'] for c in commands if c['command']=='config.row' and c['params']['name']=='5')
        values.update({k.removeprefix('param:'):float(v) for k,v in row.items()})
        values['length']=40
        points=next(c['params']['points'] for c in commands if c['command']=='sketch.line')
        xs=[eval(point[0],{'__builtins__':{}},values) if isinstance(point[0],str) else point[0] for point in points]
        self.assertEqual(max(xs),44)
        self.assertIn(42,xs)
        self.assertIn(42.7,xs)

    def test_d12_recipe_uses_m3_t4_and_describes_g6_midpoint(self):
        commands=json.loads(next(PKG.glob('*.recipe.json')).read_text())['commands']
        row=next(c['params']['values'] for c in commands if c['command']=='config.row' and c['params']['name']=='12')
        self.assertEqual(float(row['param:end_offset']),3)
        self.assertEqual(float(row['param:flange_t']),4)
        shaft=next(c['params'] for c in commands if c['command']=='parameters.add' and c['params']['name']=='shaft_d')
        self.assertIn('middle of the printed g6 limits',shaft['comment'])

    def test_every_printed_cell(self):
        for key,values in PRINTED.items():
            for column,value in values.items():
                self.assertEqual(float(CAT.SIZES[key][column]),value,(key,column))

    def test_every_listed_code_has_equal_verdict_and_message(self):
        for line in (GEN.dir/'codes.txt').read_text().splitlines():
            code=line.split('#')[0].strip()
            if not code:continue
            refused=code.startswith('!'); code=code.lstrip('!')
            with self.subTest(code=code):
                if refused:
                    with self.assertRaises(ValueError) as err:GEN.parse(code)
                    reply,message=rhai_reader.read(GEN.dir,code)
                    self.assertIsNone(reply)
                    self.assertEqual(CAT.usage(code) if message=='no template' else message,str(err.exception))
                else:
                    part=GEN.parse(code)
                    reply=READER.parse(code)[0]
                    self.assertEqual(reply['configuration'],part.key)
                    self.assertEqual(reply['properties']['part_number'],part.code)
                    if CAT.DYNAMIC:self.assertEqual(reply['parameters'][CAT.DYNAMIC],part.value)

    def test_range_boundaries_and_text_are_refused_identically(self):
        if not CAT.DYNAMIC:return
        template='{typ}{key}-{value}'
        for key,row in CAT.SIZES.items():
            for typ in CAT.TYPES:
                for value in [str(row['low']),str(row['high']),str(int(row['low'])-1),str(int(row['high'])+1),'A','1.5','01','9999999999999999999']:
                    code=template.format(typ=typ,key=key,value=value)
                    try:
                        part=GEN.parse(code)
                    except ValueError as error:
                        reply,message=rhai_reader.read(GEN.dir,code)
                        self.assertIsNone(reply,code)
                        self.assertEqual(message,str(error),code)
                    else:
                        self.assertEqual(READER.parse(code)[0]['configuration'],part.key)

    def test_fields_round_trip(self):
        reply=READER.parse(FIXTURE['code'])[0]
        fields=READER.call('fields',reply['configuration'],reply['parameters'])
        repeated=READER.call('resolve',fields)
        self.assertEqual(repeated['properties']['part_number'],FIXTURE['code'])

    def test_empty_option_is_refused(self):
        with self.assertRaises(ValueError):GEN.parse(FIXTURE['code']+'-')
        self.assertIsNone(rhai_reader.read(GEN.dir,FIXTURE['code']+'-')[0])

    def test_reader_and_recipe_budgets(self):
        self.assertEqual(rhai_static.check((PKG/'generator.rhai').read_text()),[])
        self.assertEqual(recipe_static.check(PKG),[])
        commands=json.loads(next(PKG.glob('*.recipe.json')).read_text())['commands']
        self.assertLessEqual(sum(c['command']=='parameters.add' for c in commands),64)
        self.assertEqual(commands[-1]['command'],'config.activate')
        self.assertEqual({c['params']['name'] for c in commands if c['command']=='config.row'},set(PRINTED))

    def test_feature_measurement_fixture(self):
        result=CHECK.evaluate(GEN.parse(FIXTURE['code']),*fixture())
        self.assertFalse([r for r in result.rows if not r[0]])

    def test_swapped_diameters_or_missing_feature_fails(self):
        m,f,e=fixture()
        for edge in e:
            for field in ('start','mid','end'):
                edge[field][1]*=1.2
        result=CHECK.evaluate(GEN.parse(FIXTURE['code']),m,f,e)
        self.assertTrue(any(not r[0] for r in result.rows))

    def test_mirror_has_the_right_verdict(self):
        m,f,e=fixture(); length=m['bodies'][0]['bbox']['max'][0]
        for edge in e:
            for field in ('start','mid','end'):edge[field][0]=length-edge[field][0]
        for face in f:face['centroid'][0]=length-face['centroid'][0]
        if CAT.SERIES=='cmf':
            # A symmetric block's meaningful mirror swaps top and bottom counterbores.
            height=m['bodies'][0]['bbox']['max'][2]
            m,f,e=fixture()
            for edge in e:
                for field in ('start','mid','end'):edge[field][2]=height-edge[field][2]
            for face in f:face['centroid'][2]=height-face['centroid'][2]
        result=CHECK.evaluate(GEN.parse(FIXTURE['code']),m,f,e)
        failed=any(not r[0] for r in result.rows)
        self.assertEqual(failed,CAT.SERIES not in ('fcl','rfc'))

    def test_only_planes_can_supply_a_flat(self):
        m,f,e=fixture()
        for face in f:face['surface_type']='cylinder'
        result=CHECK.evaluate(GEN.parse(FIXTURE['code']),m,f,e)
        if CAT.SERIES!='cmfl':self.assertTrue(any(not r[0] for r in result.rows))

    def test_bore_intersection_is_not_a_circular_rim(self):
        edge={'start':[0,2,0],'mid':[0,-1,0],'end':[0,2,0]}
        self.assertEqual(CHECK.circular_edges([edge]),[])

    def test_shaft_checks_printed_g6_interval_not_a_chosen_midpoint(self):
        for radius,valid in [(2.497,True),(2.5,False)]:
            m,f,e=fixture()
            for edge in e:
                if abs(abs(edge['start'][1])-2.496)<1e-8:
                    for field in ('start','mid','end'):
                        edge[field][1]*=radius/2.496
            if CAT.SERIES=='rfc':
                m['bodies'][0]['bbox']['min'][1:]=[-radius,-radius]
                m['bodies'][0]['bbox']['max'][1:]=[radius,radius]
            rows=CHECK.evaluate(GEN.parse(FIXTURE['code']),m,f,e)
            self.assertEqual(not any(not r[0] for r in rows.rows),valid)

    def test_printed_material_prefixes_are_not_inferred_from_the_last_letter(self):
        with (GEN.dir/'data/types.csv').open(newline='') as source:
            types={r['key']:r for r in csv.DictReader(source)}
        self.assertEqual(types['RFS']['material'],'1045 Carbon Steel or Equivalent')
        self.assertEqual(types['RFS']['surface'],'Black Oxide')
        self.assertEqual(types['RFSS']['material'],'304 Stainless Steel')
        self.assertEqual(types['RFSS']['surface'],'None')

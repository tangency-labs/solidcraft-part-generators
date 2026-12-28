"""Offline catalog/code parity and feature-side regression tests; no SolidCraft build."""
import copy
import csv
import json
import unittest
from pathlib import Path
from runtime import registry, recipe_static, rhai_static
from tests import rhai_reader

GEN=next(g for g in registry.generators() if g.id=='misumi.edc.shaft-end-cap')
CAT=GEN.module('catalogue')
CHECK=GEN.module('check')
PKG=GEN.dir/'parametric'/'edc-shaft-end-cap'
READER=rhai_reader.readers(GEN.dir)['edc-shaft-end-cap']
PRINTED={'10': {'D': 10, 'D1': 14, 'Ds': 13.4, 'T': 5, 'F': 2, 'd': 4.5, 'left_c': 0.5, 'right_c': 0.3}, '12': {'D': 12, 'D1': 16, 'Ds': 15.4, 'T': 5, 'F': 2, 'd': 5.5, 'left_c': 0.5, 'right_c': 0.3}, '15': {'D': 15, 'D1': 19, 'Ds': 18.4, 'T': 5, 'F': 2, 'd': 5.5, 'left_c': 0.5, 'right_c': 0.3}, '17': {'D': 17, 'D1': 21, 'Ds': 20.4, 'T': 7, 'F': 3, 'd': 6.6, 'left_c': 0.5, 'right_c': 0.3}, '20': {'D': 20, 'D1': 26, 'Ds': 25.4, 'T': 7, 'F': 3, 'd': 6.6, 'left_c': 0.5, 'right_c': 0.3}, '25': {'D': 25, 'D1': 31, 'Ds': 30.4, 'T': 7, 'F': 3, 'd': 6.6, 'left_c': 0.5, 'right_c': 0.3}, '30': {'D': 30, 'D1': 37, 'Ds': 36.4, 'T': 8, 'F': 3, 'd': 9, 'left_c': 0.5, 'right_c': 0.3}, '35': {'D': 35, 'D1': 42, 'Ds': 41.4, 'T': 10, 'F': 4, 'd': 11, 'left_c': 0.5, 'right_c': 0.3}, '40': {'D': 40, 'D1': 47, 'Ds': 46.4, 'T': 10, 'F': 4, 'd': 14, 'left_c': 0.5, 'right_c': 0.3}}
FIXTURE={'code': 'EDCB10', 'bounds': ([0, -7, -7], [5, 7, 7]), 'rings': [(0, 2.25), (0, 6.5), (0.5, 7), (4.7, 7), (5, 6.7), (5, 5.3), (4.7, 5), (3, 5), (3, 2.25)], 'planes': [(0, 0), (0, 5), (0, 3)]}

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

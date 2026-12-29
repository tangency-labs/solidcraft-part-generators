"""XPLTE: printed catalog rows, independent checker fixtures and parser parity."""
import copy
import json
import math
import unittest
from runtime import recipe_static, registry
from tests import rhai_reader

GEN=next(g for g in registry.generators() if g.id=='misumi.xplte.adapter-plate')
CAT,CHECK=GEN.module('catalogue'),GEN.module('check')
READERS=rhai_reader.readers(GEN.dir)
PRINTED={'40': (40, 40, 6, 1, 12), '60': (60, 60, 6, 1, 16)}


def measured(code):
    part=GEN.parse(code); r=part.row
    w,h,t,c=(r[k] for k in ('width','height','thick','chamfer'))
    volume=(w*h-2*c*c)*t
    faces=[{'surface_type':'plane','plane_normal':normal,'centroid':center,'area':w*h} for normal,center in
           [([-1,0,0],[-w/2,0,t/2]),([1,0,0],[w/2,0,t/2]),([0,-1,0],[0,-h/2,t/2]),([0,1,0],[0,h/2,t/2]),([0,0,-1],[0,0,0]),([0,0,1],[0,0,t])]]
    if c:
        for sx,sy in ((-1,-1),(-1,1),(1,-1),(1,1)):
            faces.append({'surface_type':'plane','plane_normal':[sx/math.sqrt(2),sy/math.sqrt(2),0],'centroid':[sx*(w/2-c/2),sy*(h/2-c/2),t/2],'area':c*math.sqrt(2)*t})
    edges=[];threads=[]
    def ring(x,y,z,radius):
        edges.append({'start':[x+radius,y,z],'mid':[x-radius,y,z],'end':[x+radius,y,z]})
    for hole in part.holes:
        x,y=hole['x'],hole['y'];d=CAT.TAPS[hole['thread']]['diameter'] if hole['thread'] else hole['diameter']
        depth=hole['blind'] or t;low=t-depth if hole['blind'] else 0
        faces.append({'surface_type':'cylinder','cylinder':{'axis':[0,0,1],'origin':[x,y,0],'radius':d/2}})
        limit=t-hole['cb_depth'] if hole['cb_side']=='top' else hole['cb_depth']
        a,b=(low,t) if not hole['cb_d'] else (0,limit) if hole['cb_side']=='top' else (limit,t)
        for z in (a,b):ring(x,y,z,d/2)
        if hole['thread']:threads.append({'designation':hole['thread'],'axis':[0,0,1],'axis_point':[x,y,0],'start':low,'end':t})
        if hole['cb_d']:
            cd=hole['cb_d']; mouth=t if hole['cb_side']=='top' else 0
            faces.append({'surface_type':'cylinder','cylinder':{'axis':[0,0,1],'origin':[x,y,0],'radius':cd/2}})
            for z in (mouth,limit):ring(x,y,z,cd/2)
            faces.append({'surface_type':'plane','plane_normal':[0,0,1 if hole['cb_side']=='top' else -1],'centroid':[x,y,limit],'area':math.pi*(cd*cd-d*d)/4})
            volume-=math.pi*(cd*cd-d*d)/4*hole['cb_depth']
        if hole['blind']:faces.append({'surface_type':'plane','plane_normal':[0,0,1],'centroid':[x,y,low],'area':math.pi*d*d/4})
        volume-=math.pi*d*d/4*depth
    m={'bodies':[{'closed':True,'bbox':{'min':[-w/2,-h/2,0],'max':[w/2,h/2,t]},'volume_mm3':volume}]}
    return m,faces,edges,threads


def failures(code, got):
    return {r[1] for r in CHECK.evaluate(GEN.parse(code),*got).rows if not r[0]}


class CatalogPlate(unittest.TestCase):
    def test_size_40_mounting_pitches_are_printed_20_by_25(self):
        # S1 p.2021: independent printed pitches, not values read from data/.
        pitch_x, pitch_y = 20, 25
        expected = {(sx*pitch_x/2, sy*pitch_y/2)
                    for sx in (-1, 1) for sy in (-1, 1)}
        part = GEN.parse('XPLTE40')
        self.assertEqual({(h['x'], h['y']) for h in part.holes if h['cb_d']}, expected)
        pkg = GEN.dir/'parametric/xplte-adapter-plate-40'
        commands = json.loads(next(pkg.glob('*.recipe.json')).read_text())['commands']
        params = {c['params']['name']: c['params']['expression'] for c in commands
                  if c['command'] == 'parameters.add'}
        row = next(c['params']['values'] for c in commands if c['command'] == 'config.row')
        for name, value in (('at_x_10', pitch_x/2), ('at_y_12_5', pitch_y/2)):
            self.assertEqual(float(params[name]), value)
            self.assertEqual(float(row['param:'+name]), value)
        for diameter in ('bore_4_5', 'counterbore_8'):
            bases = {tuple(c['params']['base'][:2]) for c in commands
                     if c['command'] == 'solid.cylinder' and c['params']['diameter'] == diameter}
            self.assertEqual(bases, {(sx+'at_x_10', sy+'at_y_12_5')
                                     for sx in ('-', '') for sy in ('-', '')})

    def test_old_25_by_25_mounting_pattern_fails(self):
        got = measured('XPLTE40')
        # Move only the four mounting features back to the old sideways pitch.
        for face in got[1]:
            point = face.get('cylinder', {}).get('origin', face.get('centroid'))
            if point and abs(point[0]) == 10 and abs(point[1]) == 12.5:
                point[0] += math.copysign(2.5, point[0])
        for edge in got[2]:
            center_x = (edge['start'][0]+edge['mid'][0])/2
            if abs(center_x) == 10 and abs(edge['start'][1]) == 12.5:
                for point in edge.values():
                    point[0] += math.copysign(2.5, center_x)
        self.assertEqual(sum(name.endswith(': coaxial walls')
                             for name in failures('XPLTE40', got)), 4)

    def test_printed_size_rows(self):
        # Dimensions and feature inventories transcribed from the accessory figure and ordering table.
        got={k:(r['width'],r['height'],r['thick'],r['chamfer'],sum(str(h['size'])==k for h in CAT.HOLES)) for k,r in CAT.SIZES.items()}
        self.assertEqual(got,PRINTED)
        for r in CAT.HOLES:
            self.assertEqual((r['source'],r['page'],r['status']),('S1',2021,'published'))

    def test_every_sample_and_refusal_in_both_readers(self):
        for line in GEN.codes():
            with self.subTest(code=line.code):
                replies=[reader.parse(line.code) for reader in READERS.values()]
                good=[reply for reply in replies if reply and reply[0]]
                if line.valid:
                    part=GEN.parse(line.code)
                    self.assertEqual(len(good),1)
                    self.assertEqual(good[0][0]['configuration'],part.key)
                    self.assertEqual(failures(line.code,measured(line.code)),set())
                else:
                    with self.assertRaises(ValueError) as caught:GEN.parse(line.code)
                    self.assertFalse(good)
                    for reply in replies:
                        if reply:self.assertEqual(reply[1],str(caught.exception))

    def test_feature_locations_are_measured(self):
        for key in CAT.SIZES:
            code=CAT.PREFIX+key;part=GEN.parse(code)
            for hole in (part.holes[0], part.holes[-1]):
                with self.subTest(code=code,hole=hole['key']):
                    got=measured(code)
                    x,y=hole['x'],hole['y']
                    for face in got[1]:
                        cylinder=face.get('cylinder')
                        if cylinder and cylinder['origin'][:2]==[x,y]:cylinder['origin'][0]+=.1
                    self.assertTrue(any(name.startswith(hole['key']+':') for name in failures(code,got)))

    def test_swapped_bore_and_counterbore_diameters_fail_under_their_own_names(self):
        code=GEN.manifest['preview_code'];part=GEN.parse(code)
        hole=next(h for h in part.holes if h['cb_d']);got=measured(code)
        x,y=hole['x'],hole['y'];d,cb=hole['diameter'],hole['cb_d']
        for edge in got[2]:
            for p in edge.values():
                radius=abs(p[0]-x)
                if p[1]==y and radius in (d/2,cb/2):
                    sign=1 if p[0]>x else -1
                    p[0]=x+sign*(cb/2 if radius==d/2 else d/2)
        bad=failures(code,got)
        self.assertIn(hole['key']+': through diameter',bad)
        self.assertIn(hole['key']+': '+hole['cb_side']+' counterbore diameter',bad)

    def test_mirror_image_reverses_the_counterbore_side_and_fails(self):
        for key in CAT.SIZES:
            code=CAT.PREFIX+key;t=CAT.SIZES[key]['thick'];got=measured(code)
            for face in got[1]:
                if face.get('centroid'):face['centroid'][2]=t-face['centroid'][2]
                if face.get('plane_normal'):face['plane_normal'][2]*=-1
            for edge in got[2]:
                for p in edge.values():p[2]=t-p[2]
            for thread in got[3]:
                thread['axis_point'][2]=t-thread['axis_point'][2];thread['axis'][2]*=-1
            bad=failures(code,got)
            self.assertTrue(any('counterbore' in name for name in bad),code)

    def test_wrong_floor_or_nonplanar_floor_fails(self):
        code=GEN.manifest['preview_code'];got=measured(code)
        floor=next(f for f in got[1] if f.get('surface_type')=='plane' and abs(f.get('plane_normal',[0,0,0])[2])>.999999 and f.get('area',1e9)<100)
        floor['centroid'][2]+=.1
        self.assertTrue(any('floor Z' in name for name in failures(code,got)))
        floor['surface_type']='cone'
        self.assertIn('flat faces, including each counterbore and blind floor',failures(code,got))

    def test_threads_have_the_printed_designation_and_extent(self):
        for key in CAT.SIZES:
            code=CAT.PREFIX+key;got=measured(code)
            if not got[3]:continue
            got[3][0]['designation']='M99'
            self.assertTrue(any(name.endswith(': thread') for name in failures(code,got)))
            got=measured(code);got[3][0]['end']-=.1
            self.assertTrue(any(name.endswith(': thread top') for name in failures(code,got)))

    def test_no_tap_drill_diameter_claim_passes(self):
        for key in CAT.SIZES:
            code=CAT.PREFIX+key
            rows=CHECK.evaluate(GEN.parse(code),*measured(code)).rows
            for row in rows:
                if row[1].endswith(': tap drill diameter'):self.assertEqual(row[0],'GAP')

    def test_recipes_have_one_full_feature_row_and_numeric_thread_picks(self):
        for pkg in (GEN.dir/'parametric').iterdir():
            self.assertEqual(recipe_static.check(pkg),[],pkg.name)
            commands=json.loads(next(pkg.glob('*.recipe.json')).read_text())['commands']
            self.assertEqual(sum(c['command']=='config.row' for c in commands),1)
            self.assertLessEqual(sum(c['command']=='parameters.add' for c in commands),64)
            self.assertEqual(commands[-1]['command'],'config.activate')
            for command in commands:
                if command['command']!='solid.thread':continue
                p=command['params']
                self.assertTrue(all(isinstance(v,(int,float)) for v in p['from']))
                self.assertEqual(p['from'][2],1000)
                self.assertTrue(all(isinstance(v,(int,float)) for f in p['faces'] for v in f['point']))

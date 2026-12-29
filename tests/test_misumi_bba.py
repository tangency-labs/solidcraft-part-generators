"""BBA: printed catalog rows, independent checker fixtures and parser parity."""
import copy
import json
import math
import unittest
from runtime import recipe_static, registry
from tests import rhai_reader

GEN=next(g for g in registry.generators() if g.id=='misumi.bba.setup-plate')
CAT,CHECK=GEN.module('catalogue'),GEN.module('check')
READERS=rhai_reader.readers(GEN.dir)
PRINTED={'4-120-120': (120, 120, 10, 0, 25), '4-150-150': (150, 150, 10, 0, 25), '4-200-200': (200, 200, 10, 0, 49), '4-120-200': (200, 120, 10, 0, 35), '4-150-200': (200, 150, 10, 0, 35), '4-120-300': (300, 120, 10, 0, 55), '4-150-300': (300, 150, 10, 0, 55), '4-200-300': (300, 200, 10, 0, 77), '6-120-120': (120, 120, 10, 0, 25), '6-150-150': (150, 150, 10, 0, 25), '6-200-200': (200, 200, 10, 0, 49), '6-120-200': (200, 120, 10, 0, 35), '6-150-200': (200, 150, 10, 0, 35), '6-120-300': (300, 120, 10, 0, 55), '6-150-300': (300, 150, 10, 0, 55), '6-200-300': (300, 200, 10, 0, 77)}
REFUSED = {'4-200-200', '6-200-200'}
ACCEPTED = tuple(key for key in PRINTED if key not in REFUSED)
REASON = ('p.2020 prints 100 between the mounting holes, '
          'but F = 25 and the drawing with corner holes give 150')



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
    def test_square_200_codes_are_refused_for_the_same_printed_conflict(self):
        samples = {line.code: line.valid for line in GEN.codes()}
        self.assertEqual({code for code, valid in samples.items() if valid},
                         {'BBA'+key for key in ACCEPTED})
        self.assertEqual(len(ACCEPTED), 14)
        self.assertEqual(set(GEN.manifest['inputs']['size']['choices']), set(ACCEPTED))
        for key in sorted(REFUSED):
            code = 'BBA'+key
            self.assertIs(samples[code], False)
            message = code+': '+REASON
            with self.assertRaises(ValueError) as caught:
                GEN.parse(code)
            self.assertEqual(str(caught.exception), message)
            for design, reader in READERS.items():
                with self.subTest(code=code, design=design):
                    reply = reader.parse(code)
                    self.assertTrue(reply)
                    self.assertFalse(reply[0])
                    self.assertEqual(reply[1], message)

    def test_other_wide_plates_keep_the_printed_central_100_pitch(self):
        for key in ACCEPTED:
            m, a, b = key.split('-')
            if b not in ('200', '300'):
                continue
            with self.subTest(code='BBA'+key):
                holes = [h for h in GEN.parse('BBA'+key).holes if h['cb_d']]
                self.assertEqual(len(holes), 4)
                self.assertEqual({h['x'] for h in holes}, {-50, 50})
                self.assertEqual({h['y'] for h in holes}, {-75, 75} if a == '200' else {-50, 50})

    def test_f_is_a_declared_conflict_only_where_the_page_contradicts_itself(self):
        for key in ACCEPTED:
            code = 'BBA'+key
            rows = [r for r in CHECK.evaluate(GEN.parse(code), *measured(code)).rows if r[1].startswith(('F: ', 'E: '))]
            self.assertEqual(len(rows), 4, code)
            wide = key.split('-')[2] in ('200', '300')
            for row in rows:
                with self.subTest(code=code, row=row[1]):
                    if row[1].startswith('F') and wide:
                        self.assertEqual(row[0], 'CONFLICT')
                        self.assertEqual(float(row[3]), 50 if key.endswith('200') else 100)
                    else:
                        self.assertIs(row[0], True)

    def test_printed_size_rows(self):
        # Dimensions and feature inventories transcribed from the accessory figure and ordering table.
        got={k:(r['width'],r['height'],r['thick'],r['chamfer'],sum(str(h['size'])==k for h in CAT.HOLES)) for k,r in CAT.SIZES.items()}
        self.assertEqual(got,{k:v for k,v in PRINTED.items() if k not in REFUSED})
        for r in CAT.HOLES:
            self.assertEqual((r['source'],r['page'],r['status']),('S1',2020,'published'))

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
        for key in ACCEPTED:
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
        for key in ACCEPTED:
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
        for key in ACCEPTED:
            code=CAT.PREFIX+key;got=measured(code)
            if not got[3]:continue
            got[3][0]['designation']='M99'
            self.assertTrue(any(name.endswith(': thread') for name in failures(code,got)))
            got=measured(code);got[3][0]['end']-=.1
            self.assertTrue(any(name.endswith(': thread top') for name in failures(code,got)))

    def test_no_tap_drill_diameter_claim_passes(self):
        for key in ACCEPTED:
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

    def test_swapped_A_and_B_fail_under_both_dimension_names(self):
        code = 'BBA4-120-200'
        got = measured(code)
        box = got[0]['bodies'][0]['bbox']
        for end in ('min', 'max'):
            box[end][0], box[end][1] = box[end][1], box[end][0]
        bad = failures(code, got)
        self.assertIn('B / width low', bad)
        self.assertIn('B / width high', bad)
        self.assertIn('A / height low', bad)
        self.assertIn('A / height high', bad)

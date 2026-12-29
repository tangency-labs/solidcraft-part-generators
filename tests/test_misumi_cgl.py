"""Published rows, reader parity, and measurement regressions; no SolidCraft geometry is built."""
import copy
import csv
import json
from pathlib import Path
import unittest
from runtime import recipe_static, registry, row_check
from tests import rhai_reader

ID = 'misumi.cgl.angle-rail'
GEN = next(g for g in registry.generators() if g.id == ID)
CAT = GEN.module('catalogue')
CHECK = GEN.module('check')
PKG = next((GEN.dir/'parametric').iterdir())
READER = rhai_reader.readers(GEN.dir)[PKG.name]
PRINTED = {'standard': (8, 10)}


def sample(key, length, typ=None, width=200):
    typ = typ or CAT.TYPES[0]
    if CAT.SERIES in ('cgl', 'cgr'):
        return f'{typ}-{length}'
    if CAT.SERIES == 'fsrp':
        return f'{typ}{key}-{length}-{width}'
    return typ + ('N-' if CAT.SERIES == 'sgl' else '') + f'{key}-{length}'


def measurement(code):
    """Synthetic API replies for checker regression, independent of the recipe and its tables."""
    p = GEN.parse(code)
    a, b, h, t, lip = p.length, p.width, p.height, p.wall, p.lip
    faces = []
    def plane(normal, centroid):
        faces.append(dict(surface_type='plane', plane_normal=normal, centroid=centroid))
    plane([-1, 0, 0], [0, b/2, h/2])
    plane([1, 0, 0], [a, b/2, h/2])
    low = [0, 0, 0]
    if CAT.SERIES == 'cgr':
        low = [0, -b/2, -b/2]
        high = [a, b/2, b/2]
        faces.append(dict(surface_type='cylinder', cylinder=dict(radius=b/2, origin=[0,0,0], axis=[1,0,0])))
        volume = None
    elif CAT.SERIES in ('nll', 'cgl'):
        high = [a, b, h]
        plane([0,-1,0], [a/2,0,h/2])
        plane([0,1,0], [a/2,t,(h-lip)/2])
        plane([0,1,0], [a/2,b,h-lip/2])
        plane([0,0,-1], [a/2,t/2,0])
        plane([0,0,-1], [a/2,(t+b)/2,h-lip])
        plane([0,0,1], [a/2,b/2,h])
        volume = a*(t*h+(b-t)*lip)
        if CAT.SERIES == 'cgl':
            s = 2**-.5
            for x, sx in ((p.corner/2,-1),(a-p.corner/2,1)):
                plane([sx*s,s,0], [x,b-p.corner/2,h-lip/2])
                plane([sx*s,0,-s], [x,t/2,p.corner/2])
    else:
        high = [a, b, h]
        for n,c in [([0,-1,0],[a/2,0,h/2]),([0,1,0],[a/2,b,h/2]),
                    ([0,0,-1],[a/2,b/2,0]),([0,0,1],[a/2,b/2,h])]:
            plane(n,c)
        volume = a*b*h
    return {'bodies':[{'closed':True,'bbox':{'min':low,'max':high},'volume_mm3':volume}]}, faces


def failures(code, data=None):
    m, f = data or measurement(code)
    return [r[1] for r in CHECK.evaluate(GEN.parse(code),m,f).rows if r[0] is False]


class Catalog(unittest.TestCase):
    def test_published_rows(self):
        self.assertEqual({k:(r['width'],r['height']) for k,r in CAT.SIZES.items()},PRINTED)
    def test_printed_ranges_and_limits(self):
        for row in CAT.SIZES.values():
            self.assertEqual(tuple(row[k] for k in ('length_min','length_max','length_step','length_lower','length_upper')),(150, 1000, 5, 0, 1))
        self.assertEqual(tuple(CAT.SIZES['standard'][k] for k in ('wall','lip','corner')),(1.5,1.5,2))

    def test_boundary_acceptance_and_refusal(self):
        for key, r in CAT.SIZES.items():
            for typ in CAT.TYPES:
                for length, accepted in ((r['length_min'],True),(r['length_max'],True),
                                         (r['length_min']-1,False),(r['length_max']+1,False),
                                         ('X',False),('100.5',False)):
                    code = sample(key,length,typ)
                    if accepted:
                        p=GEN.parse(code)
                        self.assertEqual(READER.parse(code)[0]['properties']['part_number'],p.code)
                    else:
                        with self.assertRaises(ValueError) as error:
                            GEN.parse(code)
                        self.assertEqual(rhai_reader.read(GEN.dir,code),(None,str(error.exception)))

    def test_missing_size_fields_are_refused(self):
        for code in (CAT.TYPES[0], CAT.TYPES[0] + '-'):
            with self.subTest(code=code):
                with self.assertRaises(ValueError) as error:
                    GEN.parse(code)
                # The template has no length to match; also exercise the reader hook itself.
                self.assertEqual(rhai_reader.read(GEN.dir, code), (None, 'no template'))
                READER.operations = 0
                with self.assertRaises(rhai_reader.Refused) as refusal:
                    READER.call('resolve', {'part_type': CAT.TYPES[0], 'tail': ''})
                self.assertEqual(refusal.exception.message, str(error.exception))

    def test_all_samples_and_refusal_messages(self):
        for entry in GEN.codes():
            with self.subTest(code=entry.code):
                if entry.valid:
                    p=GEN.parse(entry.code)
                    reply=READER.parse(entry.code)[0]
                    self.assertEqual(reply['configuration'],p.key)
                    self.assertEqual(reply['properties']['part_number'],p.code)
                    self.assertEqual(reply['parameters']['length'],p.length)
                    self.assertEqual(reply['parameters']['width'],p.width)
                    self.assertEqual(failures(entry.code),[])
                else:
                    with self.assertRaises(ValueError) as error:
                        GEN.parse(entry.code)
                    self.assertEqual(str(error.exception),entry.note)
                    self.assertEqual(rhai_reader.read(GEN.dir,entry.code),(None,entry.note))

    def test_field_hook_round_trip(self):
        for entry in GEN.codes():
            if not entry.valid:
                continue
            reply=READER.parse(entry.code)[0]
            fields=READER.call('fields',reply['configuration'],reply['parameters'])
            self.assertEqual(READER.templates.print(fields),entry.code)
            READER.operations=0
            self.assertEqual(READER.call('resolve',fields),reply)

    def test_envelope_names_follow_unlettered_catalog_sizes(self):
        code = GEN.manifest['preview_code']
        rows = CHECK.evaluate(GEN.parse(code), *measurement(code)).rows
        expected = ['L envelope', 'overall width envelope', 'overall height envelope']
        self.assertEqual([r[1] for r in rows[1:4]], expected)
        self.assertTrue(all(r[0] is True for r in rows[1:4]))
        for axis, label in enumerate(expected):
            changed = copy.deepcopy(measurement(code))
            changed[0]['bodies'][0]['bbox']['max'][axis] += 15
            self.assertIn(label, failures(code, changed))

    def test_wrong_feature_dimensions_fail(self):
        code=GEN.manifest['preview_code']
        m,f=measurement(code)
        for axis in range(3):
            changed=copy.deepcopy((m,f))
            changed[0]['bodies'][0]['bbox']['max'][axis]+=15
            self.assertTrue(failures(code,changed),axis)
        changed=copy.deepcopy((m,f))
        hi=changed[0]['bodies'][0]['bbox']['max']
        hi[1],hi[2]=hi[2],hi[1]
        if CAT.SERIES!='cgr':
            self.assertTrue(failures(code,changed))

    def test_swapped_axial_and_transverse_letters(self):
        code=GEN.manifest['preview_code']
        changed=copy.deepcopy(measurement(code))
        hi=changed[0]['bodies'][0]['bbox']['max']
        hi[0],hi[1]=hi[1],hi[0]
        self.assertTrue(failures(code,changed))

    def test_feature_planes_cannot_be_cylinders(self):
        code=GEN.manifest['preview_code']
        changed=copy.deepcopy(measurement(code))
        changed[1][0]['surface_type']='cylinder'
        self.assertTrue(failures(code,changed))

    def test_l_section_side_and_letter_mutations(self):
        if CAT.SERIES not in ('nll','cgl'):
            return
        code=GEN.manifest['preview_code']
        p=GEN.parse(code)
        m,f=measurement(code)
        # Reflect Y while preserving the same envelope: the return lip moves to the other side.
        changed=copy.deepcopy((m,f))
        for face in changed[1]:
            face['centroid'][1]=p.width-face['centroid'][1]
            face['plane_normal'][1]*=-1
        self.assertTrue(failures(code,changed))
        # Move the actual inner wall and underside separately, preserving the outside envelope.
        for index in (3,6):
            changed=copy.deepcopy((m,f))
            c=changed[1][index]['centroid']
            c[1 if index==3 else 2]+=.1
            self.assertTrue(failures(code,changed),index)
        changed=copy.deepcopy((m,f))
        for face in changed[1]:
            face['centroid'][1],face['centroid'][2]=face['centroid'][2],face['centroid'][1]
            face['plane_normal'][1],face['plane_normal'][2]=face['plane_normal'][2],face['plane_normal'][1]
        self.assertTrue(failures(code,changed))

    def test_swapped_wall_and_lip_thicknesses(self):
        if CAT.SERIES != 'nll':
            return
        code=GEN.manifest['preview_code']
        p=GEN.parse(code)
        changed=copy.deepcopy(measurement(code))
        changed[1][3]['centroid'][1]=p.lip
        changed[1][6]['centroid'][2]=p.height-p.wall
        self.assertTrue(failures(code,changed))

    def test_special_feature_mutations(self):
        code=GEN.manifest['preview_code']
        if CAT.SERIES=='cgl':
            for index in range(8,12):
                changed=copy.deepcopy(measurement(code))
                changed[1][index]['centroid'][0]+=.1
                self.assertTrue(failures(code,changed),index)
                changed=copy.deepcopy(measurement(code))
                changed[1][index]['plane_normal'][0]*=.8
                self.assertTrue(failures(code,changed),index)
        if CAT.SERIES=='cgr':
            changed=copy.deepcopy(measurement(code))
            changed[1][2]['cylinder']['radius']+=.1
            self.assertIn('12 outside diameter',failures(code,changed))

    def test_vertical_cuts_reach_the_part(self):
        # The second axis of an XZ sketch points to -Z: a cut at the part's height has a negative second coordinate.
        recipe=json.loads((PKG/(PKG.name+'.recipe.json')).read_text())['commands']
        starts=[i for i,c in enumerate(recipe) if c['command']=='sketch.create' and c['params']['plane']=='XZ']
        self.assertEqual(len(starts),2)
        for i in starts:
            self.assertEqual(recipe[i]['params']['offset'],'-1')
            self.assertEqual([p[1] for p in recipe[i+1]['params']['points']],[0,0,'-(corner)'])
            self.assertEqual(recipe[i+3]['params']['distance'],'width+2')

    def test_tables_rows_and_recipe(self):
        for name,expected in GEN.module('tables').tables(PKG.name).items():
            with (PKG/'tables'/name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)),expected)
        self.assertEqual(recipe_static.check(PKG),[])
        result=row_check.check(GEN)
        self.assertEqual(result.findings,[])
        self.assertEqual(result.unmapped,[])
        self.assertEqual(result.unbuilt,[])
        self.assertEqual(result.unread,[])
        recipe=json.loads((PKG/(PKG.name+'.recipe.json')).read_text())['commands']
        names=[c['params']['name'] for c in recipe if c['command']=='parameters.add']
        self.assertNotIn('g',names)
        self.assertLessEqual(len(names),64)


class GuidewayNamespace(unittest.TestCase):
    def test_hiwin_keeps_existing_sample_verdicts_and_field_round_trips(self):
        hiwin=next(g for g in registry.generators() if g.id=='hiwin.cg.guideway')
        readers=rhai_reader.readers(hiwin.dir)
        for entry in hiwin.codes():
            with self.subTest(code=entry.code):
                design, message=rhai_reader.read(hiwin.dir,entry.code)
                if not entry.valid:
                    if message != 'no template':
                        self.assertEqual(message,entry.note)
                    self.assertIsNone(design)
                    continue
                self.assertIsNone(message)
                reader=readers[design]
                reply=reader.parse(entry.code)[0]
                self.assertEqual(reply['properties']['part_number'],entry.code)
                fields=reader.call('fields',reply['configuration'],reply['parameters'])
                self.assertEqual(reader.templates.print(fields),entry.code)
                reader.operations=0
                again=reader.call('resolve',fields)
                self.assertEqual(again,reply)

    def test_changed_generators_have_no_foreign_template(self):
        from runtime import fieldtemplate
        generators=registry.generators()
        changed={'hiwin.cg.guideway'}
        changed.update('misumi.'+s+'.'+k for s,k in (
            ('nlba','guide-strip'),('nll','rail-shield'),('fsrp','chute-plate'),
            ('sgl','guide-rail'),('cgl','angle-rail'),('cgr','round-guide')))
        designs=[(g.id,p.parent,fieldtemplate.load(p.parent)) for g in generators
                 for p in g.dir.glob('parametric/*/generator.toml')]
        for gen in generators:
            if gen.id not in changed:
                continue
            for entry in gen.codes():
                if not entry.valid:
                    continue
                for owner,design,templates in designs:
                    if owner != gen.id:
                        self.assertIsNone(templates.match(entry.code),
                                          (gen.id,entry.code,str(design.relative_to(registry.ROOT))))

    def test_misumi_codes_do_not_enter_any_hiwin_template(self):
        hiwin=next(g for g in registry.generators() if g.id=='hiwin.cg.guideway')
        for family in ('cgl','cgr'):
            gen=next(g for g in registry.generators() if g.id.startswith('misumi.'+family+'.'))
            for entry in gen.codes():
                if not entry.valid:
                    continue
                for reader in rhai_reader.readers(hiwin.dir).values():
                    self.assertIsNone(reader.templates.match(entry.code),(entry.code,reader.design.name))


if __name__=='__main__':
    unittest.main()

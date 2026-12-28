"""THUS unshrunk columns and explicit recovery-state separation, 2019 US p.1980."""
import copy
import json
import unittest
from runtime import recipe_static, registry
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.thus.heat-shrink-tube')
CAT, CHECK = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['thus-unshrunk-tube']


def measured(code):
    r = GEN.parse(code).row
    length, inner, thick = r['length'], r['inner_d']/2, r['thick']
    faces = [{'surface_type':'cylinder','cylinder':{'axis':[1,0,0],'origin':[0,0,0],'radius':a}} for a in (inner,inner+thick)]
    faces += [{'surface_type':'plane','plane_normal':[sign,0,0],'centroid':[x,0,0]} for x,sign in ((0,-1),(length,1))]
    return {'bodies':[{'closed':True,'bbox':{'min':[0,-inner-thick,-inner-thick],'max':[length,inner+thick,inner+thick]}}]},faces


def failures(code, result):
    return {r[1] for r in CHECK.evaluate(GEN.parse(code),*result).rows if not r[0]}


class Thus(unittest.TestCase):
    def test_printed_unshrunk_columns(self):
        self.assertEqual([(r['inner_d'],r['thick'],r['length']) for r in CAT.SIZES.values()],[(.8,.1,20),(1.4,.1,20),(1.9,.1,20),(2.3,.1,20)])
        self.assertEqual([r['recovered_max'] for r in CAT.SIZES.values()],[.4,.5,.75,1])
        for r in CAT.SIZES.values():
            self.assertEqual((r['inner_tolerance'],r['recovered_wall_min']),(.25,.25))

    def test_every_sample_and_refusal_in_both_readers(self):
        for line in GEN.codes():
            with self.subTest(code=line.code):
                reply = READER.parse(line.code)
                if line.valid:
                    part = GEN.parse(line.code)
                    self.assertEqual(reply[0]['configuration'],part.key)
                    self.assertEqual(failures(line.code,measured(line.code)),set())
                else:
                    with self.assertRaises(ValueError) as caught:
                        GEN.parse(line.code)
                    if reply:
                        self.assertEqual(reply[1],str(caught.exception))

    def test_wrong_length_wall_and_bore_fail(self):
        code = 'THUS1.0'
        good = measured(code)
        cases = []
        wrong = copy.deepcopy(good); wrong[0]['bodies'][0]['bbox']['max'][0] = 200; cases.append((wrong,'Length, axial end to axial end'))
        wrong = copy.deepcopy(good); wrong[1][1]['cylinder']['radius'] += .02; cases.append((wrong,'Thickness, unshrunk wall'))
        wrong = copy.deepcopy(good)
        for f in wrong[1][:2]: f['cylinder']['radius'] -= .2
        cases.append((wrong,'Inner Dia., unshrunk bore'))
        for wrong,label in cases: self.assertIn(label,failures(code,wrong))

    def test_recovered_dimensions_are_never_pass_rows(self):
        rows = CHECK.evaluate(GEN.parse('THUS1.0'),*measured('THUS1.0')).rows
        self.assertEqual(next(r[0] for r in rows if r[1]=='after-shrinking limits'),'GAP')

    def test_nonplanar_end_cannot_count_as_a_flat(self):
        got = measured('THUS1.0'); got[1][2]['surface_type']='cone'
        self.assertIn('two annular end faces',failures('THUS1.0',got))

    def test_recipe_static_and_parameters(self):
        pkg = GEN.dir/'parametric/thus-unshrunk-tube'
        self.assertEqual(recipe_static.check(pkg),[])
        cmds = json.loads((pkg/'thus-unshrunk-tube.recipe.json').read_text())['commands']
        rows = {c['params']['name']:c['params']['values'] for c in cmds if c['command']=='config.row'}
        self.assertEqual(set(rows),set(CAT.SIZES))
        for k,r in CAT.SIZES.items():
            for col in ('inner_d','thick','length'): self.assertEqual(float(rows[k]['param:'+col]),r[col])
        self.assertEqual(cmds[-1],{'command':'config.activate','params':{'row':'2.0'}})

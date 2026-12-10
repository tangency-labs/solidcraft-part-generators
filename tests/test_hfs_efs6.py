"""EFS6 catalogue grammar, section recipes and tapping without SolidCraft."""
import json
import math
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/misumi/hfs/extrusion'
sys.path[:0] = [str(ROOT), str(GEN)]
with patch.dict(sys.modules, {'pypdf': types.SimpleNamespace(PdfReader=None), 'pypdf.generic': types.SimpleNamespace(ContentStream=None)}):
    from src import ext, profiles as pr, proof, free
from src.recipe8 import emit_loop
from runtime.table import read_csv

SIZES = {'3030':1,'3060':2,'3090':3,'30120':4,'30300':10,'606030':3}

class EFS6(unittest.TestCase):
    def test_codes_lengths_finishes_and_tapping(self):
        for size,count in SIZES.items():
            for typ in ['EFS6'] + (['EFSB6'] if size in ('3030','3060','3090','30120') else []):
                for length in ('50','497.5','4000'):
                    e = ext.parse(f'{typ}-{size}-{length}')
                    self.assertEqual(e.profile,'E'+size)
                    self.assertEqual(e.material,'A6N01SS-T5')
                e=ext.parse(f'{typ}-{size}-500-TPW')
                self.assertEqual(e.spec.tap,('M8',24.))
                self.assertEqual(len(pr.tap_bores(e.spec)),count)
                self.assertEqual(ext.parse(f'K{typ}-{size}-4000').length,4000)
                with self.assertRaises(ext.CodeError):ext.parse(f'K{typ}-{size}-1000')
        for typ in ('NEFS6','NEFSB6','GFS6','HFSL6','EFSF6'):
            with self.assertRaises(ext.NotModelled):ext.parse(f'{typ}-3030-500')
        for size in ('6060','6090','60120','5050','50100','100100'):
            with self.assertRaises(ext.CodeError):ext.parse(f'EFS6-{size}-500')
        for size in ('30300','606030'):
            with self.assertRaises(ext.CodeError):ext.parse(f'EFSB6-{size}-500')

    def test_committed_sketches_and_conflicts(self):
        recipe=json.loads((GEN/'parametric/hfs-other-shapes/hfs-other-shapes.recipe.json').read_text())['commands']
        from runtime.proof.section import _circle
        for size in SIZES:
            key='E'+size;p=pr.P[key]
            self.assertIn(key,proof.DRAWINGS)
            start=next(i for i,c in enumerate(recipe) if c['command']=='sketch.create' and c['params']['name']=='Profile'+key)
            end=next(i for i in range(start+1,len(recipe)) if recipe[i]['command']=='sketch.finish')
            expected=[];nl=na=0;area=0.;refs={};li=ai=0;offset=0
            for name,lp in pr.free_of(p).loops.items():
                commands,nl,na=emit_loop(lp,nl,na);expected.extend(commands)
                # Reconstruct from the committed command points, including endpoint references.
                cmds=recipe[start+1+offset:start+1+offset+len(commands)];offset+=len(commands);rebuilt=[]
                point=lambda v: refs[v] if isinstance(v,str) else tuple(v)
                for cmd in cmds:
                    v=cmd['params']
                    if cmd['command']=='sketch.line':
                        a,b=map(point,v['points']);rebuilt.append(('L',a,b));li+=1;ref=f'l{li}'
                    else:
                        a,m,b=map(point,(v['start'],v['through'],v['end']));c,r=_circle(a,m,b)
                        angles=[math.atan2(q[1]-c[1],q[0]-c[0]) for q in (a,m,b)];sw=(angles[2]-angles[0])%math.tau
                        if (angles[1]-angles[0])%math.tau>sw:sw-=math.tau
                        rebuilt.append(('A',c,r,angles[0],sw));ai+=1;ref=f'a{ai}'
                    refs[ref+'.start']=a;refs[ref+'.end']=b
                area+=(1 if name=='outer' else -1)*free.props(rebuilt)[0]
            self.assertEqual(recipe[start+1:end],expected)
            # All reconstructed arc radii must be named, and counts must match the section.
            named={round(float(r['value']),3) for r in read_csv(GEN/'data/series-common.csv') if not r['fills']}
            named.update((p.corner_r,p.slot.tip_r))
            self.assertTrue(set(pr.free_arc_counts(p)) <= named)
            self.assertIn(key,proof.CONFLICT_SWEEP)
            self.assertEqual(pr.free_arc_counts(p),proof.EFS6_SECTION[key]['radii'])
            self.assertAlmostEqual(area,proof.EFS6_SECTION[key]['area'],delta=.001)
            self.assertAlmostEqual(area,pr.expected_area(p),delta=.001)
            self.assertEqual(abs(area-p.published_area)>max(.5,p.published_area*.003),(key,'area') in pr.CONFLICTS)
            for lp in pr.free_of(p).loops.values():
                for a,b in zip(lp,lp[1:]+lp[:1]):
                    end=a[2] if a[0]=='L' else free._arc_pt(a,1)
                    start=b[1] if b[0]=='L' else free._arc_pt(b,0)
                    self.assertLess(math.dist(end,start),1e-4)

    def test_thread_picks_are_on_core_cylinders(self):
        recipe=json.loads((GEN/'parametric/hfs-other-shapes/hfs-other-shapes.recipe.json').read_text())['commands']
        for size in SIZES:
            key='E'+size
            arcs=[z for lp in pr.free_of(pr.P[key]).loops.values() for z in lp if z[0]=='A' and abs(z[2]-3.4)<1e-8]
            threads=[c['params'] for c in recipe if c['command']=='solid.thread' and c['params']['name'].split('_')[0][4:]==key]
            self.assertTrue(threads)
            for t in threads:
                self.assertTrue(t['single_face_selection'])
                self.assertEqual(len(t['faces']),1)
                x,y,z=t['faces'][0]['point']
                def on_arc(a):
                    angle=math.atan2(z-a[1][1],y-a[1][0])
                    delta=(angle-a[3])%math.tau if a[4]>0 else (a[3]-angle)%math.tau
                    return abs(math.hypot(y-a[1][0],z-a[1][1])-a[2])<1e-7 and delta<abs(a[4])+1e-8
                self.assertTrue(any(on_arc(a) for a in arcs),t['name'])

    def test_pooled_density_does_not_leave_hfs6_mass_failures(self):
        self.assertEqual(pr.density('A6N01SS-T5').value,2.703)
        for key,p in pr.P.items():
            if p.series!=6 or key.startswith('E'):
                continue
            mass=pr.expected_area(p)*pr.density('A6N01SS-T5').value/1000
            if abs(mass-p.published_mass)>pr.MASS_HALF[key]:
                self.assertTrue(pr.mass_conflict(key,'A6N01SS-T5'),key)

    def test_version_lower_bound(self):
        import tomllib
        version=tomllib.loads((GEN/'generator.toml').read_text())['version']
        self.assertGreaterEqual(tuple(map(int,version.split('.'))),(0,16,0))

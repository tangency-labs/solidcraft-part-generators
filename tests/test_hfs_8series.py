"""Offline catalogue, parsing, tapping and recipe coverage of standard slot-10 HFS8."""
import json
import math
import pathlib
import sys
import types
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parent.parent
GEN = ROOT / 'vendors/misumi/hfs/extrusion'
sys.path[:0] = [str(ROOT), str(GEN)]
with patch.dict(sys.modules, {'pypdf': types.SimpleNamespace(PdfReader=None),
                              'pypdf.generic': types.SimpleNamespace(ContentStream=None)}):
    from src import ext, profiles as pr, proof

# Independent transcription of the supplied printed product tables.
PRINTED = {'4040': (640, 104000, 104000, 1.73, 'M12', 36, 1),
           '4080': (1109, 198000, 719000, 3.0, 'M12', 36, 2),
           '8080': (1691, 1291000, 1291000, 4.57, 'M8', 24, 4),
           '40160': (2049, 386000, 4980000, 5.54, 'M12', 36, 4),
           '80160': (3891, 2950000, 10010000, 10.51, 'M8', 24, 4),
           '808040': (1550, 942000, 942000, 4.19, 'M12', 36, 3)}


class Standard8(unittest.TestCase):
    def test_every_new_sample_parses_or_is_refused(self):
        for line in (GEN / 'codes.txt').read_text().splitlines():
            code = line.split('#')[0].strip()
            if not code or '8-' not in code:
                continue
            with self.subTest(code=code):
                if code.startswith('!'):
                    with self.assertRaises(ValueError):
                        ext.parse(code[1:])
                else:
                    self.assertEqual(ext.parse(code).spec.series, 8)

    def test_printed_tables_and_declared_gaps(self):
        for size, (area, ix, iy, mass, *_rest) in PRINTED.items():
            sp = ext.parse(f'HFS8-{size}-500').spec
            with self.subTest(size=size):
                self.assertEqual((sp.published_area, *sp.published_i, sp.published_mass),
                                 (area, ix, iy, mass))
                ours, _, x, y, _ = pr.free_section(sp)
                self.assertTrue(math.isfinite(ours) and ours > 0)
                # Every printed-rounding gap remains visible, never counted as a match.
                self.assertIn((sp.key, 'area'), pr.CONFLICTS)
                self.assertGreater(abs(ours - area), .5)
                independent = proof.independent(f"HFS8-{size}-500",
                                                {"area": ours, "Iu": x, "Iv": y}, {"spec_rows": []})
                self.assertAlmostEqual(independent[0]["tol_pct"] * area / 100, .5)
                for label, got, want, unit in zip(('smaller', 'larger'), sorted((x, y)),
                                                  sorted((ix, iy)), pr.MOMENT_UNIT[sp.key]):
                    if abs(got - want) > unit / 2:
                        self.assertTrue(pr.moment_conflict(sp.key, label))

    def test_tapping_and_material(self):
        for size, (*_totals, thread, depth, count) in PRINTED.items():
            e = ext.parse(f'HFS8-{size}-500-TPW')
            self.assertEqual((e.spec.tap, len(e.spec.tapped)), ((thread, depth), count))
            self.assertEqual(e.end_tap, 'LR')
            self.assertEqual(e.material, 'A6N01SS-T5')
        self.assertEqual(pr.density('A6N01SS-T5').value, 2.704)
        self.assertTrue(set('8'+s for s in PRINTED) <= set(pr.density('A6N01SS-T5').left_out))

    def test_shared_slot_and_distinct_5_series_keys(self):
        for size in PRINTED:
            sp = ext.parse(f'HFS8-{size}-500').spec
            self.assertEqual((sp.slot.mouth, sp.slot.lip, sp.core, sp.corner_r), (10, 5.5, 15, 3))
        self.assertEqual(ext.parse('HFS5-4040-500').spec.series, 5)
        self.assertEqual(ext.parse('HFS5-4080-500').spec.series, 5)
        self.assertEqual(pr.shared_mismatches(8), [])

    def test_refused_sections_and_unsold_finishes(self):
        for typ in sorted(t for t in ext.OTHER_TYPES if t.endswith('8')):
            with self.subTest(typ=typ), self.assertRaises(ext.NotModelled):
                ext.parse(f'{typ}-4040-500')
        for code in ('HFS8-40120-500', 'HFSB8-40160-500', 'CAF8-80160-500',
                     'HFSY8-4080-500', 'KHFS8-8080-1000', 'HFS8-4040-50-TPW'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                ext.parse(code)

    def test_drawings_and_recipe_coverage(self):
        recipe = json.loads((GEN / 'parametric/hfs-other-shapes/hfs-other-shapes.recipe.json').read_text())['commands']
        rows = {c['params']['name'] for c in recipe if c['command'] == 'config.row'}
        for size in PRINTED:
            e = ext.parse(f'HFS8-{size}-500')
            self.assertIn(e.profile, rows)
            drawing = proof.drawing(e.code)
            self.assertIn('/2014/p2_', drawing['url'])
            self.assertEqual(drawing['stroke_pt'], .567)
        import tomllib
        version = tomllib.loads((GEN / 'generator.toml').read_text())['version']
        self.assertGreaterEqual(tuple(map(int, version.split('.'))), (0, 15, 0))

class SymmetricSections(unittest.TestCase):
    def test_named_radii_and_closed_chains(self):
        from src import free
        for size in PRINTED:
            p = pr.P['8'+size]
            allowed = {.3, .4, .5, 1., 2., 3., 3.4, 5.25, 6.}
            for lp in pr.free_of(p).loops.values():
                for i, s in enumerate(lp):
                    if s[0] == 'A':
                        self.assertIn(s[2], allowed)
                    end = s[2] if s[0] == 'L' else free._arc_pt(s, 1)
                    nxt = lp[(i+1) % len(lp)]
                    start = nxt[1] if nxt[0] == 'L' else free._arc_pt(nxt, 0)
                    self.assertLess(math.dist(end, start), 1e-10)

    def test_emitted_loops_integrate_to_the_section(self):
        from src import free
        from src.recipe8 import emit_loop
        from runtime.proof.section import _circle
        # Reconstruct the curves from emitted three-point arcs, resolving references
        # exactly as the sketch does. This also catches endpoint rounding and gaps.
        for size in PRINTED:
            p = pr.P['8'+size]; total = 0.
            recipe = json.loads((GEN / 'parametric/hfs-other-shapes/hfs-other-shapes.recipe.json').read_text())['commands']
            start = next(i for i,c in enumerate(recipe) if c['command']=='sketch.create' and c['params']['name']=='Profile'+p.key)
            end = next(i for i in range(start+1,len(recipe)) if recipe[i]['command']=='sketch.finish')
            expected = []; nl = na = 0
            for lp in list(pr.free_of(p).loops.values()) + [[('A',(x,y),d/2,0.,math.tau)] for x,y,d in p.bores]:
                commands,nl,na = emit_loop(lp,nl,na); expected.extend(commands)
            self.assertEqual(recipe[start+1:end],expected)
            for name, lp in pr.free_of(p).loops.items():
                cmds, _, _ = emit_loop(lp); refs = {}; nl = na = 0; rebuilt = []
                def point(v): return refs[v] if isinstance(v, str) else tuple(v)
                for cmd in cmds:
                    v = cmd['params']
                    if cmd['command'] == 'sketch.circle.center':
                        rebuilt.append(('A', tuple(v['center']), v['diameter']/2, 0., math.tau)); continue
                    if cmd['command'] == 'sketch.line':
                        a,b=map(point,v['points']); rebuilt.append(('L',a,b)); nl+=1; ref=f'l{nl}'
                    else:
                        a,m,b=map(point,(v['start'],v['through'],v['end']))
                        c,r=_circle(a,m,b)
                        angles=[math.atan2(q[1]-c[1],q[0]-c[0]) for q in (a,m,b)]
                        sw=(angles[2]-angles[0])%math.tau
                        if (angles[1]-angles[0])%math.tau>sw:sw-=math.tau
                        rebuilt.append(('A',c,r,angles[0],sw)); na+=1; ref=f'a{na}'
                    refs[ref+'.start']=a; refs[ref+'.end']=b
                total += (1 if name=='outer' else -1)*free.props(rebuilt)[0]
            total -= sum(math.pi*d*d/4 for x,y,d in p.bores)
            self.assertAlmostEqual(total,pr.free_section(p)[0],delta=.001)

    def test_each_tapped_lobed_bore_has_four_recognisable_walls(self):
        from src.recipe8 import emit_loop
        from runtime.proof.section import _circle
        from runtime.check import cyl_groups
        for size in ('4040','4080','40160','808040'):
            p=pr.P['8'+size]
            for b in pr.tap_bores(p):
                self.assertEqual(pr.tap_arcs(p,b),pr.tap_arcs(pr.P['2525'],pr.P['2525'].bores[0]))
                walls=[s for lp in pr.free_of(p).loops.values() for s in lp
                       if s[0]=='A' and math.dist(s[1],b[:2])<1e-10 and abs(s[2]-b[2]/2)<1e-10]
                faces=[]
                for s in walls:
                    from src.free import _arc_pt
                    c,r=_circle(*[_arc_pt(s,t) for t in (0,.5,1)])
                    faces.append({'cylinder':dict(radius=r,origin=[0,*c],axis=[1,0,0])})
                self.assertEqual(len(cyl_groups(faces)[round(b[2]/2,3)]),4)

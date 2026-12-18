"""US HNTA availability, seating and fillet feasibility without PDF dependencies."""
import importlib
import math
import unittest

n = importlib.import_module('vendors.misumi.hnt.nut.src.hnta')
t = importlib.import_module('vendors.misumi.hnt.nut.src.tables')


class HNTA(unittest.TestCase):
    def test_sold_codes_and_refusals(self):
        from runtime.fieldtemplate import load
        pkg = n.DATA.parent/'parametric'
        readers = [load(pkg/d) for d in ('hnt-nut', 'hnta-nut')]
        for typ, r in n.TYPES.items():
            sold = n.SIZES[r['size']]['threads'].split('|') if typ.startswith(('HNTA5', 'HNTA6', 'HNTA8', 'HNTASN5', 'HNTASN6', 'PACK-')) else [r['size']]
            for m in range(1, 13):
                code = typ+'-'+str(m)
                if str(m) in sold:
                    self.assertEqual(n.parse(code).m, m)
                    accepted = 0
                    for reader in readers:
                        try:
                            matched = reader.match(code)
                            if matched:
                                accepted += 1
                        except ValueError:
                            pass
                    self.assertEqual(accepted, 1)
                else:
                    with self.assertRaisesRegex(ValueError, n.REFUSAL.replace('(', r'\(').replace(')', r'\)')):
                        n.parse(code)
            with self.assertRaises(ValueError):
                n.parse(typ)

    def test_shared_values_and_clearance(self):
        rows = t.tables('hnta-nut')['series.csv']
        for s, spec in n.SIZES.items():
            shared = n.series_values(s)
            self.assertFalse(set(spec) & set(shared))
            self.assertLess(float(spec['neck']), shared['mouth'])
            self.assertLess(float(spec['width']), shared['cavity'])
            self.assertLessEqual(float(spec['thickness']), shared['depth'])
            self.assertEqual(next(r[1:] for r in rows[1:] if r[0] == s), [shared[k] for k in rows[0][1:]])

    def test_all_adjacent_rounds_fit(self):
        for s, row in n.SIZES.items():
            v = {k: float(row[k]) for k in ('width', 'neck', 'shoulder', 'thickness')}
            v.update({r['name']: float(r['value']) for r in n.read(n.DATA/'hnta-outline.csv') if r['size'] == s})
            w,nk,h,tb,b,e = [v[k] for k in ('width','neck','shoulder','thickness','bottom_half','bevel_inset')]
            pts=[(-b,0),(-w/2,h-e),(-w/2,h),(-nk/2,h),(-nk/2,tb),(nk/2,tb),(nk/2,h),(w/2,h),(w/2,h-e),(b,0)]
            rs=[v[k+'_round'] if k else 0 for k in ('back','crest','tip',None,'tip','tip',None,'tip','crest','back')]
            tangents=[]
            for i,p in enumerate(pts):
                a=tuple(x-y for x,y in zip(pts[i-1],p));b=tuple(x-y for x,y in zip(pts[(i+1)%len(pts)],p))
                angle=math.acos(sum(x*y for x,y in zip(a,b))/math.hypot(*a)/math.hypot(*b))
                tangents.append(rs[i]/math.tan(angle/2))
            for i,p in enumerate(pts):
                j=(i+1)%len(pts)
                self.assertLess(tangents[i]+tangents[j],math.dist(p,pts[j]), (s,i))

    def test_hnta_measures_through_the_entry_module(self):
        # runtime.model.spec_check renames the inserted body by patching run_measure on the entry module (src/check.py);
        # the HNTA checker must measure through it, or the renamed body is never found.
        from unittest import mock
        entry = importlib.import_module('vendors.misumi.hnt.nut.src.check')
        hc = importlib.import_module('vendors.misumi.hnt.nut.src.hnta_check')

        class Seen(Exception):
            pass

        def fake(design, commands, out, name):
            raise Seen(name)
        with mock.patch.object(entry, 'run_measure', fake):
            with self.assertRaises(Seen) as got:
                hc.check(n.parse('HNTA6-6'), 'design.sc', 'out')
        self.assertEqual(str(got.exception), 'hnta-nut')

    def test_shoulder_is_the_plane_separation_not_the_diagonal(self):
        hc = importlib.import_module('vendors.misumi.hnt.nut.src.hnta_check')
        face = {'planar': True, 'type': 'face'}
        # CI's reply for HNTA6-6: bottom flat and shoulder do not overlap along Z, so the minimum distance is diagonal.
        reply = {'angle_deg': 180.0, 'delta': [0.0, 0.769803473087491, 5.5], 'distance_mm': 5.553611202377923,
                 'items': [face, face]}
        self.assertAlmostEqual(hc.plane_gap(reply, 2), 5.5)
        self.assertIsNone(hc.plane_gap(dict(reply, angle_deg=90.0), 2))
        self.assertIsNone(hc.plane_gap(dict(reply, items=[face, {'planar': False}]), 2))
        self.assertIsNone(hc.plane_gap({'error': 'no face'}, 2))

    def test_proof_import_needs_no_pypdf(self):
        import sys
        from unittest.mock import patch
        with patch.dict(sys.modules, {'pypdf': None}):
            proof = importlib.import_module('vendors.misumi.hnt.nut.src.proof')
            self.assertEqual(proof.drawing('HNTA8-8')['at'], 0)

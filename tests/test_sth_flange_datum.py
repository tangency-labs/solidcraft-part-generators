"""Printed H must be centered on the shaft, not merely have the right span."""
import importlib
import unittest

support = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.support')
check = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.check')


class FlangeDatum(unittest.TestCase):
    def test_translated_envelopes_fail_for_every_family_and_size(self):
        for availability in (support.AVAILABILITY, support.THICK_AVAILABILITY,
                             support.SQUARE_AVAILABILITY, support.THICK_SQUARE_AVAILABILITY):
            for typ, sizes in availability.items():
                for size in sizes:
                    if typ in (support.THICK_TYPES | support.THICK_SQUARE_TYPES) and size in ('10', '12', '13'):
                        continue
                    part = support.parse(typ+size)
                    half = float(part.spec['flange_d'])/2
                    for axis in (1, 2):
                        for shift in (0, -.1, .1):
                            lo, hi = [0, -half, -half], [24, half, half]
                            lo[axis] += shift
                            hi[axis] += shift
                            measurement = dict(bodies=[dict(closed=True, bbox=dict(min=lo, max=hi))])
                            rows = check.evaluate(part, measurement, []).rows
                            datum = [r for r in rows if 'from shaft axis' in r[1]]
                            with self.subTest(code=part.code, axis=axis, shift=shift):
                                self.assertEqual(len(datum), 4)
                                self.assertEqual(sum(r[0] is False for r in datum), 0 if shift == 0 else 2)
                                self.assertTrue(all(r[5] == part.spec['source']+' p.'+part.spec['page'] for r in datum))
                                spans = [r for r in rows if r[1].startswith('flange diameter')]
                                self.assertTrue(all(r[0] is True for r in spans))

    def test_missing_envelope_never_becomes_a_datum_pass(self):
        rows = check.evaluate(support.parse('STHRB12'), {}, []).rows
        datum = [r for r in rows if 'from shaft axis' in r[1]]
        self.assertEqual(len(datum), 4)
        self.assertTrue(all(r[0] is False for r in datum))

"""Catalogue range and refusal coverage for the incomplete straight-bushing draft."""
import unittest
from runtime import registry


class LinearBushingDraft(unittest.TestCase):
    def test_sample_codes_and_sizes(self):
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        hook = gen.module('bushing')
        for line in (gen.dir / 'codes.txt').read_text().splitlines():
            if line.startswith('!'):
                with self.assertRaises(ValueError, msg=line):
                    hook.parse(line[1:])
            else:
                part = hook.parse(line)
                self.assertGreater(float(part.spec['outer_d']), float(part.spec['shaft_d']))

    def test_economy_refusal(self):
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        for code in ('E-LB12DUU', 'C-LBF20UU'):
            with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
                gen.module('bushing').parse(code)


class LinearBushingCheck(unittest.TestCase):
    def measure(self, code='LMU12', bore=6, split=False, eccentric=False):
        from unittest.mock import patch
        gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        part = gen.module('bushing').parse(code)
        spec = part.spec
        outer = float(spec['outer_d']) / 2
        faces = [dict(cylinder=dict(radius=outer, axis=[1, 0, 0], origin=[0, 0, 0]))]
        if bore is not None:
            faces.append(dict(cylinder=dict(radius=bore, axis=[1, 0, 0],
                                           origin=[0, 1 if eccentric else 0, 0])))
            if split:
                faces.append(dict(cylinder=dict(radius=bore, axis=[-1, 0, 0], origin=[7, 0, 0])))
        result = [dict(bodies=[dict(closed=True, volume_mm3=100,
                       bbox=dict(min=[0, -outer, -outer],
                                 max=[float(spec['length']), outer, outer]))]), dict(faces=faces)]
        checker = gen.module('check')
        with patch.object(checker, 'run_measure', return_value=result):
            return checker.check(part, None, None).rows

    def test_bore_ignores_outer_and_groups_split_surfaces(self):
        for split in (False, True):
            rows = self.measure(split=split)
            self.assertTrue(next(r[0] for r in rows if r[1] == 'shaft bore'))
            self.assertFalse(any(r[0] is False for r in rows))

    def test_wrong_missing_and_eccentric_bores_fail(self):
        for args in (dict(bore=6.2), dict(bore=None), dict(eccentric=True)):
            rows = self.measure(**args)
            self.assertFalse(next(r[0] for r in rows if r[1] == 'shaft bore'))

    def test_omissions_are_gaps_without_invented_measurements(self):
        gaps = [r for r in self.measure() if r[0] == 'GAP']
        self.assertEqual({r[1] for r in gaps},
                         {'groove_span', 'groove_w', 'groove_d', 'end_r', 'mass_g'})
        self.assertTrue(all(r[3] == '-' for r in gaps))

    def test_absent_grooves_have_no_dimension_rows(self):
        rows = self.measure(code='LMU3', bore=1.5)
        self.assertFalse(any(r[1].startswith('groove_') for r in rows))

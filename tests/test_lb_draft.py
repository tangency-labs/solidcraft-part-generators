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

"""Protection checks must not reuse the table driving recipe lengths."""
import unittest
from unittest.mock import patch

from vendors.hiwin.qe.guideway.src import check
from vendors.hiwin.qe.guideway.src.guideway import BLOCKS, PROTECTION, parse


class IndependentProtection(unittest.TestCase):
    def test_every_printed_protection_pair_has_independent_rows(self):
        self.assertEqual(len(check.PROTECTION_SPEC), 80)
        self.assertEqual(len({(r['model'], r['protection'], r['dimension'])
                              for r in check.PROTECTION_SPEC}), 80)
        for model in BLOCKS:
            for protection in ('SS', 'ZZ', 'DD', 'KK'):
                suffix = '' if protection == 'SS' else '+' + protection
                for tail in ('ZAP', '2R1000ZAP'):
                    part = parse(model + tail + suffix)
                    key = 'QE' + part.size + model[-2] + ':' + protection
                    with self.subTest(code=part.code):
                        before = list(check.spec_rows(part))
                        expected = next(float(r['value']) for r in before
                                        if r['dimension'] == 'L_max')
                        with patch.dict(PROTECTION[key], L='999', L_max='999',
                                        source='BROKEN', page='0'):
                            self.assertEqual(list(check.spec_rows(part)), before)
                            rows = {r[1]: r for r in check.evaluate(
                                part, {'L_max': expected}).rows}
                            self.assertIs(rows['L_max'][0], True)
                            wrong = {r[1]: r for r in check.evaluate(
                                part, {'L_max': 999}).rows}
                            self.assertIs(wrong['L_max'][0], False)
                        self.assertEqual(rows['L'][0], 'GAP')
                        self.assertEqual(rows['L_max'][5], 'S114 p.114')

    def test_rail_does_not_acquire_block_protection_dimensions(self):
        labels = {r['dimension'] for r in check.spec_rows(rail_component('QER15R1000P'))}
        self.assertTrue(labels.isdisjoint(('L', 'L_max')))

def rail_component(code):
    """Synthetic rail component for probe tests; never an accepted ordering code."""
    from dataclasses import replace
    import re
    from vendors.hiwin.qe.guideway.src.guideway import parse
    size, mount, length, suffix = re.fullmatch(r'(?:EG|QE)R(\d{2})([RU])(\d+)(.*)', code).groups()
    assembly = parse(f'QEH{size}CA1{mount}{length}ZA{suffix}')
    return replace(assembly, kind='rail', block=None, count=0, preload='NONE')

"""US stock boundaries and Economy refusals, independent of SolidCraft."""
from math import pi
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'vendors/misumi/sfj/shaft/src'
spec = importlib.util.spec_from_file_location('sfj_test', SRC / '__init__.py', submodule_search_locations=[str(SRC)])
package = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = package
spec.loader.exec_module(package)
from sfj_test.shaft import parse, SIZES, TYPES, REFUSALS, STOCK, FLATS, UNMODELLED
from sfj_test.check import evaluate


class ShaftTests(unittest.TestCase):
    def test_published_unmodelled_types(self):
        for typ, row in UNMODELLED.items():
            with self.subTest(typ=typ), self.assertRaisesRegex(ValueError, 'valid type, not modelled'):
                parse(f'{typ}12-100-M4')
            self.assertIn(row['page'], {'202', '204', '206', '208', '210', '248', '252'})
        for reader in (SRC.parent / 'parametric').glob('*/generator.rhai'):
            self.assertIn('table("unmodelled", typ, "source")', reader.read_text())
        with self.assertRaisesRegex(ValueError, 'type not listed'):
            parse('UNKNOWN12-100')

    def test_every_size_and_finish_boundaries(self):
        for typ in TYPES.keys() - {'RSFJ', 'ZSFJ'}:
            for size, row in SIZES.items():
                for length in (row['l_min'], row['l_max']):
                    with self.subTest(typ=typ, size=size, length=length):
                        self.assertEqual(parse(f'{typ}{size}-{length}').size, size)
                for length in (float(row['l_min'])-1, float(row['l_max'])+1):
                    with self.assertRaisesRegex(ValueError, 'range'):
                        parse(f'{typ}{size}-{length}')

    def test_special_stock_tables(self):
        for key, row in STOCK.items():
            typ = 'RSFJ' if key.startswith('R') else 'ZSFJ'
            size = key[len(typ):]
            lengths = (row['l_min'], row['l_max'])
            if typ == 'ZSFJ':
                lengths = row['fixed_lengths'].split('|')
            for length in lengths:
                part = parse(f'{key}-{length}')
                self.assertEqual(part.spec['l_max'], row['l_max'])
                self.assertEqual(part.spec['g6_lower'], SIZES[size]['g6_lower'])
            for length in (int(row['l_min'])-1, int(row['l_max'])+1):
                with self.assertRaises(ValueError):
                    parse(f'{key}-{length}')
            if typ == 'RSFJ':
                self.assertTrue(parse(f'{key}-{row["l_min"]}.1-LKC').precision)
        for code in ('RSFJ35-100', 'RSFJ40-100', 'RSFJ50-100',
                     'RSFJ6-19', 'RSFJ6-501', 'ZSFJ6-100',
                     'ZSFJ12-200', 'ZSFJ10-100-LKC'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                parse(code)

    def test_economy_refusal_and_suggestions(self):
        for code, row in REFUSALS.items():
            with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US') as got:
                parse(code)
            if row['standard'] != 'NONE':
                self.assertIn(row['standard'], str(got.exception))
        with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
            parse('C-PSFJ6-20')

    def test_options_and_increments(self):
        self.assertEqual(parse('SSFJ10-123.4-LKC').length, 123.4)
        for code in ('SFJ6-20.1', 'SFJ6-20.01-LKC', 'SFJ6-20-SC13', 'SFJ6-20-LKC-LKC'):
            with self.assertRaises(ValueError):
                parse(code)
        with self.assertRaisesRegex(ValueError, 'valid type, not modelled'):
            parse('PSFJT12-60-M6')

    def test_checker_detects_wrong_envelope(self):
        part = parse('SFJ6-20-LKC')
        good = {'bodies': [{'closed': True, 'volume_mm3': pi*3**2*20, 'bbox': {'min': [0,-3,-3], 'max': [20,3,3]}}]}
        self.assertTrue(all(r[0] for r in evaluate(part, good).rows))
        good['bodies'][0]['bbox']['max'][1] = 4
        self.assertTrue(any(r[0] is False for r in evaluate(part, good).rows))
        self.assertTrue(any(r[0] is False for r in evaluate(part, {}).rows))

    def test_checker_rejects_box_and_displaced_stock(self):
        part = parse('SFJ6-20')
        body = {'closed': True, 'volume_mm3': 6*6*20,
                'bbox': {'min': [0,-3,-3], 'max': [20,3,3]}}
        rows = evaluate(part, {'bodies': [body]}).rows
        self.assertTrue(any(r[0] is False and 'volume' in r[1] for r in rows))
        body['volume_mm3'] = pi*3**2*20
        body['bbox'] = {'min': [1,-3,-3], 'max': [21,3,3]}
        rows = evaluate(part, {'bodies': [body]}).rows
        self.assertTrue(any(r[0] is False and 'datum X' in r[1] for r in rows))

    def test_nominal_tolerances_are_gaps(self):
        part = parse('SFJ6-20')
        body = {'closed': True, 'volume_mm3': pi*3**2*20,
                'bbox': {'min': [0,-3,-3], 'max': [20,3,3]}}
        limits = [r for r in evaluate(part, {'bodies': [body]}).rows
                  if 'limit' in r[1]]
        self.assertEqual(len(limits), 2)
        self.assertTrue(all(r[0] == 'GAP' for r in limits))

    def test_lkc_tolerance_boundaries(self):
        for length, tolerance in ((199.9, .03), (200, .05),
                                  (499.9, .05), (500, .1)):
            part = parse(f'SFJ10-{length}-LKC')
            body = {'closed': True, 'volume_mm3': pi*5**2*length,
                    'bbox': {'min': [0,-5,-5], 'max': [length,5,5]}}
            row = next(r for r in evaluate(part, {'bodies': [body]}).rows
                       if r[1] == 'L (LKC)')
            self.assertEqual(row[4], f'+-{tolerance:g}')

    def test_proof_import_without_pypdf(self):
        # Whole import is under the stub: no hidden dependency on proof packages.
        from unittest.mock import patch
        with patch.dict(sys.modules, {'pypdf': None}):
            from sfj_test import proof
            self.assertEqual(proof.DRAWINGS, {})


class WrenchFlatTests(unittest.TestCase):
    def test_all_printed_sizes_and_sc_endpoints(self):
        for size, flat in FLATS.items():
            ell = int(flat['flat_length'])
            for at in (0, 100-ell):
                self.assertEqual(parse(f'SFJ{size}-100-SC{at}').flat_at, at)
            with self.assertRaisesRegex(ValueError, r'SC \+ l1'):
                parse(f'SFJ{size}-100-SC{101-ell}')
            self.assertTrue(parse(f'SFJ{size}-100.1-SC0-LKC').precision)

    def test_wsc_source_conflict_is_explicit(self):
        for code in ('SFJ6-100-WSC12-X8', 'PSFJ20-300-LKC-WSC12-X8',
                     'RSFJ30-100-X8-WSC12'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'CONFLICT: US p.203'):
                parse(code)
        for reader in (SRC.parent / 'parametric').glob('*/generator.rhai'):
            self.assertIn('CONFLICT: US p.203', reader.read_text())

    def test_invalid_sc_grammar(self):
        for code in ('SFJ3-100-SC0', 'SFJ6-20-SC-1', 'SFJ6-20-SC1.5',
                     'SFJ6-20-SC0-SC1', 'SFJ6-20-SC0-LKC-LKC',
                     'ZSFJ10-100-SC0'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                parse(code)

    def test_flat_width_and_removed_volume(self):
        from math import acos, sqrt
        for size, flat in FLATS.items():
            part = parse(f'SFJ{size}-100-SC5')
            radius, half = int(size)/2, float(flat['width'])/2
            segment = radius**2*acos(half/radius)-half*sqrt(radius**2-half**2)
            volume = pi*radius**2*100-2*segment*float(flat['flat_length'])
            body = {'closed': True, 'volume_mm3': volume,
                    'bbox': {'min': [0,-radius,-radius], 'max': [100,radius,radius]}}
            rows = evaluate(part, {'bodies': [body]}, 2*half).rows
            self.assertFalse(any(r[0] is False for r in rows))
            bad = evaluate(part, {'bodies': [body]}, 2*half+1).rows
            self.assertTrue(any(r[0] is False and 'width W' in r[1] for r in bad))


class SetFlatTests(unittest.TestCase):
    def test_fc_boundaries(self):
        for size in SIZES:
            d = int(size)
            for length, start in ((1, 0), (3*d, 2)):
                part = parse(f'SFJ{size}-400-FC{length}-A{start}')
                self.assertEqual(part.flat_length, length)
                self.assertEqual(part.flat_start, start)
            with self.assertRaisesRegex(ValueError, '3xD'):
                parse(f'SFJ{size}-400-FC{3*d+1}-A0')
        for code in ('SFJ6-100-FC5-A1', 'SFJ6-20-FC11-A0',
                     'SFJ6-100-FC0-A0', 'SFJ6-100-FC5-A96',
                     'SFJ6-100-FC5', 'SFJ6-100-A0',
                     'SFJ6-100-FC5-A0-A2', 'SFJ6-100-FC5-A0-SC0',
                     'SFJ6-100-FC5.5-A0', 'SFJ6-100-FC5-A0.5'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                parse(code)
        self.assertEqual(parse('SFJ6-20-FC9-A2').flat_length, 9)
        self.assertEqual(parse('SFJ6-20-FC10-A2').flat_length, 10)

    def test_independent_fc_checks(self):
        from math import acos, sqrt
        from sfj_test.shaft import DEPTHS
        for size in SIZES:
            part = parse(f'SFJ{size}-100-FC5-A2')
            radius = int(size)/2
            depth = float(DEPTHS[size]['depth'])
            chord = radius-depth
            segment = radius**2*acos(chord/radius)-chord*sqrt(radius**2-chord**2)
            body = {'closed': True, 'volume_mm3': pi*radius**2*100-5*segment,
                    'bbox': {'min': [0,-radius,-radius], 'max': [100,radius,radius]}}
            rows = evaluate(part, {'bodies': [body]}, flat_depth=depth).rows
            self.assertFalse(any(r[0] is False for r in rows))
            bad = evaluate(part, {'bodies': [body]}, flat_depth=depth+1).rows
            self.assertTrue(any(r[0] is False and r[1] == 'FC depth h' for r in bad))
            position = next(r for r in rows if r[1] == 'FC position A')
            self.assertEqual(position[0], 'GAP')

    def test_registered_samples(self):
        for line in (SRC.parent / 'codes.txt').read_text().splitlines():
            code = line.strip()
            if not code or code.startswith('#'):
                continue
            with self.subTest(code=code):
                if code.startswith('!'):
                    with self.assertRaises(ValueError):
                        parse(code[1:])
                else:
                    parse(code)

    def test_flat_covering_whole_length(self):
        from math import acos, sqrt
        part = parse('SFJ20-30-FC30-A0')
        radius, depth = 10, 2
        chord = radius-depth
        segment = radius**2*acos(chord/radius)-chord*sqrt(radius**2-chord**2)
        body = {'closed': True, 'volume_mm3': (pi*radius**2-segment)*30,
                'bbox': {'min': [0,-10,-10], 'max': [30,10,8]}}
        rows = evaluate(part, {'bodies': [body]}, flat_depth=depth).rows
        self.assertFalse(any(r[0] is False for r in rows))


class TwoSetFlatTests(unittest.TestCase):
    def test_wfc_rules(self):
        for size in SIZES:
            d = int(size)
            self.assertEqual(parse(f'SFJ{size}-{400 if d <= 30 else 1000}-WFC{3*d}-A0-E2').flat_end, 2)
        self.assertEqual(parse('SFJ6-40-WFC10-A0-E0').flat_length, 10)
        for suffix in ('WFC11-A0-E0', 'WFC5-A1-E0', 'WFC5-A0-E1',
                       'WFC5-A0', 'WFC5-E0', 'WFC5-A0-E0-E2',
                       'WFC5-A0-E0-FC5', 'WFC5-A0-E0-SC0',
                       'WFC5.5-A0-E0', 'WFC5-A0-E0.5',
                       'WFC5-A0-E28'):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                parse('SFJ6-40-'+suffix)

    def test_both_depths_and_total_cut_volume(self):
        from math import acos, sqrt
        from sfj_test.shaft import DEPTHS
        for size in SIZES:
            part = parse(f'SFJ{size}-100-WFC5-A0-E2')
            radius = int(size)/2
            depth = float(DEPTHS[size]['depth'])
            chord = radius-depth
            segment = radius**2*acos(chord/radius)-chord*sqrt(radius**2-chord**2)
            body = {'closed': True, 'volume_mm3': pi*radius**2*100-10*segment,
                    'bbox': {'min': [0,-radius,-radius], 'max': [100,radius,radius]}}
            rows = evaluate(part, {'bodies': [body]}, flat_depth=depth, second_depth=depth).rows
            self.assertFalse(any(r[0] is False for r in rows))
            gaps = [r for r in rows if r[0] == 'GAP' and r[1].startswith('WFC')]
            self.assertEqual(len(gaps), 5)
            rows = evaluate(part, {'bodies': [body]}, flat_depth=depth, second_depth=depth+1).rows
            self.assertTrue(any(r[0] is False and r[1] == 'WFC second depth h' for r in rows))

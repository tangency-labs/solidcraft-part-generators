"""Offline QW catalogue transcription and grammar checks (standard library only)."""
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('qw_catalogue', ROOT / 'vendors/hiwin/qw/guideway/src/catalogue.py')
qw = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = qw
SPEC.loader.exec_module(qw)


class QWCatalogueTests(unittest.TestCase):
    def test_all_sizes_and_types(self):
        for size in qw.RAILS:
            for typ, mounting in [('H', 'A'), ('W', 'C')]:
                p = qw.parse(f'QW{typ}{size}C{mounting}ZAC+DD+RC')
                self.assertEqual(p.size, size)
                self.assertEqual(p.kind, 'block')
                self.assertIn('WB', p.spec)
                self.assertEqual(float(p.spec['W']), float(p.spec['WR']) + 2 * float(p.spec['N']))
                self.assertEqual(float(p.spec['W']), float(p.spec['B']) + 2 * float(p.spec['B1']))

    def test_matched_assembly_and_special_requests(self):
        p = qw.parse('QWW27CCE2R1600EZAPII+KK+RC')
        self.assertEqual((p.count, p.length, p.axis_rails), (2, 1600, 'II'))
        self.assertTrue(p.special_block and p.special_rail)

    def test_standard_rail_equation(self):
        for size, r in qw.RAILS.items():
            for length in r['standard_lengths'].split('|') + [r['max_standard']]:
                p = qw.parse(f'WER{size}R{length}P')
                holes = p.rail_holes()
                self.assertEqual(holes[0], int(r['end']))
                self.assertEqual(p.length - holes[-1], int(r['end']))
                self.assertTrue(all(b-a == int(r['pitch']) for a, b in zip(holes, holes[1:])))

    def test_nonstandard_end_distance(self):
        for size, r in qw.RAILS.items():
            for length in (100, 101, 777, 4000):
                p = qw.parse(f'QWR{size}R{length}C')
                holes = p.rail_holes()
                self.assertGreater(holes[0], 0)
                self.assertLessEqual(holes[0], int(r['pitch'])/2)
                self.assertEqual(holes[0], length-holes[-1])

    def test_refusals_name_rules(self):
        for code in ['QWH15CAZAC', 'QWH17CCZAC', 'QWW21CAZAC', 'QWW27CCZBC',
                     'QWH35CAZASP', 'QWR17R99C', 'QWR35R4001P', 'QWR17R110C+KK',
                     'QWH17CAZAC+DD+KK', 'QWH17CAZAC+RC+ZZ', 'QWH17CA0R110ZAC']:
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'p'):
                qw.parse(code)

    def test_citations_and_missing_labels(self):
        self.assertEqual(len({r['model'] for r in qw.DIMENSIONS}), 8)
        for r in qw.DIMENSIONS:
            self.assertEqual(r['source'], 'S' + r['page'])
            if r['value'] == '-':
                self.assertEqual(r['label'], 'K1')
                self.assertIn('17', r['model'])
            else:
                self.assertEqual(r['status'], 'labelled')

class QWAuxiliaryTests(unittest.TestCase):
    def test_rail_labels_agree_between_square_and_flange_tables(self):
        # The checker uses p.129 for rails shared by the two block families.
        for size in qw.RAILS:
            square = qw.parse(f'QWH{size}CAZAC').spec
            flange = qw.parse(f'QWW{size}CCZAC').spec
            for label in ('WR', 'WB', 'HR', 'D', 'h', 'd', 'P', 'E', 'rail_kg_m'):
                with self.subTest(size=size, label=label):
                    self.assertEqual(square[label], flange[label])

    def test_protection_lengths_for_every_size_and_option(self):
        for size in qw.RAILS:
            for option in ('SS', 'ZZ', 'DD', 'KK'):
                suffix = '' if option == 'SS' else '+'+option
                part = qw.parse(f'QWH{size}CAZAC{suffix}')
                r = part.protection
                self.assertEqual(r['source'], 'S126')
                self.assertGreaterEqual(float(r['max_length']), float(r['length']))
                if option == 'SS':
                    self.assertEqual(float(r['length']), float(part.spec['L']))
        with self.assertRaisesRegex(ValueError, 'blocks only'):
            qw.parse('QWR17R110C').protection

    def test_mounting_clearance_matches_dimension_tables(self):
        for size, mounting in qw.MOUNTING.items():
            for model in ('QWH'+size+'CA', 'QWW'+size+'CC'):
                h1 = next(r['value'] for r in qw.DIMENSIONS if r['model'] == model and r['label'] == 'H1')
                self.assertEqual(float(mounting['H1']), float(h1))

    def test_rail_checks_measure_geometry_and_detect_defects(self):
        # Load as a package so the checker keeps its normal relative imports.
        import types
        package = types.ModuleType('qw_check_test')
        package.__path__ = [str(ROOT / 'vendors/hiwin/qw/guideway/src')]
        sys.modules[package.__name__] = package
        from qw_check_test.check import evaluate_rail
        for size in qw.RAILS:
            part = qw.parse(f'QWR{size}R'+qw.RAILS[size]['standard_lengths'].split('|')[0]+'C')
            spec = {r['label']: r['value'] for r in qw.DIMENSIONS if r['model'] == 'QWH'+size+'CA'}
            w, h = float(spec['WR']), float(spec['HR'])
            measure = {'bodies': [{'closed': True, 'bbox': {'min': [-w/2, 0, 0], 'max': [w/2, part.length, h]}}]}
            faces = [{'cylinder': {'radius': float(spec[d])/2, 'axis': [0,0,1], 'origin': [x,y,0]}}
                     for x in (-float(spec['WB'])/2, float(spec['WB'])/2)
                     for y in part.rail_holes() for d in ('d','D')]
            result = evaluate_rail(part, measure, faces).rows
            dimensions = [r for r in result if r[1] != 'rail mass kg/m']
            self.assertTrue(all(r[0] is True for r in dimensions))
            mass = next(r for r in result if r[1] == 'rail mass kg/m')
            self.assertEqual(mass[0], 'GAP')
            self.assertEqual(mass[3], '-')
            self.assertIn('no cited material density', mass[-1])
            # Face order and cylinder direction are not geometric dimensions.
            reversed_faces = [dict(cylinder=dict(f['cylinder'], axis=[0, 0, -1]))
                              for f in reversed(faces)]
            ordered = evaluate_rail(part, measure, reversed_faces).rows
            self.assertTrue(all(r[0] is True for r in ordered if r[1] != 'rail mass kg/m'))
            # The old, single centreline pattern must fail even with correct diameters.
            centreline = [dict(cylinder=dict(f['cylinder'], origin=[0, f['cylinder']['origin'][1], 0]))
                          for f in faces[:len(faces)//2]]
            self.assertTrue(any(r[0] is False for r in evaluate_rail(part, measure, centreline).rows))
            # A displaced counterbore must fail independently of the through bore.
            shifted = [dict(cylinder=dict(f['cylinder'])) for f in faces]
            shifted[1]['cylinder']['origin'] = [99, part.rail_holes()[0], 0]
            self.assertTrue(any(r[0] is False for r in evaluate_rail(part, measure, shifted).rows))
            faces.pop()
            self.assertTrue(any(r[0] is False for r in evaluate_rail(part, measure, faces).rows))
            self.assertTrue(any(r[0] is False for r in evaluate_rail(part, {}, []).rows))


if __name__ == '__main__':
    unittest.main()

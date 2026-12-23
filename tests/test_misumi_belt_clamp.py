"""MISUMI timing belt fittings TBCS and TBCR (2019 US pp.1450-1451): the printed values, the code readers, the recipe rows and the check."""
import dataclasses
import importlib.util
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/misumi/tbc/belt-clamp'
sys.path.insert(0, str(ROOT))
from tests import rhai_reader                                         # noqa: E402

spec = importlib.util.spec_from_file_location('misumi_tbc_catalogue', GEN / 'src/catalogue.py')
cat = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cat
spec.loader.exec_module(cat)


def load_check():
    from runtime import registry
    return [g for g in registry.generators() if g.id == 'misumi.tbc.belt-clamp'][0].module('check')


class Page(unittest.TestCase):
    def test_counts(self):
        self.assertEqual({t: sum(r['part_type'] == t for r in cat.SIZES.values()) for t in ('TBCS', 'TBCR')}, {'TBCS': 35, 'TBCR': 30})

    def test_pinned_rows(self):
        """(W, A, B, T, T2, L, P, d, holes) as printed."""
        for code, want in {'TBCS-MXL025': (6.4, 26, 18, 4, 4, 19, 11, 3.4, 6), 'TBCS-XL037': (9.5, 66, 26, 6, 5, 56, 16, 4.5, 6),
                           'TBCS-H200': (50.8, 165, 70, 10, 5, 147, 58, 5.5, 8), 'TBCS-S8M400': (40, 104, 60, 8, 5, 84, 47, 5.5, 8),
                           'TBCS-T5200': (20, 65, 38, 6, 5, 51, 26, 4.5, 6), 'TBCR-L150': (38.1, 66, 58, 8, None, 50, 46, 5.5, 4),
                           'TBCR-H150': (38.1, 89, 58, 10, None, 70, 45, 5.5, 6), 'TBCR-S3M060': (6, 21, 20, 4, None, 15, 11, 3.4, 4),
                           'TBCR-T10300': (30, 70, 50, 8, None, 50, 37, 5.5, 6)}.items():
            p = cat.parse(code)
            self.assertEqual((p.W, p.A, p.B, p.T, p.T2, p.L, p.P, p.d, p.holes), want, code)

    def test_the_holes_miss_the_belt_and_stay_in_the_plate(self):
        """Known without the page: the screws pass beside the belt and the holes are inside the plate."""
        for key, r in cat.SIZES.items():
            self.assertGreater(r['P'] - r['d'], r['W'], key)
            self.assertGreater(r['B'], r['P'] + r['d'], key)
            self.assertGreater(r['A'], r['L'] + r['d'], key)
            self.assertLess(r['h'], r['T'], key)


class Readers(unittest.TestCase):
    def test_both_readers_agree(self):
        belts = cat.belts() + ['2GT', '3GT', 'P2M', 'P3M', 'P5M', 'P8M', 'AT5']
        widths = sorted({r['width_code'] for r in cat.SIZES.values()} | {'030', '600'})
        codes = [f'{t}-{b}{w}' for t in ('TBCS', 'TBCR') for b in belts for w in widths]
        codes += [c.replace('-', '') for c in codes] + ['TBCS-XL', 'TBCS-T10', 'TBCR-QQ']
        accepted = 0
        readers = rhai_reader.readers(GEN)
        for code in codes:
            try:
                part, message = cat.parse(code), None
            except ValueError as error:
                part, message = None, str(error)
            design, shown = rhai_reader.read(GEN, code)
            self.assertEqual(shown, message, code)
            if part:
                accepted += 1
                reply = readers[design].parse(code)[0]
                self.assertEqual((design, reply['configuration'], reply['properties']['part_number']),
                                 (part.part_type.lower() + '-clamp', part.key, part.code))
        self.assertEqual(accepted, 65)

    def test_refusals(self):
        for code, words in (('TBCS-2GT060', 'not interchangeable'), ('TBCR-3GT100', 'S3M has the same pitch'),
                            ('TBCS-P5M100', 'did you mean TBCS-S5M100'), ('TBCR-MXL025', 'not offered as TBCR'),
                            ('TBCS-XL075', 'widths: 025, 031, 037, 050'), ('TBCSXL025', 'did you mean TBCS-XL025')):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, words):
                cat.parse(code)


def built(code):
    """(x, y) of the holes each recipe row leaves unsuppressed, per body."""
    part = cat.parse(code)
    path = GEN / f'parametric/{part.part_type.lower()}-clamp/{part.part_type.lower()}-clamp.recipe.json'
    commands = json.loads(path.read_text())['commands']
    values = next(c['params']['values'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == part.key)
    names = {'hole_l': float(values['param:hole_l']), 'hole_p': float(values['param:hole_p'])}
    holes = {}
    for c in commands:
        if c['command'] == 'solid.cylinder' and not values.get('suppress:' + c['params']['name']):
            x, y = (eval(v, {'__builtins__': {}}, names) for v in c['params']['base'][:2])
            holes.setdefault(c['params']['targets'][0], []).append((x, y))
    return holes, values


class Recipes(unittest.TestCase):
    def test_every_row_has_the_printed_holes_and_sizes(self):
        check = load_check()
        for r in cat.SIZES.values():
            part = cat.parse(f"{r['part_type']}-{r['belt']}{r['width_code']}")
            holes, values = built(part.code)
            want = sorted((x, y) for x in check.columns(part) for y in (-part.P / 2, part.P / 2))
            self.assertEqual(sorted(holes), sorted(check.body_names(part)), part.code)
            for body in holes.values():
                self.assertEqual(len(body), part.holes, part.code)
                for got, expected in zip(sorted(body), want):
                    self.assertAlmostEqual(got[0], expected[0], 9, part.code)
                    self.assertAlmostEqual(got[1], expected[1], 9, part.code)
            self.assertEqual((float(values['param:plate_a']), float(values['param:plate_b']), float(values['param:plate_t']),
                              float(values['param:hole_d'])), (part.A, part.B, part.T, part.d), part.code)


def measurement(part, check):
    """What inspect.measure and model.faces report for a fitting built to `part`'s numbers."""
    spans = [(0, part.T)] + ([(part.T, part.T + part.T2)] if part.part_type == 'TBCS' else [])
    bodies, faces = [], {}
    for name, (z0, z1) in zip(check.body_names(part), spans):
        volume = (part.A * part.B - part.holes * math.pi * part.d**2 / 4) * (z1 - z0)
        bodies.append({'name': name, 'closed': True, 'volume_mm3': volume,
                       'bbox': {'min': [-part.A / 2, -part.B / 2, z0], 'max': [part.A / 2, part.B / 2, z1]}})
        faces[name] = [{'cylinder': {'radius': part.d / 2, 'origin': [x, y, z0], 'axis': [0, 0, 1]}}
                       for x in check.columns(part) for y in (-part.P / 2, part.P / 2)]
    return {'bodies': bodies}, faces


def failures(check, part, reply):
    return [r[1] for r in check.evaluate(part, *reply).rows if r[0] is False]


class Check(unittest.TestCase):
    CODES = ('TBCS-XL037', 'TBCS-S8M400', 'TBCS-MXL025', 'TBCR-L150', 'TBCR-H150')

    def test_a_fitting_built_to_the_table_passes(self):
        check = load_check()
        for code in self.CODES:
            part = cat.parse(code)
            self.assertEqual(failures(check, part, measurement(part, check)), [], code)

    def test_swapped_letters_fail(self):
        check = load_check()
        for code in self.CODES:
            part = cat.parse(code)
            pairs = [('A', 'B'), ('L', 'P'), ('T', 'd')] + ([('T', 'T2')] if part.T2 else [])
            for one, two in pairs:
                if getattr(part, one) == getattr(part, two):
                    continue
                wrong = dataclasses.replace(part, **{one: getattr(part, two), two: getattr(part, one)})
                with self.subTest(code=code, swap=(one, two)):
                    self.assertTrue(failures(check, part, measurement(wrong, check)))

    def test_the_mirror_image_fails(self):
        """The plates reflected in z = 0: the tooth face and the support plate on the other side of the back face."""
        check = load_check()
        for code in self.CODES:
            part = cat.parse(code)
            measure, faces = measurement(part, check)
            for body in measure['bodies']:
                box = body['bbox']
                box['min'][2], box['max'][2] = -box['max'][2], -box['min'][2]
            with self.subTest(code=code):
                self.assertTrue(failures(check, part, (measure, faces)))

    def test_a_missing_hole_fails(self):
        check = load_check()
        part = cat.parse('TBCR-H150')
        measure, faces = measurement(part, check)
        faces['Plate'].pop()
        self.assertTrue(failures(check, part, (measure, faces)))


if __name__ == '__main__':
    unittest.main()

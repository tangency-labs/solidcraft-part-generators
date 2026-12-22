"""MISUMI GBN 2GT belts: the printed values, the check, the recipe rows, the code reader."""
import csv
import importlib.util
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/misumi/gbn/belt-2gt'
PKG = GEN / 'parametric/gbn-2gt'
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('misumi_gbn_catalogue', GEN / 'src/catalogue.py')
cat = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cat
spec.loader.exec_module(cat)

PRINTED_LENGTHS = ([66] + list(range(72, 101, 2)) + [102] + list(range(106, 197, 2)) + [200, 202, 204, 208, 210, 212, 214, 216, 220]
                   + [224, 226, 228, 230, 232, 236, 240, 242, 244, 248, 250, 252, 254, 256, 258, 260, 264, 266, 268, 270,
                      278, 280, 282, 284, 286, 288, 290, 292, 294, 300, 302, 304, 308, 310, 314, 318, 320, 322, 324, 326,
                      328, 332, 336, 338, 340, 344, 346, 348, 350, 352, 354, 358, 360, 366, 370, 372, 376, 380, 382, 386,
                      394, 400, 406, 412, 420, 426, 430, 436, 440, 444, 446, 448, 452, 460, 470, 478, 484, 486, 488, 492,
                      494, 500, 502, 504, 506, 516, 524, 530, 544, 550, 558, 570, 572, 578, 586, 598, 600, 606, 616, 630,
                      634, 646, 660, 670, 676, 690, 696, 702, 726, 742, 752, 760, 772, 782, 800, 810, 852, 860, 866, 892,
                      900, 930, 950, 976, 994])


def load_check():
    from runtime import registry
    generator = [g for g in registry.generators() if g.id == 'misumi.gbn.belt-2gt'][0]
    return generator.module('check')


def reader(code):
    """Mirror generator.rhai from its generated tables only: (part number, row key, length)."""
    from runtime import fieldtemplate
    from runtime.table import read_csv
    from tests import rhai_reader
    match = fieldtemplate.load(PKG).match(code)
    if match is None:
        raise ValueError('no template matches')
    if match[0] > 0:             # the hyphen is missing: the refusal of the real generator.rhai
        raise ValueError(rhai_reader.read(GEN, code)[1])
    f = match[1]
    belts = {r['key']: r for r in read_csv(PKG / 'tables/belts.csv')}
    widths = {r['key']: r for r in read_csv(PKG / 'tables/widths.csv')}
    page = str(belts['2GT']['page'])
    width = str(f['width'])
    if 'W' + width not in widths:
        raise ValueError(f"GBN{f['belt_len']}-2GT-{width}: width code {width} is not printed; listed: 40 (4 mm), 60 (6 mm), "
                         f"90 (9 mm) (2019 US catalog p.{page})")
    requested = str(f['belt_len'])
    listed = '|'.join(str(belts['2GT'][c]) for c in ('lengths1', 'lengths2', 'lengths3')).split('|')
    if requested not in listed:
        raise ValueError(f"GBN{requested}-2GT-{width}: {requested} mm is not a listed 2GT belt length "
                         f"(2019 US catalog p.{page}); listed: {', '.join(listed)}")
    return f'GBN{requested}-2GT-{width}', 'W' + width, int(requested)


def measurement(part):
    """What inspect.measure reports for a belt built to `part`'s numbers."""
    return {'bodies': [{'closed': True, 'bbox': {'min': [0, 0, 0], 'max': [part.length, part.H, part.width]}}]}


class PrintedValues(unittest.TestCase):
    def test_profile_values(self):
        row = cat.BELTS['2GT']
        self.assertEqual((row['pitch'], row['H'], row['h']), (2, 1.38, 0.75))

    def test_part_number_example_is_cited_to_its_page(self):
        """The example GBN 200 2GT 60 is printed on p.1431, not on p.1430 with the 2GT table."""
        import tomllib
        rows = {d['id']: d for d in tomllib.loads((GEN / 'sources.toml').read_text())['dimension']}
        self.assertIn('part number example on 1431', rows[2]['page'])

    def test_widths(self):
        self.assertEqual({k: v['width_mm'] for k, v in cat.WIDTHS.items()}, {'40': 4, '60': 6, '90': 9})

    def test_length_list(self):
        """The printed 2GT list: 197 belt numbers, pinned; every length is teeth x pitch."""
        lengths = [int(x) for x in cat.BELTS['2GT']['lengths'].split('|')]
        self.assertEqual(lengths, PRINTED_LENGTHS)
        self.assertEqual(len(lengths), 197)
        self.assertEqual((lengths[0], lengths[-1]), (66, 994))
        self.assertEqual(lengths, sorted(set(lengths)))
        self.assertTrue(all(n % 2 == 0 for n in lengths))

    def test_voron_loop(self):
        part = cat.parse('GBN188-2GT-60')
        self.assertEqual((part.length, part.teeth, part.width, part.H), (188, 94, 6, 1.38))

    def test_counts(self):
        codes = [c for c in (f'GBN{n}-2GT-{w}' for n in PRINTED_LENGTHS for w in (40, 60, 90))]
        self.assertEqual(len(codes), 591)
        for code in codes:
            self.assertEqual(cat.parse(code).code, code)

    def test_not_printed_refused(self):
        for code, text in (('GBN187-2GT-60', 'not a listed 2GT belt length'), ('GBN188-2GT-50', 'width code 50'),
                           ('GBN1000-2GT-60', 'listed'), ('GBN188-3GT-60', 'invalid code'), ('GBN188-2GT', 'invalid code')):
            with self.assertRaises(ValueError, msg=code) as ctx:
                cat.parse(code)
            self.assertIn(text, str(ctx.exception))


class CheckAndReader(unittest.TestCase):
    def test_check_passes_and_fails_on_a_wrong_value(self):
        check = load_check()
        part = cat.parse('GBN188-2GT-60')
        rows = check.evaluate(part, measurement(part))
        self.assertEqual([r for r in rows.rows if r[0] is False], [])
        wrong = measurement(part)
        wrong['bodies'][0]['bbox']['max'][2] = 9
        self.assertTrue([r for r in check.evaluate(part, wrong).rows if r[0] is False])
        wrong = measurement(part)
        wrong['bodies'][0]['bbox']['max'][0] = 190
        self.assertTrue([r for r in check.evaluate(part, wrong).rows if r[0] is False])

    def test_recipe_rows_equal_data(self):
        recipe = json.loads((PKG / 'gbn-2gt.recipe.json').read_text())['commands']
        rows = {c['params']['name']: c['params']['values'] for c in recipe if c['command'] == 'config.row'}
        data = {r['key']: r for r in csv.DictReader((GEN / 'data/widths.csv').open())}
        self.assertEqual(sorted(rows), sorted(data))
        thickness = cat.BELTS['2GT']['H']
        for key, values in rows.items():
            self.assertEqual(float(values['param:belt_w']), float(data[key]['width_mm']), key)
            self.assertEqual(float(values['param:belt_h']), thickness, key)

    def test_reader_matches_parser_for_every_code(self):
        for n in PRINTED_LENGTHS:
            for w in (40, 60, 90):
                code = f'GBN{n}-2GT-{w}'
                self.assertEqual(reader(code)[0], cat.parse(code).code, code)
        for code in ('GBN187-2GT-60', 'GBN1000-2GT-60', 'GBN100-2GT-50'):
            with self.assertRaises(ValueError, msg=code):
                reader(code)
            with self.assertRaises(ValueError, msg=code):
                cat.parse(code)

    def test_codes_file(self):
        lines = [l.split('#')[0].strip() for l in (GEN / 'codes.txt').read_text().splitlines()]
        for code in [l for l in lines if l and not l.startswith('!')]:
            self.assertEqual(cat.parse(code).code, code)
        for code in [l[1:] for l in lines if l.startswith('!')]:
            with self.assertRaises(ValueError, msg=code):
                cat.parse(code)


if __name__ == '__main__':
    unittest.main()

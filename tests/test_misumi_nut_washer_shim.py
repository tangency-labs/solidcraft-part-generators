"""MISUMI hex nuts, flat washers and shim rings: the printed values, the check, the recipe rows, the code reader."""
import csv
import dataclasses
import importlib.util
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/misumi/lbnr/nut-washer-shim'
ID = 'misumi.lbnr.nut-washer-shim'
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('misumi_nws_catalogue', GEN / 'src/catalogue.py')
cat = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cat
spec.loader.exec_module(cat)

DESIGNS = {'hex-nut': ('LBNR', 'SLBNR', 'KNTR', 'SKNTR'), 'flat-washer': ('PWF', 'SPWF'), 'shim-ring': ('CIMRS', 'CIMRB', 'CIMR')}
NUT_SIZES = {'SLBNR': ['2', '3', '4', '5', '6', '8', '10', '12', '16'],
             'LBNR': ['3', '4', '5', '6', '8', '10', '12', '16'], 'KNTR': ['3', '4', '5', '6', '8', '10', '12', '16'],
             'SKNTR': ['3', '4', '5', '6', '8', '10', '12', '16']}
WASHER_SIZES = ['2', '2.5', '2.6', '3', '4', '5', '6', '8', '10', '12', '16', '20', '24']
SHIM_D = ['2', '3', '4', '5', '6', '8', '10', '12', '15', '16', '17', '20', '22', '25', '28', '30', '35', '40', '45']


def load_check():
    from runtime import registry
    generator = [g for g in registry.generators() if g.id == ID][0]
    return generator.module('check')


def reader(code):
    """Mirror the three generator.rhai readers from their generated tables only: (part number, row key)."""
    from runtime import fieldtemplate
    from tests import rhai_reader
    from runtime.table import read_csv
    for design, types in DESIGNS.items():
        pkg = GEN / 'parametric' / design
        match = fieldtemplate.load(pkg).match(code)
        if match is None:
            continue
        if match[0] > 0:             # a hyphen is missing: the refusal of the real generator.rhai
            raise ValueError(rhai_reader.read(GEN, code)[1])
        f = match[1]
        kinds = {r['key']: r for r in read_csv(pkg / 'tables/types.csv')}
        typ = str(f['part_type'])
        page = str(kinds[typ]['page'])
        if design == 'shim-ring':
            shims = {r['key']: r for r in read_csv(pkg / 'tables/shims.csv')}
            d, outer, thick = str(f['d_code']), str(f['outer_code']), str(f['t_code'])
            row = shims.get(typ + d)
            if row is None:
                raise ValueError(f"{typ}{d}: not offered here; this generator models {typ} in {kinds[typ]['sizes_text']} "
                                 f"(2019 US catalog p.{page})")
            if outer not in str(row['D_list']).split('|'):
                raise ValueError(f"{typ}{d}-{outer}: D {outer} mm is not listed for d {d} mm (2019 US catalog p.{page}); "
                                 f"listed: {', '.join(str(row['D_list']).split('|'))}")
            if thick not in str(row['T_list']).split('|'):
                raise ValueError(f"{typ}{d}-{outer}-{thick}: thickness {thick} mm is not listed (2019 US catalog p.{page}); "
                                 f"listed: {', '.join(str(row['T_list']).split('|'))}")
            return f'{typ}{d}-{outer}-{thick}', typ + d
        table = 'nuts' if design == 'hex-nut' else 'washers'
        rows = {r['key']: r for r in read_csv(pkg / f'tables/{table}.csv')}
        size = str(f['size_code'])
        if typ + size not in rows:
            raise ValueError(f"{typ}{size}: not offered here; this generator models {typ} in {kinds[typ]['sizes_text']} "
                             f"(2019 US catalog p.{page})")
        return f'{typ}{size}', typ + size
    raise ValueError('no template matches')


def python(code):
    p = cat.parse(code)
    return p.code, p.key


def measurement(part):
    """What inspect.measure and model.faces report for a part built to `part`'s numbers (a prism along Z from z = 0)."""
    if part.design == 'hex-nut':
        across_corners = part.af * 2 / math.sqrt(3)
        extent = (across_corners, part.af, part.height)
        bore = part.inner_d
    else:
        extent = (part.outer_d, part.outer_d, part.thickness)
        bore = part.inner_d
    faces = [{'cylinder': {'radius': bore / 2, 'origin': [0, 0, 0], 'axis': [0, 0, 1]}}]
    body = {'closed': True, 'bbox': {'min': [-extent[0] / 2, -extent[1] / 2, 0], 'max': [extent[0] / 2, extent[1] / 2, extent[2]]}}
    return {'bodies': [body]}, faces


class PrintedValues(unittest.TestCase):
    def test_hex_drawing_values(self):
        """Pinned to the printed table of p.2429: size -> (pitch, B, e, T, T1)."""
        printed = {'2': (0.4, 4, 4.6, 1.6, 1.2), '2.5': (0.45, 5, 5.8, 2, 1.6), '2.6': (0.45, 5, 5.8, 2, 1.6),
                   '3': (0.5, 5.5, 6.4, 2.4, 1.8), '4': (0.7, 7, 8.1, 3.2, 2.4), '5': (0.8, 8, 9.2, 4, 3.2),
                   '6': (1.0, 10, 11.5, 5, 3.6), '8': (1.25, 13, 15, 6.5, 5), '10': (1.5, 17, 19.6, 8, 6),
                   '12': (1.75, 19, 21.9, 10, 7), '16': (2.0, 24, 27.7, 13, 10), '20': (2.5, 30, 34.6, 16, 12),
                   '24': (3.0, 36, 41.6, 19, 14)}
        self.assertEqual(sorted(cat.HEX_SIZES, key=float), sorted(printed, key=float))
        for size, values in printed.items():
            row = cat.HEX_SIZES[size]
            self.assertEqual((row['pitch'], row['B'], row['e'], row['T'], row['T1']), values, size)

    def test_nut_types_use_their_printed_height(self):
        """JIS class 1 (LBNR, SLBNR) is drawn with T, class 3 (KNTR, SKNTR) with T1."""
        self.assertEqual(cat.parse('LBNR3').height, 2.4)
        self.assertEqual(cat.parse('SLBNR3').height, 2.4)
        self.assertEqual(cat.parse('KNTR3').height, 1.8)
        self.assertEqual(cat.parse('SKNTR5').height, 3.2)
        self.assertEqual(cat.parse('LBNR5').af, 8)
        self.assertEqual(cat.parse('SLBNR2').af, 4)
        for typ, sizes in NUT_SIZES.items():
            for size in sizes:
                part = cat.parse(typ + size)
                printed = cat.HEX_SIZES[size]
                self.assertEqual(part.af, printed['B'])
                self.assertEqual(part.height, printed['T'] if typ in ('LBNR', 'SLBNR') else printed['T1'])
        self.assertEqual({k for k in cat.NUTS}, {t + s for t, sizes in NUT_SIZES.items() for s in sizes})

    def test_washer_drawing_values(self):
        """Pinned to the printed table of p.2434: size -> (d, D PWF, D SPWF, t)."""
        printed = {'2': (2.2, 4.3, 5, 0.3), '2.5': (2.7, 5, 6.5, 0.5), '2.6': (2.8, 5, 6.5, 0.5), '3': (3.2, 6, 7, 0.5),
                   '4': (4.3, 8, 9, 0.8), '5': (5.3, 10, 10, 1.0), '6': (6.4, 12.5, 12.5, 1.6), '8': (8.4, 15.5, 17, 1.6),
                   '10': (10.5, 18, 21, 2.0), '12': (13, 21, 24, 2.5), '16': (17, 28, 30, 3.0), '20': (21, 34, 37, 3.0),
                   '24': (25, 39, 44, 4.0)}
        self.assertEqual(sorted(printed, key=float), WASHER_SIZES)
        for size, (d, outer_pwf, outer_spwf, t) in printed.items():
            for typ, outer in (('PWF', outer_pwf), ('SPWF', outer_spwf)):
                part = cat.parse(typ + size)
                self.assertEqual((part.inner_d, part.outer_d, part.thickness), (d, outer, t), typ + size)

    def test_washer_standard_is_printed_for_pwf_only(self):
        """p.2434 prints JIS B 1256 in the PWF row; the SPWF row has a dash."""
        self.assertEqual(cat.parse('PWF3').grade, 'JIS B 1256')
        self.assertEqual(cat.parse('SPWF3').grade, 'not printed')

    def test_nut_sizes_left_out_give_the_right_reason(self):
        """p.2429: SLBNR M2.5 and M2.6 and KNTR M20 have dots inside their size notes, so dots and notes do not disagree there."""
        import tomllib
        rows = {d['id']: d for d in tomllib.loads((GEN / 'sources.toml').read_text())['dimension']}
        self.assertIn('without a conflict but not offered here: SLBNR M2.5 and M2.6, KNTR M20', rows[2]['note'])

    def test_shim_lists(self):
        listed = lambda key, column: str(cat.SHIMS[key][column]).split('|')
        self.assertEqual(listed('CIMRS2', 'D_list'), ['3', '4', '5', '6'])
        self.assertEqual(listed('CIMRS3', 'D_list'), ['4', '5', '6', '7', '8', '9', '10'])
        self.assertEqual(listed('CIMRS5', 'D_list'), ['7', '8', '9', '10', '12', '13', '14', '15', '16'])
        self.assertEqual(listed('CIMRS45', 'D_list'), ['50', '55'])
        self.assertEqual(listed('CIMRB3', 'D_list'), ['5', '6', '7', '8', '10'])
        self.assertEqual(listed('CIMR8', 'D_list'), ['12', '14', '16', '18', '20'])
        self.assertEqual(listed('CIMRS3', 'T_list'), ['0.01', '0.02', '0.03', '0.05', '0.1', '0.2', '0.3', '0.5', '1.0'])
        self.assertEqual(listed('CIMRB3', 'T_list'), ['0.05', '0.1', '0.2', '0.3', '0.5', '1.0'])
        self.assertEqual(listed('CIMR3', 'T_list'), ['0.1', '0.2', '0.3', '0.5', '1.0'])
        for typ in DESIGNS['shim-ring']:
            self.assertEqual([k[len(typ):] for k in cat.SHIMS if cat.SHIMS[k]['part_type'] == typ], SHIM_D, typ)
        for key, row in cat.SHIMS.items():
            outers = [int(x) for x in str(row['D_list']).split('|')]
            self.assertEqual(outers, sorted(set(outers)), key)
            self.assertTrue(all(o > row['d'] for o in outers), key)

    def test_counts(self):
        counts = {}
        for row in cat.NUTS.values():
            counts[row['part_type']] = counts.get(row['part_type'], 0) + 1
        for row in cat.WASHERS.values():
            counts[row['part_type']] = counts.get(row['part_type'], 0) + 1
        for row in cat.SHIMS.values():
            counts[row['part_type']] = counts.get(row['part_type'], 0) + (
                len(str(row['D_list']).split('|')) * len(str(row['T_list']).split('|')))
        self.assertEqual(counts, {'SLBNR': 9, 'LBNR': 8, 'KNTR': 8, 'SKNTR': 8, 'PWF': 13, 'SPWF': 13,
                                  'CIMRS': 990, 'CIMRB': 546, 'CIMR': 455})

    def test_reader_numbers_cover_every_printed_spelling(self):
        """The shim reader turns the printed D and T into numbers through parametric/shim-ring/tables/numbers.csv, never by parsing."""
        numbers = {r['key']: r['value'] for r in csv.DictReader((GEN / 'parametric/shim-ring/tables/numbers.csv').open())}
        spellings = {x for row in cat.SHIMS.values() for x in str(row['D_list']).split('|') + str(row['T_list']).split('|')}
        self.assertEqual(set(numbers), spellings)
        for key, value in numbers.items():
            self.assertEqual(float(key), float(value))
        self.assertEqual(float(numbers['1.0']), 1.0)

    def test_voron_rows(self):
        """Which Voron parts the catalog offers; the others are refused, never guessed."""
        for code in ('SLBNR2', 'LBNR3', 'KNTR3', 'SLBNR3', 'LBNR5', 'PWF3', 'SPWF3', 'PWF5', 'SPWF5', 'CIMRS5-10-1.0',
                     'CIMRS3-6-0.5'):
            cat.parse(code)
        shim = cat.parse('CIMRS3-6-0.5')
        self.assertEqual((shim.inner_d, shim.outer_d, shim.thickness), (3, 6, 0.5))
        for code in ('LBNR2', 'KNTR2', 'SLBNR2.5', 'LBNR20', 'SKNTR24', 'PWF7', 'CIMRS3-11-0.5', 'CIMRS3-6-0.4', 'CIMR3-6-0.05'):
            with self.assertRaises(ValueError, msg=code):
                cat.parse(code)


class SpecCheck(unittest.TestCase):
    def test_a_built_part_passes(self):
        check = load_check()
        for code in ('SLBNR3', 'KNTR5', 'LBNR16', 'PWF3', 'SPWF5', 'CIMRS3-6-0.5', 'CIMRB4-8-0.1', 'CIMR45-55-1.0'):
            part = cat.parse(code)
            rows = check.evaluate(part, *measurement(part))
            failed = [r for r in rows.rows if r[0] is False]
            self.assertEqual(failed, [], code)

    def test_a_wrong_value_is_caught(self):
        """A part built to a deliberately wrong table value fails the check against the printed value."""
        check = load_check()
        nut = cat.parse('LBNR5')
        for field, wrong in (('af', 7.0), ('height', 3.2), ('inner_d', 4.0)):
            rows = check.evaluate(nut, *measurement(dataclasses.replace(nut, **{field: wrong})))
            self.assertTrue([r for r in rows.rows if r[0] is False], field)
        washer = cat.parse('PWF3')
        for field, wrong in (('outer_d', 7.0), ('inner_d', 3.4), ('thickness', 0.8)):
            rows = check.evaluate(washer, *measurement(dataclasses.replace(washer, **{field: wrong})))
            self.assertTrue([r for r in rows.rows if r[0] is False], field)
        shim = cat.parse('CIMRS3-6-0.5')
        for field, wrong in (('outer_d', 7.0), ('inner_d', 4.0), ('thickness', 0.51)):
            rows = check.evaluate(shim, *measurement(dataclasses.replace(shim, **{field: wrong})))
            self.assertTrue([r for r in rows.rows if r[0] is False], field)

    def test_an_empty_measurement_fails(self):
        check = load_check()
        rows = check.evaluate(cat.parse('SLBNR3'), {'bodies': []}, [])
        self.assertTrue([r for r in rows.rows if r[0] is False])


class Recipes(unittest.TestCase):
    @staticmethod
    def g(value):
        return ('%.4f' % float(value)).rstrip('0').rstrip('.')

    def rows(self, design):
        commands = json.loads((GEN / f'parametric/{design}/{design}.recipe.json').read_text())['commands']
        return {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}

    def read(self, name):
        return list(csv.DictReader((GEN / f'data/{name}.csv').open()))

    def test_recipe_rows_match_data(self):
        want = {r['key']: {'param:af': self.g(r['B']), 'param:height': self.g(r['height']), 'param:bore_d': self.g(r['size'])}
                for r in self.read('nuts')}
        self.assertEqual(self.rows('hex-nut'), want)
        want = {r['key']: {'param:inner_d': self.g(r['d']), 'param:outer_d': self.g(r['D']), 'param:thickness': self.g(r['t'])}
                for r in self.read('washers')}
        self.assertEqual(self.rows('flat-washer'), want)
        want = {r['key']: {'param:inner_d': self.g(r['d'])} for r in self.read('shims')}
        self.assertEqual(self.rows('shim-ring'), want)

    def test_a_wrong_recipe_value_differs(self):
        rows = self.rows('hex-nut')
        self.assertEqual(rows['KNTR3']['param:height'], '1.8')
        rows['KNTR3']['param:height'] = '2.4'
        self.assertNotEqual(rows['KNTR3']['param:height'], self.g(cat.NUTS['KNTR3']['height']))

    def test_tables_follow_data(self):
        import subprocess
        done = subprocess.run([str(ROOT / 'tools/tables'), '--check', str(GEN)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


def outcome(function, code):
    try:
        return ('ok', function(code))
    except ValueError as error:
        return ('refused', str(error))


class Reader(unittest.TestCase):
    def test_reader_matches_parser_nuts_and_washers(self):
        for typ in ('LBNR', 'SLBNR', 'KNTR', 'SKNTR', 'PWF', 'SPWF'):
            for size in ['1', '2', '2.5', '2.6', '3', '4', '5', '6', '7', '8', '10', '12', '14', '16', '20', '24', '30']:
                if typ.endswith('NTR') or typ.endswith('BNR'):
                    if '.' in size:
                        continue
                code = f'{typ}{size}'
                self.assertEqual(outcome(reader, code), outcome(python, code), code)

    def test_reader_matches_parser_shims(self):
        for typ in DESIGNS['shim-ring']:
            for d in range(1, 48):
                for outer in range(1, 58):
                    for thick in ('0.05', '1.0', '0.4'):
                        code = f'{typ}{d}-{outer}-{thick}'
                        self.assertEqual(outcome(reader, code), outcome(python, code), code)

    def test_every_offered_code_is_read_the_same(self):
        for row in cat.SHIMS.values():
            for outer in str(row['D_list']).split('|'):
                for thick in str(row['T_list']).split('|'):
                    code = f"{row['key']}-{outer}-{thick}"
                    self.assertEqual(outcome(reader, code), outcome(python, code), code)
                    self.assertEqual(outcome(python, code)[0], 'ok', code)

    def test_codes_file(self):
        """Valid codes parse and reach their design; each refusal gives the reason written after it."""
        for line in (GEN / 'codes.txt').read_text().splitlines():
            text, _, why = line.partition('#')
            text = text.strip()
            if not text:
                continue
            code = text.lstrip('!')
            if text.startswith('!'):
                with self.assertRaises(ValueError, msg=text) as refused:
                    cat.parse(code)
                self.assertEqual(str(refused.exception), why.strip(), text)
                with self.assertRaises(ValueError) as refused:
                    reader(code)
                self.assertEqual(str(refused.exception), why.strip(), text)
            else:
                self.assertEqual(python(code), reader(code), text)

    def test_codes_stay_ours(self):
        from runtime import registry
        for code in ('SLBNR3', 'LBNR5', 'KNTR4', 'PWF3', 'SPWF5', 'PWF2.5', 'CIMRS3-6-0.5', 'CIMRS5-10-1.0'):
            self.assertEqual(registry.find(code).id, ID, code)

    def test_voron_rows_have_codes(self):
        lines = {l.split('#')[0].strip() for l in (GEN / 'codes.txt').read_text().splitlines()}
        for code in ('SLBNR2', 'LBNR3', 'LBNR5', 'PWF3', 'PWF5', 'CIMRS5-10-1.0', 'CIMRS3-6-0.5'):
            self.assertIn(code, lines)


if __name__ == '__main__':
    unittest.main()

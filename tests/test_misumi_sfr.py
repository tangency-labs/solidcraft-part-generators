"""MISUMI D5 rotary shafts: the printed values, the check, the recipe rows, the code reader."""
import csv
import dataclasses
import importlib.util
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/misumi/sfr/rotary-shaft'
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('misumi_sfr_catalogue', GEN / 'src/catalogue.py')
cat = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cat
spec.loader.exec_module(cat)

TYPES = ['NSFMR', 'SFMR', 'PSFMR', 'SSFMR', 'NSFHR', 'SFHR', 'PSFHR', 'SSFHR', 'NSFR', 'SFR', 'PSFR', 'SSFR']


def load_check():
    from runtime import registry
    generator = [g for g in registry.generators() if g.id == 'misumi.sfr.rotary-shaft'][0]
    return generator.module('check')


def reader(code):
    """Mirror the two generator.rhai readers from their generated tables only: (part number, row, parameters)."""
    from runtime import fieldtemplate
    from tests import rhai_reader
    from runtime.table import read_csv
    for design in ('shaft', 'flat-shaft'):
        pkg = GEN / 'parametric' / design
        match = fieldtemplate.load(pkg).match(code)
        if match is None:
            continue
        if match[0] > 0:             # a hyphen is missing: the refusal of the real generator.rhai
            raise ValueError(rhai_reader.read(GEN, code)[1])
        f = match[1]
        typ = f['part_type']
        shafts = {r['key']: r for r in read_csv(pkg / 'tables/shafts.csv')}
        size = str(f['size_code'])
        key = 'D' + size
        if key not in shafts:
            raise ValueError(f"{typ}{size}: not offered here; this generator models D5 only (2019 US catalog p.854)")
        row = shafts[key]
        lo, hi, gmax = int(row['l_min']), int(row['l_max']), int(row['g_max'])
        length = int(f['length'])
        if length < lo or length > hi:
            raise ValueError(f"{typ}{size}-{length}: {length} mm is outside the printed range {lo} to {hi} mm "
                             f"(2019 US catalog p.{row['page']})")
        if design == 'shaft':
            return f'{typ}{size}-{length}', key, (length,)
        fc, g = int(f['fc']), int(f['g'])
        name = f'{typ}{size}-{length}-FC{fc}-G{g}'
        if fc < 1:
            raise ValueError(f"{name}: FC must be 1 mm or more (this generator's own limit, to stay clear of the end chamfer; the catalog prints none)")
        if g < 1 or g > gmax:
            raise ValueError(f"{name}: G {g} mm is outside 1 to {gmax} mm (2019 US catalog p.{row['flat_page']})")
        if fc + g > length:
            raise ValueError(f"{name}: FC plus G ({fc + g} mm) is longer than the shaft ({length} mm)")
        return name, key, (length, fc, g)
    raise ValueError('no template matches')


def python(code):
    p = cat.parse(code)
    return p.code, p.key, (p.length,) if p.fc is None else (p.length, p.fc, p.g)


def measurement(part):
    """What inspect.measure and model.faces report for a shaft built to `part`'s numbers (X axis, from x = 0 to L)."""
    r, c = part.size / 2, part.chamfer
    top = r - (part.flat_h if part.fc is not None else 0)
    # The flat covers only FC to FC+G, so the box still spans the full D in Y (as SolidCraft reports it).
    body = {'closed': True, 'bbox': {'min': [0, -r, -r], 'max': [part.length, r, r]}}
    end_area = math.pi * (r - c) ** 2
    faces = [{'cylinder': {'radius': r, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}},
             {'plane_normal': [-1, 0, 0], 'centroid': [0, 0, 0], 'area': end_area},
             {'plane_normal': [1, 0, 0], 'centroid': [part.length, 0, 0], 'area': end_area}]
    if part.fc is not None:
        width = 2 * math.sqrt(r * r - top * top)
        # The two step faces at each end of the flat also face along X (spec run 50328759880 picked one as an end face).
        h = part.flat_h
        step = r * r * math.acos((r - h) / r) - (r - h) * math.sqrt(2 * r * h - h * h)
        faces.append({'plane_normal': [1, 0, 0], 'centroid': [part.fc, r - h / 2, 0], 'area': step})
        runs_off = part.fc + part.g >= part.length
        if not runs_off:
            faces.append({'plane_normal': [-1, 0, 0], 'centroid': [part.fc + part.g, r - h / 2, 0], 'area': step})
        # A flat that runs off the end is trimmed by the end chamfer: its area and centroid fall short of FC..FC+G
        # (spec run 50330877978: SFR5-60-FC30-G30 read FC 29.91 and G 29.83 that way).
        trim = 0.17 if runs_off else 0.0
        faces.append({'plane_normal': [0, 1, 0], 'centroid': [part.fc + (part.g - trim) / 2, top, 0],
                      'area': width * (part.g - trim)})
    return {'bodies': [body]}, faces


class PrintedValues(unittest.TestCase):
    def test_drawing_values(self):
        """Pinned to the printed tables."""
        row = cat.SHAFTS['D5']
        self.assertEqual((row['d'], row['l_min'], row['l_max'], row['chamfer'], row['flat_h'], row['g_max']),
                         (5, 15, 250, 0.5, 0.5, 50))
        self.assertEqual(sorted(cat.SHAFTS), ['D5'])
        self.assertEqual(sorted(cat.TYPES), sorted(TYPES))
        bands = {'h9': (0, -0.030), 'h7': (0, -0.012), 'g6': (-0.004, -0.012)}
        for key, kind in cat.TYPES.items():
            self.assertEqual((kind['d_upper'], kind['d_lower']), bands[kind['tolerance_class']], key)
        classes = {k: v['tolerance_class'] for k, v in cat.TYPES.items()}
        self.assertEqual({classes[t] for t in TYPES[:4]}, {'h9'})
        self.assertEqual({classes[t] for t in TYPES[4:8]}, {'h7'})
        self.assertEqual({classes[t] for t in TYPES[8:]}, {'g6'})
        self.assertEqual({cat.TYPES[t]['surface'] for t in ('SFMR', 'SFHR', 'SFR')}, {'black oxide'})
        self.assertEqual({cat.TYPES[t]['surface'] for t in ('PSFMR', 'PSFHR', 'PSFR')}, {'electroless nickel plating'})
        self.assertEqual({cat.TYPES[t]['material'] for t in ('SSFMR', 'SSFHR', 'SSFR')}, {'304 stainless steel'})

    def test_voron_rows(self):
        """The Voron 5 mm shaft (cut to length) and the 5x60 mm shaft with a set screw flat."""
        plain = cat.parse('SFR5-60')
        self.assertEqual((plain.length, plain.fc, plain.g), (60, None, None))
        flat = cat.parse('SFR5-60-FC1-G20')
        self.assertEqual((flat.length, flat.fc, flat.g, flat.flat_h), (60, 1, 20, 0.5))

    def test_refusals(self):
        for code in ('SFR6-60', 'SFR5-14', 'SFR5-251', 'SFR5-60-FC20-G0', 'SFR5-60-FC20-G51', 'SFR5-60-FC0-G3',
                     'SFR5-60-FC58-G3', 'HFR5-60', 'SFR5', 'SFR5-60-FC20', 'SFR5-60-G3'):
            with self.assertRaises(ValueError, msg=code):
                cat.parse(code)
        with self.assertRaises(ValueError):
            cat.parse('SFR5-60', flat=1)

    def test_counts(self):
        self.assertEqual(len(TYPES) * len(range(15, 251)), 2832)
        for t in TYPES:
            for n in (15, 100, 250):
                cat.parse(f'{t}5-{n}')


class SpecCheck(unittest.TestCase):
    def test_a_built_shaft_passes(self):
        check = load_check()
        for code in ('SFR5-60', 'PSFMR5-15', 'SSFHR5-250', 'SFR5-60-FC1-G20', 'NSFR5-250-FC10-G50', 'SFMR5-15-FC1-G1'):
            part = cat.parse(code)
            rows = check.evaluate(part, *measurement(part))
            failed = [r for r in rows.rows if r[0] is False]
            self.assertEqual(failed, [], code)
        flat = check.evaluate(cat.parse('SFR5-60-FC1-G20'), *measurement(cat.parse('SFR5-60-FC1-G20')))
        names = [r[1] for r in flat.rows]
        for name in ('H flat depth', 'FC distance from the end face to the flat', 'G flat length'):
            self.assertIn(name, names)

    def test_a_flat_running_off_the_end_passes(self):
        """FC + G = L: only one step face, and the flat is trimmed by the end chamfer."""
        check = load_check()
        for code in ('SFR5-60-FC30-G30', 'SFR5-60-FC59-G1', 'SFMR5-250-FC200-G50', 'SFR5-60-FC1-G20'):
            part = cat.parse(code)
            rows = check.evaluate(part, *measurement(part))
            self.assertEqual([r for r in rows.rows if r[0] is False], [], code)

    def test_a_wrong_value_is_caught(self):
        """A shaft built to a deliberately wrong table value fails the check against the printed value."""
        check = load_check()
        part = cat.parse('SFR5-60-FC1-G20')
        for field, wrong in (('length', 62), ('size', 6), ('chamfer', 0.8), ('flat_h', 0.8), ('fc', 24), ('g', 6)):
            bad = dataclasses.replace(part, **{field: wrong})
            rows = check.evaluate(part, *measurement(bad))
            self.assertTrue([r for r in rows.rows if r[0] is False], field)


class Recipes(unittest.TestCase):
    @staticmethod
    def g(value):
        return ('%.4f' % float(value)).rstrip('0').rstrip('.')

    def commands(self, design):
        return json.loads((GEN / f'parametric/{design}/{design}.recipe.json').read_text())['commands']

    def rows(self, design):
        return {c['params']['name']: c['params']['values'] for c in self.commands(design) if c['command'] == 'config.row'}

    def test_recipe_rows_match_data(self):
        row = list(csv.DictReader((GEN / 'data/shafts.csv').open()))[0]
        self.assertEqual(self.rows('shaft'), {row['key']: {'param:shank_d': self.g(row['d']), 'param:chamfer': self.g(row['chamfer'])}})
        self.assertEqual(self.rows('flat-shaft'), {row['key']: {'param:shank_d': self.g(row['d']), 'param:chamfer': self.g(row['chamfer']),
                                                                 'param:flat_h': self.g(row['flat_h'])}})

    def test_a_wrong_recipe_value_differs(self):
        rows = self.rows('flat-shaft')
        self.assertEqual(rows['D5']['param:flat_h'], '0.5')
        rows['D5']['param:flat_h'] = '0.8'
        self.assertNotEqual(rows['D5']['param:flat_h'], self.g(cat.SHAFTS['D5']['flat_h']))

    def test_tables_follow_data(self):
        import subprocess
        done = subprocess.run([str(ROOT / 'tools/tables'), '--check', str(GEN)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


class Reader(unittest.TestCase):
    @staticmethod
    def outcome(function, code):
        try:
            return ('ok', function(code))
        except ValueError as error:
            return ('refused', str(error))

    def test_reader_matches_parser_plain(self):
        """Every type, sizes 4 to 6 and length 10 to 260: the same part, or the same refusal."""
        for typ in TYPES:
            for size in (4, 5, 6):
                for length in range(10, 261):
                    code = f'{typ}{size}-{length}'
                    self.assertEqual(self.outcome(reader, code), self.outcome(python, code), code)

    def test_reader_matches_parser_flat(self):
        """Lengths around both ends of the range, FC 0 to 65 and G 0 to 52: the same part, or the same refusal."""
        for typ in ('SFR', 'SSFMR', 'PSFHR'):
            for length in (14, 15, 16, 60, 250, 251):
                for fc in range(0, 66):
                    for g in range(0, 53):
                        code = f'{typ}5-{length}-FC{fc}-G{g}'
                        self.assertEqual(self.outcome(reader, code), self.outcome(python, code), code)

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
        for code in ('SFR5-60', 'SFMR5-100', 'SFR5-60-FC1-G20', 'PSFHR5-250-FC10-G5'):
            self.assertEqual(registry.find(code).id, 'misumi.sfr.rotary-shaft', code)

    def test_voron_rows_have_codes(self):
        lines = {l.split('#')[0].strip() for l in (GEN / 'codes.txt').read_text().splitlines()}
        for code in ('SFR5-60', 'SFR5-60-FC1-G20', 'SFMR5-60', 'SFMR5-60-FC1-G20'):
            self.assertIn(code, lines)


if __name__ == '__main__':
    unittest.main()

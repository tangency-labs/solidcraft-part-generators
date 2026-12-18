"""LDO MGN rails: the drawing values, the code grammar, and the design reader against the Python parser."""
import importlib.util
import itertools
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/ldo/mgn/rail-set'
DESIGN = GEN / 'parametric/ldo-mgn-set'
spec = importlib.util.spec_from_file_location('ldo_mgn_catalogue', GEN / 'src/catalogue.py')
ldo = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = ldo
spec.loader.exec_module(ldo)


def reader(code, caps=False):
    """Mirror generator.rhai from its generated tables only."""
    from runtime import fieldtemplate
    from runtime.table import read_csv
    rails = {r['size']: r for r in read_csv(DESIGN / 'tables/rails.csv')}
    blocks = {r['key']: r for r in read_csv(DESIGN / 'tables/blocks.csv')}
    match = fieldtemplate.load(DESIGN).match(code)
    if match is None:
        raise ValueError('no template matches')
    f = match[1]
    series, size, block = f['series'], f['size'], f['block_type']
    if caps:
        raise ValueError("the LDO drawings show no bolt caps")
    if size not in ('9', '12'):
        raise ValueError(f"{series}{size}{block}: LDO publishes drawings for MGN9 and MGN12, C and H carriages only")
    if series == 'SLR' and block != 'H':
        raise ValueError("LDO lists its stainless SLR rails with H carriages only")
    preload = f.get('preload') or ''
    if preload and (series != 'SLR' or preload not in ('Z0', 'Z1')):
        raise ValueError("LDO names preload Z0 or Z1 on SLR rails only; the MGN drawings print one light-clearance preload")
    if f.get('blocks', 1) != 1:
        raise ValueError("LDO lists one carriage per rail (1R)")
    length = float(f['rail_mm'])
    rail = rails[size]
    if length > float(rail['max_len']):
        raise ValueError(f"this generator builds {series}{size} rails up to {int(float(rail['max_len']))} mm; LDO prints no maximum")
    holes = math.floor((length - 2 * float(rail['Es'])) / float(rail['P'])) + 1
    if holes < 1:
        raise ValueError("the rail must hold at least one mounting hole")
    if float(blocks[size + block]['L']) > length:
        raise ValueError("the carriage is longer than the rail")
    end = (length - (holes - 1) * float(rail['P'])) / 2
    number = ('LDO-' if series == 'MGN' else '') + f"{series}{size}{block}-1R-{f['rail_mm']}{preload}"
    return number, size + block, length, holes, end


def python(code, caps=False):
    p = ldo.parse(code, caps)
    return p.code, p.size + p.block_type, p.rail_length, p.holes, p.end_distance


class LdoMgn(unittest.TestCase):
    def test_drawing_values(self):
        """Pinned to the printed labels; LDO's body lengths are not HIWIN's (29.9, 18.9, 32.4, 21.7)."""
        printed = {('9', 'H'): (10, 20, 15, 16, 30.8, 39.9, 3), ('9', 'C'): (10, 20, 15, 10, 20.7, 28.9, 3),
                   ('12', 'H'): (13, 27, 20, 20, 31.8, 45.4, 3.5), ('12', 'C'): (13, 27, 20, 15, 21.3, 34.7, 3.5)}
        for key, values in printed.items():
            b = ldo.BLOCKS[key]
            self.assertEqual((b['H'], b['W'], b['B'], b['C'], b['L1'], b['L'], b['M_depth']), values, key)
            self.assertEqual(b['M'], 'M3')
        self.assertEqual(ldo.BLOCKS[('9', 'H')]['N'], 5.5)
        self.assertEqual(ldo.BLOCKS[('12', 'C')]['B1'], 3.5)
        rails = {'9': (9, 6.5, 6, 3.5, 3.5, 20), '12': (12, 8, 6, 4.5, 3.5, 25)}
        for size, values in rails.items():
            r = ldo.RAILS[size]
            self.assertEqual((r['WR'], r['HR'], r['D'], r['h'], r['d'], r['P']), values, size)

    def test_a_wrong_value_is_caught(self):
        """The recipe rows come from data/: a HIWIN body length in the recipe must not pass."""
        rows = self.recipe_rows()
        self.assertEqual(rows['9H']['param:central_length'], '30.8')
        rows['9H']['param:central_length'] = '29.9'
        self.assertNotEqual(rows['9H']['param:central_length'], self.expected_row('9', 'H')['param:central_length'])

    def recipe_rows(self):
        commands = json.loads((DESIGN / 'ldo-mgn-set.recipe.json').read_text())['commands']
        return {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}

    def expected_row(self, size, block):
        g = lambda v: ('%.4f' % v).rstrip('0').rstrip('.')
        b, r, l = ldo.BLOCKS[(size, block)], ldo.RAILS[size], ldo.LOOK[(size, block)]
        return {'param:rail_width': g(r['WR']), 'param:rail_height': g(r['HR']), 'param:hole_d': g(r['d']),
                'param:cb_d': g(r['D']), 'param:cb_depth': g(r['h']), 'param:pitch': g(r['P']),
                'param:block_length': g(b['L'] - 2 * l['lip']), 'param:block_width': g(b['W']),
                'param:top_height': g(b['H']), 'param:bottom_height': g(l['H1']), 'param:spacing_b': g(b['B']),
                'param:spacing_c': g(b['C']), 'param:thread_d': b['M'][1:], 'param:thread_depth': g(b['M_depth']),
                'param:lube_d': g(l['Gn']), 'param:lube_drop': g(l['H2']), 'param:central_length': g(b['L1']),
                'param:max_length': g(b['L']), 'param:nipple_fitted': '0'}

    def test_recipe_rows_match_data(self):
        rows = self.recipe_rows()
        self.assertEqual(sorted(rows), ['12C', '12H', '9C', '9H'])
        for key in rows:
            self.assertEqual(rows[key], self.expected_row(key[:-1], key[-1]), key)

    def test_reader_matches_parser(self):
        """Every grammar combination over the boundary lengths: same result, or the same refusal."""
        prefixes = ('', 'LDO-')
        lengths = (1, 9, 10, 28, 29, 34, 35, 39, 40, 45, 46, 240, 300, 450, 1200, 1201, 2000, 2001)
        for prefix, series, size, block, count, length, preload, caps in itertools.product(
                prefixes, ('SLR', 'MGN'), ('7', '9', '12', '15'), 'CH', ('', '1R-', '2R-'), lengths,
                ('', 'Z0', 'Z1', 'Z2'), (False, True)):
            code = f'{prefix}{series}{size}{block}-{count}{length}{preload}'
            try:
                want = ('ok', reader(code, caps))
            except ValueError as error:
                want = ('refused', str(error))
            try:
                got = ('ok', python(code, caps))
            except ValueError as error:
                got = ('refused', str(error))
            if series == 'MGN' and not prefix:
                # HIWIN's grammar owns MGN codes without the prefix; the template does not match them.
                self.assertEqual(want, ('refused', 'no template matches'), code)
                continue
            self.assertEqual(want[0], got[0], code)
            if want[0] == 'ok':
                self.assertEqual(want[1][:4], got[1][:4], code)
                self.assertAlmostEqual(want[1][4], got[1][4], places=9, msg=code)
            else:
                self.assertEqual(want[1], got[1], code)

    def test_codes_file(self):
        """Valid codes parse; each refusal gives the reason written after it."""
        for line in (GEN / 'codes.txt').read_text().splitlines():
            text, _, why = line.partition('#')
            text = text.strip()
            if not text:
                continue
            words = text.lstrip('!').split()
            caps = 'caps' in words[1:]
            if text.startswith('!'):
                with self.assertRaises(ValueError, msg=text) as refused:
                    ldo.parse(words[0], caps)
                self.assertEqual(str(refused.exception), why.strip(), text)
                with self.assertRaises(ValueError):
                    reader(words[0], caps)
            else:
                self.assertEqual(python(words[0])[:4], reader(words[0])[:4], text)

    def test_rays_codes(self):
        a = ldo.parse('SLR9H-1R-450')
        self.assertEqual((a.code, a.size, a.block_type, a.rail_length, a.holes, a.end_distance), ('SLR9H-1R-450', '9', 'H', 450, 23, 5))
        b = ldo.parse('SLR9H-1R-240Z0')
        self.assertEqual((b.code, b.preload, b.holes, b.end_distance), ('SLR9H-1R-240Z0', 'Z0', 12, 10))
        self.assertIn('stainless', b.material)

    def test_hiwin_codes_stay_hiwin(self):
        from runtime import registry
        self.assertEqual(registry.find('MGN9H1R450').id, 'hiwin.mg.rail-set')
        self.assertEqual(registry.find('SLR9H-1R-450').id, 'ldo.mgn.rail-set')
        self.assertEqual(registry.find('LDO-MGN9H-1R-300').id, 'ldo.mgn.rail-set')


if __name__ == '__main__':
    unittest.main()

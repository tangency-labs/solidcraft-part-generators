"""LDO MGN rails: the drawing values, the code grammar, and the design reader against the Python parser."""
import importlib.util
import itertools
import json
from pathlib import Path
import sys
import unittest
import unittest.mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import rhai_reader

GEN = ROOT / 'vendors/ldo/mgn/rail-set'
DESIGN = GEN / 'parametric/ldo-mgn-set'
spec = importlib.util.spec_from_file_location('ldo_mgn_catalogue', GEN / 'src/catalogue.py')
ldo = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = ldo
spec.loader.exec_module(ldo)


def reader(code, caps=False):
    """Run the design's own generator.rhai (tests/rhai_reader.py)."""
    design = rhai_reader.readers(GEN)['ldo-mgn-set']
    found = design.templates.match(code)
    if found is None:
        raise ValueError('no template matches')
    design.operations, design.matched = 0, found[0]
    try:
        reply = design.call('resolve', {**found[1], 'options': {'caps': caps}})
    except rhai_reader.Refused as refusal:
        raise ValueError(refusal.message) from None
    p = reply['parameters']
    return reply['properties']['part_number'], reply['configuration'], p['rail_length'], p['hole_count'], p['end_distance']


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
        lengths = (1, 28, 29, 34, 35, 39, 40, 45, 46, 227, 300, 1200, 1201, 2000, 2001, 10000)
        for prefix, series, size, block, count, length, preload, caps in itertools.product(
                prefixes, ('SLR', 'SLRW', 'MGN'), ('7', '9', '12', '15'), 'CH', ('', '1R-', '2R-'), lengths,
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

    def test_printed_stainless_names(self):
        """Every size 9 and 12 name in LDO's bills of materials is accepted, C carriages included (S3, S4)."""
        for code, key in (('SLR9C-1R-227Z1', '9C'), ('SLR12C-1R-235Z1', '12C'), ('LDO-SLR12H-350Z0', '12H'),
                          ('LDO-SLR12H-400Z1', '12H'), ('LDO-SLR9H-350Z0', '9H'), ('LDO-SLR12H-300', '12H')):
            self.assertEqual(python(code), reader(code), code)
            self.assertEqual(python(code)[1], key)
        a = ldo.parse('SLR9C-1R-227Z1')
        self.assertEqual((a.code, a.holes, a.end_distance, a.block['L']), ('SLR9C-1R-227Z1', 11, 13.5, 28.9))

    def test_printed_names_that_are_not_modeled(self):
        for code in ('LDO-SLR7H-1R-150Z0', 'LDO-SLR15C-2R-250Z1', 'SLRW9C-1R-257Z1'):
            for read in (python, reader):
                with self.assertRaisesRegex(ValueError, 'not modeled', msg=code):
                    read(code)

    def test_spelling(self):
        """The checker reads and refuses the same spellings as the design: no leading zeros, ASCII only, one separator."""
        for code in ('SLR9H-1R-0450', 'SLR9H-01R-450', 'SLR09H-1R-450', '\u017fLR9H-1R-450', 'SLR9H-1R-\u0664\u0665\u0660',
                     'SLR9H-1R450', 'SLR9H--450', 'LDO-MGNW9C-1R-257', 'SLR9H-1R-450  Z0', 'SLR9H-1R-100000'):
            for read in (python, reader):
                with self.assertRaises(ValueError, msg=code):
                    read(code)
        for code in ('slr9h-1r-450z0', ' SLR9H-1R-450Z0 ', 'SLR9H-1R-450 Z0', 'SLR 9 H-1R-450-Z0'):
            self.assertEqual(python(code), reader(code), code)
            self.assertEqual(python(code)[0], 'SLR9H-1R-450Z0')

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


    def test_shifted_rail_holes_fail(self):
        """Holes moved along the rail keep count and pitch; only the two end distances catch it."""
        spec = importlib.util.spec_from_file_location('ldo_mgn_check', GEN / 'src/check.py')
        check = importlib.util.module_from_spec(spec)
        with unittest.mock.patch.dict(sys.modules, {'catalogue': ldo}):
            spec.loader.exec_module(check)
        part = ldo.parse('LDO-MGN12H-1R-400')

        def rows(shift):
            holes = [{'cylinder': {'origin': [part.end_distance + shift + j*part.rail['P'], 0, 0], 'axis': [0, 0, 1],
                                   'radius': part.rail[key]/2}} for key in ('d', 'D') for j in range(part.holes)]
            box = {'min': [0, -part.rail['WR']/2, 0], 'max': [part.rail_length, part.rail['WR']/2, part.rail['HR']]}
            reply = [{'bodies': [{'name': 'Rail', 'bbox': box}]}, {'faces': holes}] + [{'faces': []}]*3
            check.run_measure = lambda *args: reply
            return {r[1]: r[0] for r in check.check(part, DESIGN, None).rows if r[1].startswith('rail ')}

        good, shifted = rows(0), rows(.5)
        ends = [f'rail {key} E {end} (appearance E rule)' for key in ('d', 'D') for end in ('start', 'end')]
        self.assertTrue(all(good[name] for name in ends))
        self.assertEqual(sorted(name for name, ok in shifted.items() if good[name] and not ok), sorted(ends))

if __name__ == '__main__':
    unittest.main()

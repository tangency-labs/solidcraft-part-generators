"""Square support routing and independent printed flat-width measurement."""
import importlib
import math
import unittest

BASE = 'vendors.misumi.sth.flanged-shaft-support.src.'
s = importlib.import_module(BASE+'support')
c = importlib.import_module(BASE+'check')


def refusal(typ, size, sizes, types):
    """The rule of the catalog that an unavailable type and size breaks: the most specific one."""
    if typ == 'ATHS' and size in ('8M', '10M'):
        return '6061 aluminum not available for 8M or 10M'
    if types[typ]['long_sleeve'] == 'true' and float(sizes[size]['long_length']) == 0:
        return 'long sleeve only for starred sizes'
    return 'Available Types'


class SquareSupport(unittest.TestCase):
    def test_square_availability(self):
        for typ in s.SQUARE_TYPES:
            for size in s.SQUARE_SIZES:
                with self.subTest(code=typ+size):
                    if size not in s.SQUARE_AVAILABILITY[typ]:
                        with self.assertRaisesRegex(ValueError, refusal(typ, size, s.SQUARE_SIZES, s.SQUARE_TYPES)):
                            s.parse(typ+size)
                    else:
                        if typ in (s.THICK_TYPES | s.THICK_SQUARE_TYPES) and size in ('10', '12', '13'):
                            continue
                        part = s.parse(typ+size+'-MB')
                        self.assertTrue(part.square)
                        self.assertEqual(part.spec, s.SQUARE_SIZES[size])
                        self.assertIsNotNone(part.screws)

    def test_independent_width_missing_and_wrong_fail(self):
        for size, spec in s.SQUARE_SIZES.items():
            part = s.parse('STHSB'+size)
            for measured in (None, float(spec['square_width'])-1,
                             float(spec['square_width']), float(spec['square_width'])+1):
                rows = c.evaluate(part, {}, [], square_width=measured).rows
                row = next(r for r in rows if r[1] == 'square flange width K')
                self.assertEqual(row[0], measured == float(spec['square_width']))

    def test_flat_and_thickness_probes_are_inside_the_faces(self):
        for size, spec in s.SQUARE_SIZES.items():
            part = s.parse('STHSB'+size)
            h, k = float(spec['flange_d']), float(spec['square_width'])
            # Circle remains at all four extrema; diagonal flats intersect it.
            self.assertLess(h/math.sqrt(2), k)
            self.assertLess(k, h)
            for item in c.square_probe(part)['params']['items']:
                x,y,z = item['point']
                self.assertAlmostEqual(abs(y)+abs(z), k/math.sqrt(2))
                self.assertLess(math.hypot(y,z), h/2)
            for item in c.thickness_probe(part)['params']['items']:
                x,y,z = item['point']
                self.assertLess(abs(y)+abs(z), k/math.sqrt(2))
                self.assertGreater(math.hypot(y,z), float(spec['sleeve_d'])/2)

    def test_square_only_availability_exclusions(self):
        for code in ('SSTHS3', 'SSTHS4', 'SSTHS5', 'SSTHS18',
                     'ATHS8M', 'ATHS10M', 'ATHS13', 'ATHS18', 'ATHS30', 'ATHS50'):
            typ = code.rstrip('0123456789M')
            message = refusal(typ, code[len(typ):], s.SQUARE_SIZES, s.SQUARE_TYPES)
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, message):
                s.parse(code)

    def test_recipe_diagonal_flats_use_printed_k_for_every_row(self):
        import json
        from pathlib import Path
        commands = json.loads((Path(s.__file__).parent.parent /
                               'parametric/sth-square/sth-square.recipe.json').read_text())['commands']
        cuts = [item for item in commands if item['command'] == 'solid.extrude']
        self.assertEqual(len(cuts), 4)
        self.assertTrue(all(item['params']['operation'] == 'cut' for item in cuts))
        for item in commands:
            if item['command'] == 'config.row':
                size = item['params']['name'].rstrip('L')
                self.assertEqual(item['params']['values']['param:square_width'],
                                 s.SQUARE_SIZES[size]['square_width'])

class ThickSquareSupport(unittest.TestCase):
    def test_every_catalog_size_and_accessory(self):
        for typ, spec in s.THICK_SQUARE_TYPES.items():
            for size in s.THICK_SQUARE_SIZES:
                with self.subTest(code=typ+size):
                    if size not in s.THICK_SQUARE_AVAILABILITY[typ]:
                        with self.assertRaisesRegex(ValueError, refusal(typ, size, s.THICK_SQUARE_SIZES, s.THICK_SQUARE_TYPES)):
                            s.parse(typ+size)
                        continue
                    if typ in (s.THICK_TYPES | s.THICK_SQUARE_TYPES) and size in ('10', '12', '13'):
                        continue
                    part = s.parse(typ+size+'-MB')
                    self.assertTrue(part.square and part.thick)
                    self.assertEqual(part.spec['source'], 'S296')
                    self.assertEqual(part.screws['thread_d'], int(part.spec['thread_d']))
                    expected = float(part.spec['square_width'])
                    for measured in (None, expected-1, expected, expected+1):
                        rows = c.evaluate(part, {}, [], square_width=measured).rows
                        row = next(row for row in rows if row[1] == 'square flange width K')
                        self.assertEqual(row[0], measured == expected)
                        self.assertEqual(row[5], 'S296 p.296')

    def test_recipe_rows_use_independent_catalog_dimensions(self):
        import json
        from pathlib import Path
        commands = json.loads((Path(s.__file__).parent.parent /
            'parametric/sth-thick-square/sth-thick-square.recipe.json').read_text())['commands']
        for command in commands:
            if command['command'] != 'config.row':
                continue
            row = command['params']
            spec = s.THICK_SQUARE_SIZES[row['name'].rstrip('L')]
            for field in ('square_width', 'flange_d', 'sleeve_d', 'flange_t', 'pitch'):
                self.assertEqual(row['values']['param:'+field], spec[field])
            self.assertEqual(row['values']['param:length'],
                             spec['long_length' if row['name'].endswith('L') else 'length'])

"""tools/mass-compare on a small made-up generator: a part drawn right agrees with its printed mass, a hollow part drawn solid is reported,
an empty mass cell is listed as missing; the volumes a recipe gives for simple solids; and every map of the repository loads."""
import csv, json, math, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace

from runtime import mass_compare as mc, recipe_volume, registry

STEEL = {'steel': 8.0, 'plastic': 1.0}
MAP = '''
[[part]]
codes = 'P(?P<no>\\d+)'
data = "masses.csv"
find = "{no}"
printed = "mass_g"
unit = "g"
material = "steel"
limit = 5
why = "Hollow, declared: the back is open."
'''
# A bar of 10 x 20 x 50 mm (10 cm3, 80 g in this steel). Row 2 is printed as a hollow part of 40 g but drawn solid, row 3 has no mass.
MASSES = [['key', 'mass_g', 'source', 'page'], ['1', '80', 'S1', '7'], ['2', '40', 'S1', '7'], ['3', '', 'S1', '7'], ['4', '90', 'S1', '7']]


def box(name, size, corner=('0', '0', '0'), **more):
    return {'command': 'solid.box', 'params': {'name': name, 'corner': list(corner), **dict(zip(('length', 'width', 'height'), size)), **more}}


def cylinder(name, diameter, height, **more):
    return {'command': 'solid.cylinder', 'params': {'name': name, 'diameter': diameter, 'height': height, 'base': ['0', '0', '0'], 'axis': 'Z', **more}}


BAR = [{'command': 'parameters.add', 'params': {'name': 'len', 'expression': '50'}},
       box('Bar', ('10', '20', 'len'), operation='new', body_name='Bar')]


class Made(unittest.TestCase):
    """A generator with one design, in a temporary folder."""

    def setUp(self):
        held = tempfile.TemporaryDirectory()
        self.addCleanup(held.cleanup)
        self.root = Path(held.name)
        self.maps = self.root / 'maps'
        for folder in (self.maps, self.root / 'data', self.root / 'parametric' / 'bar', self.root / 'checks'):
            folder.mkdir(parents=True)
        with open(self.root / 'data' / 'masses.csv', 'w', newline='') as stream:
            csv.writer(stream, lineterminator='\n').writerows(MASSES)
        self.recipe(BAR)

    def recipe(self, commands):
        (self.root / 'parametric' / 'bar' / 'bar.recipe.json').write_text(json.dumps({'commands': commands}))

    def record(self, version, name, body):
        (self.root / 'checks' / version).mkdir(exist_ok=True)
        (self.root / 'checks' / version / f'{name}.txt').write_text(body)

    def run_map(self, text, *codes, reader=lambda folder, code: [('bar', 'only', {})]):
        (self.maps / 'made.up.part.toml').write_text(text)
        lines = [SimpleNamespace(code=code, name=code, valid=True, opts={}) for code in codes]
        generator = SimpleNamespace(id='made.up.part', dir=self.root, codes=lambda: lines)
        return mc.compare(generator, reader, self.maps, STEEL)


class Compared(Made):
    def test_a_part_drawn_right_agrees(self):
        result = self.run_map(MAP, 'P1')
        self.assertEqual(result.errors, [])
        line, = result.lines
        self.assertAlmostEqual(line.computed, 80, delta=0.8)
        self.assertAlmostEqual(line.difference, 0, delta=1)
        self.assertFalse(line.over)
        self.assertEqual((line.printed, line.source, line.page, line.volume_from), ('80', 'S1', '7', 'recipe'))

    def test_a_hollow_part_drawn_solid_is_reported_with_its_reason(self):
        line, = self.run_map(MAP, 'P2').lines
        self.assertAlmostEqual(line.difference, 100, delta=2)
        self.assertTrue(line.over)
        self.assertIn('Hollow', line.why)

    def test_a_missing_mass_is_listed_and_never_compared(self):
        result = self.run_map(MAP, 'P3')
        self.assertEqual((result.lines, result.errors), ([], []))
        self.assertEqual(result.missing, [('', '3', 'P3')])

    def test_a_missing_mass_inside_a_formula(self):
        result = self.run_map(MAP.replace('"mass_g"', '"mass_g * 2"'), 'P3')
        self.assertEqual((result.missing, result.errors), ([('', '3', 'P3')], []))

    def test_rows_no_code_reaches_are_named(self):
        result = self.run_map(MAP, 'P1', 'P2')
        self.assertEqual(result.unread, [('masses.csv (mass_g)', ['4'])])
        self.assertEqual(result.missing, [('', '3', '')])

    def test_a_code_without_a_data_row_is_an_error(self):
        self.assertIn('no row 9', self.run_map(MAP, 'P1', 'P9').errors[0])

    def test_the_limit(self):
        line, = self.run_map(MAP, 'P4').lines                         # 80 g drawn, 90 g printed: 11 % light
        self.assertTrue(line.over)
        line, = self.run_map(MAP.replace('limit = 5', 'limit = 15'), 'P4').lines
        self.assertFalse(line.over)

    def test_mass_per_length(self):
        text = MAP.replace('unit = "g"', 'unit = "kg/m"\nlength = "part.len"').replace('"mass_g"', '"mass_g / 50"')
        line, = self.run_map(text, 'P1').lines                        # 80 g over 50 mm is 1.6 kg/m
        self.assertAlmostEqual(line.computed, 1.6, delta=0.02)
        self.assertAlmostEqual(line.difference, 0, delta=1)

    def test_a_printed_range_counts_from_its_nearest_end(self):
        rows = [['key', 'mass_g'], ['1', '70-90'], ['2', '100-120']]
        with open(self.root / 'data' / 'masses.csv', 'w', newline='') as stream:
            csv.writer(stream, lineterminator='\n').writerows(rows)
        inside, light = self.run_map(MAP, 'P1', 'P2').lines
        self.assertEqual(inside.difference, 0)
        self.assertAlmostEqual(light.difference, -20, delta=1)

    def test_the_newest_check_record_with_the_code_is_used(self):
        self.record('0.9.0', 'P1', 'PASS  volume of the part   spec 1  got 1000.0  +-1 [S1]\n')
        self.record('0.10.0', 'P1', 'PASS  volume of the part   spec 1  got 5000.0  +-1 [S1]\nFAIL  bore   spec 1  got 7.0 [S1]\n')
        self.record('0.11.0', 'P2', 'PASS  volume of the part   spec 1  got 9.0  +-1 [S1]\n')
        line, = self.run_map(MAP + 'record = "volume of the part"\n', 'P1').lines
        self.assertAlmostEqual(line.computed, 40)
        self.assertEqual(line.volume_from, 'check record')

    def test_a_check_record_that_did_not_pass_gives_no_volume(self):
        text = MAP + 'record = "volume of the part"\n'
        good = 'PASS  volume of the part, left   spec 1  got 2500.0  +-1 [S1]\n'
        self.record('0.9.0', 'P1', good + 'PASS  volume of the part, right  spec 1  got 2500.0 [S1]\n')
        self.assertAlmostEqual(self.run_map(text, 'P1').lines[0].computed, 40)
        self.record('0.10.0', 'P1', good + 'FAIL  volume of the part, right  spec 1  got 2400.0 [S1]\n')
        result = self.run_map(text, 'P1', 'P2')
        self.assertEqual(result.lines, [])
        self.assertIn('did not pass', result.errors[0])
        self.assertIn('no check record says', result.errors[1])

    def test_a_code_no_reader_accepts_or_that_breaks_the_reader_is_an_error(self):
        def reader(folder, code):
            if code == 'P2':
                raise KeyError('row')
            return [] if code == 'P4' else [('bar', 'only', {})]
        result = self.run_map(MAP, 'P1', 'P2', 'P4', reader=reader)
        self.assertEqual([line.code for line in result.lines], ['P1'])
        self.assertEqual(len(result.errors), 2)
        self.assertIn('P4: no code reader accepts', result.errors[1])

    def test_a_broken_recipe_is_one_error_and_not_the_end_of_the_run(self):
        self.recipe(BAR + [box('Bad', ('10', '1/0', '5'), operation='cut')])
        result = self.run_map(MAP, 'P1', 'P2')
        self.assertEqual((result.lines, len(result.errors)), ([], 2))

    def test_codes_in_no_group_are_named(self):
        result = self.run_map(MAP, 'P1', 'Q7')
        self.assertEqual((result.outside, result.errors), (['Q7'], []))

    def test_a_body_of_the_map_that_no_code_has_is_an_error(self):
        bodies = MAP.replace('material = "steel"\n', '') + '[part.bodies]\n"Bar" = "steel"\n"Magnet" = "steel"\n'
        error, = self.run_map(bodies, 'P1').errors
        self.assertIn("'Magnet' of bodies", error)

    def test_a_row_no_code_reaches_is_tried_with_the_codes_the_map_names(self):
        def reader(folder, code):
            return [] if code == 'P4' else [('bar', 'only', {})]
        first, second = (result := self.run_map(MAP + 'also = ["P{key}"]\n', 'P1', reader=reader)).lines
        self.assertEqual((first.code, first.codes, first.note), ('P1', 1, ''))
        self.assertEqual((second.code, second.note), ('P2', mc.EXTRA))
        self.assertEqual(result.missing, [('', '3', 'P3')])
        self.assertEqual((result.unread, result.errors), ([('masses.csv (mass_g)', ['4'])], []))       # the reader refuses P4

    def test_where_leaves_out_other_data_rows(self):
        rows = [['key', 'label', 'mass_g'], ['1', 'mass', '80'], ['1', 'width', '20'], ['5', 'width', '20']]
        with open(self.root / 'data' / 'masses.csv', 'w', newline='') as stream:
            csv.writer(stream, lineterminator='\n').writerows(rows)
        result = self.run_map(MAP + 'where = "label == \'mass\'"\n', 'P1')
        self.assertEqual((result.lines[0].printed, result.unread, result.errors), ('80', [], []))

    def test_what_the_volume_leaves_out_stands_in_the_table(self):
        self.recipe(BAR + [box('Rib', ('10', '20', '0'), operation='add', targets=['Bar'])])
        result = self.run_map(MAP, 'P1')
        self.assertIn('Rib', result.lines[0].note)
        self.assertIn('Rib', mc.table([result]).splitlines()[1].split('\t')[-1])

    def test_open_is_not_an_explanation(self):
        self.assertFalse(self.run_map(MAP, 'P2').lines[0].open)
        self.assertTrue(self.run_map(MAP.replace('Hollow, declared', 'Open'), 'P2').lines[0].open)
        self.assertTrue(self.run_map(MAP.replace('why =', '# why ='), 'P2').lines[0].open)
        self.assertFalse(self.run_map(MAP.replace('Hollow, declared', 'Open'), 'P1').lines[0].open)

    def test_bodies_have_their_own_material_and_none_is_skipped_silently(self):
        self.recipe(BAR + [box('Cap', ('10', '20', '5'), ('0', '0', '50'), operation='new', body_name='Cap')])
        bodies = MAP.replace('material = "steel"\n', '') + '[part.bodies]\n"Bar" = "steel"\n'
        self.assertIn("body 'Cap'", self.run_map(bodies, 'P1').errors[0])
        line, = self.run_map(bodies + '"Cap" = "plastic"\n', 'P1').lines
        self.assertAlmostEqual(line.computed, 81, delta=0.8)
        line, = self.run_map(bodies + '[part.skip]\n"Cap" = "not in the printed mass"\n', 'P1').lines
        self.assertAlmostEqual(line.computed, 80, delta=0.8)

    def test_the_table_has_one_row_for_every_printed_mass(self):
        header, first, second, third = mc.table([self.run_map(MAP, 'P1', 'P2', 'P3')]).splitlines()
        self.assertEqual(third.split('\t')[12], 'missing')
        self.assertEqual(header.split('\t'), list(mc.COLUMNS))
        self.assertEqual(first.split('\t')[12], 'no')
        self.assertEqual(second.split('\t')[12], 'yes')


class BadMaps(Made):
    def test_what_a_map_may_not_say(self):
        for wrong, said in ((MAP.replace('"steel"', '"wood"'), 'no density'), (MAP.replace('unit = "g"', 'unit = "lb"'), 'unknown unit'),
                            (MAP.replace('unit = "g"', 'unit = "g/m"'), 'drawn length'), (MAP + 'color = "red"\n', 'unknown key'),
                            (MAP + 'also = ["P{key}"]\nrecord = "volume"\n', 'no check record'),
                            (MAP.replace('material = "steel"\n', ''), 'either material')):
            with self.subTest(said), self.assertRaisesRegex(mc.MapError, said):
                self.run_map(wrong, 'P1')


class Volumes(unittest.TestCase):
    def volume(self, *commands):
        found = recipe_volume.Model(list(commands)).volumes()
        self.assertEqual(len(found), 1)
        return next(iter(found.values()))

    def test_simple_solids(self):
        self.assertAlmostEqual(self.volume(box('A', ('10', '20', '30'), operation='new')), 6000, delta=1)
        whole = math.pi / 4 * 20 ** 2 * 50
        self.assertAlmostEqual(self.volume(cylinder('A', '20', '50', operation='new')), whole, delta=whole * 0.01)

    def test_a_cut_and_an_overlap_count_once(self):
        tube = self.volume(cylinder('A', '20', '50', operation='new', body_name='T'), cylinder('B', '10', '50', operation='cut', targets=['T']))
        want = math.pi / 4 * (20 ** 2 - 10 ** 2) * 50
        self.assertAlmostEqual(tube, want, delta=want * 0.01)
        both = self.volume(box('A', ('10', '10', '10'), operation='new', body_name='T'),
                           box('B', ('10', '10', '10'), ('5', '0', '0'), operation='add', targets=['T']))
        self.assertAlmostEqual(both, 1500, delta=15)

    def near(self, got, want, percent=1):
        self.assertAlmostEqual(got, want, delta=want * percent / 100)

    def outline(self, *points, plane='XY', **more):
        return [{'command': 'sketch.create', 'params': {'name': 'S', 'plane': plane, **more}},
                {'command': 'sketch.line', 'params': {'points': [list(point) for point in points], 'closed': True}}]

    def pushed(self, distance='10', **more):
        return {'command': 'solid.extrude', 'params': {'name': 'E', 'distance': distance, 'operation': 'new', **more}}

    def test_a_cone_a_turned_outline_and_a_ball(self):
        self.near(self.volume(cylinder('A', '20', '30', operation='new', top_diameter='10') | {'command': 'solid.cone'}),
                  math.pi * 30 / 12 * (20 ** 2 + 20 * 10 + 10 ** 2))
        ring = self.outline((0, 5), (20, 5), (20, 10), (0, 10))
        self.near(self.volume(*ring, {'command': 'solid.revolve', 'params': {'name': 'R', 'axis': 'X', 'operation': 'new'}}),
                  math.pi * (10 ** 2 - 5 ** 2) * 20)
        self.near(self.volume({'command': 'solid.sphere', 'params': {'name': 'B', 'center': [0, 0, 0], 'diameter': '20', 'operation': 'new'}}),
                  math.pi / 6 * 20 ** 3)

    def test_a_half_disk_keeps_its_area(self):
        half = [{'command': 'sketch.create', 'params': {'name': 'S', 'plane': 'XY'}},
                {'command': 'sketch.arc.three_point', 'params': {'start': [-10, 0], 'through': [0, 10], 'end': [10, 0]}},
                {'command': 'sketch.line', 'params': {'points': ['a1.end', 'a1.start']}}]
        edges = recipe_volume.Model([*half, self.pushed()]).sketches['S'].edges
        area = abs(sum(a * d - c * b for (a, b), (c, d) in edges)) / 2
        self.near(area, math.pi * 50, 1e-6)

    def test_a_sketch_fillet_rounds_the_corner(self):
        square = self.outline((0, 0), (20, 0), (20, 20), (0, 20))
        fillet = {'command': 'sketch.fillet', 'params': {'points': ['l1.end', 'l2.end', 'l3.end', 'l4.end'], 'radius': '10'}}
        model = recipe_volume.Model([*square, fillet, self.pushed()])
        self.assertEqual(model.notes, set())
        self.near(model.volumes()['Body1'], math.pi * 100 * 10)
        fillet['params']['radius'] = '15'                             # four of them do not fit: some corner stays square, and that is said
        self.assertTrue(recipe_volume.Model([*square, fillet, self.pushed()]).notes)

    def test_the_last_parameters_change_counts_and_a_row_comes_before_it(self):
        def add(name, value):
            return {'command': 'parameters.add', 'params': {'name': name, 'expression': value}}
        start = [add('a', '1'), add('b', '1'), add('c', '1'),
                 {'command': 'parameters.change', 'params': {'name': 'a', 'expression': '2'}},
                 {'command': 'parameters.change', 'params': {'changes': {'b': '3', 'c': 'a*4'}}}]
        row = {'command': 'config.row', 'params': {'name': 'big', 'values': {'param:b': '7'}}}
        self.assertEqual(recipe_volume.resolve([*start, row], 'big')[0], {'a': 2, 'b': 7, 'c': 8})
        with self.assertRaisesRegex(recipe_volume.Unsupported, 'after a configuration row'):
            recipe_volume.resolve([row, *start], 'big')

    def test_a_change_after_the_rows_may_only_repeat_a_row(self):
        def change(**values):
            return {'command': 'parameters.change', 'params': {'changes': values}}
        start = [*({'command': 'parameters.add', 'params': {'name': name, 'expression': '1'}} for name in 'ab'),
                 {'command': 'config.row', 'params': {'name': 'big', 'values': {'param:a': '7', 'param:b': '8'}}},
                 {'command': 'config.row', 'params': {'name': 'small', 'values': {'param:a': '3', 'param:b': '4'}}},
                 {'command': 'config.row', 'params': {'name': 'half', 'values': {'param:a': '5'}}}]
        self.assertEqual(recipe_volume.resolve([*start, change(a='3', b='4')], 'big')[0], {'a': 7, 'b': 8})
        for row, late in (('big', change(a='3', b='5')), ('half', change(a='3', b='4'))):
            with self.subTest(row), self.assertRaisesRegex(recipe_volume.Unsupported, 'after a configuration row'):
                recipe_volume.resolve([*start, late], row)

    def test_a_ring_of_cuts(self):
        def ring(angle):
            return [cylinder('A', '40', '10', operation='new', body_name='Disk'),
                    box('Gap', ('6', '4', '10'), ('10', '-2', '0'), operation='cut', targets=['Disk']),
                    {'command': 'solid.pattern.circular', 'params': {'name': 'Gaps', 'features': ['Gap'], 'axis': 'Z', 'count': '6',
                                                                     'angle': angle}}]
        disk = ring(360)
        whole = math.pi / 4 * 40 ** 2 * 10
        self.near(self.volume(*disk), whole - 6 * 6 * 4 * 10)
        self.near(self.volume(disk[0], disk[1]), whole - 6 * 4 * 10)
        with self.assertRaisesRegex(recipe_volume.Unsupported, 'circular pattern'):
            self.volume(*ring(180))

    def test_a_row_of_holes_and_a_suppressed_one(self):
        def holes(**more):
            return [box('A', ('100', '10', '10'), operation='new', body_name='Bar'),
                    {'command': 'sketch.create', 'params': {'name': 'H', 'plane': 'XY', 'offset': '10'}},
                    {'command': 'sketch.point', 'params': {'point': [10, 5]}},
                    {'command': 'solid.hole', 'params': {'name': 'Hole', 'sketch': 'H', 'diameter': '4', 'type': 'counterbore',
                                                         'cb_diameter': '8', 'cb_depth': '5', 'targets': ['Bar']}},
                    {'command': 'solid.pattern.rectangular', 'params': {'name': 'P', 'features': ['Hole'], 'dir1': 'X', 'count1': '5',
                                                                        'spacing1': '20'}}, *more.get('then', [])]
        one = math.pi / 4 * (8 ** 2 * 5 + 4 ** 2 * 5)
        self.near(self.volume(*holes()), 10000 - 5 * one)
        for off in ('Hole', 'H'):
            with self.subTest(off):
                self.near(self.volume(*holes(then=[{'command': 'timeline.suppress', 'params': {'feature': off, 'suppressed': True}}])), 10000)

    def test_overlapping_cuts_are_taken_away_once(self):
        self.assertEqual(recipe_volume.minus([(0, 10), (12, 20)], [(-1, 1), (3, 4), (9, 13), (19, 30)]), [(1, 3), (4, 9), (13, 19)])
        self.assertEqual(recipe_volume.minus([(0, 10)], [(0, 10)]), [])
        self.assertEqual(recipe_volume.minus([(0, 10)], []), [(0, 10)])
        self.near(self.volume(box('A', ('10', '10', '10'), operation='new'), box('B', ('10', '10', '4'), operation='cut'),
                              box('C', ('10', '10', '4'), ('0', '0', '2'), operation='cut'),
                              box('D', ('10', '10', '1'), operation='add')), 500)

    def test_a_shared_body_is_measured_once(self):
        known, bar = {}, box('A', ('10', '20', '30'), operation='new')
        first = recipe_volume.Model([bar]).volumes(known=known)
        self.assertEqual(recipe_volume.Model([bar]).volumes(known=known), first)
        self.assertEqual(len(known), 1)
        recipe_volume.Model([box('A', ('10', '20', '31'), operation='new')]).volumes(known=known)
        self.assertEqual(len(known), 2)

    def test_a_feature_without_its_body_is_left_out_and_named(self):
        model = recipe_volume.Model([box('A', ('10', '10', '10'), operation='new', body_name='Bar'),
                                     box('Boss', ('5', '5', '5'), ('0', '0', '10'), operation='add', targets=['Gone'])])
        self.near(model.volumes()['Bar'], 1000)
        self.assertIn('Boss', ''.join(model.notes))

    def test_what_it_does_not_know_is_refused_and_never_skipped(self):
        bar = box('A', ('10', '10', '10'), operation='new')
        open_outline = self.outline((0, 0), (20, 0), (20, 20))
        open_outline[1]['params']['closed'] = False
        for wrong, said in (([bar | {'params': {**bar['params'], 'taper': '3'}}], 'taper'), ([bar, {'command': 'body.scale', 'params': {}}], 'body.scale'),
                            ([*open_outline, self.pushed()], 'open outline'), ([*open_outline, self.pushed('100')], 'open outline'),
                            ([box('A', ('10', '10', 'size'), operation='new')], 'size'), ([box('A', ('10', '10', '2 +'), operation='new')], '2 +')):
            with self.subTest(said), self.assertRaisesRegex(recipe_volume.Unsupported, said.replace('+', '[+]')):
                self.volume(*wrong)

    def test_an_unknown_feature_is_refused(self):
        with self.assertRaises(recipe_volume.Unsupported):
            self.volume(box('A', ('1', '1', '1'), operation='new'), {'command': 'solid.loft', 'params': {'name': 'L', 'operation': 'new'}})


class Repository(unittest.TestCase):
    def test_every_map_loads_and_every_generator_is_listed_once(self):
        known, ids = mc.densities(), [generator.id for generator in registry.generators()]
        for name in ids:
            with self.subTest(name):
                mc.load_map(name, known)
        self.assertEqual(mc.unlisted(ids), ([], []))

    def test_every_density_has_a_source(self):
        with open(mc.DENSITIES, newline='') as stream:
            for row in csv.DictReader(stream):
                with self.subTest(row['material']):
                    self.assertTrue(row['source'].strip())
                    self.assertIn(row['basis'], ('page', 'nominal'))
                    self.assertGreater(float(row['g_cm3']), 0)


if __name__ == '__main__':
    unittest.main()

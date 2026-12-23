"""misumi.hxf.magnet-with-holder: the two readers, the refusals, the recipes and the checker."""
import copy
import importlib.util
import json
import sys
import unittest
from math import pi
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import rhai_reader  # noqa: E402

GEN = ROOT / 'vendors/misumi/hxf/magnet-with-holder'
spec = importlib.util.spec_from_file_location('holder_src', GEN / 'src/__init__.py', submodule_search_locations=[str(GEN / 'src')])
package = importlib.util.module_from_spec(spec)
sys.modules['holder_src'] = package
spec.loader.exec_module(package)
from holder_src import catalogue, check  # noqa: E402

READERS = rhai_reader.readers(GEN)


def lines():
    return [line for line in (GEN / 'codes.txt').read_text().splitlines() if line and not line.startswith('#')]


def offered():
    return [line for line in lines() if not line.startswith('!')]


def read(code):
    for design, reader in READERS.items():
        found = reader.parse(code)
        if found is not None:
            return (design, found[0]) if found[0] is not None else (None, found[1])
    return None, None


class Codes(unittest.TestCase):
    def test_rows_read_off_the_page(self):
        # code: D, L, d1, d2, seat depth, counterbore depth, thread
        for code, want in {'HXF13': (13, 10, 10, 11, 4, 4, 'M4'), 'HXUMN25': (25, 15, 21.5, 23, 6, 5.1, 'M6'),
                           'HXUS10': (10, 8, 7, 8, 3, 2.1, 'M4'), 'HXMN10': (10, 6, 7, 8, 1.5, 1, 'M4'),
                           'HXSNS20': (20, 10, 16.5, 18, 3, 2.5, 'M5'), 'HXG13': (13, 8, 10, 11, 6, 6, ''),
                           'HXGS16': (16, 6, 12, 13, 3.3, 3.3, ''), 'HXD13': (13, 4, 9.5, 11, 2, 1.5, ''),
                           'HXK10': (10, 6, 7, 8, 1.5, 1, 'M4'), 'HXE8': (8, 6, 5, 6, 2, 1.5, 'M3')}.items():
            p = catalogue.parse(code)
            got = (p.D, p.L, p.d1, p.d2, round(p.seat, 3), p.step, p.thread)
            self.assertEqual(got, want, code)
        self.assertEqual([catalogue.parse(c).S for c in ('HXE8', 'HXE10', 'HXE13', 'HXE16')], [.5, 1, 1, 1])
        self.assertEqual((catalogue.parse('HXG6').W, catalogue.parse('HXG6').B), (2, 3))

    def test_every_offered_code_in_both_readers(self):
        self.assertEqual(len(offered()), 129)
        for code in offered():
            part = catalogue.parse(code)
            design, reply = read(code)
            self.assertEqual((design, reply['configuration']), (part.design, part.key), code)
            self.assertEqual(reply['properties']['part_number'], code, code)
            self.assertEqual(reply['properties']['material'], part.material, code)

    def test_refusals_are_the_same_words(self):
        rejected = dict(line[1:].split('  # ', 1) for line in lines() if line.startswith('!'))
        for code, words in rejected.items():
            with self.assertRaises(ValueError, msg=code) as caught:
                catalogue.parse(code)
            self.assertEqual(str(caught.exception), words, code)
            self.assertEqual(read(code), (None, words), code)

    def test_samarium_types_start_at_6(self):
        for typ in ('HXU', 'HXUM', 'HXUS', 'HX', 'HXM'):
            for d in ('4', '5'):
                with self.assertRaisesRegex(ValueError, 'prints a dash'):
                    catalogue.parse(typ + d)

    def test_one_separator_after_the_type_is_read(self):
        for code in ('HXMN-S-20', 'HXMN-S 20', 'HXF.10'):
            self.assertTrue(catalogue.parse(code).code, code)

    def test_only_hxmn_s_is_south_in_front(self):
        for code in offered():
            reply = read(code)[1]
            south = 'pocket face S' in reply['properties']['description']
            self.assertEqual(south, catalogue.parse(code).part_type == 'HXMN-S', code)


def recipe(design):
    return json.loads((GEN / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def value(expression, names):
    text = str(expression).replace(' mm', '')
    return eval(text, {'__builtins__': {}}, names)    # our own recipe: numbers, names and + - * /


def rows_of(commands):
    return {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}


def row_names(commands, row):
    names = {c['params']['name']: float(c['params']['expression']) for c in commands
             if c['command'] == 'parameters.add' and c['params']['unit'] == 'mm'}
    names.update({k[6:]: float(v) for k, v in rows_of(commands)[row].items() if k.startswith('param:')})
    return names


class Recipes(unittest.TestCase):
    def test_bodies_of_every_row_are_the_checkers(self):
        for code in offered():
            part = catalogue.parse(code)
            commands = recipe(part.design)
            names = row_names(commands, part.key)
            made = {}
            for c in commands:
                p = c['params']
                if c['command'] == 'solid.cylinder' and p.get('operation') == 'new':
                    low = value(p['base'][2], names)
                    made[p['body_name']] = [value(p['diameter'], names), 0, low, low + value(p['height'], names)]
                if c['command'] == 'solid.cylinder' and p.get('targets') == ['Ring']:
                    made['Ring'][1] = value(p['diameter'], names)
            want = check.extents(part)
            self.assertEqual(sorted(made), sorted(want), code)
            for name in want:
                for got, exp in zip(made[name], want[name]):
                    self.assertAlmostEqual(got, exp, 6, f'{code} {name}')

    def test_holder_section_and_pockets_of_every_row(self):
        for code in offered():
            part = catalogue.parse(code)
            commands = recipe(part.design)
            names = row_names(commands, part.key)
            points = next(c['params']['points'] for c in commands if c['command'] == 'sketch.line')
            section = [(value(x, names), -value(z, names)) for x, z in points]
            R, L = part.D / 2, part.L
            want = [(0, 0), (R - part.back_c, 0), (R, part.back_c)]
            want += [(R, L - part.front_c), (R - part.front_c, L), (0, L)] if part.front_c else [(R, L), (0, L)]
            self.assertEqual([(round(a, 4), round(b, 4)) for a, b in section], [(round(a, 4), round(b, 4)) for a, b in want], code)
            cuts = {p['name']: (value(p['diameter'], names), value(p['base'][2], names)) for p in (c['params'] for c in commands)
                    if p.get('targets') == ['Holder'] and not p['name'].startswith('TapBore')}
            floors = sorted((round(d, 3), round(L - z, 3)) for d, z in cuts.values())
            expect = [(part.d1, part.seat), (part.d2, part.step)] if 'Seat' in cuts else [(part.d2, part.seat)]
            self.assertEqual(floors, sorted((round(d, 3), round(z, 3)) for d, z in expect), code)

    def test_every_row_has_its_own_thread_and_no_other(self):
        for code in offered():
            part = catalogue.parse(code)
            values = rows_of(recipe(part.design))[part.key]
            on = sorted(k[9:] for k, v in values.items() if k.startswith('suppress:') and not v)
            want = sorted([f'TapBore{part.thread}', f'Thread{part.thread}']) if part.thread else []
            self.assertEqual(on, want, code)

    def test_thread_picks_are_on_a_wall_that_exists(self):
        for design in READERS:
            commands = recipe(design)
            names = {c['params']['name']: float(c['params']['expression']) for c in commands
                     if c['command'] == 'parameters.add' and c['params']['unit'] == 'mm'}
            defaults = dict(names)
            bore = None
            for c in commands:
                p = c['params']
                if c['command'] == 'parameters.change':
                    names[p['name']] = float(p['expression'])
                if c['command'] == 'solid.cylinder' and p['name'].startswith('TapBore'):
                    bore = (value(p['base'][0], names), p['diameter'] / 2)
                if c['command'] == 'solid.thread':
                    x, y, z = p['faces'][0]['point']
                    self.assertAlmostEqual(x, bore[0] + bore[1], 6, design)
                    self.assertTrue(0 < z < names['body_l'] - names['seat_h'], design)
                    self.assertLess(x, names['od'] / 2 - names['back_c'], design)
                    self.assertEqual(y, 0)
            self.assertEqual(names, defaults, design)


def model(part, drill=None, gap=None):
    """Faces, box, circle edges and thread of the bodies the page shows, from the parsed part; `drill` and `gap` build another tap
    drill and another recess or cover thickness than the modeled ones."""
    def plane(side, z, area):
        return {'surface_type': 'plane', 'plane_normal': [0, 0, side], 'centroid': [0, 0, z], 'area': area}

    def box(name, outer, low, high, volume):
        return {'name': name, 'closed': True, 'bbox': {'min': [-outer / 2, -outer / 2, low], 'max': [outer / 2, outer / 2, high]},
                'volume_mm3': volume}

    faces = {'Holder': [plane(s, z, a) for (s, z), a in check.holder_faces(part, drill).items()] +
             [{'surface_type': 'cone'}] * (2 if part.front_c else 1)}
    edges = {'Holder': [{'start': [x + d / 2, 0, z], 'mid': [x - d / 2, 0, z], 'end': [x + d / 2, 0, z]}
                        for z, x, d in check.holder_circles(part, drill)]}
    bodies = [box('Holder', part.D, 0, part.L, check.holder_volume(part, drill))]
    for name, (outer, inner, low, high) in check.extents(part, gap).items():
        area = pi * (outer ** 2 - inner ** 2) / 4
        faces[name] = [plane(-1, low, area), plane(1, high, area)]
        bodies.append(box(name, outer, low, high, area * (high - low)))
    threads = []
    if part.thread:
        threads = [{'designation': part.thread, 'axis_point': [part.S, 0, 0], 'axis': [0, 0, 1], 'start': 0,
                    'end': part.L - part.seat}]
    return {'bodies': bodies}, faces, edges, threads


def failed(part, solid):
    return [row[1] for row in check.evaluate(part, *solid).rows if row[0] is False]


CASES = ['HXF4', 'HXUMN16', 'HXMN-S10', 'HXG13', 'HXGS8', 'HXD6', 'HXK16', 'HXE8']


class Checker(unittest.TestCase):
    def test_the_right_solid_passes(self):
        for code in offered():
            part = catalogue.parse(code)
            self.assertEqual(failed(part, model(part)), [], code)

    def test_turned_over_along_z_fails(self):
        for code in CASES:
            part = catalogue.parse(code)
            measurement, faces, edges, threads = copy.deepcopy(model(part))
            for body in measurement['bodies']:
                lo, hi = body['bbox']['min'][2], body['bbox']['max'][2]
                body['bbox']['min'][2], body['bbox']['max'][2] = part.L - hi, part.L - lo
            for group in faces.values():
                for face in group:
                    if 'centroid' in face:
                        face['centroid'][2] = part.L - face['centroid'][2]
                        face['plane_normal'][2] *= -1
            for group in edges.values():
                for edge in group:
                    for point in edge.values():
                        point[2] = part.L - point[2]
            self.assertIn('Holder: circle edges (z, center x, diameter)', failed(part, (measurement, faces, edges, threads)), code)

    def test_the_eccentric_hole_on_the_other_side_fails(self):
        part = catalogue.parse('HXE10')
        measurement, faces, edges, threads = copy.deepcopy(model(part))
        for edge in edges['Holder']:
            for point in edge.values():
                point[0] *= -1
        threads[0]['axis_point'][0] *= -1
        names = failed(part, (measurement, faces, edges, threads))
        self.assertIn('thread axis x (HXE: S toward +X)', names)
        self.assertIn('Holder: circle edges (z, center x, diameter)', names)

    def test_swapped_or_wrong_values_fail(self):
        for code in CASES:
            part = catalogue.parse(code)
            for name in ('D', 'L', 'd1', 'd2', 'B', 'H', 'W', 'S', 'back_c', 'front_c'):
                if not getattr(part, name):
                    continue
                wrong = copy.copy(part)
                setattr(wrong, name, getattr(part, name) + .1)
                if name == 'B' and part.design == 'pole-magnet':
                    continue                  # HXG: H = B + W is what the solid takes; data/pole.csv is checked below
                self.assertTrue(failed(part, model(wrong)), f'{code}: {name}')
            wrong = copy.copy(part)
            wrong.d1, wrong.d2 = part.d2, part.d1
            self.assertTrue(failed(part, model(wrong)), f'{code}: d1 and d2')

    def test_hxg_depth_is_magnet_plus_pole_piece(self):
        for code in offered():
            part = catalogue.parse(code)
            if part.design == 'pole-magnet':
                self.assertEqual(part.H, part.B + part.W, code)

    def test_recess_outside_the_printed_range_fails(self):
        for code in ('HXUMN10', 'HXMN10', 'HXD8', 'HXE8', 'HXGS8'):
            part = catalogue.parse(code)
            for recess in (part.recess_min - .05, part.recess_max + .05):
                wrong = copy.copy(part)
                wrong.recess = recess
                self.assertIn('Magnet: face behind the front face, within the printed range', failed(part, model(wrong)), code)

    def test_the_tap_drill_is_read_off_the_part_and_not_judged(self):
        for code in ('HXF4', 'HXUMN16', 'HXE8', 'HXK16'):
            part = catalogue.parse(code)
            for drill in (part.drill - .1, part.drill + .1):
                self.assertEqual(failed(part, model(part, drill=drill)), [], f'{code} {drill}')
            self.assertTrue(failed(part, model(part, drill=float(part.thread[1:]) + .1)), f'{code}: a hole over the thread size')

    def test_any_value_inside_a_printed_range_passes(self):
        for code in ('HXUMN10', 'HXMN10', 'HXD8', 'HXE8', 'HXK10'):
            part = catalogue.parse(code)
            for gap in (part.recess_min, part.recess_max):
                self.assertEqual(failed(part, model(part, gap=gap)), [], f'{code} {gap}')

    def test_cover_outside_the_printed_range_fails(self):
        part = catalogue.parse('HXK10')
        for gap in (part.recess_min - .05, part.recess_max + .05):
            self.assertIn('Cover: thickness, within the printed range', failed(part, model(part, gap=gap)), gap)

    def test_the_body_names_are_the_recipes(self):
        for code in CASES:
            part = catalogue.parse(code)
            made = {c['params']['body_name'] for c in recipe(part.design) if 'body_name' in c['params']}
            self.assertEqual(made, set(check.body_names(part)), code)


if __name__ == '__main__':
    unittest.main()

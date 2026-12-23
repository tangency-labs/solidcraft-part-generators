import copy
import csv
import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import rhai_reader  # noqa: E402

GEN = ROOT / 'vendors/misumi/se/cable-carrier'
spec = importlib.util.spec_from_file_location('cable_src', GEN / 'src/__init__.py', submodule_search_locations=[str(GEN / 'src')])
package = importlib.util.module_from_spec(spec)
sys.modules['cable_src'] = package
spec.loader.exec_module(package)
from cable_src import catalogue, check  # noqa: E402

READERS = rhai_reader.readers(GEN)


def offered():
    return [line.split()[0] for line in (GEN / 'codes.txt').read_text().splitlines() if line and line[0] not in '#!']


def rejected():
    return [line.split()[0][1:] for line in (GEN / 'codes.txt').read_text().splitlines() if line.startswith('!')]


def read(code):
    """(design, reply) or (None, message) from the rhai readers."""
    for design, reader in READERS.items():
        found = reader.parse(code)
        if found is not None:
            return (design, found[0]) if found[0] is not None else (None, found[1])
    return None, None


def rows(name):
    with (GEN / 'data' / (name + '.csv')).open(newline='') as stream:
        return {row['key']: row for row in csv.DictReader(stream)}


class Data(unittest.TestCase):
    def test_bracket_chains_add_up_to_the_end_length(self):
        flanges, sizes = rows('flanges'), rows('sizes')
        for row in sizes.values():
            f = flanges[row['series']]
            chain = sum(float(f[c] or 0) for c in ('first', 'gap', 'rest'))
            self.assertAlmostEqual(chain, float(row['end_len']), msg=row['key'])

    def test_rows_by_the_page(self):
        sizes = rows('sizes')
        self.assertEqual([sizes['14F-3'][c] for c in ('A', 'B', 'C', 'W', 'F', 'G', 'teeth')], ['19', '25', '38', '50', '23', '49.3', '4'])
        self.assertEqual([sizes['16F-2'][c] for c in ('C', 'W', 'F', 'G', 'teeth')], ['23', '37.5', '12', '35.5', '3'])
        self.assertEqual([sizes['08F-50'][c] for c in ('W', 'F', 'G', 'teeth')], ['58.2', '42', '58.2', '5'])
        self.assertEqual((sizes['08F-20']['F'], len(sizes)), ('', 12))
        self.assertEqual(rows('radii')['14F-100']['links_max'], '33')


class Codes(unittest.TestCase):
    def test_every_offered_code_in_both_readers(self):
        for code in offered():
            part = catalogue.parse(code)
            design, reply = read(code)
            self.assertEqual((design, reply['configuration']), (part.design, part.no), code)
            self.assertEqual(reply['properties']['part_number'], part.code, code)
            self.assertEqual(reply['parameters']['links'], code.split('-')[3], code)
            slit_z = 0 if part.slit == 'outer' else (part.A + part.B) / 2
            self.assertAlmostEqual(float(reply['parameters']['slit_z']), slit_z, msg=code)

    def test_every_size_row_has_a_code(self):
        self.assertEqual({f'{p.series}-{p.no}' for p in map(catalogue.parse, offered())}, set(catalogue.SIZES))

    def test_refusals_are_the_same_words(self):
        for code in rejected() + ['SE14F-3048-20', 'SE08F-16028-10']:
            with self.assertRaises(ValueError, msg=code) as caught:
                catalogue.parse(code)
            self.assertEqual(read(code), (None, str(caught.exception)), code)

    def test_the_nearer_14F_slot_is_right_of_the_comb_in_both_brackets(self):
        """Each bracket of the recipe measured by itself: comb direction, the face the screw head is on (the cable side), and the signed
        distance of each slot to the right of the comb, right = comb x face."""
        commands = json.loads((GEN / 'parametric/se14f/se14f.recipe.json').read_text())['commands']
        params, places = {}, {}
        for c in commands:
            p = c['params']
            if c['command'] == 'parameters.add' and p['unit'] != 'text':
                params[p['name']] = eval(p['expression'], {}, params)
            if c['command'] in ('solid.box', 'solid.cylinder'):
                places[p['name']] = [eval(str(v), {}, params) for v in p.get('corner', p.get('base'))]
        middle = params['links'] * params['pitch'] / 2
        for end in ('Fixed', 'Moving'):
            comb = 1 if places[end + 'Tooth'][0] > middle else -1
            face = 1 if places[end + 'Plate'][2] + params['plate_t'] / 2 < params['outer_h'] / 2 else -1
            right = (0, -comb * face, 0)                       # (comb, 0, 0) x (0, 0, face)
            signed = {}
            for slot in ('Near', 'Far'):
                ends = [places[end + 'Slot' + slot + 'End' + side][1] for side in ('Right', 'Left')]
                signed[slot] = sum(ends) / 2 * right[1]
            self.assertEqual((signed['Near'], signed['Far']), (params['side_y'] / 2, -params['side_y'] / 2), end)
            self.assertEqual(right[1], 1, end)                 # the two screw-head faces look opposite ways, so right is +y at both

    def test_the_brackets_match_the_recipe_places(self):
        """Every round hole and slot the recipe cuts in the starting row is one the checker expects."""
        for path in sorted(GEN.glob('parametric/*/*.recipe.json')):
            commands = json.loads(path.read_text())['commands']
            params = {}
            for c in commands:
                p = c['params']
                if c['command'] == 'parameters.add' and p['unit'] != 'text':
                    params[p['name']] = eval(p['expression'], {}, params)
            series = path.parent.name[2:].upper()
            no = commands[-1]['params']['row']
            radius = next(r for r in catalogue.RADII.values() if r['series'] == series)['radius']
            part = catalogue.parse(f'SE{series}-{no}-{radius}-{int(params["links"])}')
            made = set()
            for c in commands:
                p = c['params']
                if c['command'] == 'solid.cylinder' and p['axis'] == 'Z':
                    x, y = (eval(str(v), {}, params) for v in p['base'][:2])
                    made.add((round(x, 2), round(y, 2), round(eval(p['diameter'], {}, params) / 2, 2)))
            optional_off = series == '08F' and not part.F
            want = {(round(x, 2), round(y, 2), r) for x, y, z, r in check.circles(part) if part.sink_d is None or r != part.sink_d / 2}
            self.assertTrue(want <= made, f'{path.name}: {want - made}')
            self.assertTrue(optional_off or made <= want, f'{path.name}: {made - want}')


def model(part):
    """Faces, box and edges of the solid the recipe builds, from the parsed part."""
    L, B, A, t = part.links * part.P, part.B, part.A, part.plate
    first, last = check.span(part)
    faces = []

    def plane(axis, sign, at, **centroid):
        normal, centre = [0, 0, 0], [centroid.get('x', 0), centroid.get('y', 0), centroid.get('z', 0)]
        normal[axis], centre[axis] = sign, at
        faces.append({'plane_normal': normal, 'centroid': centre, 'surface_type': 'plane'})

    for z in ((B - A) / 2, t, B):
        plane(2, 1, z)
    for z in (0, B - t, (B + A) / 2):
        plane(2, -1, z)
    wall = (B - A) / 2
    for side in (-1, 1):
        plane(1, side, side * part.W / 2, x=L / 2)
        plane(1, side, side * part.G / 2, x=-1)
        plane(1, -side, side * part.C / 2, x=L / 2)
        plane(1, -side, side * 1, x=L / 2, z=wall / 2 if part.slit == 'outer' else B - wall / 2)
    plane(0, -1, -part.end_len)
    plane(0, 1, L + part.end_len)
    for i in range(part.teeth):
        y = (i - (part.teeth - 1) / 2) * part.comb_pitch
        plane(0, -1, first, y=y, z=t / 2)
        plane(0, 1, last, y=y, z=B - t / 2)
    for i in range(part.links + 1):
        faces.append({'cylinder': {'origin': [i * part.P, part.W / 2, B / 2], 'axis': [0, 1, 0], 'radius': .2 * B}})
    faces += [{'surface_type': 'cone'}] * (2 * len(part.sinks))
    edges = [{'start': [x - r, y, z], 'mid': [x + r, y, z], 'end': [x - r, y, z]} for x, y, z, r in check.circles(part)]
    measurement = {'bodies': [{'closed': True, 'bbox': {'min': [first, -max(part.W, part.G) / 2, 0],
                                                        'max': [last, max(part.W, part.G) / 2, B]}}]}
    return measurement, faces, edges


def failed(part, measurement, faces, edges):
    return [row[1] for row in check.evaluate(part, measurement, faces, edges).rows if row[0] is False or row[0] == 'FAIL']


def mirrored(measurement, faces, edges, axis):
    measurement, faces, edges = copy.deepcopy((measurement, faces, edges))
    box = measurement['bodies'][0]['bbox']
    box['min'][axis], box['max'][axis] = -box['max'][axis], -box['min'][axis]
    for face in faces:
        if 'centroid' in face:
            face['centroid'][axis] *= -1
            face['plane_normal'][axis] *= -1
        if 'cylinder' in face:
            face['cylinder']['origin'][axis] *= -1
    for edge in edges:
        for point in edge.values():
            point[axis] *= -1
    return measurement, faces, edges


CASES = ['SE045F-16-018-10', 'SZ045F-16-038-1', 'SE08F-16-028-4', 'SZ08F-50-048-40', 'SE14F-2-028-3', 'SZ14F-4-100-33',
         'SE16F-3-075-7', 'SZ16F-2-060-2']


class Checker(unittest.TestCase):
    def test_the_right_solid_passes(self):
        for code in CASES:
            part = catalogue.parse(code)
            self.assertEqual(failed(part, *model(part)), [], code)

    def test_the_mirror_image_fails(self):
        for code in CASES:
            part = catalogue.parse(code)
            self.assertTrue(failed(part, *mirrored(*model(part), axis=0)), code)
            if part.series == '14F':                     # only the slots have a handedness across the carrier
                self.assertIn('bracket holes and slots: place, side, diameter, countersink',
                              failed(part, *mirrored(*model(part), axis=1)), code)

    def test_swapped_letters_fail(self):
        swaps = [('A', 'B'), ('C', 'W'), ('W', 'G'), ('P', 'end_len')]
        for code in CASES:
            part = catalogue.parse(code)
            for one, other in swaps:
                a, b = getattr(part, one), getattr(part, other)
                if a == b:
                    continue
                wrong = copy.copy(part)
                setattr(wrong, one, b)
                setattr(wrong, other, a)
                self.assertTrue(failed(part, *model(wrong)), f'{code}: {one} and {other}')

    def test_an_unprinted_plate_or_slit_width_is_never_counted(self):
        for code in ('SE045F-16-018-10', 'SE14F-2-028-3'):
            part = catalogue.parse(code)
            other = copy.copy(part)
            other.plate += .4
            self.assertEqual(failed(part, *model(other)), [], code)
        part = catalogue.parse('SE08F-16-028-4')                 # here the plate is printed
        other = copy.copy(part)
        other.plate += .4
        self.assertTrue(failed(part, *model(other)))

    def test_a_slit_level_on_a_half_hundredth(self):
        part = catalogue.parse('SZ045F-16-038-6')                # B 12.5, A 9.4: the wall's middle is 11.725
        for by, wrong in ((1e-12, False), (-1e-12, False), (.006, True)):
            measurement, faces, edges = model(part)
            for face in faces:
                if face.get('plane_normal', [0, 0, 0])[1] and abs(face['centroid'][1]) == 1:
                    face['centroid'][2] += by
            self.assertEqual('slit in the inner circumference wall' in failed(part, measurement, faces, edges), wrong, by)

    def test_a_wrong_slit_side_or_link_count_fails(self):
        part = catalogue.parse('SE14F-3-048-8')
        for name, value in (('slit', 'inner'), ('links', 9), ('teeth', 3)):
            wrong = copy.copy(part)
            setattr(wrong, name, value)
            self.assertTrue(failed(part, *model(wrong)), name)


if __name__ == '__main__':
    unittest.main()

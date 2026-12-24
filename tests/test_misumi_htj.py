"""MISUMI blind joint screws, plates and Torx bits: the printed values, the two code readers and the recipe against the check."""
import csv
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from tests import rhai_reader

ID = 'misumi.htj.blind-joint'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)

VALID = ['HCJ5', 'HCJ6', 'HCJ8', 'HCJ8-45', 'HCJ8-60', 'SHCJ6', 'HTJXL25', 'HTJXL40']
# code: words the refusal must say
REFUSED = {
    'HTJ5': 'no shank or thread diameter', 'HTJ6': 'no shank or thread diameter', 'HTJ8': 'no shank or thread diameter',
    'HTJ-6': 'no shank or thread diameter', 'HTJ10': 'none of them is built',
    'SHCJ5': 'HCJ5', 'SHCJ8': 'HCJ8', 'SHCJ8-45': 'HCJ8-45', 'HCJ7': 'listed: 5, 6, 8, 8-45, 8-60',
    'HCJ845': 'did you mean HCJ8-45?', 'HCJ860': 'did you mean HCJ8-60?', 'HCJ6-SET1': 'order HCJ6', 'HCJ8-45-SET1': 'order HCJ8-45', 'HTJXL30': 'listed: 25, 40', 'HTJXL6': 'HTJXL40',
    'HTJXL5': 'HTJXL25', 'HTJXLT25': 'did you mean HTJXL25?',
}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READERS[design].parse(code)[0]['properties']['part_number'], None


def design_of(code):
    return rhai_reader.read(GEN.dir, code)[0]


def recipe(design):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


def values_of(code):
    """The parameter values of the recipe for this code: defaults, then the row, then what the reader sends."""
    design = design_of(code)
    reply = READERS[design].parse(code)[0]
    commands = recipe(design)
    values = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
    row = next(c['params']['values'] for c in commands
               if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row.items() if k.startswith('param:')})
    values.update(reply['parameters'])
    off = {k.removeprefix('suppress:') for k, v in row.items() if k.startswith('suppress:') and v}
    numbers = {}
    for name, value in values.items():
        try:
            numbers[name] = float(value)
        except ValueError:
            pass
    return design, numbers, off


def built(design, numbers, off):
    """What SolidCraft would measure, read off the recipe's own sketches and primitives (no booleans)."""
    at = lambda v: float(eval(v, {'__builtins__': {}, 'sqrt': math.sqrt}, numbers)) if isinstance(v, str) else float(v)
    sketches, name, bodies, threads = {}, None, {}, []

    def body(key):
        return bodies.setdefault(key, {'faces': [], 'edges': [], 'points': []})

    def plane(b, axis, centroid):
        normal = [0, 0, 0]
        normal[axis] = 1
        b['faces'].append({'surface_type': 'plane', 'plane_normal': normal, 'centroid': centroid})

    def extrude(b, x0, x1, loop):
        for (y0, z0), (y1, z1) in zip(loop, loop[1:] + loop[:1]):
            length = math.hypot(y1 - y0, z1 - z0)
            b['faces'].append({'surface_type': 'plane', 'plane_normal': [0, (z1 - z0) / length, -(y1 - y0) / length],
                               'centroid': [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]})
            for x in (x0, x1):
                b['edges'].append({'start': [x, y0, z0], 'mid': [x, (y0 + y1) / 2, (z0 + z1) / 2], 'end': [x, y1, z1]})
                b['points'].append([x, y0, z0])

    for command in recipe(design):
        kind, p = command['command'], command['params']
        if kind == 'sketch.create':
            name = p['name']
            plane_of = p['plane']
            sketches[name] = {'x': 0 if plane_of == 'XY' else at(plane_of['origin'][0]) if not _gone(off, name) else 0, 'points': []}
        elif kind in ('sketch.line', 'sketch.arc.three_point'):
            points = p['points'] if kind == 'sketch.line' else [p['start'], p['through'], p['end']]
            sketches[name]['raw'] = sketches[name].get('raw', []) + points
        elif kind == 'solid.revolve' and p['name'] not in off:
            b = body(p.get('body_name') or p['targets'][0])
            loop = [(at(x), at(r)) for x, r in sketches[p['sketch']]['raw']]
            for (x0, r0), (x1, r1) in zip(loop, loop[1:] + loop[:1]):
                if abs(x0 - x1) < 1e-9 and abs(r0 - r1) > 1e-9:
                    plane(b, 0, [x0, 0, 0])
                elif abs(r0 - r1) < 1e-9 and r0 > 0 and abs(x0 - x1) > 1e-9:
                    b['faces'].append({'surface_type': 'cylinder', 'cylinder': {'radius': r0, 'origin': [x0, 0, 0], 'axis': [1, 0, 0]}})
            for x, r in loop:
                if r > 0:
                    b['edges'].append({'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]})
                    if p.get('operation') != 'cut':
                        b['points'] += [[x, r, 0], [x, -r, 0], [x, 0, r], [x, 0, -r]]
        elif kind == 'solid.extrude' and p['name'] not in off:
            b = body(p.get('body_name') or p['targets'][0])
            sketch = sketches[p['sketch']]
            x0 = sketch['x']
            x1 = x0 + at(p['distance'])
            loop = [(at(y), at(z)) for y, z in sketch['raw']]
            points = list(b['points'])
            extrude(b, x0, x1, loop)
            if p['operation'] == 'cut':
                b['points'] = points
                plane(b, 0, [x1, 0, 0])
            else:
                plane(b, 0, [x0, 0, 0])
                plane(b, 0, [x1, 0, 0])
        elif kind == 'solid.box' and p['name'] not in off:
            b = body(p.get('body_name') or p['targets'][0])
            x, y, z = (at(v) for v in p['corner'])
            dx, dy, dz = at(p['length']), at(p['width']), at(p['height'])
            extrude(b, x, x + dx, [(y, z), (y + dy, z), (y + dy, z + dz), (y, z + dz)])
            plane(b, 0, [x, y + dy / 2, z + dz / 2])
            plane(b, 0, [x + dx, y + dy / 2, z + dz / 2])
        elif kind == 'solid.cylinder' and p['name'] not in off:
            body(p['targets'][0])['faces'].append(
                {'surface_type': 'cylinder', 'cylinder': {'radius': at(p['diameter']) / 2, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}})
        elif kind == 'solid.thread' and p['name'] not in off:
            length = at(p['length'])
            threads.append({'designation': p['designation'], 'axis': [1, 0, 0], 'axis_point': [0, 0, 0],
                            'start': numbers['length'] - length, 'end': numbers['length']})
    measured = {'bodies': [{'name': key, 'closed': True,
                            'bbox': {'min': [min(q[i] for q in b['points']) for i in range(3)],
                                     'max': [max(q[i] for q in b['points']) for i in range(3)]}} for key, b in bodies.items()]}
    return measured, {k: b['faces'] for k, b in bodies.items()}, {k: b['edges'] for k, b in bodies.items()}, threads


def _gone(off, sketch):
    return any(sketch.startswith(name) for name in off)


def results(code, change=None, mirror=None):
    design, numbers, off = values_of(code)
    numbers.update(change or {})
    measured, faces, edges, threads = built(design, numbers, off)
    if mirror is not None:
        flip(measured, faces, edges, threads, *mirror)
    part = GEN.parse(code)
    if part.part_type == 'HTJXL':
        faces, edges = faces['Bit'], edges['Bit']
    rows = checker.evaluate(part, measured, faces, edges, threads)
    return {r[1]: r[0] for r in rows.rows}


def flip(measured, faces, edges, threads, body, axis):
    """Mirror one body across the plane normal to `axis`."""
    for b in measured['bodies']:
        if b['name'] == body:
            lo, hi = b['bbox']['min'], b['bbox']['max']
            lo[axis], hi[axis] = -hi[axis], -lo[axis]
    for face in faces[body]:
        for key in ('centroid', 'plane_normal'):
            if key in face:
                face[key] = [-v if i == axis else v for i, v in enumerate(face[key])]
    for edge in edges[body]:
        for key in ('start', 'mid', 'end'):
            edge[key] = [-v if i == axis else v for i, v in enumerate(edge[key])]


def failed(found):
    return sorted(k for k, ok in found.items() if not ok)


class Printed(unittest.TestCase):
    def test_screw_bolts_as_printed(self):
        page = {'M5': ('5', '0.8', '15', '9.5', '2.75', '3', '1.56', '', '1.6'),
                'M8': ('8', '1.25', '20', '14', '4.4', '5', '2.6', '', '3.5'),
                'M12': ('12', '1.75', '29.4', '18', '4.5', '6', '3.6', '9.8', '8.4')}
        for key, row in page.items():
            self.assertEqual(tuple(cat.SCREWS[key][c] for c in ('m', 'p', 'l', 'a', 'e', 'b', 'c', 'd', 'e_ref')), row)

    def test_plates_and_bits_as_printed(self):
        page = {'5': '5.5 4 10 2 14 5 0.8 8.2', '6': '8.3 5 15 3 24 7.5 1.5 12.2', '8': '12.3 6 18 3.5 34 12 2.0 15.2',
                '8-45': '12.3 6 18 3.5 39 12 2.0 19.2'}
        for key, row in page.items():
            self.assertEqual(' '.join(cat.PLATES[key][c] for c in ('n', 'a', 'b', 'e', 'l', 'height', 'thk', 'k')), row)
        self.assertEqual([cat.BITS[k]['tip_b'] for k in ('25', '40')], ['4.40', '6.6'])

    def test_each_number_takes_its_screw_and_extrusions(self):
        self.assertEqual({k: (r['screw'], r['plate'], r['types']) for k, r in cat.SETS.items()},
                         {'5': ('M5', '5', 'HCJ'), '6': ('M8', '6', 'HCJ|SHCJ'), '8': ('M12', '8', 'HCJ'),
                          '8-45': ('M12', '8-45', 'HCJ'), '8-60': ('M12', '8-60', 'HCJ')})
        page = {'5': '5-2020 5-2040 5-2060 5-2080 5-4040', '6': '6-3030 6-3060 6-3090 6-30120 6-6060 6-6090 6-60120',
                '8': '8-4040 8-4080 8-40120 8-40160', '8-45': '8-4545 8-4590 8-45180', '8-60': '8-6060'}
        self.assertEqual({k: ' '.join(r['extrusions'].split('|')) for k, r in cat.SETS.items()}, page)

    def test_stainless_is_number_6_only(self):
        self.assertEqual([k for k, r in cat.SETS.items() if 'SHCJ' in r['types']], ['6'])


class Codes(unittest.TestCase):
    def test_both_readers_take_the_printed_codes(self):
        for code in VALID:
            self.assertEqual(python(code), (code, None), code)
            self.assertEqual(solidcraft(code), (code, None), code)

    def test_a_hyphen_after_the_type_reads_as_the_code(self):
        for typed, code in (('HCJ-6', 'HCJ6'), ('HTJXL-40', 'HTJXL40'), ('hcj8-45', 'HCJ8-45')):
            self.assertEqual(python(typed), (code, None), typed)
            self.assertEqual(solidcraft(typed), (code, None), typed)

    def test_both_readers_refuse_with_the_same_words(self):
        for code, words in REFUSED.items():
            number, message = python(code)
            self.assertIsNone(number, code)
            self.assertIn(words, message, code)
            self.assertEqual(solidcraft(code), (None, message), code)


class Recipe(unittest.TestCase):
    def test_every_code_passes_its_own_check(self):
        for code in VALID:
            self.assertEqual(failed(results(code)), [], code)

    def test_swapped_letters_fail(self):
        for code, a, b in (('HCJ6', 'head_d', 'plate_b'), ('HCJ6', 'head_h', 'hex_af'), ('HCJ6', 'plate_a', 'plate_e'),
                           ('HCJ6', 'plate_k', 'plate_l'), ('HCJ6', 'plate_h', 'plate_k'), ('HCJ8', 'neck_d', 'e_len'),
                           ('HCJ8-60', 'plate_h', 'plate_b'), ('HCJ8-60', 'plate_a', 'plate_h'), ('HTJXL25', 'tip_b', 'hex_f'),
                           ('HTJXL40', 'groove_e', 'tip_len')):
            numbers = values_of(code)[1]
            self.assertTrue(failed(results(code, {a: numbers[b], b: numbers[a]})), (code, a, b))

    def test_mirrored_parts_fail(self):
        for code, body, axis in (('HCJ6', 'Bolt', 0), ('HCJ6', 'Plate', 0), ('HCJ8', 'Bolt', 0), ('HCJ8-60', 'Plate', 0),
                                 ('HCJ8-60', 'Plate', 1), ('HTJXL25', 'Bit', 0)):
            self.assertTrue(failed(results(code, mirror=(body, axis))), (code, body, axis))

    def test_wrong_scaled_free_values_fail(self):
        self.assertIn('(C) socket depth', failed(results('HCJ6', {'hex_depth': 2.0})))
        self.assertIn('(e) thread starts this far from the seat', failed(results('HCJ6', {'e_len': 2.0})))
        self.assertIn('E butt end to groove center', failed(results('HTJXL25', {'groove_e': 8.0})))

    def test_thread_steps_name_every_bolt_size(self):
        names = {c['params']['designation'] for c in recipe('htj-screw-joint') if c['command'] == 'solid.thread'}
        self.assertEqual(names, {'M5', 'M8', 'M12'})


class SecondReading(unittest.TestCase):
    def test_both_bits_have_one_drive_end_groove(self):
        # E, F and L are shared by both bits, so the groove is too; the reference (B) does not scale it.
        self.assertEqual({values_of(c)[1]['groove_d'] for c in ('HTJXL25', 'HTJXL40')}, {float(cat.SCALED['groove_d']['value'])})
        self.assertEqual(cat.SCALED['groove_d']['value'], '4.7')

    def test_screw_joints_cite_the_right_hand_page(self):
        for table in (cat.SCREWS, cat.PLATES, cat.ANGLE, cat.SETS):
            self.assertEqual({r['page'] for r in table.values()}, {'2845'})
        self.assertEqual(GEN.parse('HCJ6').page, '2845')
        self.assertIn('p.2845', python('SHCJ5')[1])
        self.assertIn('p.2844', python('HTJ6')[1])

    def test_the_tapping_joint_refusal_claims_only_what_the_page_shows(self):
        # No.6 scaled against A would be larger than its 6.8 pilot hole.
        for code in ('HTJ5', 'HTJ6', 'HTJ8'):
            self.assertNotIn('smaller than that hole', python(code)[1])


if __name__ == '__main__':
    unittest.main()

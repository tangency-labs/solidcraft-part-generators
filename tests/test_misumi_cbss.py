"""MISUMI extra low and ultra low head screws: the printed values, the check, the recipe profiles and the two code readers."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.cbss.low-head-screw')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)


def words(text):
    return text.split()


# The dotted cells of 2019 US p.2394, one line per type.
EXTRA_LOW = {
    'CBSS': {'2': '4 5 6 8 10 12', '2.5': '4 5 6 8 10 12', '3': '6 8 10', '4': '6 8 10', '5': '8 10 12 16 20', '6': '8 10 12 16 20 25',
             '8': '8 10 12 16 20 25 30', '10': '10 12 16 20 25 30'},
    'CBSM': {'3': '6 8 10 12', '4': '6 8 10 12', '5': '6 8 10 12 16 20', '6': '6 8 10 12 16 20 25', '8': '6 8 10 12 16 20 25 30'},
    'CBSA': {'2': '4 5 6 8 10 12', '2.5': '5 6 8 10 12', '3': '4 5 6 8 10 12', '4': '5 6 8 10 12 16', '5': '6 8 10 12 16 20',
             '6': '6 8 10 12 16 20 25 30', '8': '6 8 10 12 16 20 25 30', '10': '10 12 16 20 25 30'},
    'CBSR': {'3': '6 8 10 12', '4': '6 8 10 12', '5': '6 8 10 12 16 20', '6': '6 8 10 12 16 20 25', '8': '6 8 10 12 16 20 25 30'},
    'CBSTS': {'2': '3 4 5 6 8 10 12', '2.5': '3 4 5 6 8 10', '3': '4 5 6 8 10 12 14 16', '4': '5 6 8 10 12 14 16 18 20',
              '5': '6 8 10 12 14 16 18 20 25', '6': '6 8 10 12 14 16 18 20 25 30', '8': '6 8 10 12 14 16 18 20 25 30',
              '10': '10 12 14 16 18 20 25 30'},
}
# p.2395: hexagon socket (all three types alike), then hexalobular (CBSSE and CBSKE alike, CBSTSE longer).
HEX = {'2': '3 4 5 6 8 10 12', '2.5': '3 4 5 6 8 10', '3': '4 5 6 8 10 12 14 16', '4': '5 6 8 10 12 14 16 18 20 25',
       '5': '6 8 10 12 14 16 18 20 25', '6': '6 8 10 12 14 16 18 20 25'}
LOBE = {'2': '3 4 5 6', '2.6': '3 4 5 6', '3': '4 5 6 8 10 12', '4': '5 6 8 10 12 16', '5': '8 10 12 16 20'}
LOBE_STAINLESS = {'2': '3 4 5 6 8 10 12', '2.6': '3 4 5 6 8 10 12', '3': '4 5 6 8 10 12 16', '4': '5 6 8 10 12 16 20 25',
                  '5': '8 10 12 16 20 25 30', '6': '8 10 12 16 20 25 30 35 40'}
PRINTED = {**EXTRA_LOW, **{t: HEX for t in ('CBSTSR', 'CBSTNR', 'CBSTBR')}, 'CBSSE': LOBE, 'CBSKE': LOBE, 'CBSTSE': LOBE_STAINLESS}


def evaluate_text(value, names):
    return float(eval(value, {'__builtins__': {}, 'sqrt': math.sqrt}, names)) if isinstance(value, str) else float(value)


def built(code):
    """(profile values, socket points, parameters) of the recipe for `code`, with the row and parameters of its reader."""
    part = GEN.parse(code)
    reply = READERS[part.design].parse(code)[0]
    commands = json.loads((GEN.dir / f'parametric/{part.design}/{part.design}.recipe.json').read_text())['commands']
    values = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items()})
    values.update(reply['parameters'])
    names = {k: float(v) for k, v in values.items() if k not in ('part_type', 'size_code')}
    lines = [c['params']['points'] for c in commands if c['command'] == 'sketch.line']
    arc = next(c['params'] for c in commands if c['command'] == 'sketch.arc.three_point')
    at = lambda p: (evaluate_text(p[0], names), evaluate_text(p[1], names))
    head = [at(p) for p in lines[0]]
    shape = {'head': head, 'arc_end': at(arc['end']), 'through': at(arc['through']), 'tip': at(lines[1][1]),
             'socket': [at(p) for p in lines[2]], 'depth': names['socket_depth']}
    return part, shape


def measured(shape):
    """inspect.measure, model.faces and model.edges of the revolved profile with its socket cut from the head top."""
    points = shape['head'] + [shape['arc_end'], shape['tip']]
    top, length = shape['head'][1][0], shape['tip'][0]
    outer = max(r for _, r in points)
    body = {'closed': True, 'bbox': {'min': [top, -outer, -outer], 'max': [length, outer, outer]}}
    shank = shape['arc_end'][1]
    faces = [{'cylinder': {'radius': r, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}} for r in (outer, shank)]
    faces += [{'plane_normal': [1, 0, 0], 'centroid': [x, 0, 0]} for x in (top, 0, length, top + shape['depth'])]
    socket = shape['socket']
    for (y0, z0), (y1, z1) in zip(socket, socket[1:] + socket[:1]):
        normal = (0, z1 - z0, y0 - y1)
        size = math.hypot(*normal[1:])
        faces.append({'plane_normal': [0, normal[1] / size, normal[2] / size],
                      'centroid': [top + shape['depth'] / 2, (y0 + y1) / 2, (z0 + z1) / 2]})
    edges = [{'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]} for x, r in points if r > 0]
    return {'bodies': [body]}, faces, edges


def failures(part, shape, mirror=False):
    measurement, faces, edges = measured(shape)
    if mirror:
        box = measurement['bodies'][0]['bbox']
        box['min'][0], box['max'][0] = -box['max'][0], -box['min'][0]
        for face in faces:
            if 'centroid' in face:
                face['centroid'] = [-face['centroid'][0], *face['centroid'][1:]]
        for edge in edges:
            for key in edge:
                edge[key] = [-edge[key][0], *edge[key][1:]]
    return {r[1] for r in checker.evaluate(part, measurement, faces, edges).rows if r[0] is False}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READERS[design if isinstance(design, str) else design.name].parse(code)[0]['properties']['part_number'], None


class Printed(unittest.TestCase):
    def test_every_dotted_cell_and_no_other(self):
        for typ, sizes in PRINTED.items():
            self.assertEqual({s: ls for s, (_, ls) in cat.size_rows(typ).items()}, {s: words(v) for s, v in sizes.items()}, typ)

    def test_head_height_and_its_footnotes(self):
        for typ, sizes in EXTRA_LOW.items():
            for size in sizes:
                want = 1.5
                if size == '2' and typ in ('CBSS', 'CBSA', 'CBSTS'):
                    want = 1.1
                if size == '2.5' and typ in ('CBSS', 'CBSA', 'CBSTS'):
                    want = 1.3
                if size == '3' and typ != 'CBSTS':
                    want = 1.3
                self.assertEqual(cat.EXTRA_LOW[typ + size]['head_h'], want, typ + size)

    def test_fillet_and_the_values_in_parentheses(self):
        base = {'2': .1, '2.5': .1, '3': .1, '4': .2, '5': .2, '6': .25, '8': .4, '10': .4}
        for key, row in cat.EXTRA_LOW.items():
            stainless = row['part_type'] == 'CBSTS'
            self.assertEqual(row['r_min'], .2 if stainless else base[str(row['size'])], key)
        self.assertEqual({t: cat.EXTRA_LOW[t + '10']['A'] for t in ('CBSS', 'CBSA', 'CBSTS')}, {'CBSS': 16, 'CBSA': 16, 'CBSTS': 15})
        self.assertEqual({s: r['r_min'] for s, r in cat.ULTRA_HEX.items()},
                         {'2': .1, '2.5': .1, '3': .1, '4': .2, '5': .2, '6': .25})
        self.assertEqual({s: (r['r_max'], r['socket_number']) for s, r in cat.ULTRA_LOBE.items()},
                         {'2': (.3, 4), '2.6': (.3, 5), '3': (.4, 6), '4': (.5, 8), '5': (.6, 10), '6': (.7, 20)})


class Shape(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failures(*built(line.code)), set())

    def test_the_socket_depth_is_at_the_printed_limit(self):
        for code, depth in (('CBSA6-12', 4.0), ('CBSA2-4', 1.2), ('CBSTSR4-10', 2.5), ('CBSKE4-10', .9), ('CBSTSE6-40', 1.2)):
            self.assertEqual(built(code)[1]['depth'], depth, code)

    def test_a_socket_without_a_floor_fails(self):
        level = 0
        for line in GEN.codes():
            if not line.valid:
                continue
            part, shape = built(line.code)
            measurement, faces, edges = measured(shape)
            floor = shape['head'][1][0] + shape['depth']
            level += abs(floor) < 1e-6
            faces.remove({'plane_normal': [1, 0, 0], 'centroid': [floor, 0, 0]})
            bad = {r[1] for r in checker.evaluate(part, measurement, faces, edges).rows if r[0] is False}
            self.assertIn('socket opens at the head top face and has a floor', bad, line.code)
        self.assertGreater(level, 0, 'no sample has its socket floor in the plane of the seat')

    def test_a_mirrored_screw_fails(self):
        for code in ('CBSA6-12', 'CBSTSR3-8', 'CBSKE5-16'):
            bad = failures(*built(code), mirror=True)
            self.assertIn('L underside to tip', bad, code)
            self.assertIn('head height, top face to underside', bad, code)

    def test_swapped_letters_fail(self):
        for code, a, b, name in (('CBSA6-12', 'A', 'head_h', 'A head diameter (Y)'), ('CBSA6-12', 'depth', 'r', 't socket depth'),
                                 ('CBSTSR4-10', 'B', 'depth', 'B across flats 0'), ('CBSKE5-16', 'head_h', 'r', 'r underside fillet, on the seat')):
            part, shape = built(code)
            setattr(part, a, getattr(part, b))
            self.assertTrue(failures(part, shape), (code, a, b, name))

    def test_a_chamfer_outside_20_to_42_degrees_fails(self):
        for code in ('CBSTSR4-10', 'CBSKE5-16'):
            for degrees, ok in ((20.5, True), (41.5, True), (19, False), (43, False)):
                part, shape = built(code)
                (x0, r0), (x1, r1) = shape['head'][2], shape['head'][3]
                shape['head'][2] = (x0, r1 - (x1 - x0) / math.tan(math.radians(degrees)))
                self.assertEqual('top face edge angle within 20 to 42 degrees' not in failures(part, shape), ok, (code, degrees))

    def test_a_square_top_edge_fails(self):
        part, shape = built('CBSTSR4-10')
        top = shape['head'][1][0]
        shape['head'][1:4] = [(top, part.A / 2)] * 3
        self.assertIn('top face edge angle within 20 to 42 degrees', failures(part, shape))

    def test_scaled_lengths_are_reported_never_verified(self):
        for code in ('CBSTSR3-8', 'CBSKE5-16'):
            part, shape = built(code)
            names = [r[1] for r in checker.evaluate(part, *measured(shape)).rows if r[0] is checker.GAP]
            self.assertTrue(any('chamfer' in n or 'dome' in n for n in names), names)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        for code in ('CBSA6-12', 'CBSKE5-16', 'CBSTSR3-8'):
            self.assertEqual(self.same(code), (code, None))

    def test_refusals_of_codes_txt(self):
        for line in GEN.codes():
            if not line.valid:
                with self.subTest(code=line.code):
                    self.assertIsNone(self.same(line.code)[0])

    def test_every_listed_code_and_no_other_length(self):
        for typ, sizes in PRINTED.items():
            for size, lengths in sizes.items():
                for length in range(2, 46):
                    code = f'{typ}{size}-{length}'
                    number, message = self.same(code)
                    self.assertEqual(number is not None, str(length) in words(lengths), (code, message))

    def test_near_codes_are_suggested(self):
        for code, suggestion in (('CBSS2.6-6', 'CBSS2.5-6'), ('CBSSE2.5-6', 'CBSSE2.6-6'), ('CBSTSR2.6-6', 'CBSTSR2.5-6'),
                                 ('CBSA612', 'CBSA6-12'), ('CBSA3.0-8', 'CBSA3-8')):
            self.assertIn(suggestion, self.same(code)[1], code)


if __name__ == '__main__':
    unittest.main()

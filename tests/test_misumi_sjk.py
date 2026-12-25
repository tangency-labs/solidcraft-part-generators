"""MISUMI screw jacks, leveling screws, leveling bolts and lock nuts (SJK, LVW, LVG, LVB, LLVB, LVN): the printed values, the recipes, the
check and the two code readers. No SolidCraft: the measurement replies are made from the numbers each recipe holds for a code, so a recipe
and a checker that disagree fail here."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.sjk.leveling-screw'
GEN = next(g for g in registry.generators() if g.id == ID)
DESIGNS = ('sjk-screw-jack', 'sjk-socket-screw', 'sjk-flat-screw', 'sjk-hex-bolt', 'sjk-lock-nut')
JACK, SOCKET, FLAT, BOLT, NUT = DESIGNS
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)


def recipe(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def command(design, wanted, **match):
    return next(c['params'] for c in recipe(design)
                if c['command'] == wanted and all(c['params'].get(k) == v for k, v in match.items()))


def number(raw, known):
    if not isinstance(raw, str):
        return float(raw)
    return float(eval(raw, {'__builtins__': {}, 'sqrt': math.sqrt}, {k: v for k, v in known.items() if not isinstance(v, str)}))


def values(code, **changed):
    """The parameters SolidCraft would hold for a code: defaults, the row, the reader's own, then the derived ones in order.
    -> (design, values, names of the features the row switches off)"""
    design = GEN.parse(code).design
    reply = READERS[design].parse(code)[0]
    row = command(design, 'config.row', name=reply['configuration'])['values']
    given = {k.removeprefix('param:'): v for k, v in row.items() if k.startswith('param:')}
    given.update(reply['parameters'])
    given.update(changed)
    out = {}
    for c in recipe(design):
        if c['command'] == 'parameters.add':
            p = c['params']
            raw = given.get(p['name'], p['expression'])
            out[p['name']] = str(raw) if p['unit'] == 'text' else number(raw, out)
    return design, out, {k.removeprefix('suppress:') for k, v in row.items() if k.startswith('suppress:') and v is True}


def solid(design, name, v):
    """The numbers of one cylinder: (diameter, start, end) along X."""
    p = command(design, 'solid.cylinder', name=name)
    start = number(p['base'][0], v)
    return number(p['diameter'], v), start, start + number(p['height'], v)


def section(design, name, v):
    """(points, circle diameters, offset) of one sketch."""
    points, circles, offset, inside = [], [], 0.0, False
    for c in recipe(design):
        p = c['params']
        if c['command'] == 'sketch.create':
            inside = p['name'] == name
            offset = number(p.get('offset', 0), v) if inside else offset
        elif inside and c['command'] == 'sketch.line':
            points = [(number(x, v), number(y, v)) for x, y in p['points']]
        elif inside and c['command'] == 'sketch.circle.center':
            circles.append(number(p['diameter'], v))
        elif c['command'] == 'sketch.finish':
            inside = False
    return points, circles, offset


def ring(radius, x):
    return {'start': [x, radius, 0], 'mid': [x, -radius, 0], 'end': [x, radius, 0]}


def cylinder(radius):
    return {'surface_type': 'cylinder', 'cylinder': {'radius': radius, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}}


def square_to_axis(xs):
    return [{'surface_type': 'plane', 'plane_normal': [1, 0, 0], 'centroid': [x, 0, 0]} for x in xs]


def prism(polygon, x, inside=False):
    out = []
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        size = math.hypot(*mid) * (-1 if inside else 1)
        out.append({'surface_type': 'plane', 'plane_normal': [0, mid[0] / size, mid[1] / size], 'centroid': [x, mid[0], mid[1]]})
    return out


def holes(design, prefix, v, off):
    """Both walls of every cross hole that is switched on."""
    out = []
    for i in (1, 2, 3):
        if prefix + str(i) in off:
            continue
        p = command(design, 'solid.cylinder', name=prefix + str(i))
        axis = [0, 0, 1] if p['axis'] == 'Z' else p['axis']
        base = [number(x, v) for x in p['base']]
        for side in (-1, 1):
            out.append({'surface_type': 'cylinder', 'centroid': [base[0], side * 5 * axis[1], side * 5 * axis[2]],
                        'cylinder': {'radius': number(p['diameter'], v) / 2, 'origin': base, 'axis': axis}})
    return out


def body(name, start, end, points):
    y, z = (max(abs(p[i]) for p in points) for i in (0, 1))
    return {'name': name, 'closed': True, 'bbox': {'min': [start, -y, -z], 'max': [end, y, z]}}


def thread(v, start, end):
    return {'designation': v['thread_size'], 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': start, 'end': end}


def disc(diameter):
    return [(diameter / 2, diameter / 2)]


def jack(design, v, off):
    head, _, under = section(design, 'HeadSection', v)
    top = under + v['head_h']
    shank, foot, _ = solid(design, 'Shank', v)
    bore = solid(design, 'ScrewBore', v)[0]
    screw = square_to_axis([foot, under, top]) + prism(head, under + v['head_h'] / 2) + [cylinder(shank / 2), cylinder(bore / 2)]
    screw += holes(design, 'WrenchHole', v, off)
    outline, hole, base = section(design, 'NutSection', v)
    nut = square_to_axis([base, base + v['nut_h']]) + prism(outline, base + v['nut_h'] / 2) + [cylinder(hole[0] / 2)]
    nut += holes(design, 'NutWrenchHole', v, off)
    bodies = [body('Screw', foot, top, head), body('Nut', base, base + v['nut_h'], outline)]
    edges = ([ring(bore / 2, foot), ring(bore / 2, top), ring(shank / 2, foot), ring(shank / 2, under)],
             [ring(hole[0] / 2, base), ring(hole[0] / 2, base + v['nut_h'])])
    return bodies, (screw, nut), edges, [thread(v, foot, under), thread(v, base, base + v['nut_h'])]


def socket(design, v, off):
    profile = section(design, 'ScrewProfile', v)[0]
    hexagon = section(design, 'SocketSection', v)[0]
    counter, outside, bore, length, floor = profile[0][1], profile[1][1], profile[3][1], profile[2][0], profile[4][0]
    faces = square_to_axis([0, v['socket_l'], floor, length]) + prism(hexagon, v['socket_l'] / 2, inside=True)
    faces += [cylinder(r) for r in (counter, outside, bore)]
    edges = [ring(outside, 0), ring(outside, length), ring(counter, v['socket_l']), ring(counter, floor), ring(bore, floor), ring(bore, length)]
    return [body('Screw', 0, length, disc(2 * outside))], (faces, []), (edges, []), [thread(v, 0, length)]


def flat(design, v, off):
    bar, start, end = solid(design, 'ScrewBar', v)
    bore = solid(design, 'ScrewBore', v)[0]
    faces = square_to_axis([start, v['wrench_l'], end]) + [cylinder(bar / 2), cylinder(bore / 2)]
    for name, index, side in (('FlatPlusY', 1, 1), ('FlatMinusY', 1, -1), ('FlatPlusZ', 2, 1), ('FlatMinusZ', 2, -1)):
        p = command(design, 'solid.box', name=name)
        near = number(p['corner'][index], v) + (0 if side > 0 else number(p['width' if index == 1 else 'height'], v))
        normal, center = [0, 0, 0], [number(p['corner'][0], v) / 2 + number(p['length'], v) / 2, 0, 0]
        normal[index], center[index] = side, near
        faces.append({'surface_type': 'plane', 'plane_normal': normal, 'centroid': center})
    _, circles, at = section(design, 'WasherSection', v)
    washer = square_to_axis([at, at + v['washer_t']]) + [cylinder(d / 2) for d in circles]
    edges = ([ring(bore / 2, start), ring(bore / 2, end), ring(bar / 2, v['wrench_l']), ring(bar / 2, end)], [])
    long = number(command(design, 'solid.thread')['length'], v)
    return ([body('Screw', start, end, disc(bar)), body('Washer', at, at + v['washer_t'], disc(max(circles)))], (faces, washer), edges,
            [thread(v, end - long, end)])


def bolt(design, v, off):
    head = section(design, 'HeadSection', v)[0]
    shank, _, end = solid(design, 'Shank', v)
    bore = solid(design, 'BoltBore', v)[0]
    faces = square_to_axis([0, v['head_t'], end]) + prism(head, v['head_t'] / 2) + [cylinder(shank / 2), cylinder(bore / 2)]
    edges = [ring(bore / 2, 0), ring(bore / 2, end), ring(shank / 2, v['head_t']), ring(shank / 2, end)]
    return [body('Bolt', 0, end, head)], (faces, []), (edges, []), [thread(v, v['head_t'], end)]


def lock_nut(design, v, off):
    outline = section(design, 'NutSection', v)[0]
    collar, _, end = solid(design, 'Collar', v)
    bore = solid(design, 'NutBore', v)[0]
    faces = square_to_axis([0, v['nut_t'], end]) + prism(outline, v['nut_t'] / 2) + [cylinder(collar / 2), cylinder(bore / 2)]
    edges = [ring(bore / 2, 0), ring(bore / 2, end), ring(collar / 2, v['nut_t']), ring(collar / 2, end)]
    return [body('Nut', 0, end, outline)], (faces, []), (edges, []), [thread(v, 0, end)]


SHAPES = {JACK: jack, SOCKET: socket, FLAT: flat, BOLT: bolt, NUT: lock_nut}


def built(code, **changed):
    design, v, off = values(code, **changed)
    bodies, faces, edges, threads = SHAPES[design](design, v, off)
    return {'bodies': bodies}, faces, edges, threads


def results(code, measured):
    return {r[1]: r[0] for r in checker.evaluate(GEN.parse(code), *measured).rows}


def failed(code, measured):
    return {name for name, ok in results(code, measured).items() if not ok}


def turned(measured, length):
    """The same part end for end: every x becomes length - x."""
    measurement, faces, edges, threads = json.loads(json.dumps(measured))
    for b in measurement['bodies']:
        low, high = b['bbox']['min'][0], b['bbox']['max'][0]
        b['bbox']['min'][0], b['bbox']['max'][0] = length - high, length - low
    for f in (f for one in faces for f in one):
        if 'centroid' in f:
            f['centroid'][0] = length - f['centroid'][0]
        if 'cylinder' in f:
            f['cylinder']['origin'][0] = length - f['cylinder']['origin'][0]
    for p in (p for one in edges for e in one for p in e.values()):
        p[0] = length - p[0]
    for t in threads:
        t['start'], t['end'] = length - t['end'], length - t['start']
    return measurement, faces, edges, threads


def valid_codes():
    return [line.code for line in GEN.codes() if line.valid]


def printed(design, columns):
    return {k: ' '.join(str(r[c]) for c in columns.split()) for k, r in cat.SIZES[design].items()}


class Printed(unittest.TestCase):
    """Typed again from pp.1714 and 1715."""

    def test_screw_jacks(self):
        self.assertEqual(printed(JACK, 'B M pitch d'), {'17': '17 10 1 5.5', '19': '19 12 1 7', '24': '24 16 1.5 9', '27': '27 20 1.5 11'})
        self.assertEqual({k: (r['L_min'], r['L_max']) for k, r in cat.STROKES.items()}, {'10': (30, 40), '20': (40, 60), '30': (50, 80)})

    def test_leveling_screws(self):
        self.assertEqual(printed(SOCKET, 'M pitch B d H1 H l_min l_max'),
                         {'12': '12 1 6 3.5 4 8.5 10 30', '16': '16 1.5 8 4.5 5 12 15 40', '20': '20 1.5 10 5.5 6 13 15 40',
                          '24': '24 1.5 14 6.5 8 17 20 50', '30': '30 1.5 17 9 10 22 25 60'})
        self.assertEqual({k: r['lengths'] for k, r in cat.SIZES[SOCKET].items()},
                         {'12': '10|15|20', '16': '15|20|30', '20': '15|20|25|35|40', '24': '20|25|30|40', '30': '25|30|40'})
        screw = {'12': '12 1 10 6 6', '16': '16 1.5 12 8 8', '20': '20 1.5 17 9 10', '24': '24 1.5 19 9 10', '30': '30 1.5 22 12 12'}
        self.assertEqual(printed(FLAT, 'M pitch B d T'), {**screw, **{k + 'S': v for k, v in screw.items()}})
        self.assertEqual(printed(FLAT, 'D d1 t'),
                         {'12': '10 4.5 1.6', '16': '16 5.5 2', '20': '16 6.5 3.2', '24': '16 6.5 3.2', '30': '20 8.5 3',
                          '12S': '10 4.5 1.5', '16S': '12 5.5 2', '20S': '13 6.5 3', '24S': '13 6.5 3', '30S': '22 8.5 3'})

    def test_leveling_bolts_and_lock_nuts(self):
        self.assertEqual(printed(BOLT, 'M pitch d T B l_min l_max'),
                         {'8': '8 0.75 3.5 4 13 5 50', '10': '10 1 5.5 4 17 10 60', '12': '12 1 7 5 19 10 60', '16': '16 1.5 9 5 22 15 80',
                          '20': '20 1.5 13 5 27 15 100', '24': '24 1.5 17 8 32 20 100', '30': '30 1.5 23 8 36 25 120',
                          '8T': '8 0.75 3.5 13 13 5 35', '10T': '10 1 5.5 16 17 10 55', '12T': '12 1 7 18 19 10 60', '16T': '16 1.5 9 20 22 15 70',
                          '20T': '20 1.5 13 24 27 15 80', '24T': '24 1.5 17 28 32 20 80', '30T': '30 1.5 23 30 36 25 80'})
        self.assertEqual(printed(NUT, 'M pitch T B'), {'8': '8 0.75 4 13', '10': '10 1 4 17', '12': '12 1 5 19', '16': '16 1.5 5 22',
                                                       '20': '20 1.5 5 27', '24': '24 1.5 8 32', '30': '30 1.5 8 36'})


class Shape(unittest.TestCase):
    def test_every_code_passes_its_check(self):
        for code in valid_codes():
            with self.subTest(code=code):
                self.assertEqual(failed(code, built(code)), set())

    def test_a_wrong_or_swapped_value_fails(self):
        cases = {'SJKB17-20-NR': [dict(head_af=19), dict(bore_d=10, thread_d=5.5), dict(head_h=8), dict(nut_h=20), dict(wrench_d=5), dict(nr_x=6),
                                  dict(thread_size='M10x1.5')],
                 'LVW16-20': [dict(socket_l=12, cbore_l=5), dict(socket_af=4.5, bore_d=8), dict(length=15), dict(thread_d=20), dict(thread_size='M16x2')],
                 'LVGS16-20': [dict(wrench_l=20, length=8), dict(wrench_af=8), dict(bore_d=5.5, washer_hole=8), dict(washer_d=16), dict(washer_t=1.6)],
                 'LVB12-15': [dict(head_t=15, length=5), dict(head_af=17), dict(bore_d=5.5), dict(thread_d=10), dict(thread_size='M12')],
                 'LLVBM24-30': [dict(head_t=30, length=28), dict(head_t=8)],
                 'LVN20': [dict(nut_t=2, collar_h=5), dict(nut_af=26), dict(thread_d=16), dict(thread_size='M20')]}
        for code, changes in cases.items():
            for changed in changes:
                with self.subTest(code=code, changed=changed):
                    self.assertTrue(failed(code, built(code, **changed)))

    def test_the_part_turned_end_for_end_fails(self):
        for code in ('SJKB17-20', 'LVW16-20', 'LVGB16-20', 'LVB12-15', 'LVN20'):
            measured = built(code)
            bodies = measured[0]['bodies']
            length = max(b['bbox']['max'][0] for b in bodies[:2 if code.startswith('SJK') else 1])
            with self.subTest(code=code):
                self.assertTrue(failed(code, turned(measured, length)))

    def test_nr_holes_are_in_the_nut_only_with_nr(self):
        with_holes, without = built('SJKB17-20-NR'), built('SJKB17-20')
        self.assertIn('no wrench holes in the nut without NR', failed('SJKB17-20', with_holes))
        self.assertIn('six wrench holes in the nut, one in each flat', failed('SJKB17-20-NR', without))

    def test_a_wrong_hexagon_direction_fails(self):
        for code in ('LVW16-20', 'LVB12-15', 'LVN20', 'SJKB17-20'):
            measurement, faces, edges, threads = built(code)
            other = [dict(f, plane_normal=[f['plane_normal'][i] for i in (0, 2, 1)], centroid=[f['centroid'][i] for i in (0, 2, 1)])
                     if 'plane_normal' in f else f for f in faces[0]]
            with self.subTest(code=code):
                self.assertTrue(failed(code, (measurement, (other, faces[1]), edges, threads)))

    def test_a_missing_body_fails(self):
        for code in ('SJKB17-20', 'LVGB16-20'):
            measurement, faces, edges, threads = built(code)
            self.assertIn('closed bodies', failed(code, ({'bodies': measurement['bodies'][:1]}, (faces[0], []), (edges[0], []), threads)))

    def test_a_cylinder_face_with_a_normal_is_not_a_flat(self):
        measurement, faces, edges, threads = built('LVB12-15')
        extra = dict(cylinder(6), plane_normal=[0, 1, 0], centroid=[10, 6, 0])
        self.assertEqual(failed('LVB12-15', (measurement, (faces[0] + [extra], []), edges, threads)), set())

    def test_values_that_are_not_printed_are_never_passes(self):
        cases = {'SJKB17-20-NR': ['threaded part below the head', 'top face of the head to the centers of its wrench holes',
                                  'diameter of the wrench holes in the nut', 'depth of the wrench holes'],
                 'LVGB16-20': ['washer to the wrench end', 'corners of the wrench end'], 'LVB12-15': ['neck between the head and the thread'],
                 'LVW16-20': ['thread end chamfers']}
        for code, names in cases.items():
            found = results(code, built(code))
            for name in names:
                self.assertEqual(found[name], 'GAP', name)

    def test_the_jack_is_drawn_at_the_shortest_printed_length_and_the_screw_stays_inside(self):
        for code in ('SJKB17-10', 'SJKB19-20', 'SJKS27-30'):
            part = GEN.parse(code)
            _, v, _ = values(code)
            with self.subTest(code=code):
                self.assertEqual(v['length'], part.limits[0])
                self.assertGreaterEqual(v['length'] - v['head_h'] - v['screw_l'], 0)
                self.assertGreater(v['screw_l'], part.limits[1] - part.limits[0])      # at the longest printed L the thread is still in the nut

    def test_recipe_rows_and_statics(self):
        for design in DESIGNS:
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [], design)
            rows = [c['params']['name'] for c in recipe(design) if c['command'] == 'config.row']
            wanted = [k + tail for k in cat.SIZES[design] for tail in (('', 'NR') if design == JACK else ('',))]
            self.assertEqual(rows, wanted)


class Readers(unittest.TestCase):
    def read(self, code):
        design, message = rhai_reader.read(GEN.dir, code)
        rhai = (None, message) if design is None else (READERS[design].parse(code)[0]['properties']['part_number'], None)
        try:
            return rhai, (GEN.parse(code).code, None)
        except ValueError as error:
            text = str(error)
            # A shape that no template reads gets its message from SolidCraft, not from a reader.
            return rhai, (None, 'no template' if rhai[1] == 'no template' and text.startswith('`') and text.endswith(' ordering code') else text)

    def test_the_two_readers_agree_on_every_type_size_and_length(self):
        for typ in [*cat.TYPES, *cat.MISPRINTS]:
            for size in ('8', '10', '12', '14', '17', '20', '24', '30', '012', '1220', '1720', '2040'):
                for length in ('', '0', '5', '10', '12', '20', '35', '60', '100', '121', '12.5', '020'):
                    code = typ + size + ('-' + length if length else '')
                    rhai, python = self.read(code)
                    with self.subTest(code=code):
                        self.assertEqual(rhai, python)

    def test_the_two_readers_agree_on_alterations(self):
        for head in ('SJKB17', 'SJKB17-20', 'SJKB18-20', 'SJKB17-15', 'LVW12-20', 'LVN20'):
            for tail in ('-NR', 'NR', '-SC', 'SC', ' NR', '-NR-NR'):
                rhai, python = self.read(head + tail)
                with self.subTest(code=head + tail):
                    self.assertEqual(rhai, python)

    def test_refusals_name_the_reason_and_the_right_code(self):
        for code, words in {'SJKB17': 'S is missing', 'SJKB1720': 'did you mean SJKB17-20?', 'SJKB10-20': 'did you mean SJKB17?',
                            'SJKB22-20': 'listed: 17, 19, 24, 27', 'SJKB17-15': 'listed: 10, 20, 30', 'SJKB17-20-SC': 'alteration SC is not printed',
                            'SJKS24-10NR': 'did you mean SJKS24-10-NR?', 'LVW12': 'L is missing', 'LVW1220': 'did you mean LVW12-20?',
                            'LVW12-12': 'did you mean LVFW12-12?', 'LVW16-25': 'did you mean LVFW16-25?', 'LVW12-35': 'listed: 10, 15, 20',
                            'LVW8-10': 'M8 is not listed', 'LVFW12-31': 'printed range 10 to 30 mm', 'LVFW12-12.5': 'not a whole number',
                            'LVGB20-22': 'L 22 mm is not listed', 'LVB30-60': 'did you mean LVFB30-60?', 'LVFB20-14': 'printed range 15 to 100 mm',
                            'LLVBB8-36': 'printed range 5 to 35 mm', 'LLVBM10': '10 to 55 mm in 1 mm steps', 'LNV20': 'did you mean LVN20?',
                            'LNVM20': 'did you mean LVNM20?', 'LVN14': 'M14 is not listed', 'LVN20-10': 'has no length'}.items():
            with self.subTest(code=code):
                _, (found, message) = self.read(code)
                self.assertIsNone(found)
                self.assertIn(words, message)
        self.assertNotIn('did you mean', self.read('LVW12-35')[1][1])
        self.assertNotIn('did you mean', self.read('LNV14')[1][1])

    def test_one_separator_and_lower_case(self):
        for code in ('lvw12-20', 'LVW-12-20', 'sjks 24-10-nr'):
            rhai, python = self.read(code)
            self.assertEqual(rhai, python)
            self.assertIsNotNone(python[0])

    def test_every_refused_example_is_refused_by_both(self):
        for line in GEN.codes():
            if not line.valid:
                rhai, python = self.read(line.code)
                with self.subTest(code=line.code):
                    self.assertEqual(rhai, python)
                    self.assertIsNone(python[0])


class ScrewLengthNote(unittest.TestCase):
    def test_the_note_is_on_every_screw_jack_and_the_outside_is_printed(self):
        """The drawn screw length is told on the part itself; the outside comes from the printed S + 10 of the nut and 10 of the head alone."""
        note = "Screw length isn't printed in the catalog; we use stroke + 10 mm. Measure yours before you rely on it."
        seen = 0
        for code in (c.code for c in GEN.codes() if c.valid):
            design, _ = rhai_reader.read(GEN.dir, code)
            reply = READERS[design].parse(code)[0]
            shown = reply['properties'].get('screw_length_note')
            self.assertEqual(shown, note if code.startswith('SJK') else None, code)
            seen += shown is not None
        self.assertGreater(seen, 0)
        recipe = {c['params']['name']: c['params']['expression'] for c in json.loads((GEN.dir / 'parametric/sjk-screw-jack/sjk-screw-jack.recipe.json').read_text())['commands']
                  if c['command'] == 'parameters.add'}
        self.assertEqual((recipe['length'], recipe['nut_h'], recipe['screw_l']), ('nut_h+head_h', 'stroke+10', 'stroke+10'))


if __name__ == '__main__':
    unittest.main()

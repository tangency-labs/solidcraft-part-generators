"""MISUMI DIN rails, sensor rails, strip brackets and grounding blocks: the printed values, the recipes, the check and the two code readers.

`model` works out the faces, threads, box and volume of the recipe's own shape for a code, so the check runs without SolidCraft. The recipes
use a small set of commands (one extruded outline along X or Z, slots and cylinders along Z, rectangular patterns); anything else fails here."""
import csv
import json
import math
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import fieldtemplate, recipe_static, registry, rhai_static
from tests import rhai_reader

ID = 'misumi.dnr.din-rail'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGNS = {'dnr-rail-27': ['DNR274'], 'dnr-rail-31': ['DNR314', 'DNR315'], 'dnr-sensor-rail': ['SERCC'], 'dnr-strip-bracket': ['EYST', 'EYSTE'],
           'dnr-grounding-block': ['ETB3', 'ETB6'], 'dnr-grounding-block-double': ['ETB12']}
SIZES = {**{t: ['1000'] for t in ('DNR274', 'DNR314', 'DNR315')}, 'SERCC': ['200', '300', '500'], **{t: ['4', '5', '6'] for t in ('ETB3', 'ETB6', 'ETB12')}}
MADE = ['EYST', 'EYSTE'] + [f'{t}-{s}' for t, sizes in SIZES.items() for s in sizes]
P2178, P2179 = ' (2019 US catalog p.2178)', ' (2019 US catalog p.2179)'


def recipe(design):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


RECIPES = {design: recipe(design) for design in DESIGNS}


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


def state(code):
    """(design, the parameters in millimeters, the suppressed features) of the recipe for a code."""
    design, message = rhai_reader.read(GEN.dir, code)
    assert design, message
    reply = READERS[design].parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in RECIPES[design] if c['command'] == 'parameters.add'}
    row = next(c['params']['values'] for c in RECIPES[design] if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k[6:]: v for k, v in row.items() if k.startswith('param:')})
    values.update(reply['parameters'])
    off = {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}
    return design, {k: float(v) for k, v in values.items() if k not in ('part_type', 'size_code')}, off


def flat(normal, centroid):
    return {'surface_type': 'plane', 'plane_normal': list(normal), 'centroid': list(centroid)}


def upright(x, y, radius):
    return {'surface_type': 'cylinder', 'cylinder': {'radius': radius, 'origin': [x, y, 0], 'axis': [0, 0, 1]}}


def outline_faces(points, place):
    """One flat face per side of a counterclockwise or clockwise outline; `place` puts (u, v) into space."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1])) / 2
    out = []
    for a, b in zip(points, points[1:] + points[:1]):
        length = math.dist(a, b)
        assert length > 1e-6, 'zero-length line'
        n = ((b[1] - a[1]) / length, (a[0] - b[0]) / length)
        n = n if area > 0 else (-n[0], -n[1])
        out.append(flat(place(*n, 0), place((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 1)))
    return out, abs(area)


def model(code, change=None, off=None):
    """(inspect.measure, model.faces, model.threads) of the recipe for a code; `change` alters parameters, `off` suppresses more features."""
    design, v, suppressed = state(code)
    v.update(change or {})
    suppressed = suppressed | set(off or ())
    at = lambda e: float(e) if not isinstance(e, str) else float(eval(e, {'__builtins__': {}}, v))
    commands = [c for c in RECIPES[design] if c['command'].startswith(('sketch.', 'solid.'))]
    count = {c['params']['features'][0]: (int(at(c['params']['count1'])), at(c['params']['spacing1']))
             for c in commands if c['command'] == 'solid.pattern.rectangular' and c['params']['name'] not in suppressed}
    faces, threads, name, sketch, lines, box, volume = [], [], None, None, [], None, 0.0
    length = v['length']
    for c in commands:
        p, what = c['params'], c['command']
        if what == 'sketch.create':
            sketch, lines = p, []
        elif what in ('sketch.line', 'sketch.arc.three_point'):
            lines.append(c)
        elif what == 'solid.extrude' and p['operation'] == 'new':
            assert len(lines) == 1 and lines[0]['params']['closed']
            points = [(at(a), at(b)) for a, b in lines[0]['params']['points']]
            name, deep = p['body_name'], at(p['distance'])
            if sketch['plane'] == 'YZ':
                made, area = outline_faces(points, lambda a, b, is_place: (deep / 2 * is_place, a, b))
                ends = [flat((-1, 0, 0), (0, 0, 1)), flat((1, 0, 0), (deep, 0, 1))]
                low, high = [0, min(a for a, _ in points), min(b for _, b in points)], [deep, max(a for a, _ in points), max(b for _, b in points)]
            else:
                made, area = outline_faces(points, lambda a, b, is_place: (a, b, deep / 2 * is_place))
                ends = [flat((0, 0, -1), (100, 0, 0)), flat((0, 0, 1), (100, 0, deep))]
                low, high = [min(a for a, _ in points), min(b for _, b in points), 0], [max(a for a, _ in points), max(b for _, b in points), deep]
            faces, box, volume, thick = made + ends, (low, high), area * deep, v.get('web_t', v.get('thick'))
        elif what == 'solid.extrude' and p['name'] not in suppressed:
            assert p['operation'] == 'cut' and [l['command'].rsplit('.')[1] for l in lines] == ['line', 'arc', 'line', 'arc']
            assert sketch['plane']['origin'][2] == -1 and at(p['distance']) > thick + 1
            (a, y1), (b, y2) = [(at(x), at(y)) for x, y in lines[0]['params']['points']]
            radius = -y1
            assert y1 == y2 and at(lines[1]['params']['through'][0]) == b + radius and at(lines[3]['params']['through'][0]) == a - radius
            assert [at(e) for e in lines[1]['params']['end']] == [b, radius] and [at(e) for e in lines[3]['params']['end']] == [a, y1]
            n, pitch = count.get(p['name'], (1, 0))
            for i in range(n):
                left, right = a + i * pitch, b + i * pitch           # a round end shows where it lies between the end faces
                faces += [upright(left, 0, radius)] if left > 0 and left - radius < length else []
                faces += [upright(right, 0, radius)] if right < length and right + radius > 0 else []
                for sign in (1, -1):
                    faces.append(flat((0, -sign, 0), ((a + b) / 2 + i * pitch, sign * radius, thick / 2)))
                volume -= (math.pi * radius ** 2 + 2 * radius * (b - a)) * thick
        elif what == 'solid.cylinder' and p['name'] not in suppressed:
            assert p['axis'] == 'Z' and p['operation'] == 'cut' and at(p['base'][2]) == -1 and at(p['height']) > thick + 1
            n, pitch = count.get(p['name'], (1, 0))
            for i in range(n):
                faces.append(upright(at(p['base'][0]) + i * pitch, at(p['base'][1]), at(p['diameter']) / 2))
                volume -= math.pi * at(p['diameter']) ** 2 / 4 * thick
        elif what == 'solid.thread' and p['name'] not in suppressed:
            bore = next(b['params'] for b in commands if b['command'] == 'solid.cylinder' and b['params']['name'] == 'Tap' + p['name'].split('_')[1])
            x, y = at(bore['base'][0]), at(bore['base'][1])
            threads.append({'designation': p['designation'], 'axis': [0, 0, 1], 'axis_point': [x, y, 0], 'start': 0, 'end': thick})
    body = {'name': name, 'closed': True, 'bbox': {'min': box[0], 'max': box[1]}, 'volume_mm3': volume}
    return {'bodies': [body]}, faces, threads


def results(code, made=None):
    return {r[1]: r[0] for r in checker.evaluate(GEN.parse(code), *(made or model(code))).rows}


def failed(verdict):
    return sorted(name for name, ok in verdict.items() if not ok)


def turned(made, axis):
    """The mirror image in the plane through the middle of the part across `axis`."""
    measured, faces, threads = json.loads(json.dumps(made))
    body = measured['bodies'][0]
    low, high = body['bbox']['min'][axis], body['bbox']['max'][axis]
    for f in faces:
        if 'cylinder' in f:
            f['cylinder']['origin'][axis] = low + high - f['cylinder']['origin'][axis]
        else:
            f['plane_normal'][axis] *= -1
            f['centroid'][axis] = low + high - f['centroid'][axis]
    for t in threads:
        t['axis_point'][axis] = low + high - t['axis_point'][axis]
        t['axis'][axis] *= -1
    return measured, faces, threads


class Printed(unittest.TestCase):
    """Typed from the page a second time, not read from the data files."""

    def test_din_rails(self):
        for typ, inner, mount, height, slot, pitch in (('DNR274', 24, 27, 7.3, (25, 4.5), 35), ('DNR314', 25, 31, 7.5, (25, 4.5), 35),
                                                       ('DNR315', 25, 31, 7.2, (8, 5.5), 12.5)):
            r = cat.RAILS[typ]
            self.assertEqual((r['width'], r['inner'], r['mount'], r['height'], r['flange_t'], r['slot_l'], r['slot_w'], r['pitch']),
                             (35, inner, mount, height, 1, *slot, pitch), typ)

    def test_the_printed_slot_distances_meet_at_both_ends(self):
        for typ, gap, edge in (('DNR274', 10, 15), ('DNR314', 10, 15), ('DNR315', 4.5, -4)):
            r, s = cat.RAILS[typ], cat.RAIL_SLOTS[typ]
            self.assertEqual(r['pitch'] - r['slot_l'], gap)
            near = s['slot_first'] - r['slot_l'] / 2
            far = 1000 - s['slot_first'] - (s['slot_count'] - 1) * r['pitch'] - r['slot_l'] / 2
            self.assertEqual((near, far), (edge, edge), typ)

    def test_sensor_rail(self):
        self.assertEqual([cat.SENSOR['SERCC'][k] for k in ('width', 'height', 'web_t', 'lip_w', 'slot_c', 'slot_w', 'pitch', 'corner_max')],
                         [15, 8, 1, 4.5, 10, 3.6, 20, .5])

    def test_strips_add_up_to_200(self):
        for typ, end, between, step, count in (('EYST', 9, 0, 13, 15), ('EYSTE', 9.5, 13, 15, 7)):
            r = cat.STRIPS[typ]
            self.assertEqual([r[k] for k in ('length', 'width', 'thick', 'corner', 'hole_w', 'end', 'slot_c', 'step', 'count')],
                             [200, 15, 1.2, 1, 7, end, between, step, count])
            self.assertEqual(2 * end + count * between + (count - 1) * step, 200)

    def test_grounding_blocks(self):
        for typ, length, width, taps, rows, span in (('ETB3', 75, 16, 3, 1, 60), ('ETB6', 120, 16, 6, 1, 105), ('ETB12', 120, 30, 6, 2, 105)):
            r = cat.BLOCKS[typ]
            self.assertEqual([r[k] for k in ('length', 'width', 'taps', 'rows', 'hole_span', 'thick', 'chamfer', 'end', 'pitch')],
                             [length, width, taps, rows, span, 6, 3, 7.5, 15])
        self.assertEqual(cat.BLOCKS['ETB12']['row_pitch'], 14)
        self.assertEqual({k: r['d'] for k, r in cat.THREADS.items()}, {'4': 4.5, '5': 5.5, '6': 6.6})


class Shape(unittest.TestCase):
    def test_every_code_passes_its_check(self):
        for code in MADE:
            with self.subTest(code=code):
                self.assertEqual(failed(results(code)), [])

    def test_a_wrong_printed_value_fails(self):
        rail = 'opening between the side walls, {} side from the middle', 'installation surface, {} side from the middle'
        for code, change, name in (
                ('DNR274-1000', {'inner': 25}, rail[0]), ('DNR274-1000', {'mount': 31}, rail[1]), ('DNR314-1000', {'mount': 27}, rail[1]),
                ('DNR315-1000', {'inner': 24}, rail[0]), ('DNR314-1000', {'flange_t': 1.4}, 'flange thickness, {} side, at the open face'),
                ('SERCC-200', {'lip_w': 4}, 'opening, the width less 4.5 on each side, {} side from the middle')):
            verdict = results(code, model(code, change))
            for side in ('+Y', '-Y'):
                self.assertIs(verdict[name.format(side)], False, (code, change))
        for code, change, name in (
                ('DNR274-1000', {'height': 7.5}, 'height along Z, to'), ('DNR274-1000', {'width': 36}, 'width along Y, to'),
                ('DNR274-1000', {'slot_w': 5.5}, 'slots: width across the round ends'), ('DNR314-1000', {'slot_l': 26}, 'slots: largest error of a place along X'),
                ('DNR314-1000', {'pitch': 35.01}, 'slots: largest error of a place along X'), ('SERCC-300', {'web_t': 1.2}, 'back wall thickness'),
                ('SERCC-300', {'slot_c': 9}, 'slots: largest error of a place along X'), ('SERCC-300', {'slot_w': 4}, 'slots: width across the round ends'),
                ('EYST', {'hole_w': 6}, 'holes: diameter'), ('EYST', {'first': 9.5}, 'holes: largest error of a place along X'),
                ('EYST', {'thick': 1}, 'height along Z, to'), ('EYSTE', {'corner': 2}, 'C corner chamfer, far +Y'),
                ('EYSTE', {'slot_c': 12}, 'slots: largest error of a place along X'), ('ETB3-4', {'hole_d': 5.5}, 'd of the near hole, row 1'),
                ('ETB6-5', {'chamfer': 2}, 'C chamfer of the front face, +Y edge'), ('ETB12-6', {'row_pitch': 13}, 'M1 of row 1: thread'),
                ('ETB12-6', {'pitch': 14}, 'M6 of row 2: thread'), ('ETB6-6', {'tap_d': 6}, 'M1 of row 1: bore on the thread axis'),
                ('ETB3-6', {'thick': 7}, 'M2 of row 1: thread to')):
            self.assertIs(results(code, model(code, change))[name], False, (code, change))

    def test_swapped_letters_fail(self):
        self.assertTrue(failed(results('DNR314-1000', model('DNR314-1000', {'inner': 27, 'mount': 25, 'wall_t': 0.5}))))
        self.assertTrue(failed(results('SERCC-200', model('SERCC-200', {'width': 8, 'height': 15, 'lip_w': 2}))))
        self.assertTrue(failed(results('EYSTE', model('EYSTE', {'slot_c': 15}))))                       # 13 and 15 exchanged
        self.assertTrue(failed(results('ETB3-4', model('ETB3-4', {'hole_d': 3.3, 'tap_d': 4.5}))))       # the d holes and the taps exchanged

    def test_another_type_of_the_page_fails(self):
        for made, code in (('DNR314-1000', 'DNR274-1000'), ('DNR315-1000', 'DNR314-1000'), ('EYSTE', 'EYST'), ('EYST', 'EYSTE'), ('ETB6-4', 'ETB3-4'),
                           ('ETB12-4', 'ETB6-4'), ('ETB6-5', 'ETB6-4'), ('SERCC-300', 'SERCC-200')):
            self.assertTrue(failed(results(code, model(made))), (made, code))

    def test_a_missing_or_extra_feature_fails(self):
        self.assertIn('M2 of row 1: thread', failed(results('ETB3-4', model('ETB3-4', off={'ThreadM4_2'}))))
        self.assertIn('holes in all', failed(results('ETB3-4', model('ETB3-4', off={'HoleFar'}))))
        self.assertIn('slots: number of round ends', failed(results('DNR274-1000', model('DNR274-1000', {'slot_count': 27}))))
        self.assertIn('holes: number', failed(results('EYST', model('EYST', off={'Holes'}))))
        measured, faces, threads = model('ETB6-4')
        faces.append(upright(60, 5, 1))
        self.assertIn('holes in all', failed(results('ETB6-4', (measured, faces, threads))))

    def test_an_upside_down_part_fails(self):
        """The parts are their own mirror images across X and Y; across Z the open side and the chamfered face change places."""
        for code in MADE:
            for axis in (0, 1):
                if axis == 0 and code.startswith('SERCC'):
                    continue                                     # the far end alone cuts a slot
                self.assertEqual(failed(results(code, turned(model(code), axis))), [], (code, axis))
            if not code.startswith('EYST'):
                self.assertTrue(failed(results(code, turned(model(code), 2))), code)

    def test_scaled_values_are_never_passed(self):
        gap = checker.GAP
        for code, names in (('DNR274-1000', ('web thickness', 'slanted step under each flange', 'bend radii')),
                            ('DNR315-1000', ('web thickness', 'side wall thickness', 'edge and flare of the installation surface')),
                            ('SERCC-500', ('side wall thickness', 'lip thickness', 'place of the first slot')), ('ETB6-5', ('tap drill of M',))):
            verdict = results(code)
            for name in names:
                self.assertEqual(verdict[name], gap, (code, name))
        moved = results('SERCC-200', model('SERCC-200', {'slot_first': 15.5}))
        self.assertEqual(failed(moved), [])


class Recipes(unittest.TestCase):
    def test_the_far_end_of_the_sensor_rail_cuts_its_last_slot(self):
        for length in SIZES['SERCC']:
            _, v, _ = state(f'SERCC-{length}')
            last = v['slot_first'] + (v['slot_count'] - 1) * v['pitch']
            self.assertLess(last - v['slot_c'] / 2, v['length'])
            self.assertGreater(last + v['slot_c'] / 2, v['length'])

    def test_each_thread_is_added_on_a_bore_of_its_own_size(self):
        major = {'M4': 3.3, 'M5': 4.2, 'M6': 5}
        for design in ('dnr-grounding-block', 'dnr-grounding-block-double'):
            values, seen, active = {}, 0, None
            for c in RECIPES[design]:
                p = c['params']
                if c['command'] in ('parameters.add', 'parameters.change') and p.get('unit') != 'text':
                    values[p['name']] = float(p['expression'])
                if c['command'] == 'solid.thread':
                    seen += 1
                    (x, y, z), = [f['point'] for f in p['faces']]
                    bore = next(b['params'] for b in RECIPES[design] if b['params'].get('name') == 'Tap' + p['name'].split('_')[1])
                    at = lambda e: float(eval(str(e), {'__builtins__': {}}, values))
                    self.assertEqual(values['tap_d'], major[p['designation']])
                    self.assertEqual(values['hole_d'], cat.THREADS[p['designation'][1:]]['d'])
                    self.assertAlmostEqual(math.hypot(x - at(bore['base'][0]), y - at(bore['base'][1])), values['tap_d'] / 2, places=6)
                    self.assertTrue(0 < z < values['thick'] and x < values['length'] and p['from'][2] < -100)
                    self.assertTrue(all(isinstance(n, (int, float)) for n in (x, y, z, *p['from'])))
            self.assertEqual(seen, 18 if design == 'dnr-grounding-block' else 36)
            first = {c['params']['name']: c['params']['expression'] for c in RECIPES[design] if c['command'] == 'parameters.add'}
            self.assertEqual((values['tap_d'], values['hole_d']), (float(first['tap_d']), float(first['hole_d'])))

    def test_a_block_has_the_threads_of_its_size_only(self):
        for typ, count in (('ETB3', 3), ('ETB6', 6), ('ETB12', 12)):
            for size in SIZES[typ]:
                threads = model(f'{typ}-{size}')[2]
                self.assertEqual([t['designation'] for t in threads], [f'M{size}'] * count)

    def test_every_sketch_is_sound_in_every_row(self):
        """A suppressed feature's sketch is still rebuilt: no line may shrink to nothing at the defaults or in any row."""
        for design, commands in RECIPES.items():
            start = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
            rows = [c['params']['values'] for c in commands if c['command'] == 'config.row']
            for row in [{}] + rows:
                v = {k: float(x) for k, x in {**start, **{k[6:]: x for k, x in row.items() if k.startswith('param:')}}.items()}
                at = lambda e: float(eval(str(e), {'__builtins__': {}}, v))
                for c in commands:
                    if c['command'] == 'sketch.line':
                        points = [(at(a), at(b)) for a, b in c['params']['points']]
                        for a, b in zip(points, points[1:] + points[:1]):
                            self.assertGreater(math.dist(a, b), .05, (design, points))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def refused(self, code, message):
        self.assertEqual(self.same(code), (None, message))

    def test_the_offered_codes(self):
        self.assertEqual(sorted(l.code for l in GEN.codes() if l.valid), sorted(MADE))
        for code in MADE:
            self.assertEqual(self.same(code), (code, None))
            self.assertEqual(self.same(code.lower()), (code, None))
            self.assertEqual(registry.find(code).id, ID)

    def test_no_other_size_is_made(self):
        for typ, sizes in SIZES.items():
            for size in [str(n) for n in range(1, 13)] + ['100', '150', '200', '250', '300', '400', '500', '1000', '1500', '2000', '0200', '04']:
                self.assertEqual(self.same(f'{typ}-{size}')[0] is not None, size in sizes, (typ, size))

    def test_the_lengths_cut_at_random_are_refused_with_that_reason(self):
        for typ in ('DNR274', 'DNR314', 'DNR315'):
            for size in ('100', '150', '200'):
                for code in (f'{typ}-{size}', f'{typ}{size}'):
                    self.refused(code, f'{typ}-{size}: rails of L 100, 150, 200 mm are cut at random positions, so the page does not fix where '
                                       f'their slots lie{P2178}; made: {typ}-1000')

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 25)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.refused(code, message)

    def test_a_missing_hyphen_or_a_written_letter_is_answered(self):
        for typ, sizes in SIZES.items():
            letter = 'M' if typ.startswith('ETB') else 'L'
            for size in sizes:
                self.refused(f'{typ}{size}', f'{typ}{size}: did you mean {typ}-{size}?')
                self.refused(f'{typ}-{letter}{size}', f'{typ}{letter}{size}: did you mean {typ}-{size}?')

    def test_a_missing_size_is_asked_for(self):
        for typ, sizes in SIZES.items():
            letter, page = ('M', P2179) if typ.startswith('ETB') else ('L', P2179 if typ == 'SERCC' else P2178)
            self.refused(typ, f"{typ}: {letter} is missing{page}; write {', '.join(f'{typ}-{s}' for s in sizes)}")

    def test_the_strips_take_no_size(self):
        self.refused('EYST-200', f'EYST-200: the code is EYST alone, without a size{P2179}')
        self.refused('EYST-E', 'EYST-E: did you mean EYSTE?')

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2178)
        for _ in range(900):
            code = rng.choice(MADE + ['DNR274-150', 'DNR315-200', 'ETB12-M4', 'EYST-E'])
            at = rng.randrange(len(code))
            code = rng.choice([code, code[:at] + code[at + 1:], code[:at] + rng.choice('-EML0145 ') + code[at:], code + rng.choice(['-4', '0', 'E', '-X'])]).strip()
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertIsNone(ours[0], code)
            else:
                self.assertEqual(theirs, ours, code)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in DESIGNS:
            made = GEN.module('tables').tables(design)
            folder = GEN.dir / 'parametric' / design / 'tables'
            self.assertEqual({p.name for p in folder.glob('*.csv')}, set(made))
            for name, rows in made.items():
                with (folder / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, (design, name))

    def test_each_design_makes_its_own_types(self):
        self.assertEqual({p.parent.name for p in GEN.dir.glob('parametric/*/generator.toml')}, set(DESIGNS))
        for design, types in DESIGNS.items():
            self.assertEqual([k for k, r in cat.TYPES.items() if r['design'] == design], types)

    def test_the_designs_share_one_reader(self):
        self.assertEqual(len({p.read_text() for p in GEN.dir.glob('parametric/*/generator.rhai')}), 1)

    def test_recipes_and_reader_are_sound(self):
        for design in DESIGNS:
            package = GEN.dir / 'parametric' / design
            self.assertEqual(recipe_static.check(package), [])
            self.assertEqual(rhai_static.check((package / 'generator.rhai').read_text()), [])
            names = [c['params']['name'] for c in RECIPES[design] if c['command'] == 'parameters.add']
            self.assertNotIn('g', names)
            self.assertLessEqual(len(names), 64)

    def test_a_design_reads_back_as_its_code(self):
        for code in MADE:
            design = rhai_reader.read(GEN.dir, code)[0]
            reader = READERS[design]
            reply = reader.parse(code)[0]
            values = reader.call('fields', reply['configuration'], reply['parameters'])
            self.assertEqual(fieldtemplate.load(GEN.dir / 'parametric' / design).print(values), code)


if __name__ == '__main__':
    unittest.main()

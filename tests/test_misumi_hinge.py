"""MISUMI hinges: the printed values, the drawn sizes, the evaluated recipes against the check, both hands, and the two code readers."""
import csv
import functools
import json
import math
import random
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import hinge_recipe as solid, rhai_reader

ID = 'misumi.hinge.leaf-hinge'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
DESIGNS = ('slotted-hinge', 'heavy-hinge', 'aluminum-hinge-left', 'aluminum-hinge-right', 'cast-hinge-left', 'cast-hinge-right')
READERS = rhai_reader.readers(GEN.dir)
LINES = (GEN.dir / 'codes.txt').read_text().splitlines()
CODES = [line for line in LINES if line and line[0] not in '#!']

# 2019 US pp.2940 and 2941, typed from the page.
PRINTED = {
    'slotted': ('L W K P J S N Z_width Z_length T E R CR D', {
        '5': (41, 36, 8, 25, 7.5, 21, 5.5, 5.5, 6.5, 2, 4.6, 4.6, 4, 5),
        '6': (48, 48, 9, 30, 8, 32, 5.5, 5.5, 10, 2, 4.6, 4.6, 4, 5),
        '8': (59, 62, 11, 37, 10, 42, 6.5, 6.5, 10, 3, 6.1, 6.1, 5, 6)}),
    'heavy': ('L W P S C C1 T N N_countersunk', {
        '6': (47, 48, 30, 32, 6, 14, 5, 5.5, 11),
        '8': (63, 62, 37, 42, 6, 14, 5, 6.5, 13),
        '8-45': (63, 80, 43, 47, 8, 16, 6, 6.5, 13)}),
    'aluminum': ('L W K P J S N N_countersunk E R', {
        '5': (47, 36, 11, 25, 7.5, 21, 5.5, 11, 5, 5),
        '6': (47, 48, 8.5, 30, 8, 32, 6.5, 13, 5.5, 5.5),
        '8': (63, 62, 13, 37, 10, 42, 6.5, 13, 5.5, 5.5)}),
    'cast': ('W J S D d h', {
        '5-25': (41, 7.5, 26, 9.5, 5.5, 4.1), '6': (55, 12, 31, 11, 6.5, 4.4), '8': (73, 16, 41, 11, 6.5, 4.4),
        '8-45': (83, 18.5, 46, 11, 6.5, 4.4)}),
    'mixed': ('W J1 F1 D d h J2 F2', {
        '6-5': (48, 12, 15.5, 9.5, 5.5, 4.1, 7.5, 13), '8-5': (57, 16, 20.5, 9.5, 5.5, 4.1, 7.5, 13),
        '845-5': (62, 18.5, 23, 9.5, 5.5, 4.1, 7.5, 13), '8-6': (64, 16, 20.5, 11, 6.5, 4.4, 12, 15.5),
        '845-6': (69, 18.5, 23, 11, 6.5, 4.4, 12, 15.5)})}


PIN = r'the {0} half (?:has the lower knuckle and )?carries the pin'


def recipe(design):
    return solid.commands(GEN.dir / 'parametric' / design / f'{design}.recipe.json')


@functools.lru_cache(None)
def _built(design, configuration, changes, with_volume):
    steps = recipe(design)
    return replies(solid.build(steps, solid.parameters(steps, configuration, dict(changes))), with_volume)


def replies(bodies, with_volume):
    faces, edges, measured = {}, {}, []
    for name, body in bodies.items():
        faces[name], edges[name] = solid.faces_and_edges(body)
        low, high = solid.bounds(body)
        measured.append({'name': name, 'closed': True, 'bbox': {'min': low, 'max': high}, 'volume_mm3': solid.volume(body) if with_volume else None})
    return {'bodies': measured}, faces, edges


def built(code, with_volume=False, **changes):
    """What SolidCraft measures on the design, configuration row and parameters that the reader gives for `code`; `changes`: other values."""
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        raise AssertionError(message)
    return _built(design, READERS[design].parse(code)[0]['configuration'], tuple(sorted(changes.items())), with_volume)


def row(code):
    design = cat.parse(code).design
    name = READERS[design].parse(code)[0]['configuration']
    values = next(c['params'] for c in recipe(design) if c['command'] == 'config.row' and c['params']['name'] == name)['values']
    return {k.removeprefix('param:'): v for k, v in values.items()}


def failures(code, measured):
    rows = checker.evaluate(cat.parse(code), *measured).rows
    return [r[1] for r in rows if not r[0] and (measured[0]['bodies'][0]['volume_mm3'] is not None or not r[1].endswith(': volume'))]


def python(code):
    try:
        return cat.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READERS[design].parse(code)[0]['properties']['part_number'], None


class Printed(unittest.TestCase):
    def test_size_tables(self):
        for family, (letters, sizes) in PRINTED.items():
            self.assertEqual(list(cat.SIZES[family]), list(sizes), family)
            for key, values in sizes.items():
                self.assertEqual(tuple(cat.SIZES[family][key][k] for k in letters.split()), values, (family, key))

    def test_drawing_labels(self):
        self.assertEqual(cat.DRAWING, {'aluminum_t': 3.5, 'aluminum_edge_r': 1, 'cast_L': 80, 'cast_P': 43, 'cast_K': 18.5, 'cast_cap': 1.5,
                                       'cast_T': 8.1, 'cast_R': 7.5, 'cast_pin_d': 8, 'mixed_wide_d': 6.5, 'mixed_wide_D': 11})

    def test_widths_add_up(self):
        """The printed letters end where the README says: their sum is W only then."""
        for r in cat.SIZES['mixed'].values():
            self.assertEqual(r['J1'] + r['F1'] + r['F2'] + r['J2'], r['W'])
        for family in ('slotted', 'aluminum', 'cast'):
            for key, r in cat.SIZES[family].items():
                self.assertEqual(2 * r['J'] + r['S'], r['W'], (family, key))

    def test_types(self):
        hands = {t: k['hand'] for t, k in cat.TYPES.items()}
        self.assertEqual({t for t, h in hands.items() if h == 'left'}, {'HHPNL', 'HHPNLK', 'HHPNLK-B', 'HHPNLK-S', 'HHPNDLK'})
        self.assertEqual({t for t, h in hands.items() if h == 'right'}, {'HHPNR', 'HHPNRK', 'HHPNRK-B', 'HHPNRK-S', 'HHPNDRK'})
        self.assertEqual({t for t, h in hands.items() if h == 'none'}, {'SHPSNA', 'SHHPSZ'})
        self.assertEqual([cat.TYPES[t]['finish'] for t in ('HHPNLK', 'HHPNLK-B', 'HHPNRK-S')],
                         ['shot blasted', 'baked finish (black)', 'baked finish (silver metallic)'])

    def test_drawn_sizes_follow_from_the_readings(self):
        """Smallest result against every printed height of the figure, or along L, or around R; rounded down to 0.1 mm (reading error 0.01; none for a depth)."""
        with (GEN.dir / 'data/readings.csv').open(newline='') as f:
            marks = list(csv.DictReader(f))
        for family, (letters, sizes) in PRINTED.items():
            figure = 'cast' if family == 'mixed' else family
            own = [m for m in marks if m['figure'] == figure]
            points = {m['name']: float(m['points']) for m in own}
            for key, values in sizes.items():
                printed = {'L': 80, 'P': 43, 'K': 18.5, 'T': 8.1, 'h': dict(zip(letters.split(), values)).get('h')} if figure == 'cast' else {'T': 3.5, **dict(zip(letters.split(), values))}
                for m in own:
                    if m['kind'] not in ('feature', 'depth'):
                        continue
                    against = [n['name'] for n in own if n['kind'] == 'height'] if m['scaled_by'] == 'heights' else [m['scaled_by']]
                    exact = min(points[m['name']] * printed[a] / points[a] for a in against)
                    drawn = cat.DRAWN[family, key][m['name']]
                    self.assertTrue(drawn <= exact + (0 if m['kind'] == 'depth' else .01) + 1e-9 and drawn > exact - .1, (family, key, m['name'], exact, drawn))
                    self.assertAlmostEqual(drawn * 10, round(drawn * 10), 9)
        self.assertEqual(cat.DRAWN['aluminum', '8'], {'knuckle': 31, 'pin_reach': 29.7, 'pin_out': 3.5, 'washer_t': 1, 'ring_end': 1.7,
                                                      'clearance': .5, 'pin_d': 5, 'washer_d': 10, 'ring_d': 9})
        for key in ('6-5', '845-5', '8-6', '845-6'):     # the unprinted J1 depth: smallest scaling, never rounded up
            self.assertEqual(cat.DRAWN['mixed', key]['wide_h'], 4.3, key)


class Geometry(unittest.TestCase):
    def test_every_size_passes_its_check(self):
        for code in CODES:
            with self.subTest(code=code):
                self.assertEqual(failures(code, built(code)), [])

    def test_volume_of_each_kind(self):
        """The volume in the check is a formula; the recipe is summed column by column."""
        for code in ('SHPSNA5', 'SHHPSZ8-45', 'HHPNL5', 'HHPNLK5-25', 'HHPNDRK8-6'):
            with self.subTest(code=code):
                measured = built(code, with_volume=True)
                self.assertEqual(failures(code, measured), [])
                heavier = [dict(b, volume_mm3=b['volume_mm3'] * 1.003) for b in measured[0]['bodies']]
                self.assertEqual(len(failures(code, ({'bodies': heavier}, *measured[1:]))), 2)

    def test_the_mirror_image_fails(self):
        """Every hinge has a side, SHPSNA by its slots and SHHPSZ by its knuckles."""
        for code in ('SHPSNA8', 'SHHPSZ6', 'HHPNL6', 'HHPNR6', 'HHPNLK8', 'HHPNRK8', 'HHPNDLK6-5', 'HHPNDRK6-5'):
            measured, faces, edges = built(code)
            bodies, turned_faces, turned_edges = [], {}, {}
            for b in measured['bodies']:
                n = b['name']
                turned_faces[n], turned_edges[n], box = solid.mirrored(faces[n], edges[n], b['bbox'])
                bodies.append(dict(b, bbox=box))
            failed = failures(code, ({'bodies': bodies}, turned_faces, turned_edges))
            self.assertTrue(any('hinge axis to its outer edge' in f for f in failed), code)
            self.assertTrue(any('across' in f for f in failed), code)

    def test_a_left_hinge_is_not_a_right_one(self):
        for left, right in (('HHPNL6', 'HHPNR6'), ('HHPNLK8-45', 'HHPNRK8-45'), ('HHPNDLK845-5', 'HHPNDRK845-5')):
            for ordered, delivered in ((left, right), (right, left)):
                self.assertTrue(any('on the' in f for f in failures(ordered, built(delivered))), (ordered, delivered))

    def test_the_pin_side(self):
        """Seen from the front, pin pointing up: left-hand = pin in the left half, in the lower knuckle; right-hand = the right half."""
        for code, sign in (('HHPNL8', -1), ('HHPNLK6', -1), ('HHPNDLK8-6', -1), ('HHPNR8', 1), ('HHPNRK6', 1), ('HHPNDRK8-6', 1)):
            measured, faces, edges = built(code)
            boxes = {b['name']: b['bbox'] for b in measured['bodies']}
            part = cat.parse(code)
            pin, free = boxes['Pin half'], boxes['Free half']
            outer = lambda box: max(box['min'][0], box['max'][0], key=abs)
            self.assertEqual((math.copysign(1, outer(pin)), math.copysign(1, outer(free))), (sign, -sign), code)
            r = part.pin_d / 2 - .1
            design = part.design
            steps = recipe(design)
            bodies = solid.build(steps, solid.parameters(steps, READERS[design].parse(code)[0]['configuration'], {}))
            middle = part.L * .6                         # above the lower knuckle: the pin, inside the other half's bore
            self.assertTrue(bodies['Pin half'].inside(r, middle, part.axis_h), code)
            self.assertFalse(bodies['Free half'].inside(r, middle, part.axis_h), code)
            self.assertTrue(bodies['Free half'].inside(part.knuckle_r - .1, middle, part.axis_h), code)
            self.assertTrue(bodies['Pin half'].inside(part.knuckle_r - .1, part.L * .2, part.axis_h), code)
            self.assertFalse(bodies['Free half'].inside(part.knuckle_r - .1, part.L * .2, part.axis_h), code)

    def test_the_right_hand_recipe_is_the_left_one_turned(self):
        """Same steps and rows; every body of one is the mirror image of the other."""
        for left, right in (('HHPNL5', 'HHPNR5'), ('HHPNDLK845-6', 'HHPNDRK845-6')):
            self.assertEqual(row(left), row(right))
            a, b = built(left), built(right)
            for one, other in zip(a[0]['bodies'], b[0]['bodies']):
                self.assertEqual(one['name'], other['name'])
                self.assertAlmostEqual(one['bbox']['min'][0], -other['bbox']['max'][0], 9)
                self.assertAlmostEqual(one['bbox']['max'][0], -other['bbox']['min'][0], 9)
                self.assertEqual(one['bbox']['min'][1:], other['bbox']['min'][1:])
            self.assertEqual(failures(right, b), [])

    def test_exchanged_bodies_fail(self):
        for code, a, b in (('SHPSNA6', 'Round-hole leaf', 'Slotted leaf'), ('SHHPSZ8', 'Outer-knuckle leaf', 'Middle-knuckle leaf'),
                           ('HHPNL6', 'Pin half', 'Free half'), ('HHPNRK6', 'Pin half', 'Free half')):
            swap = {a: b, b: a}
            measured, faces, edges = built(code)
            turned = ({'bodies': [dict(m, name=swap.get(m['name'], m['name'])) for m in measured['bodies']]},
                      {swap.get(k, k): v for k, v in faces.items()}, {swap.get(k, k): v for k, v in edges.items()})
            self.assertTrue(failures(code, turned), code)

    def test_swapped_letters_fail(self):
        for code, a, b, word in (
                ('SHPSNA6', 'edge_to_hole', 'hole_span', 'across'), ('SHPSNA6', 'hole_low', 'hole_pitch', 'height'),
                ('SHPSNA8', 'slot_w', 'slot_l', 'slot'), ('SHPSNA8', 'overall_w', 'leaf_l', 'W overall'), ('SHPSNA8', 'corner_r', 'pin_d', 'corner'),
                ('SHPSNA8', 'leaf_t', 'axis_h', 'T leaf'),
                ('SHHPSZ6', 'hole_span', 'hole_pitch', 'across'), ('SHHPSZ6', 'hole_d', 'sink_d', 'diameter'), ('SHHPSZ6', 'leaf_t', 'pin_d', 'pin'),
                ('HHPNL6', 'hole_low', 'hole_pitch', 'height'), ('HHPNR6', 'overall_w', 'leaf_l', 'W overall'), ('HHPNL5', 'hole_d', 'sink_d', 'diameter'),
                ('HHPNLK6', 'pin_hole_d', 'pin_bore_d', 'diameter'), ('HHPNRK6', 'free_hole_d', 'free_bore_d', 'diameter'),
                ('HHPNDLK8-5', 'pin_reach_w', 'free_reach_w', 'outer edge'), ('HHPNDLK8-5', 'pin_hole_x', 'free_hole_x', 'across'),
                ('HHPNDRK8-5', 'pin_hole_x', 'free_hole_x', 'across'), ('HHPNDRK6-5', 'pin_hole_d', 'free_hole_d', 'through'),
                ('HHPNDLK6-5', 'pin_bore_h', 'free_bore_h', 'depth')):
            values = row(code)
            self.assertNotEqual(values[a], values[b], (code, a, b))
            failed = failures(code, built(code, **{a: values[b], b: values[a]}))
            self.assertTrue(any(word in f for f in failed), (code, a, b, failed))

    def test_a_small_error_in_any_value_fails(self):
        """Every number of a row reaches a measured dimension: 0.05 mm on it is found."""
        for code in ('SHPSNA6', 'SHHPSZ6', 'HHPNL6', 'HHPNDLK8-5'):
            for name, value in row(code).items():
                if name in ('part_type', 'size_code'):
                    continue
                measured = built(code, **{name: f'{float(value) + .05:g}'})
                if name in ('clearance', 'joint_gap') and not failures(code, measured):
                    measured = built(code, with_volume=True, **{name: f'{float(value) + .5:g}'})     # only the volume sees the gap beside a leaf
                self.assertTrue(failures(code, measured), (code, name))


class Codes(unittest.TestCase):
    def same(self, code):
        ours, theirs = python(code), solidcraft(code)
        self.assertEqual(ours, theirs, code)
        return ours

    def test_every_type_and_size_is_built_once(self):
        self.assertEqual(sorted(CODES), sorted(t + s for t in cat.TYPES for s in cat.sizes(t)))
        self.assertEqual(len(CODES), 46)
        for code in CODES:
            self.assertEqual(self.same(code), (code, None))

    def test_the_design_follows_the_hand(self):
        for code, design in (('SHPSNA5', 'slotted-hinge'), ('SHHPSZ8-45', 'heavy-hinge'), ('HHPNL6', 'aluminum-hinge-left'),
                             ('HHPNR6', 'aluminum-hinge-right'), ('HHPNLK-B6', 'cast-hinge-left'), ('HHPNRK-S6', 'cast-hinge-right'),
                             ('HHPNDLK6-5', 'cast-hinge-left'), ('HHPNDRK6-5', 'cast-hinge-right')):
            self.assertEqual(rhai_reader.read(GEN.dir, code), (design, None))
            self.assertEqual(cat.parse(code).design, design)

    def test_other_spellings(self):
        for code in ('hhpnl6', 'HHPNL-6', 'HHPNL 6'):
            self.assertEqual(self.same(code), ('HHPNL6', None))
        self.assertEqual(self.same('HHPNLK-B-8-45'), ('HHPNLK-B8-45', None))

    def test_refusals_state_their_reason(self):
        lines = [line for line in LINES if line.startswith('!')]
        self.assertGreater(len(lines), 15)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            self.assertEqual(self.same(code), (None, message))

    def test_near_codes_name_the_right_one(self):
        for code, named in (('HHPNLK845', 'HHPNLK8-45'), ('HHPNL8-45', 'HHPNLK8-45'), ('HHPNRK8-S', 'HHPNRK-S8'), ('HHPNDLK845', 'HHPNDLK845-6'),
                            ('SHHPSZ6-SET', 'SHHPSZ6'), ('HHPNR5-SST', 'HHPNR5'), ('HHPNRK8-5', 'HHPNDRK8-5')):
            message = self.same(code)[1]
            self.assertTrue(message and re.search(rf'(?<!\S){re.escape(named)}(?=$|\?| )', message), message)
            self.assertIsNone(self.same(named)[1])

    def test_a_named_code_is_always_offered(self):
        for typ in cat.TYPES:
            for no, answer in cat.near(typ).items():
                named = re.findall(r'(?:SH|HH)[A-Z]+(?:-[BS])?\d[\d-]*', answer)
                self.assertTrue(named and all(python(n)[1] is None for n in named), (typ, no, answer))

    def test_a_code_of_another_type_is_not_read(self):
        """HHPNLK6 is no HHPNL with the size K6."""
        for code in ('HHPNLX', 'HHPNLB6', 'HHPN6', 'SHPSN6', 'HHPNDK6-5', 'HHPNL', 'HHPNLK'):
            self.assertIsNone(python(code)[0], code)
            self.assertIsNone(solidcraft(code)[0], code)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2940)
        numbers = sorted({s for t in cat.TYPES for s in cat.sizes(t)})
        for _ in range(1200):
            code = (rng.choice([*cat.TYPES, 'hhpnlk', 'HHPNLKB']) + rng.choice(['', '', '', '-', ' ', '.', '--']) + rng.choice([*numbers, '10', '845', '4'])
                    + rng.choice(['', '', '', '-SET', '-SST', '-B', '-S', 'S', '-', 'SET']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-BSK0.5') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in CODES:
            self.assertEqual(registry.find(code).id, ID, code)

    def test_the_description_names_the_pin_side(self):
        text = lambda code: READERS[cat.parse(code).design].parse(code)[0]['properties']['description']
        self.assertRegex(text('HHPNL6'), PIN.format('left'))
        self.assertRegex(text('HHPNR6'), PIN.format('right'))
        self.assertRegex(text('HHPNDRK6-5'), PIN.format('right'))
        for code in CODES:
            self.assertIn('Not made, endorsed or checked by MISUMI.', text(code))


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in DESIGNS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), [[str(v) for v in r] for r in rows], (design, name))

    def test_recipes_and_readers_are_sound(self):
        for design in DESIGNS:
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [], design)
            self.assertNotIn('g', [c['params']['name'] for c in recipe(design) if c['command'] == 'parameters.add'])

    def test_one_reader_for_all_designs(self):
        self.assertEqual(len({(GEN.dir / 'parametric' / d / 'generator.rhai').read_text() for d in DESIGNS}), 1)

    def test_a_design_reads_back_as_its_code(self):
        for code in CODES:
            values = READERS[cat.parse(code).design].parse(code)[0]['parameters']
            self.assertEqual(values['part_type'] + values['size_code'], code)

    def test_proof_page(self):
        proof = GEN.module('proof')
        for code in ('SHPSNA8', 'SHHPSZ6', 'HHPNL8', 'HHPNRK6', 'HHPNDLK6-5'):
            build = {'properties': {'bodies': built(code)[0]['bodies']}}
            for line in proof.dimensions(code, None, None, build):
                self.assertLessEqual(abs(line['ours'] - line['printed']), line['tol'] + 1e-9, (code, line['item']))
            spec = proof.drawing(code)
            self.assertTrue(spec['schematic'] and all(v > 0 for v in spec['size_mm']))
            self.assertTrue(proof.notes(code, None, None))


if __name__ == '__main__':
    unittest.main()

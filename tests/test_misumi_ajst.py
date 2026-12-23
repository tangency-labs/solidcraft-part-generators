"""MISUMI adjusting bolts (AJST, AJSTC, AJSTR, AJKTN, AJSTK): the printed values, the recipes, the check and the two code readers.
No SolidCraft: the measurement replies are made from each recipe's own sketches, so a recipe and a checker that disagree fail here."""
import csv
import json
import math
from pathlib import Path
import random
import re
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader, thread_picks

ID = 'misumi.ajst.adjusting-bolt'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
VALID = [line.code for line in GEN.codes() if line.valid]
REFUSED = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]

# Typed again from pp.1710 and 1711: M -> (shortest L, longest L, then the letters in the order of the page).
AJST = {3: (10, 45, 2.5, 7, None, .5, 3, 4.5, 5, 6), 4: (10, 60, 3.5, 7, .5, .7, 3, 5.5, 5, 7), 5: (10, 70, 4.5, 9, .5, .8, 4.6, 7.5, 10, 8),
        6: (15, 80, 5.5, 9, .75, 1, 4.6, 8.5, 10, 10), 8: (20, 100, 7.5, 12, .75, 1.25, 6, 11.5, 15, 13),
        10: (25, 100, 9.5, 16, 1, 1.5, 7, 15.5, 15, 17), 12: (25, 150, 11.5, 19, 1, 1.75, 7, 17.5, 20, 19),
        16: (25, 150, 15.5, 19, None, 2, 8, 21.5, 20, 24)}
AJSTC = {4: (10, 60, 3.5, 3, .5, .7, 3, 5.5, 5, 7), 5: (10, 70, 4.5, 5, .5, .8, 4.6, 7.5, 10, 8), 6: (15, 80, 5.5, 5, .75, 1, 4.6, 8.5, 10, 10),
         8: (20, 100, 7.5, 5, .75, 1.25, 6, 11.5, 15, 13)}
AJSTR = {4: (10, 50, 3.5, 7, .7, 3, 5.5, 5, 7, 2.5, 2.5), 5: (10, 50, 4.5, 9, .8, 4.6, 7.5, 10, 8, 3, 3),
         6: (15, 50, 5.5, 9, 1, 4.6, 8.5, 10, 10, 4, 4), 8: (20, 50, 7.5, 12, 1.25, 6, 11.5, 15, 13, 5, 5)}
AJKTN = {3: (10, 45, 2.5, 7, None, .5, 3, 4.5, 7, 10, 5, 4), 4: (10, 60, 3.5, 7, .5, .7, 3, 5.5, 7, 10, 5, 4),
         5: (10, 70, 4.5, 9, .5, .8, 4.6, 7.5, 15, 15, 8, 7), 6: (15, 80, 5.5, 9, .75, 1, 4.6, 8.5, 15, 15, 8, 7),
         8: (20, 100, 7.5, 12, .75, 1.25, 6, 11.5, 15, 15, 8, 7), 10: (25, 100, 9.5, 16, 1, 1.5, 7, 15.5, 25, 20, 10, 9),
         12: (25, 150, 11.5, 19, 1, 1.75, 7, 17.5, 25, 20, 10, 9), 16: (25, 150, 15.5, 19, None, 2, 8, 21.5, 25, 24, 10, 9)}
AJSTK = {3: (10, 20, 2.5, 7, 3, 4.5, 4, 16), 4: (10, 30, 3.5, 7, 3, 5.5, 4, 16), 5: (10, 40, 4.5, 9, 4.6, 7.5, 6, 20),
         6: (15, 50, 5.5, 9, 4.6, 8.5, 6, 20), 8: (20, 50, 7.5, 12, 6, 11.5, 6, 20)}
GENERIC = re.compile(r'^`.*` is not a .* ordering code$')
PRINTED = {'AJST': (AJST, 'l_min l_max d T fine coarse B D C E'), 'AJSTC': (AJSTC, 'l_min l_max d T fine coarse B D C E'),
           'AJSTR': (AJSTR, 'l_min l_max d T coarse B D C E E1 l'), 'AJKTN': (AJKTN, 'l_min l_max d T fine coarse B D A F E2 l'),
           'AJSTK': (AJSTK, 'l_min l_max d T B D A F')}
# The sizes with a dash, per type. The other tables have no dots.
DASHES = {'AJSTS': {12, 16}, 'AJSTF': {3, 16}, 'AJSTMF': {3, 16}, 'AJSTFS': {3, 12, 16}, 'AJKTNS': {3, 10, 12, 16},
          'AJKTNF': {3, 16}, 'AJKTNMF': {3, 16}}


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


def recipe(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


RECIPES = {design: recipe(design) for design in READERS}


def number(raw, known):
    if not isinstance(raw, str):
        return float(raw)
    return float(eval(raw, {'__builtins__': {}, 'sqrt': math.sqrt}, {k: v for k, v in known.items() if not isinstance(v, str)}))


def values(code, **changed):
    """(design, parameters, whether the socket is cut) as SolidCraft would hold them: defaults, the row, then the reader's own."""
    design = GEN.parse(code).design
    reply = READERS[design].parse(code)[0]
    row = next(c['params'] for c in RECIPES[design] if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])['values']
    given = {k.removeprefix('param:'): v for k, v in row.items() if k.startswith('param:')}
    given.update(reply['parameters'])
    given.update(changed)
    out = {}
    for c in RECIPES[design]:
        if c['command'] == 'parameters.add':
            raw = given.get(c['params']['name'], c['params']['expression'])
            out[c['params']['name']] = str(raw) if c['params']['unit'] == 'text' else number(raw, out)
    return design, out, not row['suppress:HexSocket']


def sketch(design, name, v):
    """(points, plane offset) of one sketch, or None when the design does not have it."""
    inside, offset = False, 0.0
    for c in RECIPES[design]:
        p = c['params']
        if c['command'] == 'sketch.create':
            inside = p['name'] == name
            offset = number(p.get('offset', 0), v)
        elif inside and c['command'] == 'sketch.line':
            return [(number(x, v), number(y, v)) for x, y in p['points']], offset
    return None


def prism(polygon, x, side):
    """The flats of a hexagon, facing outward (side 1) or into a socket (side -1)."""
    out = []
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        size = side * math.hypot(*mid)
        out.append({'surface_type': 'plane', 'plane_normal': [0, mid[0] / size, mid[1] / size], 'centroid': [x, *mid]})
    return out


def disc(x, side):
    return {'surface_type': 'plane', 'plane_normal': [side, 0, 0], 'centroid': [x, 0, 0]}


def ring(radius, x):
    return {'start': [x, radius, 0], 'mid': [x, -radius, 0], 'end': [x, radius, 0]}


def built(code, **changed):
    """inspect.measure, model.faces, model.edges and model.threads of the recipe's own profile turned about X, with its hexagons."""
    design, v, socket = values(code, **changed)
    profile, _ = sketch(design, 'BoltProfile', v)
    faces, edges = [], [ring(r, x) for x, r in profile if r > 0]
    for (x1, r1), (x2, r2) in zip(profile, profile[1:]):
        if abs(x1 - x2) < 1e-9:                          # the profile runs from the tip along the outside to the head end
            faces.append(disc(x1, 1 if r2 > r1 else -1))
        elif abs(r1 - r2) < 1e-9:
            faces.append({'surface_type': 'cylinder', 'cylinder': {'radius': r1, 'origin': [x1, 0, 0], 'axis': [1, 0, 0]}})
        else:
            faces.append({'surface_type': 'cone', 'plane_normal': [1, 0, 0], 'centroid': [x1, 0, 0]})
    if design == 'ajst-hex-head':
        polygon, start = sketch(design, 'HeadSection', v)
        faces = [f for f in faces if f['surface_type'] != 'plane' or f['centroid'][0] > start + v['head_l'] + 1e-9]
        faces += [disc(start, -1), disc(start + v['head_l'], 1), *prism(polygon, start + v['head_l'] / 2, 1)]
    if socket:
        polygon, start = sketch(design, 'SocketSection', v)
        faces += [disc(start + v['socket_l'], -1), *prism(polygon, start + v['socket_l'] / 2, -1)]
    thread = {'designation': v['thread_size'], 'axis': [-1, 0, 0], 'axis_point': [v['length'], 0, 0], 'start': v['chamfer'], 'end': v['length']}
    return {'bodies': [{'name': 'Bolt', 'closed': True}]}, faces, edges, [thread]


def mirrored(measured):
    bodies, faces, edges, threads = measured
    turn = lambda p: [-p[0], *p[1:]]
    return (bodies, [{**f, **{k: turn(f[k]) for k in ('plane_normal', 'centroid') if k in f}} for f in faces],
            [{k: turn(p) for k, p in e.items()} for e in edges], [{**t, 'axis': turn(t['axis']), 'axis_point': turn(t['axis_point'])} for t in threads])


def moved(measured, by):
    bodies, faces, edges, threads = measured
    shift = lambda p: [p[0] + by, *p[1:]]
    return (bodies, [{**f, 'centroid': shift(f['centroid'])} if 'centroid' in f else f for f in faces],
            [{k: shift(p) for k, p in e.items()} for e in edges], [{**t, 'axis_point': shift(t['axis_point'])} for t in threads])


def rows_of(code, measured=None):
    return checker.evaluate(GEN.parse(code), *(measured or built(code))).rows


def failed(code, measured=None):
    return {r[1] for r in rows_of(code, measured) if not r[0]}


class Printed(unittest.TestCase):
    def test_every_printed_cell(self):
        for family, (table, letters) in PRINTED.items():
            self.assertEqual(set(cat.SIZES[family]), {str(m) for m in table}, family)
            for m, cells in table.items():
                row = cat.SIZES[family][str(m)]
                for letter, want in zip(letters.split(), cells, strict=True):
                    got = cat._pitch(row[letter]) if letter in ('fine', 'coarse') else row[letter]
                    self.assertEqual(got, want, f'{family} M{m} {letter}')
                for letter in ('fine', 'coarse'):
                    if row.get(letter):
                        self.assertTrue(row[letter].startswith(f'{m} x '), (family, m, letter))

    def test_dots_and_dashes(self):
        for typ, kind in cat.TYPES.items():
            sizes = {m for m in PRINTED[kind['family']][0] if m not in DASHES.get(typ, ())}
            self.assertEqual({int(m) for m in cat.sizes_of(typ)}, sizes, typ)

    def test_types_materials_and_threads(self):
        for typ, kind in cat.TYPES.items():
            suffix = typ.removeprefix('AJKTN' if typ.startswith('AJKTN') else 'AJST')
            family = 'AJKTN' if typ.startswith('AJKTN') else 'AJSTK' if 'K' in suffix else 'AJSTR' if 'R' in suffix else 'AJSTC' if 'C' in suffix else 'AJST'
            self.assertEqual(kind['family'], family, typ)
            self.assertEqual(kind['thread'], 'fine' if 'F' in suffix else 'coarse', typ)
            self.assertEqual(kind['material'], '304 stainless steel' if 'S' in suffix else '1045 carbon steel or equivalent', typ)
            self.assertEqual(kind['surface'], 'none printed' if 'S' in suffix else 'electroless nickel plating' if 'M' in suffix else 'black oxide', typ)
            self.assertEqual(kind['page'], 1710 if family in ('AJST', 'AJSTC') else 1711, typ)
        self.assertEqual(len(cat.TYPES), 23)

    def test_drawing_labels(self):
        self.assertEqual(cat.DRAWING, {'chamfer': 1, 'D_upper': .2, 'D_lower': 0, 'd_upper': -.1, 'd_lower': -.2, 'T_upper': .2, 'T_lower': .1,
                                       'shoulder_AJKTN': 1, 'shoulder_AJSTK': 5})

    def test_the_shoulder_is_drawn_at_the_collar_diameter(self):
        """AJKTN and AJSTK print no shoulder diameter. Both figures draw it with the collar's own lines (the same y on the vector
        paths of p.1711), so every knob size takes its printed D, in the recipe and in the checker's gap row."""
        for typ in ('AJKTN', 'AJSTK'):
            for m, cells in PRINTED[typ][0].items():
                code = f'{typ}{m}-{cells[0]}'
                design, v, _ = values(code)
                profile, _ = sketch(design, 'BoltProfile', v)
                at = -(v['collar_l'] + v['neck_l'])
                diameter = cat.SIZES[typ][str(m)]['D']
                self.assertEqual(2 * max(r for x, r in profile if abs(x - at) < 1e-9), diameter, code)
                gap = next(r for r in rows_of(code) if r[1] == 'shoulder diameter')
                self.assertEqual((gap[0], float(gap[2])), ('GAP', diameter), code)
        for name in ('figure.csv', 'shoulder.csv'):
            self.assertFalse((GEN.dir / 'data' / name).exists(), name)

    def test_the_number_of_codes_the_readme_states(self):
        total = sum((cat.SIZES[k['family']][m]['l_max'] - cat.SIZES[k['family']][m]['l_min']) // 5 + 1
                    for t, k in cat.TYPES.items() for m in cat.sizes_of(t))
        self.assertIn(f'{total:,} codes', (GEN.dir / 'README.md').read_text())


class Shape(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for code in VALID:
            with self.subTest(code=code):
                self.assertEqual(failed(code), set())

    def test_codes_build_every_row(self):
        rows = {READERS[GEN.parse(c).design].parse(c)[0]['configuration'] for c in VALID}
        self.assertEqual(rows, {c['params']['name'] for r in RECIPES.values() for c in r if c['command'] == 'config.row'})
        self.assertEqual({GEN.parse(c).part_type for c in VALID}, set(cat.TYPES))

    def test_values_that_are_not_printed_are_gaps(self):
        for code in ('AJST8-25', 'AJSTR8-25', 'AJKTN8-25', 'AJSTK8-25'):
            status = {r[1]: r[0] for r in rows_of(code)}
            for name, state in status.items():
                if any(word in name for word in ('shoulder diameter', 'run-out', 'knurl', 'cone', 'chamfer of the hexagon', 'roughness')):
                    self.assertEqual(state, 'GAP', (code, name))

    def test_a_mirrored_bolt_fails(self):
        """Also when it is moved so that the collar face lies at x = 0 again, for every size at its shortest and longest L."""
        for typ, kind in cat.TYPES.items():
            for m in cat.sizes_of(typ):
                for end in ('l_min', 'l_max'):
                    code = f"{typ}{m}-{cat.SIZES[kind['family']][m][end]}"
                    turned = mirrored(built(code))
                    self.assertIn('collar face on the thread side at x = 0', failed(code, turned), code)
                    wrong = failed(code, moved(turned, -cat.SIZES[kind['family']][m]['B']))
                    self.assertGreater(len(wrong), 3, code)

    def test_swapped_letters_fail(self):
        def swap(code, a, b):
            v = values(code)[1]
            return failed(code, built(code, **{a: v[b], b: v[a]}))
        self.assertIn('B collar length', swap('AJST8-25', 'collar_l', 'neck_l'))
        self.assertIn('C hexagon head length', swap('AJST8-25', 'neck_l', 'head_l'))
        self.assertIn('L collar face on the thread side to the tip', swap('AJST8-25', 'length', 'head_l'))
        self.assertIn('D collar diameter, neck side', swap('AJST8-25', 'collar_d', 'neck_d'))
        self.assertIn('E1 hex socket across the flats, a corner up', swap('AJSTR8-25', 'head_af', 'socket_af'))
        self.assertIn('l socket depth from the head end', swap('AJKTN8-25', 'socket_l', 'socket_af'))
        self.assertIn('A knob length', swap('AJKTN5-25', 'head_l', 'shoulder_l'))
        self.assertIn('F knob diameter', swap('AJKTN10-80', 'head_d', 'collar_d'))
        self.assertIn('5 shoulder between the neck and the knob', swap('AJSTK8-25', 'shoulder_l', 'head_l'))

    def test_every_wrong_value_fails(self):
        for code in ('AJST8-25', 'AJSTCF4-20', 'AJSTR4-20', 'AJKTNMF10-80', 'AJSTK4-25'):
            _, v, socket = values(code)
            for name, value in v.items():
                if isinstance(value, str) or name.startswith('socket_') and not socket:
                    continue
                for by in (.12, -.12):                    # more than half of the printed 0.1 mm limits, on a diameter or a length
                    with self.subTest(code=code, parameter=name, by=by):
                        if name == 'collar_d' and by > 0:
                            by = .22                      # D has limits 0/+0.2
                        self.assertTrue(failed(code, built(code, **{name: str(value + by)})))

    def test_nominal_neck_values_lie_outside_their_limits(self):
        self.assertIn('d neck diameter at the collar', failed('AJST8-25', built('AJST8-25', neck_d='7.5')))
        self.assertIn('T collar to the head inner face', failed('AJST8-25', built('AJST8-25', neck_l='12')))
        self.assertIn('T collar to the shoulder face', failed('AJKTN8-25', built('AJKTN8-25', neck_l='13.15')))      # T that includes the shoulder

    def test_a_wrong_thread_fails(self):
        for code, wrong in (('AJSTF8-25', 'M8'), ('AJST8-25', 'M8x0.75'), ('AJSTK4-25', 'M4x0.5'), ('AJSTR4-20', 'M5')):
            self.assertEqual(failed(code, built(code, thread_size=wrong)), {n for n in failed(code, built(code, thread_size=wrong)) if n.startswith('thread M')})
            self.assertTrue(failed(code, built(code, thread_size=wrong)))
        bodies, faces, edges, threads = built('AJST8-25')
        self.assertIn('one thread on the bolt', failed('AJST8-25', (bodies, faces, edges, [])))
        neck = [{**threads[0], 'axis_point': [-6, 0, 0], 'start': 0, 'end': 12}]
        self.assertIn('the thread is on the tip side of the collar', failed('AJST8-25', (bodies, faces, edges, neck)))

    def test_a_socket_where_it_does_not_belong_fails(self):
        _, faces, edges, threads = built('AJSTR8-25')
        self.assertIn('no hex socket', failed('AJST8-25', built('AJSTR8-25')))
        self.assertTrue(failed('AJSTR8-25', built('AJST8-25')))
        turned = [{**f, 'plane_normal': [0, f['plane_normal'][2], -f['plane_normal'][1]], 'centroid': [f['centroid'][0], f['centroid'][2], -f['centroid'][1]]}
                  if f['surface_type'] == 'plane' and abs(f['plane_normal'][0]) < .5 else f for f in faces]
        self.assertIn('E hexagon head across the flats, a corner up', failed('AJSTR8-25', ({'bodies': [{'closed': True}]}, turned, edges, threads)))

    def test_a_chamfer_on_the_inner_rim_of_the_knob_fails(self):
        bodies, faces, edges, threads = built('AJKTN8-25')
        inner = max(x for r, x in checker.rings(edges) if abs(r - 7.5) < 1e-9)
        cut = [ring(6.5, inner) if abs(e['start'][1] - 7.5) < 1e-9 and e['start'][0] == inner else e for e in edges]
        self.assertIn('F knob diameter', failed('AJKTN8-25', (bodies, faces, cut, threads)))

    def test_two_bodies_fail(self):
        _, faces, edges, threads = built('AJST8-25')
        self.assertIn('one closed bolt body', failed('AJST8-25', ({'bodies': [{'closed': True}, {'closed': True}]}, faces, edges, threads)))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        for code in ('AJST8-25', 'AJSTC8-25', 'AJSTR4-20', 'AJKTN10-80', 'AJSTK4-25'):
            self.assertEqual(self.same(code), (code, None))
            self.assertEqual(registry.find(code).id, ID)

    def test_one_spelling_per_part(self):
        for code in ('ajst8-25', 'AJST 8-25', 'AJST-8-25'):
            self.assertEqual(self.same(code), ('AJST8-25', None))

    def test_sample_refusals_state_their_reason(self):
        self.assertGreater(len(REFUSED), 20)
        for line in REFUSED:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_a_separator_after_the_type_does_not_hide_the_missing_hyphen(self):
        for code in ('AJST-825', 'AJST.825', 'AJST 825'):
            self.assertEqual(self.same(code), (None, 'AJST825: did you mean AJST8-25?'))
        self.assertEqual(self.same('AJSTCF-620'), (None, 'AJSTCF620: did you mean AJSTCF6-20?'))      # the template reads AJSTC, F, 620

    def test_a_refusal_only_names_codes_that_are_offered(self):
        for line in REFUSED:
            answer = re.search(r'(?:did you mean|; offered:) (.*?)\??$', line)
            for code in re.split(r', | or ', answer[1]) if answer else ():
                self.assertEqual(python(code), (code, None), line)

    def test_every_type_and_size_at_the_ends_of_its_range(self):
        for typ, kind in cat.TYPES.items():
            for m, cells in PRINTED[kind['family']][0].items():
                for length in (cells[0] - 5, cells[0], cells[0] + 1, cells[1] - 1, cells[1], cells[1] + 5):
                    good = m not in DASHES.get(typ, ()) and cells[0] <= length <= cells[1] and length % 5 == 0
                    self.assertEqual(self.same(f'{typ}{m}-{length}')[1] is None, good, (typ, m, length))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1710)
        for _ in range(1500):
            code = (rng.choice([*cat.TYPES, 'AJSTX', 'ajst']) + rng.choice(['', '', '', '-', ' ', '.', '--', 'M'])
                    + rng.choice(['3', '4', '5', '6', '8', '10', '12', '16', '7', '08', '100']) + rng.choice(['-', '-', '-', '', '--', '.', ' '])
                    + rng.choice(['10', '15', '20', '25', '30', '27', '100', '150', '155', '025', '25.0', '5.', '0', '1234567']) + rng.choice(['', '', '', '-X', '-']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-CFKMRS0.8') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template') or GENERIC.match(theirs[1] or ''):
                # No design reads the code, or each design that starts to read it spells the rest its own way.
                self.assertRegex(ours[1] or 'accepted', GENERIC, code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_declared_patterns_read_the_offered_codes_only(self):
        matches = tomllib.loads((GEN.dir / 'generator.toml').read_text())['declares']['matches']
        for typ, kind in cat.TYPES.items():
            for m in cat.sizes_of(typ):
                code = f"{typ}{m}-{cat.SIZES[kind['family']][m]['l_max']}"
                self.assertEqual([r['generator'] for r in matches if re.search(r['pattern'], code)], [GEN.parse(code).design], code)
        for r in matches:
            for code in r['examples']:
                self.assertEqual(python(code)[1], None, code)
            for code in r['negative_examples']:
                self.assertIsNone(re.search(r['pattern'], code), code)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in READERS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, (design, name))

    def test_both_designs_use_the_same_reader(self):
        texts = {(GEN.dir / 'parametric' / d / 'generator.rhai').read_text() for d in READERS}
        self.assertEqual(len(texts), 1)

    def test_recipes_and_readers_are_sound(self):
        for design, commands in RECIPES.items():
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [])
            names = [c['params']['name'] for c in commands if c['command'] == 'parameters.add']
            self.assertNotIn('g', names)
            self.assertLessEqual(len(names), 64)

    def test_the_thread_is_picked_on_the_thread_and_starts_beyond_the_tip(self):
        for design, commands in RECIPES.items():
            self.assertEqual(thread_picks.check_picks(self, commands, design), 1)
            thread = next(c['params'] for c in commands if c['command'] == 'solid.thread')
            self.assertGreater(thread['from'][0], 150)
            shortest = min(row[0] for table, _ in PRINTED.values() for row in table.values())
            self.assertLess(thread['faces'][0]['point'][0], values('AJST8-25')[1]['length'] - 1)
            self.assertGreaterEqual(shortest, 10)

    def test_a_design_reads_back_as_its_code(self):
        for code in VALID:
            v = READERS[GEN.parse(code).design].parse(code)[0]['parameters']
            self.assertEqual(f"{v['part_type']}{v['size_code']}-{v['length_code']}", code)


if __name__ == '__main__':
    unittest.main()

"""MISUMI base plates HAJP, HAJPC, HAJPD: the printed values, the check on every recipe, wrong parts, and both code readers."""
import copy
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
from runtime import recipe_static, registry
from runtime.check import GAP
from tests import rhai_reader

ID = 'misumi.hajp.base-plate'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGNS = sorted(p.name for p in (GEN.dir / 'parametric').iterdir())

# 2019 US p.2921, typed from the page: A B T M1 M2 D L1 to L9 and the mass; "-" is a printed dash.
PRINTED = '''
HAJP-5       75   -  6 12 - 5.5    8 30 27   -  43    -   -  -  - 0.24
HAJP-6       75   -  6 12 -   7   13 25 31   -  43    -   -  -  - 0.24
HAJP-8      100   -  9 16 -   9   20 45 25   -  60    -   -  -  - 0.65
HAJPC-5     135  75  6 12 - 5.5    8 30 87  27  43  122  60  -  - 0.45
HAJPC-2525  135  75  6 12 - 5.5 10.5 30 87  27  43  122  60  -  - 0.45
HAJPC-54040 100 125  9 16 6 5.5    8 20 20 107  82   11  10 36 54 0.82
HAJPC-6     135  75  6 12 -   7   13 25 87  31  43  122  60  -  - 0.44
HAJPC-8     166 125  9 16 6   9   20 45 86  45  60  120  61 36 54 1.03
HAJPC-5050  166 125  9 16 6   7   10 60 20  65 106   10  10 36 54 1.03
HAJPC-6060  125   -  9 16 6   7   12 12 30   -  98   17   8 36 54 1.03
HAJPC-8080  150   - 12 20 8   9   15 15 40   - 115  9.5 9.5 63 63 2
HAJPC-9090  165   - 12 20 8   9   15 15 45   - 130   14  14 63 63 2.5
HAJPD-5     184  50  6  6 - 5.5  154 20 10  40  56  112  11 28 25 0.53
HAJPD-6     237  74  9  8 -   7  193 30 20  50  55  129  16 42 37 0.9
HAJPD-8     250  82 12  8 -   9  193 40 20  55  55  144  20 42 41 2.1
'''
COLUMNS = ('A', 'B', 'T', 'M1', 'M2', 'D', *(f'L{i}' for i in range(1, 10)), 'mass')
SMALL, LARGE = '5 6 8'.split(), '5 6 8 2525 54040 5050 6060 8080 9090'.split()
OFFERED = {'HAJP': SMALL, 'HAJPSS': SMALL, 'HAJPC': LARGE, 'HAJPCS': LARGE, 'HAJPD': SMALL, 'HAJPDS': SMALL}
CODES = [t + n for t, numbers in OFFERED.items() for n in numbers]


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


def swap(params, a, b):
    params[a], params[b] = params[b], params[a]


def built(code, change=None, edit=None):
    """The plate that the recipe makes for `code`, worked out from its commands: the outline, the cylinders cut into it and the threads.
    `change(parameters)` alters the parameters, `edit(plate)` the finished plate."""
    design, _ = rhai_reader.read(GEN.dir, code)
    reply = READERS[design].parse(code)[0]
    commands = recipe(design)
    text = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
    row = next(c['params']['values'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    text.update({k.removeprefix('param:'): v for k, v in row.items() if k.startswith('param:')})
    off = {k.removeprefix('suppress:') for k, v in row.items() if k.startswith('suppress:') and v in (True, 'true', '1')}
    values = {'__builtins__': {}, 'sqrt': math.sqrt}
    for name, expression in text.items():
        if name in ('part_type', 'size_code'):
            continue
        values[name] = eval(expression.replace('^', '**'), values)
    if change:
        change(values)
    at = lambda v: float(v) if not isinstance(v, str) else float(eval(v.replace('^', '**'), values))
    plate = {'cuts': [], 'threads': []}
    for c in commands:
        p = c['params']
        if c['command'] == 'solid.box':
            a, b = at(p['length']), at(p['width'])
            plate.update(outline=[(0, 0), (a, 0), (a, b), (0, b)], thick=at(p['height']))
        elif c['command'] == 'sketch.line':
            plate['outline'] = [(at(x), at(y)) for x, y in p['points']]
        elif c['command'] == 'solid.extrude':
            plate['thick'] = at(p['distance'])
        elif c['command'] == 'solid.cylinder':
            x, y, z = (at(v) for v in p['base'])
            plate['cuts'].append([x, y, at(p['diameter']), z, z + at(p['height'])])
        elif c['command'] == 'solid.thread' and p['name'] not in off:
            plate['threads'].append((p['designation'], p['name'], p['faces'][0]['point'], p['from']))
    if edit:
        edit(plate)
    return plate


def thread_places(code):
    """The center each thread cylinder has in this row: the drill cut with the thread's own name."""
    design, _ = rhai_reader.read(GEN.dir, code)
    cuts = [c['params']['name'] for c in recipe(design) if c['command'] == 'solid.cylinder']
    return {n: i for i, n in enumerate(cuts)}


def measured(code, plate):
    """What inspect.measure, model.faces, model.edges and model.threads reply for the plate."""
    outline, thick = plate['outline'], plate['thick']
    faces, edges = [], []
    area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1]))) / 2
    volume = area * thick
    for a, b in zip(outline, outline[1:] + outline[:1]):
        length = math.dist(a, b)
        faces.append({'surface_type': 'plane', 'plane_normal': [(b[1] - a[1]) / length, (a[0] - b[0]) / length, 0]})
        middle = [(p + q) / 2 for p, q in zip(a, b)]
        edges += [{'start': [*a, z], 'mid': [*middle, z], 'end': [*b, z]} for z in (0, thick)]
    faces += [{'surface_type': 'plane', 'plane_normal': [0, 0, s]} for s in (-1, 1)]
    walls = {}
    for x, y, d, low, high in plate['cuts']:
        walls.setdefault((round(x, 6), round(y, 6)), []).append((d, max(low, 0), min(high, thick)))
    for (x, y), stack in walls.items():
        done = []
        for d, low, high in sorted(stack, reverse=True):          # a wide cut takes the narrow wall inside it away
            for _, a, b in done:
                low, high = (b, high) if a <= low else (low, min(high, a)) if b >= high else (low, high)
            done.append((d, low, high))
            volume -= math.pi / 4 * d * d * (high - low)
            faces.append({'surface_type': 'cylinder', 'cylinder': {'radius': d / 2, 'origin': [x, y, low], 'axis': [0, 0, 1]},
                          'normal': [-1, 0, 0], 'point': [x + d / 2, y, (low + high) / 2]})
            edges += [{'start': [x + d / 2, y, z], 'mid': [x - d / 2, y, z], 'end': [x + d / 2, y, z]} for z in (low, high)]
    index, threads = thread_places(code), []
    for designation, name, *_ in plate['threads']:
        x, y, _, low, high = plate['cuts'][index['Drill' + name.removeprefix('Thread').split('x')[0]]]
        threads.append({'designation': designation, 'axis_point': [x, y, 0], 'axis': [0, 0, 1], 'start': max(low, 0), 'end': min(high, thick)})
    xs, ys = [p[0] for p in outline], [p[1] for p in outline]
    body = {'name': 'Plate', 'closed': True, 'volume_mm3': volume, 'bbox': {'min': [min(xs), min(ys), 0], 'max': [max(xs), max(ys), thick]}}
    return {'bodies': [body]}, faces, edges, threads


def rows(code, change=None, edit=None, built_as=None):
    return checker.evaluate(GEN.parse(code), *measured(built_as or code, built(built_as or code, change, edit))).rows


def failed(*args, **kw):
    return {r[1] for r in rows(*args, **kw) if not r[0]}


def mirrored(plate):
    wide = max(p[0] for p in plate['outline'])
    plate['outline'] = [(wide - x, y) for x, y in reversed(plate['outline'])]
    for cut in plate['cuts']:
        cut[0] = wide - cut[0]


def upside_down(plate):
    for cut in plate['cuts']:
        cut[3], cut[4] = plate['thick'] - cut[4], plate['thick'] - cut[3]


class Printed(unittest.TestCase):
    def test_every_cell_of_the_size_table(self):
        want = {}
        for line in PRINTED.split('\n'):
            if line:
                key, *cells = line.split()
                want[key] = dict(zip(COLUMNS, ('' if c == '-' else c for c in cells), strict=True))
        self.assertEqual({k: {c: r[c] for c in COLUMNS} for k, r in cat.SIZES.items()}, want)

    def test_drawing_labels(self):
        self.assertEqual({k: r['corner'] for k, r in cat.SIZES.items() if r['corner'] and r['corner'] != r['D']},
                         {'HAJP-8': '14', 'HAJPC-6': '9', 'HAJPC-8': '14'})
        self.assertEqual({k for k, r in cat.SIZES.items() if not r['corner']},
                         {'HAJPC-54040', 'HAJPC-5050', 'HAJPC-6060', 'HAJPC-8080', 'HAJPC-9090', 'HAJPD-5', 'HAJPD-6', 'HAJPD-8'})
        self.assertEqual(cat.DRAWING, {'cb_hole': 9, 'cb_d': 14, 'cb_depth': 4, 'cb_edge': 42, 'center_M': 12})

    def test_types_and_their_sizes(self):
        self.assertEqual({t: r['sizes'].split('|') for t, r in cat.TYPES.items()}, OFFERED)
        for typ, row in cat.TYPES.items():
            stainless = typ in ('HAJPSS', 'HAJPCS', 'HAJPDS')
            self.assertIn('304' if stainless else '1018', row['material'], typ)
            self.assertEqual(row['wider'], '' if row['family'] == 'HAJPC' else 'HAJPCS' if stainless else 'HAJPC')

    def test_the_number_of_codes_the_readme_states(self):
        self.assertEqual(len(CODES), 30)
        self.assertEqual({l.code for l in GEN.codes() if l.valid}, set(CODES))
        self.assertIn(f'All {len(CODES)} printed codes', (GEN.dir / 'README.md').read_text())


class Shape(unittest.TestCase):
    def test_every_code_passes_its_check(self):
        for code in CODES:
            with self.subTest(code=code):
                self.assertEqual(failed(code), set())

    def test_values_the_page_does_not_print_are_gaps(self):
        gaps = {code: {r[1] for r in rows(code) if r[0] == GAP} for code in ('HAJP5', 'HAJPC6060', 'HAJPD5')}
        always = {'mass', 'edge chamfers and countersinks', 'material and surface'}
        self.assertEqual(gaps['HAJP5'], always | {'tap drill of the M1 thread M12'})
        self.assertEqual(gaps['HAJPC6060'], always | {'tap drill of the M1 thread M16', 'tap drill of the M2 thread M6'})
        self.assertEqual(gaps['HAJPD5'], always | {'tap drill of the M1 thread M6', 'tap drill of the M12 thread M12',
                         'distance of the d holes from the slanted edge, left end', 'distance of the d holes from the slanted edge, right end'})

    def test_another_size_fails(self):
        by_design = {}
        for code in CODES:
            if cat.TYPES[GEN.parse(code).part_type]['family'] == GEN.parse(code).part_type:
                by_design.setdefault(rhai_reader.read(GEN.dir, code)[0], []).append(code)
        for codes in by_design.values():
            for code in codes:
                for other in codes:
                    if other != code:
                        self.assertTrue(failed(code, built_as=other), f'{other} passes as {code}')

    def test_swapped_letters_fail(self):
        """Every pair of printed lengths, exchanged in the design's parameters, for every size where the two differ."""
        for code in CODES:
            if not cat.TYPES[GEN.parse(code).part_type]['family'] == GEN.parse(code).part_type:
                continue
            part = GEN.parse(code)
            letters = [k for k in part.size if k not in ('A', 'B', 'T')]
            for i, a in enumerate(letters):
                for b in letters[i + 1:]:
                    if part.size[a] != part.size[b]:
                        def edit(row, a=a, b=b):
                            row[a], row[b] = row[b], row[a]
                        wrong = copy.deepcopy(part)
                        edit(wrong.size)
                        try:
                            bad = {r[1] for r in checker.evaluate(wrong, *measured(code, built(code))).rows if not r[0]}
                        except ValueError:            # HAJPD: a short edge shorter than its own width
                            continue
                        self.assertTrue(bad, f'{code}: {a} and {b} exchanged')

    def test_every_printed_length_is_held(self):
        """0.05 mm on any one parameter of the design fails."""
        for code in CODES[:3] + [c for c in CODES if c.startswith('HAJPC') and not c.startswith('HAJPCS')] + ['HAJPD5', 'HAJPD6', 'HAJPD8']:
            design, _ = rhai_reader.read(GEN.dir, code)
            names = next(c['params']['params'] for c in recipe(design) if c['command'] == 'config.configure')
            for name in names:
                if name.startswith('tap'):
                    continue
                with self.subTest(code=code, name=name):
                    self.assertTrue(self.changed(code, name, .05))

    @staticmethod
    def changed(code, name, by):
        design, _ = rhai_reader.read(GEN.dir, code)
        part = GEN.parse(code)
        commands = recipe(design)
        values = {}

        def change(params):
            params[name] += by
            for c in commands:                       # the derived parameters follow
                if c['command'] == 'parameters.add' and re.search('[a-z]', c['params']['expression']) and c['params']['unit'] != 'text':
                    params[c['params']['name']] = eval(c['params']['expression'].replace('^', '**'), params)
            values.update(params)
        return {r[1] for r in checker.evaluate(part, *measured(code, built(code, change))).rows if not r[0]}

    def test_the_mirror_image_fails(self):
        """Every plate whose drawing is not symmetric itself. HAJPD is its own mirror image."""
        for code in CODES:
            with self.subTest(code=code):
                self.assertEqual(bool(failed(code, edit=mirrored)), not code.startswith('HAJPD'))

    def test_counterbores_belong_to_the_drawn_face(self):
        self.assertTrue(any('counterbore' in n for n in failed('HAJPC6060', edit=upside_down)))

        def shallow(plate):
            for cut in plate['cuts']:
                if cut[2] == 14 and cut[3] > 0:
                    cut[3] += .5
        self.assertTrue(any('counterbore' in n for n in failed('HAJPC6060', edit=shallow)))

    def test_the_other_side_of_the_counterbored_pair_fails(self):
        def turned(plate):                           # both places mirrored about the other diagonal
            for cut in plate['cuts']:
                if cut[2] in (9, 14) and cut[0] != cut[1] and {cut[0], cut[1]} == {113, 83}:
                    cut[0], cut[1] = 125 - cut[1], 125 - cut[0]
        self.assertTrue(failed('HAJPC6060', edit=turned))

    def test_wrong_holes_and_threads_fail(self):
        def blind(plate):
            plate['cuts'][0][3] = 1

        def extra(plate):
            plate['cuts'].append([60, 60, 5.5, -1, 20])

        def fewer(plate):
            plate['threads'].pop()

        def coarse(plate):
            designation, *rest = plate['threads'][0]
            plate['threads'][0] = ('M10', *rest)
        for code in ('HAJP5', 'HAJPC8', 'HAJPC5050', 'HAJPC9090', 'HAJPD6'):
            for edit in (blind, extra, fewer, coarse):
                self.assertTrue(failed(code, edit=edit), (code, edit.__name__))

    def test_a_hole_moved_along_or_off_the_slanted_edge(self):
        """The printed chain holds the places along the edge; the distance from the edge is reported, never a pass."""
        def lower(plate):
            plate['cuts'][0][0] += .5
        bad = failed('HAJPD5', edit=lower)
        self.assertTrue(any('L4' in n for n in bad))
        self.assertFalse(any('right end' in n for n in bad))

        def tilted(plate):
            x, y = plate['outline'][2]
            plate['outline'][2] = (x, y + .5)
        self.assertTrue(any('L2 short slanted edge, right end' in n for n in failed('HAJPD5', edit=tilted)))

    def test_hajpd_angles_the_texts_state(self):
        for no, tip, short, long, inset in (('5', 13.229, 41.41, 45.61, 8.7), ('6', 20.396, 42.83, 44.79, 13.8), ('8', 28.067, 44.56, 45.5, 19.7)):
            plate = built('HAJPD' + no)
            foot, _, right, top = plate['outline'][:4]
            self.assertAlmostEqual(right[1], tip, 2)
            self.assertAlmostEqual(math.degrees(math.atan2(right[1], foot[0])), short, 1)
            self.assertAlmostEqual(math.degrees(math.atan2(top[1] - right[1], right[0] - top[0])), long, 1)
            row = next(r for r in rows('HAJPD' + no) if r[1].startswith('distance of the d holes'))
            self.assertAlmostEqual(float(row[3]), inset, 1)


class Recipes(unittest.TestCase):
    def test_sound(self):
        for design in DESIGNS:
            names = [c['params']['name'] for c in recipe(design) if c['command'] == 'parameters.add']
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [], design)
            self.assertNotIn('g', names)
            self.assertLessEqual(len(names), 64)

    def test_each_thread_is_picked_on_its_own_wall(self):
        """When a thread is added, the parameters are those of a row with that thread size, and its pick point lies on the drill wall."""
        seen = 0
        for design in DESIGNS:
            values, drills, designs = {}, {}, recipe(design)

            def number(v):
                return float(v) if not isinstance(v, str) else float(eval(v.replace('^', '**'), {'__builtins__': {}, 'sqrt': math.sqrt}, worked()))

            def worked():
                out = {}
                for k, v in values.items():
                    out[k] = float(eval(v.replace('^', '**'), {'__builtins__': {}, 'sqrt': math.sqrt}, out))
                return out
            for c in designs:
                p = c['params']
                if c['command'] == 'parameters.add' and p['unit'] != 'text':
                    values[p['name']] = p['expression']
                elif c['command'] == 'parameters.change':
                    values.update(p['changes'])
                elif c['command'] == 'solid.cylinder':
                    drills[p['name']] = p
                elif c['command'] == 'solid.thread':
                    seen += 1
                    drill = drills['Drill' + p['name'].removeprefix('Thread').split('x')[0]]
                    x, y, _ = (number(v) for v in drill['base'])
                    point, start = p['faces'][0]['point'], p['from']
                    self.assertTrue(all(isinstance(v, (int, float)) for v in point), p['name'])
                    self.assertAlmostEqual(math.dist(point[:2], (x, y)), number(drill['diameter']) / 2, 6, p['name'])
                    self.assertTrue(0 < point[2] < worked()['thick'])
                    self.assertGreater(start[2], 12)
                    self.assertLess(number(drill['diameter']), float(p['designation'][1:]))
                    row = next((r['params']['values'] for r in designs if r['command'] == 'config.row' and
                                all(float(values[k[6:]]) == float(v) for k, v in r['params']['values'].items() if k.startswith('param:'))), None)
                    self.assertIsNotNone(row, f'{design} {p["name"]}: not the sizes of one row')
        self.assertEqual(seen, 2 + 2 + 5 + 5 + 5 + 5 + 9)

    def test_tables_follow_the_data(self):
        for design in DESIGNS:
            for name, want in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), want, (design, name))

    def test_the_readers_differ_only_in_their_design(self):
        texts = set()
        for design in DESIGNS:
            text = (GEN.dir / 'parametric' / design / 'generator.rhai').read_text()
            self.assertIn(f'fn design() {{ "{design}" }}', text)
            texts.add(re.sub(r'^// .*This design.*\n|fn design\(\).*\n', '', text, flags=re.M))
        self.assertEqual(len(texts), 1)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_code_in_both_readers_and_one_design_each(self):
        for code in CODES:
            self.assertEqual(self.same(code), (code, None))
            self.assertEqual(registry.find(code).id, ID)
            takers = [d for d, r in READERS.items() if self.takes(r, code)]
            self.assertEqual(len(takers), 1, code)

    @staticmethod
    def takes(reader, code):
        return reader.parse(code)[0] is not None

    def test_every_type_with_every_number(self):
        for typ, numbers in OFFERED.items():
            for no in LARGE + ['7', '45', '4040', '9191']:
                got, message = self.same(typ + no)
                self.assertEqual(got is not None, no in numbers, typ + no)
                if got is None:
                    self.assertIn(f'No. {no} is not listed for {typ} ', message)
                    self.assertIn('listed: ' + ', '.join(numbers), message)
                    meant = 'HAJPCS' if typ in ('HAJPSS', 'HAJPDS') else 'HAJPC'
                    self.assertEqual(message.endswith(f'No. {no} is {meant}{no}'), no in LARGE and numbers is SMALL, message)

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 15)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_spellings(self):
        for code in ('hajp5', 'HAJP-5', 'HAJP 5'):
            self.assertEqual(self.same(code), ('HAJP5', None))
        for code, meant in (('HAJPC5040', 'HAJPC54040'), ('HAJPCS5040', 'HAJPCS54040'), ('HAJPD8-45', 'HAJPD8'), ('HAJPC60-60', 'HAJPC6060'),
                            ('HAJPDS08', 'HAJPDS8')):
            self.assertEqual(self.same(code), (None, f'{code}: did you mean {meant}?'))
        self.assertEqual(self.same('HAJP-C5'), (None, 'HAJPC5: the type is written without a separator between its letters'))

    def test_every_unit_names_its_plate(self):
        for key, row in cat.UNITS.items():
            got, message = self.same(key)
            self.assertIsNone(got)
            self.assertTrue(message.endswith('its plate alone is ' + row['plate']), message)
            self.assertIn(row['plate'], CODES)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2921)
        numbers = LARGE + ['5040', '8-45', '08', '8*', '50-50', 'S5', 'S6060', '7', '']
        for _ in range(500):
            code = rng.choice([*OFFERED, 'HAJ', 'hajpc', 'HAJPX']) + rng.choice(['', '', '', '-', ' ', '.', '--']) + rng.choice(numbers) + rng.choice(['', '', '', '-L30', '.'])
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-CDS05') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_proof_scale(self):
        proof = GEN.module('proof')
        for code in CODES:
            spec = proof.drawing(code)
            self.assertTrue(spec['schematic'])
            self.assertEqual(spec['size_mm'], (GEN.parse(code).size['A'], GEN.parse(code).size['B']))


if __name__ == '__main__':
    unittest.main()

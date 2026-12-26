"""What SolidCraft should measure on the MISUMI roller recipes, worked out from the recipe itself, and the tests the roller generators share.

`model(gen, code)` follows the recipe of the design that reads `code`, with the configuration row and the parameters of the code reader:
every body becomes an outside (steps along X, or a crown), the coaxial cuts and the holes along Y or Z; every thread keeps its place. A
test may move one of them. `replies(model)` writes the measurements in the form of inspect.measure, model.faces, model.edges and
model.threads. SolidCraft did not make these replies.
"""
import csv
import json
import math
import random
import re

from runtime import recipe_static, registry
from tests import rhai_reader
from tests.thread_picks import check_picks, value



def recipe(gen, design):
    return json.loads((gen.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


def in_force(commands, reply):
    """(parameters, switched off features) with the row and the parameters of the code reader; the rules decide their own features."""
    numbers = {c['params']['name']: c['params'] for c in commands if c['command'] == 'parameters.add'}
    values = {k: p['expression'] for k, p in numbers.items()}
    row = next(c['params']['values'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k[6:]: v for k, v in row.items() if k.startswith('param:')})
    values.update(reply['parameters'])
    known = {}
    for name, p in numbers.items():
        if p['unit'] != 'text':
            known[name] = value(values[name], known)
    off = {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}
    for command in commands:
        for rule in command['params'].get('rules', []) if command['command'] == 'config.rule' else []:
            test = rule['condition'].get('condition', rule['condition'])
            met = (known[test['parameter']] > float(test['expression'])) != (rule['condition']['type'] == 'not')
            if met:
                (off.add if rule['effect']['value'] else off.discard)(rule['effect']['feature'])
    return known, off


def model(gen, code):
    design, message = rhai_reader.read(gen.dir, code)
    if design is None:
        raise ValueError(message)
    commands = recipe(gen, design)
    known, off = in_force(commands, rhai_reader.readers(gen.dir)[design].parse(code)[0])
    at = lambda v: value(v, known)
    bodies, holes, threads, sketch = {}, {}, [], []
    for command in commands:
        kind, p = command['command'], command['params']
        if kind == 'sketch.create':
            sketch = []
        elif kind == 'sketch.line':
            sketch = [[at(v) for v in point] for point in p['points']]
        elif kind == 'sketch.arc.three_point':
            sketch.append([at(v) for v in p['through']])
        if kind not in ('solid.cylinder', 'solid.revolve', 'solid.thread') or p['name'] in off:
            continue
        if kind == 'solid.revolve':
            ends = [q[0] for q in sketch]
            bodies[p['body_name']] = {'steps': [], 'cuts': [], 'holes': [], 'crown': (min(ends), max(ends), sketch[0][1], sketch[-1][1])}
        elif kind == 'solid.thread':
            threads.append({'designation': p['designation'], 'hole': holes[p['name'].replace('Tap', 'Hole', 1)]})
        else:
            base, radius, height = [at(v) for v in p['base']], at(p['diameter']) / 2, at(p['height'])
            if p['axis'] == 'X':
                step = [base[0], base[0] + height, radius]
                if p['operation'] == 'new':
                    bodies[p['body_name']] = {'steps': [step], 'cuts': [], 'holes': [], 'crown': None}
                else:
                    bodies[p['targets'][0]]['steps' if p['operation'] == 'join' else 'cuts'].append(step)
            else:
                along = 'XYZ'.index(p['axis'])
                hole = {'axis': along, 'side': 1 if base[along] > -1e-9 else -1, 'x': base[0], 'off': base[3 - along], 'radius': radius}
                bodies[p['targets'][0]]['holes'].append(hole)
                holes[p['name']] = hole
                hole['body'] = p['targets'][0]
    return {'bodies': bodies, 'threads': threads}


def spans(steps, low, high):
    """[(x0, x1, largest radius)] over low..high, equal neighbors joined; 0 where no step reaches."""
    marks = sorted({low, high, *(min(max(v, low), high) for s in steps for v in s[:2])})
    out = []
    for a, b in zip(marks, marks[1:]):
        if b - a < 1e-9:
            continue
        radius = max([s[2] for s in steps if s[0] <= (a + b) / 2 <= s[1]], default=0)
        if out and abs(out[-1][2] - radius) < 1e-9:
            out[-1] = (out[-1][0], b, radius)
        else:
            out.append((a, b, radius))
    return out


def ring(radius, x):
    return {'start': [x, radius, 0.0], 'mid': [x, -radius, 0.0], 'end': [x, radius, 0.0]}


def outside(body):
    """The outside as [(x0, x1, radius at x0, radius at x1)], and its largest radius."""
    if body['crown']:
        a, b, end, top = body['crown']
        return [(a, b, end, end)], top
    low, high = min(s[0] for s in body['steps']), max(s[1] for s in body['steps'])
    found = spans(body['steps'], low, high)
    return [(a, b, r, r) for a, b, r in found], max(r for _, _, r in found)


def solid(name, body):
    outer, top = outside(body)
    low, high = outer[0][0], outer[-1][1]
    inner = spans(body['cuts'], low, high)
    faces, edges = [], []
    for walls, crowned in ((outer, body['crown']), ([(a, b, r, r) for a, b, r in inner], None)):
        for a, b, first, last in walls:
            if first and not crowned:
                faces.append({'surface_type': 'cylinder', 'cylinder': {'radius': first, 'origin': [a, 0.0, 0.0], 'axis': [1.0, 0.0, 0.0]}})
            edges += [ring(r, x) for r, x in ((first, a), (last, b)) if r]
    for hole in body['holes']:
        middle = [hole['x'], 0.0, 0.0]
        middle[3 - hole['axis']] = hole['off']
        axis = [0.0, 0.0, 0.0]
        axis[hole['axis']] = 1.0
        faces.append({'surface_type': 'cylinder', 'cylinder': {'radius': hole['radius'], 'origin': middle, 'axis': axis}})
        for reach in wall(body, hole['x']):
            points = []
            for turn in (0, 1, 0):
                point = list(middle)
                point[0] += hole['radius'] * (1 - 2 * turn)
                point[hole['axis']] = hole['side'] * reach
                points.append(point)
            edges.append(dict(zip(('start', 'mid', 'end'), points)))
    return {'name': name, 'closed': True, 'bbox': {'min': [low, -top, -top], 'max': [high, top, top]}}, faces, edges


def wall(body, x):
    """(inner, outer) radius of the body at x."""
    outer, top = outside(body)
    inner = max([c[2] for c in body['cuts'] if c[0] <= x <= c[1]], default=0)
    return inner, top if body['crown'] else next(r for a, b, r, _ in outer if a <= x <= b)


def replies(found):
    """-> ([(measured body, its faces, its edges)], threads)."""
    threads = []
    for thread in found['threads']:
        hole = thread['hole']
        inner, outer = wall(found['bodies'][hole['body']], hole['x'])
        point, axis = [hole['x'], 0.0, 0.0], [0.0, 0.0, 0.0]
        point[3 - hole['axis']] = hole['off']
        axis[hole['axis']] = 1.0
        ends = sorted((hole['side'] * inner, hole['side'] * outer))
        threads.append({'designation': thread['designation'], 'axis_point': point, 'axis': axis, 'start': ends[0], 'end': ends[1]})
    return [solid(name, body) for name, body in found['bodies'].items()], threads


def switch(found, body, old, new):
    """Give every cut and step of `body` that has the radius `old` the radius `new`."""
    for step in found['bodies'][body]['cuts'] + found['bodies'][body]['steps']:
        if abs(step[2] - old) < 1e-9:
            step[2] = new


class Shared:
    """Tests of a roller generator: set ID, KINDS (other types to garble with), HOLES (threads in the recipes) and CLAIMED (codes)."""
    ID, KINDS, SEPARATED, HOLES, CLAIMED = '', [], ['', '', '', '-', ' ', '.', '--'], 0, ()

    @classmethod
    def setUpClass(cls):
        cls.gen = next(g for g in registry.generators() if g.id == cls.ID)
        cls.cat, cls.checker = cls.gen.module('catalogue'), cls.gen.module('check')
        cls.designs = sorted(p.parent.name for p in cls.gen.dir.glob('parametric/*/generator.rhai'))

    # ---- helpers

    def results(self, code, edit=None):
        found = model(self.gen, code)
        if edit:
            edit(found)
        return {r[1]: r[0] for r in self.checker.evaluate(self.gen.parse(code), *replies(found)).rows}

    def failed(self, code, edit=None):
        return {name for name, ok in self.results(code, edit).items() if not ok}

    def assert_reach(self, code, rows, slack=0):
        """`rows`: the names of the rows that hold the threads of `code` to both walls, in the order of the threads. `slack`: the play of
        the inner end."""
        part = self.gen.parse(code)
        solids, threads = replies(model(self.gen, code))
        verdict = lambda cut: {r[1]: r[0] for r in self.checker.evaluate(part, solids, cut).rows}
        right = verdict(threads)
        self.assertEqual([right[name] for name in rows], ['GAP'] * len(rows), code)
        self.assertEqual([name for name, ok in right.items() if not ok], [])
        for name, thread in zip(rows, threads):
            low, high = thread['start'], thread['end']
            middle = (low + high) / 2
            for start, end in ((middle - .05, middle + .05), (low, low + .1), (high - .1, high),
                               (low, high - .5 - slack), (low + .5 + slack, high), (low, high + .5 + slack), (low - .5 - slack, high)):
                cut = [dict(t, start=start, end=end) if t is thread else t for t in threads]
                self.assertIs(verdict(cut)[name], False, (code, name, start, end))
            crest = [dict(t, start=t['start'] + 4e-5 * (1 if t['start'] < 0 else -1), end=t['end'] + 4e-5 * (1 if t['end'] < 0 else -1)) for t in threads]
            self.assertEqual(verdict(crest)[name], 'GAP')       # SolidCraft gives the ends of a thread on a round wall a hair inside it

    def python(self, code):
        try:
            return self.gen.parse(code).code, None
        except ValueError as error:
            return None, str(error)

    def solidcraft(self, code):
        design, message = rhai_reader.read(self.gen.dir, code)
        if design is None:
            return None, message
        return rhai_reader.readers(self.gen.dir)[design].parse(code)[0]['properties']['part_number'], None

    def same(self, code):
        got = self.python(code)
        self.assertEqual(self.solidcraft(code), got, code)
        return got

    def same_or_unread(self, code):
        """The code the readers agree on, or None. Where no template fits, SolidCraft refuses in its own words."""
        theirs, ours = self.solidcraft(code), self.python(code)
        if theirs == (None, 'no template'):
            self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
        else:
            self.assertEqual(theirs, ours, code)
        return ours[0]

    def refused(self, code, message):
        self.assertEqual(self.same(code), (None, message))

    def rows(self, design):
        return {c['params']['name']: c['params']['values'] for c in recipe(self.gen, design) if c['command'] == 'config.row'}

    def garble(self, rng):
        code = rng.choice([line.code for line in self.gen.codes()] + [kind + '20-8-30' for kind in self.KINDS])
        kind, rest = re.fullmatch(r'([A-Za-z]+)(.*)', code).groups()
        code = kind + rng.choice(self.SEPARATED) + rest
        for _ in range(rng.choice((0, 1, 1, 2))):
            at = rng.randrange(len(code))
            code = rng.choice([code[:at] + code[at + 1:], code[:at] + rng.choice('-0158.ELMCU ') + code[at:], code.lower()])
        return code

    # ---- tests

    def test_every_sample_code_passes_its_check(self):
        for line in self.gen.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(self.failed(line.code), set())
                    self.assertEqual(self.same(line.code), (line.code, None))

    def test_a_missing_body_fails(self):
        code = self.gen.manifest['preview_code']
        self.assertTrue(self.failed(code, lambda m: m['bodies'].popitem()))

    def test_sample_refusals_state_their_reason_in_both_readers(self):
        lines = [x for x in (self.gen.dir / 'codes.txt').read_text().splitlines() if x.startswith('!')]
        self.assertGreater(len(lines), 10)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.python(code), (None, message))
                self.same_or_unread(code)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1142)
        for _ in range(600):
            self.same_or_unread(self.garble(rng))

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for line in self.gen.codes():
            if line.valid:
                self.assertEqual(registry.find(line.code).id, self.ID, line.code)

    def test_tables_follow_the_data(self):
        for design in self.designs:
            for name, rows in self.gen.module('tables').tables(design).items():
                with (self.gen.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, (design, name))

    def test_recipe_and_reader_are_sound(self):
        threads = 0
        for design in self.designs:
            commands = recipe(self.gen, design)
            self.assertEqual(recipe_static.check(self.gen.dir / 'parametric' / design), [])
            self.assertNotIn('g', [c['params']['name'] for c in commands if c['command'] == 'parameters.add'])
            self.assertEqual(commands[-1]['command'], 'config.activate')
            threads += check_picks(self, commands, design)
        self.assertEqual(threads, self.HOLES)

    def test_a_thread_starts_outside_the_longest_part(self):
        for design in self.designs:
            for command in recipe(self.gen, design):
                if command['command'] == 'solid.thread':
                    start = command['params']['from']
                    self.assertGreater(max(abs(start[1]), abs(start[2])), 400, command['params']['name'])


class Coded:
    """Tests of the families coded <type><D>-<d>-<L>[-<alteration>]."""

    def test_a_design_reads_back_as_its_code(self):
        """fields() gives the values resolve() stored, so an edited part keeps its code."""
        for line in self.gen.codes():
            if not line.valid:
                continue
            design, _ = rhai_reader.read(self.gen.dir, line.code)
            reader = rhai_reader.readers(self.gen.dir)[design]
            reply = reader.parse(line.code)[0]
            again = reader.call('fields', reply['configuration'], reply['parameters'])
            code = f"{again['part_type']}{again['size']}-{again['bore']}-{again['length_mm']}" + (f"-{again['alt']}" if 'alt' in again else '')
            self.assertEqual(code, line.code)

    def test_a_wrong_dimension_fails(self):
        """One feature moved at a time; the row that names it fails. L 100 with d 12 has the relief."""
        code = self.LONG
        part = self.gen.parse(code)
        self.assertEqual(self.failed(code), set())
        self.assertIn('d bore', self.failed(code, lambda m: switch(m, 'Core', part.bore / 2, part.bore / 2 + .1)))
        self.assertIn('relief diameter d + 1', self.failed(code, lambda m: switch(m, 'Core', (part.bore + 1) / 2, (part.bore + 2) / 2)))
        self.assertIn('d bore', self.failed(code, lambda m: switch(m, 'Core', part.bore / 2, part.outer / 2 - 4)))

        def lands(m):
            next(c for c in m['bodies']['Core']['cuts'] if abs(c[2] - (part.bore + 1) / 2) < 1e-9)[0] += 1
        self.assertIn(f'relief ends at x = {2 * part.bore}, 2 x d from the end face', self.failed(code, lands))

        def shorter(m):
            m['bodies']['Core']['steps'][0][1] -= .1
        self.assertIn('core: L to the other end face', self.failed(code, shorter))
        self.assertIn('core diameter under the lining, D - 2 x 3', self.failed(code, lambda m: switch(m, 'Core', part.core / 2, part.core / 2 - .5)))
        self.assertIn('lining thickness at the middle', self.failed(code, lambda m: switch(m, 'Lining', part.core / 2, part.core / 2 - .5)))
        self.assertIn('D outside diameter of the straight roller', self.failed(code, lambda m: switch(m, 'Lining', part.outer / 2, part.outer / 2 + .1)))

    def test_swapped_diameters_fail(self):
        """D in the place of d and L in the place of D: the printed letters are not interchangeable."""
        code = self.LONG
        size, bore, length = re.fullmatch(r'[A-Z]+(\d+)-(\d+)-(\d+)', code).groups()
        other = re.match('[A-Z]+', code)[0] + f'{size}-{self.OTHER_BORE}-{length}'
        built = model(self.gen, other)
        verdict = {r[1]: r[0] for r in self.checker.evaluate(self.gen.parse(code), *replies(built)).rows}
        self.assertFalse(verdict['d bore'])

    def test_the_tapped_holes_have_their_sides(self):
        code = self.TAPPED
        self.assertEqual(self.failed(code), set())

        def mirrored(m):
            for hole in m['bodies']['Core']['holes']:
                hole['side'] = -hole['side']
        self.assertTrue({'tapped hole at L/2, +Z, up', 'tapped hole at L/2, -Y, toward the viewer'} <= self.failed(code, mirrored))

        def opposite(m):                # 180 degrees apart in place of 90
            for hole in m['bodies']['Core']['holes']:
                hole['axis'] = 2
        self.assertIn('tapped hole at L/2, -Y, toward the viewer', self.failed(code, opposite))

        def moved(m):
            for hole in m['bodies']['Core']['holes']:
                hole['x'] += 1
        self.assertIn('tapped hole at L/2, +Z, up', self.failed(code, moved))

        def other_size(m):
            m['threads'][0]['designation'] = 'M6'
        self.assertIn('threads', self.failed(code, other_size))

        def narrow(m):
            for hole in m['bodies']['Lining']['holes']:
                hole['radius'] -= .5
        self.assertIn('clearance M + 1 through the lining, along Z', self.failed(code, narrow))

        def other_side(m):
            for hole in m['bodies']['Lining']['holes']:
                hole['side'] = -hole['side']
        self.assertIn('clearance hole opens on the +Z side only', self.failed(code, other_side))

    def test_a_thread_that_stops_short_of_a_wall_fails(self):
        """The tapped holes run through the wall of the core. The length is not printed: right, the row is a GAP and never a PASS."""
        rows = ['thread through the wall of the core, +Z, up', 'thread through the wall of the core, -Y, toward the viewer']
        self.assert_reach(self.TAPPED, rows)
        self.assert_reach(self.RELIEVED, rows)
        self.assert_reach(self.STRADDLED, rows, .5)     # a relief shorter than the hole is wide: the inner end may lie on d or on d + 1

    def test_a_loose_code_is_read_as_one_part(self):
        strict = self.LONG
        kind, rest = re.fullmatch(r'([A-Z]+)(.*)', strict).groups()
        for code in (strict.lower(), f'{kind}-{rest}', f'{kind} {rest}', f' {strict} '):
            self.assertEqual(self.same(code), (strict, None))
        for code in (f'{kind}--{rest}', strict.replace('-', '.'), strict + '.5', strict + '-'):
            self.assertIsNone(self.same_or_unread(code), code)


class WithBearings:
    """Tests of the families coded <type><size>-<L>[-<alteration>] with a bearing in each end. LINED: a straight lined code of No. 40 and L 30."""

    def test_a_design_reads_back_as_its_code(self):
        for line in self.gen.codes():
            if line.valid:
                design, _ = rhai_reader.read(self.gen.dir, line.code)
                reader = rhai_reader.readers(self.gen.dir)[design]
                reply = reader.parse(line.code)[0]
                again = reader.call('fields', reply['configuration'], reply['parameters'])
                code = f"{again['part_type']}{again['size']}{again.get('wide', '')}-{again['length_mm']}" + (f"-{again['alt']}" if 'alt' in again else '')
                self.assertEqual(code, line.code)

    def test_a_wrong_dimension_fails(self):
        """One wall moved at a time: D 40, core 34, dh 24, D1 28, d 12, B 8, L 30."""
        code = self.LINED
        self.assertEqual(self.failed(code), set())
        for (body, old, new), row in {('Core', 12, 11): 'core: dh between the bearings', ('Core', 14, 14.2): 'core: D1 seats of the bearings',
                                      ('Core', 17, 16.5): 'core diameter under the lining, D - 2 x 3', ('BearingStart', 6, 7): 'bearing at x = 0: d bore',
                                      ('BearingEnd', 6, 7): 'bearing at the far end: d bore', ('BearingEnd', 14, 13): 'bearing at the far end: D1 in the core',
                                      ('Lining', 17, 16.5): 'lining thickness at the middle', ('Lining', 20, 20.1): 'D outside diameter of the straight roller'}.items():
            self.assertIn(row, self.failed(code, lambda m: switch(m, body, old, new)))

        def shorter(m):
            m['bodies']['Core']['steps'][0][1] -= 1
        self.assertIn('core: L to the other end face', self.failed(code, shorter))

    def test_each_end_has_its_seat_and_its_bearing(self):
        code = self.LINED

        def one_seat(m):
            m['bodies']['Core']['cuts'] = [c for c in m['bodies']['Core']['cuts'] if not (c[2] == 14 and c[0] > 15)]
        found = self.failed(code, one_seat)
        self.assertTrue({'core: D1 opens in the end face at x = 30', 'core: seat B deep, to x = 22'} <= found)
        self.assertNotIn('core: seat B deep, to x = 8', found)

        def deeper(m):
            next(c for c in m['bodies']['Core']['cuts'] if c[2] == 14 and c[0] < 15)[1] += 2
        self.assertIn('core: seat B deep, to x = 8', self.failed(code, deeper))

        def pushed_in(m):
            for step in m['bodies']['BearingEnd']['steps'] + m['bodies']['BearingEnd']['cuts']:
                step[0] -= 2
                step[1] -= 2
        self.assertTrue({'bearing at the far end: starts at', 'bearing at the far end: ends at'} <= self.failed(code, pushed_in))
        self.assertTrue(self.failed(code, lambda m: m['bodies'].pop('BearingStart')))

    def test_a_loose_code_is_read_as_one_part(self):
        strict = self.LINED
        kind, rest = re.fullmatch(r'([A-Z]+)(.*)', strict).groups()
        for code in (strict.lower(), f'{kind}-{rest}', f'{kind} {rest}', f' {strict} '):
            self.assertEqual(self.same(code), (strict, None))
        for code in (f'{kind}--{rest}', strict.replace('-', '.'), strict + '.5', strict + '-', strict.replace('-', '--')):
            self.assertIsNone(self.same_or_unread(code), code)

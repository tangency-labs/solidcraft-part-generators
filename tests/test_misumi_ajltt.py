"""MISUMI threaded stopper blocks: the printed values, the two code readers, the recipes and the check.

`model` turns a recipe (with the row, the parameters and the rules a code gives) into the faces, threads, box and volume SolidCraft
would report, so the check runs against the recipe's geometry without SolidCraft."""
import copy
import dataclasses
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.ajltt.stopper-block')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)


def codes():
    lines = [line.split('#')[0].strip() for line in (GEN.dir / 'codes.txt').read_text().splitlines()]
    return [c for c in lines if c and not c.startswith('!')], [c[1:] for c in lines if c.startswith('!')]


def recipe(design):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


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
    """(design, parameter values, suppressed features) of the recipe for a code."""
    design, message = rhai_reader.read(GEN.dir, code)
    assert design, message
    reply = READERS[design].parse(code)[0]
    values, off = {}, set()
    commands = recipe(design)
    for c in commands:
        p = c['params']
        if c['command'] == 'parameters.add':
            values[p['name']] = p['expression']
        elif c['command'] == 'config.row' and p['name'] == reply['configuration']:
            values.update({k[6:]: v for k, v in p['values'].items() if k.startswith('param:')})
            off |= {k[9:] for k, v in p['values'].items() if k.startswith('suppress:') and v}
    values.update(reply['parameters'])
    for c in commands:
        if c['command'] == 'config.rule':
            for rule in c['params']['rules']:
                condition, negated = rule['condition'], rule['condition']['type'] == 'not'
                if negated:
                    condition = condition['condition']
                met = float(values[condition['parameter']]) == float(condition['expression'])
                if met != negated and rule['effect']['value']:
                    off.add(rule['effect']['feature'])
    numbers = {}
    for name, value in values.items():
        try:
            numbers[name] = float(value)
        except (TypeError, ValueError):
            pass
    return design, numbers, off


def threaded_states(design):
    """(thread, its row's sizes, the parameters in force, its pick points) at every solid.thread of the recipe."""
    commands = recipe(design)
    rows = {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}
    values, out = {}, []
    for c in commands:
        p = c['params']
        if c['command'] in ('parameters.add', 'parameters.change'):
            values[p['name']] = p['expression']
        elif c['command'] == 'solid.thread':
            name = p['name']
            row = next((r for r in rows.values() if r.get(f'suppress:{name}') is False), None)
            if row is None:                              # a front hole of the two-hole block: the first No. that offers its size
                column = 'MA_list' if name.startswith('Second') else 'MS_list' if 'x' in p['designation'] else 'M_list'
                size = p['designation'][1:].split('x')[0]
                row = rows[next(str(no) for no, r in cat.TWO.items() if size in str(r[column]).split('|'))]
            sizes = {k[6:]: float(v) for k, v in row.items() if k.startswith('param:') and k not in ('param:tap_d', 'param:first_d')}
            if design == 'ajltt-side-counterbored':      # the reader sets L (stainless is wider), so it is not a row value
                m = name.removeprefix('Thread').split('x')[0].removeprefix('M')
                sizes['foot_l'] = float(cat.SIZES['side-counterbored'][m]['L'])
            out.append((p, sizes, dict(values), values))
    return out


def sound(design, v):
    """What must hold for the profile and the cuts while the parameters are changed one at a time."""
    v = {k: float(x) for k, x in v.items() if str(x).replace('.', '', 1).isdigit()}
    half = v['thick']
    if design in ('ajltt-parallel', 'ajltt-perpendicular'):
        return [v['leg_w'] + v['fil_r'] < v['off_g'] - v['cb_d'] / 2 + .5, v['off_g'] + v['pitch_p'] + v['cb_d'] / 2 < v['foot_l'],
                v['pitch_p'] > v['cb_d'], v['cb_d'] < half, v['hole_d'] < v['cb_d'], v['base_s'] + v['fil_r'] < v['h_face'],
                design == 'ajltt-parallel' or 2 * v['cham'] < v['leg_w']]
    if design == 'ajltt-t-shaped':
        return [v['leg_w'] < v['pitch_p'] - v['hole_d'], v['pitch_p'] + v['hole_d'] < v['foot_l'], v['hole_d'] < half]
    if design == 'ajltt-side-counterbored':
        return [v['pitch_p'] > v['cb_d'], v['pitch_p'] + v['cb_d'] < v['foot_l'], v['hole_d'] < v['cb_d']]
    return [v['pitch_p'] + v['cb_d'] < v['foot_l'], v['cb_d'] < half, v['hole_d'] < v['cb_d'],
            v['pitch_h'] + v['first_d'] < v['pitch_p'] - v['hole_d'], v['pitch_h'] + v['second_d'] < v['pitch_p'] - v['hole_d'],
            v['first_d'] + v['second_d'] < 2 * v['pitch_h']]


class ThreadStates(unittest.TestCase):
    def test_no_parameter_change_passes_through_a_broken_shape(self):
        for design in (f'ajltt-{d}' for d in cat.DESIGNS):
            values = {}
            for i, c in enumerate(recipe(design)):
                if c['command'] in ('parameters.add', 'parameters.change'):
                    values[c['params']['name']] = c['params']['expression']
                if c['command'] == 'parameters.change':
                    with self.subTest(design=design, command=i, parameter=c['params']['name']):
                        self.assertNotIn(False, sound(design, values))
    def test_each_thread_is_added_with_the_sizes_of_its_own_row(self):
        for design in (f'ajltt-{d}' for d in cat.DESIGNS):
            defaults = {c['params']['name']: c['params']['expression'] for c in recipe(design) if c['command'] == 'parameters.add'}
            states = threaded_states(design)
            self.assertTrue(states, design)
            for p, sizes, values, final in states:
                with self.subTest(design=design, thread=p['name']):
                    self.assertEqual(sizes, {k: float(values[k]) for k in sizes})
                    x, y, z = p['faces'][0]['point']
                    if p['name'].startswith('Base'):
                        side = -1 if 'Left' in p['name'] else 1
                        self.assertAlmostEqual(x, side * sizes['pitch_p'] / 2 + float(values['n_tap']) / 2)
                    else:
                        tap = float(values['first_d' if p['name'].startswith('First') else
                                           'second_d' if p['name'].startswith('Second') else 'tap_d'])
                        axis = {'ajltt-parallel': sizes.get('leg_w', 0) / 2, 'ajltt-perpendicular': sizes.get('leg_w', 0) / 2,
                                'ajltt-two-hole': (-1 if p['name'].startswith('First') else 1) * sizes.get('pitch_h', 0) / 2}
                        self.assertAlmostEqual(x, axis.get(design, 0))
                        self.assertAlmostEqual(z, float(values['h_face']) + tap / 2)
            self.assertEqual({k: str(v) for k, v in defaults.items()}, {k: str(final[k]) for k in defaults},
                             f'{design}: a parameter changed for threading is not set back')


def model(code, mirror=False):
    design, numbers, off = state(code)
    at = lambda v: float(v) if not isinstance(v, str) else float(eval(v, {'__builtins__': {}}, numbers))
    faces, threads, bores, sketches, name = [], [], {}, {}, None
    area = chamfer_volume = length = start = 0.0
    low, high = [0.0] * 3, [0.0] * 3
    flat = lambda n, c: faces.append({'surface_type': 'plane', 'plane_normal': list(n), 'centroid': list(c)})
    for command in recipe(design):
        kind, p = command['command'], command['params']
        if kind == 'sketch.create':
            name = p['name']
            sketches[name] = {'plane': p['plane'], 'offset': at(p['offset']), 'loops': []}
        elif kind == 'sketch.line':
            if isinstance(p['points'][0], str):            # goes on from the arc
                sketches[name]['loops'][-1] += p['points'][1:]
            else:
                sketches[name]['loops'].append(list(p['points']))
        elif kind == 'sketch.arc.three_point':
            sketches[name]['arc'] = (len(sketches[name]['loops'][-1]) - 1, p)
            sketches[name]['loops'][-1].append(p['end'])
        elif kind == 'solid.extrude' and p.get('operation') == 'new':
            s = sketches[p['sketch']]
            assert s['plane'] == 'XZ'
            pts = [(at(x), -at(z)) for x, z in s['loops'][0]]
            start, length = s['offset'], at(p['distance'])
            arc = s.get('arc')
            twice = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:]))
            area = abs(twice) / 2
            turn = 1 if twice > 0 else -1
            for i, (a, b) in enumerate(zip(pts, pts[1:])):
                if arc and i == arc[0]:
                    r = abs(b[0] - a[0])
                    faces.append({'surface_type': 'cylinder', 'cylinder': {'radius': r, 'origin': [a[0], 0, b[1]], 'axis': [0, 1, 0]}})
                    area += r * r * (1 - math.pi / 4) - r * r / 2          # the chord was counted; the wall is the arc
                    continue
                dx, dz = b[0] - a[0], b[1] - a[1]
                size = math.hypot(dx, dz)
                flat((turn * dz / size, 0, -turn * dx / size), ((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2))
            flat((0, -1, 0), (0, start, 1))
            flat((0, 1, 0), (0, start + length, 1))
            low = [min(a[0] for a in pts), start, min(a[1] for a in pts)]
            high = [max(a[0] for a in pts), start + length, max(a[1] for a in pts)]
        elif kind == 'solid.extrude':
            s = sketches[p['sketch']]
            assert s['plane'] == 'YZ'
            for loop in s['loops']:
                a, b, c = [(at(y), at(z)) for y, z in loop]
                dy, dz = b[0] - a[0], b[1] - a[1]
                n = (-dz, dy)
                if n[0] * (c[0] - a[0]) + n[1] * (c[1] - a[1]) < 0:
                    n = (dz, -dy)
                size = math.hypot(*n)
                flat((0, n[0] / size, n[1] / size), (0, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
                leg = numbers['h_face'] + numbers['h_top'] - min(a[1], b[1]) - 1          # the chamfer's own leg
                chamfer_volume += leg * leg / 2 * numbers['leg_w']
        elif kind == 'solid.cylinder':
            axis = 'XYZ'.index(p['axis'])
            base = [at(v) for v in p['base']]
            r, h = at(p['diameter']) / 2, at(p['height'])
            faces.append({'surface_type': 'cylinder', 'cylinder': {'radius': r, 'origin': base, 'axis': [1 if i == axis else 0 for i in range(3)]}})
            bores[p['name']] = (axis, base, r, base[axis], base[axis] + h)
            if p['name'].startswith('Counterbore'):
                down = base[axis] > low[axis]                  # opened from the top face, or from the front face
                floor = list(base)
                floor[axis] = base[axis] if down else base[axis] + h
                flat([(1 if down else -1) if i == axis else 0 for i in range(3)], floor)
        elif kind == 'solid.thread' and p['name'] not in off:
            feature = p['name']
            bore = next(b for prefix, b in (('FirstThread', 'FirstBore'), ('SecondThread', 'SecondBore'), ('BaseThreadLeft', 'BaseBoreLeft'),
                                            ('BaseThreadRight', 'BaseBoreRight'), ('Thread', 'ThreadBore')) if feature.startswith(prefix))
            axis, base = bores[bore][:2]
            ends = (0, p['length']) if 'length' in p else (low[axis], min(high[axis], numbers['leg_w']) if axis == 0 else high[axis])
            threads.append({'designation': p['designation'], 'axis': [1 if i == axis else 0 for i in range(3)],
                            'axis_point': [0 if i == axis else base[i] for i in range(3)], 'start': ends[0], 'end': ends[1]})
    if 'BaseBoreLeft' in bores:                                # the step between the tap bore and the clearance bore
        wide_above = bores['ClearanceLeft'][2] > bores['BaseBoreLeft'][2]
        for side in ('Left', 'Right'):
            base = bores[f'BaseBore{side}'][1]
            flat((0, 0, 1 if wide_above else -1), (base[0], 0, numbers['n_depth']))
    lines = {}
    for axis, base, r, a, b in bores.values():
        key = (axis,) + tuple(round(base[i], 6) for i in range(3) if i != axis)
        end = numbers['leg_w'] if axis == 0 else numbers.get('base_s', high[axis]) if axis == 2 else high[axis]
        lines.setdefault(key, []).append((max(a, low[axis]), min(b, end), r))
    removed = 0.0
    for parts in lines.values():
        cuts = sorted({v for a, b, _ in parts for v in (a, b)})
        for a, b in zip(cuts, cuts[1:]):
            removed += (b - a) * math.pi * max([r for x, y, r in parts if x <= a and b <= y], default=0) ** 2
    body = {'name': 'Block', 'closed': True, 'bbox': {'min': low, 'max': high}, 'volume_mm3': area * length - chamfer_volume - removed}
    if design != 'ajltt-parallel':
        assert chamfer_volume == 0
    if mirror:
        flip = lambda v: [-v[0], v[1], v[2]]
        for f in faces:
            if 'cylinder' in f:
                f['cylinder']['origin'] = flip(f['cylinder']['origin'])
            else:
                f['plane_normal'], f['centroid'] = flip(f['plane_normal']), flip(f['centroid'])
        for t in threads:
            t['axis_point'] = flip(t['axis_point'])
            if t['axis'][0]:
                t['start'], t['end'] = -t['end'], -t['start']
        body['bbox'] = {'min': [-high[0], low[1], low[2]], 'max': [-low[0], high[1], high[2]]}
    return {'bodies': [body]}, faces, threads


def failed(code, part=None, **kw):
    rows = checker.evaluate(part or GEN.parse(code), *model(code, **kw))
    return [f'{r[1]}: {r[2]} got {r[3]}' for r in rows.rows if not r[0]]


class Printed(unittest.TestCase):
    def test_heights_of_every_size(self):
        short = lambda design: {m: r['heights'] for m, r in cat.SIZES[design].items()}
        groups = lambda *g: {str(m): h for sizes, h in g for m in sizes}
        self.assertEqual(short('parallel'), groups(((3, 4, 5, 6), '15|20'), ((8, 10, 12), '25|30|35'), ((16, 20), '35|40')))
        self.assertEqual(short('perpendicular'), groups(((3, 4), '10|15'), ((5, 6), '15|20'), ((8, 10, 12), '20|25|30'), ((16, 20), '30|35|40')))
        self.assertEqual(short('t-shaped'), groups(((3, 4, 5), '15|20'), ((6, 8, 10, 12), '20|25|30'), ((16, 20), '25|30|40')))
        self.assertEqual(short('side-counterbored'), groups(((3, 4, 5), '20|25'), ((6,), '20|25|35'), ((8, 10, 12), '35|40|50'), ((16, 20), '40|50')))

    def test_stainless_length(self):
        for m, length, stainless in (('6', 32, 32), ('10', 44, 50), ('20', 60, 65)):
            h = cat.SIZES['side-counterbored'][m]['heights'].split('|')[0]
            for typ, want in (('AJFN', length), ('AJFNS', stainless), ('AJFSS', stainless)):
                self.assertEqual(state(f'{typ}{m}-{h}')[1]['foot_l'], want, typ + m)

    def test_base_thread_is_twice_its_size_deep(self):
        for command in recipe('ajltt-two-hole'):
            p = command['params']
            if command['command'] == 'solid.thread' and p['name'].startswith('Base'):
                self.assertEqual(p['length'], cat.DRAWING['n_depth_factor'] * int(p['designation'][1:]))
        for code in ('AJWB1-M5-MA8-H15', 'AJWM2-M8-MA8-H20', 'AJWS3-M16-MA16-H20'):
            no, n = GEN.parse(code).key, state(code)[1]
            self.assertEqual(n['n_depth'], 2 * int(cat.TWO[no]['N'][1:]))
            tap, d2 = n['n_tap'], cat.TWO[no]['d2']          # the narrower cut runs on into the wider one
            self.assertEqual((n['n_top'] - n['n_depth'], n['n_depth'] - n['clear_z']), (1, 0) if d2 > tap else (0, 1))


class Readers(unittest.TestCase):
    def test_codes_of_the_list(self):
        good, bad = codes()
        for code in good:
            self.assertEqual(python(code), solidcraft(code), code)
            self.assertEqual(python(code)[0], code)
        for code in bad:
            self.assertEqual(python(code), solidcraft(code), code)
            self.assertIsNone(python(code)[0], code)

    def test_every_thread_and_height(self):
        for typ, kind in cat.TYPES.items():
            if kind['design'] == 'two-hole':
                continue
            for m, row in cat.SIZES[kind['design']].items():
                for h in row['heights'].split('|') + ['99']:
                    code = f'{typ}{m}-{h}'
                    self.assertEqual(python(code), solidcraft(code), code)

    def test_two_hole_choices(self):
        for no in '124':
            for left in ('M3', 'MS3', 'D6', 'M14', 'MS14', 'D14', 'M20', 'MA8'):
                for right in ('MA8', 'MSA14', 'DA20', 'M8'):
                    for h in ('H20', '20', 'H99'):
                        code = f'AJWS{no}-{left}-{right}-{h}'
                        self.assertEqual(python(code), solidcraft(code), code)

    def test_refusals_say_why(self):
        for code, part in (('AJLN5-20', 'no drawing'), ('AJLSS16-30', 'no drawing'), ('AJLSTTS5-15', 'no stainless'),
                           ('AJWB2-M14-MA8-H20', 'is for MS'), ('AJWM2-MS8-MSA14-H20', 'MSA14 is not listed'), ('AJLTT520', 'AJLTT5-20'),
                           ('AJFN05-20', 'M05 is not listed'), ('AJTN8-15', 'H 15 mm is not offered'), ('AJLCTY5-10', 'H 10 mm')):
            self.assertIn(part, python(code)[1] or '', code)
            self.assertEqual(python(code), solidcraft(code), code)


class Recipes(unittest.TestCase):
    def test_one_thread_of_the_right_designation_per_hole(self):
        for code in codes()[0]:
            part = GEN.parse(code)
            _, numbers, off = state(code)
            live = [c['params'] for c in recipe('ajltt-' + part.design) if c['command'] == 'solid.thread' and c['params']['name'] not in off]
            if part.design != 'two-hole':
                self.assertEqual([p['designation'] for p in live], [cat.thread_of(part)[0]], code)
                self.assertEqual(numbers['tap_d'], cat.thread_of(part)[1], code)
                continue
            front = [cat.thread_of(part, *hole) for hole in part.holes]
            want = [cat.TWO[part.key]['N']] * 2 + [d for d, _ in front if d]
            self.assertEqual(sorted(p['designation'] for p in live), sorted(want), code)
            self.assertEqual([numbers['first_d'], numbers['second_d']], [t for _, t in front], code)

    def test_every_listed_code_passes_the_check(self):
        for code in codes()[0]:
            self.assertEqual(failed(code), [], code)


class Sides(unittest.TestCase):
    """A letter given to the wrong feature, or a part built the other way round, fails."""

    def swapped(self, code, a, b):
        part = GEN.parse(code)
        row = dict(part.row)
        row[a], row[b] = row[b], row[a]
        self.assertTrue(failed(code, dataclasses.replace(part, row=row)), f'{code}: {a} and {b}')

    def test_swapped_letters(self):
        for code, pairs in (('AJLTT3-15', (('W1', 'S'), ('H1', 'S'))),
                            ('AJLTT10-30', (('W1', 'L1'), ('G1', 'P'), ('d1', 'd2'), ('T1', 'L1'))),
                            ('AJLCTY8-20', (('W', 'S'), ('G', 'P'), ('d1', 'd2'), ('T', 'W'), ('C', 'S'))),
                            ('AJTN8-25', (('L', 'P1'), ('W', 'H1'), ('S', 'd1'), ('T', 'W'))),
                            ('AJFN5-20', (('P', 'L'), ('G', 'H1'), ('d1', 'd2'), ('l', 'G'))),
                            ('AJWM2-M8-MSA12-H30', (('P', 'P1'), ('d1', 'd2'), ('T', 'H1')))):
            for a, b in pairs:
                self.swapped(code, a, b)

    def test_left_and_right_holes_of_the_two_hole_block(self):
        part = GEN.parse('AJWM2-M8-MSA12-H30')
        self.assertTrue(failed('AJWM2-M8-MSA12-H30', dataclasses.replace(part, holes=part.holes[::-1])))

    def test_mirror_image(self):
        for code in ('AJLTT10-30', 'AJLSTTM3-15', 'AJLCTY8-20', 'AJWM2-M8-MSA12-H30'):
            self.assertTrue(failed(code, mirror=True), code)

    def test_counterbores_on_the_back_fail(self):
        part = GEN.parse('AJFN5-20')
        summary, faces, threads = model('AJFN5-20')
        for f in faces:
            if 'cylinder' not in f:
                for key in ('plane_normal', 'centroid'):
                    f[key] = [f[key][0], -f[key][1], f[key][2]]
        self.assertTrue([r for r in checker.evaluate(part, summary, faces, threads).rows if not r[0]])

    def test_a_missing_chamfer_or_thread_fails(self):
        part = GEN.parse('AJTN8-25')
        summary, faces, threads = model('AJTN8-25')
        tilted = [f for f in faces if 'cylinder' not in f and 0 < abs(f['plane_normal'][2]) < .9]
        for faces_, threads_ in (([f for f in faces if f is not tilted[0]], threads), (faces, [])):
            self.assertTrue([r for r in checker.evaluate(part, copy.deepcopy(summary), faces_, threads_).rows if not r[0]])


if __name__ == '__main__':
    unittest.main()

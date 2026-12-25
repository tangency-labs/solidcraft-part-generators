"""MISUMI 5 series tabbed brackets: the printed values, the check (sides, legs, tabs, threads), the recipes and the code readers."""
import json
import math
from pathlib import Path
import re
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from runtime.check import label
from tests import rhai_reader, thread_picks

GEN = next(g for g in registry.generators() if g.id == 'misumi.hblfsn5.tabbed-bracket')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
MADE = list(cat.TYPES)
CODES = [line.code for line in GEN.codes() if line.valid]


def recipe_of(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def built(code):
    """The body box, model.faces and model.threads of the recipe's features for `code`: whole faces of each feature, not trimmed by the later ones."""
    design = GEN.parse(code).design
    recipe = recipe_of(design)
    reply = READERS[design].parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in recipe if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in recipe if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    off = {k.removeprefix('suppress:') for k, v in row['values'].items() if k.startswith('suppress:') and v}
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items() if k.startswith('param:')})
    if reply['parameters'].get('cover') == '0':
        off |= {'CoverBoreMinus', 'CoverBorePlus', 'CoverThreadMinus', 'CoverThreadPlus'}
    names, threads = {}, []
    for k, v in values.items():
        try:
            names[k] = float(v)
        except ValueError:
            pass

    def at(v):
        if isinstance(v, list):
            return [at(x) for x in v]
        return float(eval(v, {'__builtins__': {}}, dict(names))) if isinstance(v, str) else float(v)

    faces, box, sketch = [], [[math.inf] * 3, [-math.inf] * 3], {}

    def grow(point):
        for i in range(3):
            box[0][i], box[1][i] = min(box[0][i], point[i]), max(box[1][i], point[i])

    def flat(normal, centroid):
        faces.append({'surface_type': 'plane', 'plane_normal': normal, 'centroid': centroid})

    def round_face(radius, origin, axis, height=0):
        faces.append({'cylinder': {'radius': radius, 'origin': origin, 'axis': axis},
                      'centroid': [origin[i] + height / 2 * axis[i] for i in range(3)]})

    for command in recipe:
        name, p = command['command'], command['params']
        if p.get('name') in off:
            continue
        if name == 'sketch.create':
            sketch = {'x': at(p.get('offset', '0')), 'lines': [], 'arcs': []}
        elif name == 'sketch.line':
            points = [at(q) for q in p['points']]
            sketch['lines'] += list(zip(points, points[1:] + (points[:1] if p.get('closed') else [])))
        elif name == 'sketch.arc.three_point':
            sketch['arcs'].append([at(p[k]) for k in ('start', 'through', 'end')])
        elif name == 'solid.extrude':
            x, length = sketch['x'], at(p['distance'])
            for (a, b), (c, d) in sketch['lines']:
                size = math.hypot(c - a, d - b)
                flat([0, (d - b) / size, (a - c) / size], [x + length / 2, (a + c) / 2, (b + d) / 2])
                if p.get('operation') != 'cut':
                    for px in (x, x + length):
                        grow([px, a, b])
            for (ax, ay), (bx, by), (cx, cy) in sketch['arcs']:
                det = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
                sq = lambda u, v: u * u + v * v
                ox = (sq(ax, ay) * (by - cy) + sq(bx, by) * (cy - ay) + sq(cx, cy) * (ay - by)) / det
                oy = (sq(ax, ay) * (cx - bx) + sq(bx, by) * (ax - cx) + sq(cx, cy) * (bx - ax)) / det
                round_face(math.hypot(ax - ox, ay - oy), [x, ox, oy], [1, 0, 0])
        elif name == 'solid.cylinder':
            axis = {'X': [1, 0, 0], 'Y': [0, 1, 0], 'Z': [0, 0, 1]}[p['axis']]
            base = at(p['base'])
            round_face(at(p['diameter']) / 2, list(base), axis, at(p['height']))
            for end in (0, at(p['height'])):
                flat(list(axis), [base[i] + end * axis[i] for i in range(3)])
        elif name == 'solid.box':
            low = at(p['corner'])
            high = [low[i] + at(p[k]) for i, k in enumerate(('length', 'width', 'height'))]
            mid = [(a + b) / 2 for a, b in zip(low, high)]
            for i in range(3):
                for side in (low, high):
                    flat([int(j == i) for j in range(3)], [side[i] if j == i else mid[j] for j in range(3)])
            if p['operation'] != 'cut':
                grow(low)
                grow(high)
        elif name == 'solid.thread':
            # as SolidCraft replies: start and end along the thread's own axis, from the side it starts on
            sign, wall = (1 if p['from'][0] > 0 else -1), names['rib']
            threads.append({'designation': p['designation'], 'axis': [-sign, 0, 0], 'axis_point': [sign * names['width'] / 2, names['cover_at'], names['cover_at']],
                            'start': 0, 'end': wall})
    return {'bodies': [{'closed': True, 'bbox': {'min': box[0], 'max': box[1]}, 'volume_mm3': 1.0}]}, faces, threads


def rows_of(code, change=None, measured=None):
    seen = built(measured or code)
    if change:
        change(*seen)
    return checker.evaluate(GEN.parse(code), *seen).rows


def failed(code, change=None, measured=None):
    return [r[1] for r in rows_of(code, change, measured) if label(r[0]) == 'FAIL']


def vectors(faces, threads):
    for f in faces:
        yield f['centroid']
        yield from ([f['cylinder']['origin'], f['cylinder']['axis']] if 'cylinder' in f else [f['plane_normal']])
    for t in threads:
        yield from (t['axis'], t['axis_point'])


def swap_legs(measurement, faces, threads):
    """The foot and the upright change places: the mirror image in the plane between them."""
    box = measurement['bodies'][0]['bbox']
    for v in [box['min'], box['max'], *vectors(faces, threads)]:
        v[1], v[2] = v[2], v[1]


def mirror_x(measurement, faces, threads):
    box = measurement['bodies'][0]['bbox']
    box['min'][0], box['max'][0] = -box['max'][0], -box['min'][0]
    for v in vectors(faces, threads):
        v[0] = -v[0]


class Printed(unittest.TestCase):
    def test_outlines_as_printed(self):
        """2019 US pp.2692 to 2695: foot, upright, width, foot thickness, tab height."""
        want = {'HBLFSNF5': (20, 30, 20, 4.5, 1), 'HBLFSN5': (30, 30, 20, 4.5, 1), 'HBLFSN5-4': (30, 30, 20, 4.5, 1), 'HBLFSNK5': (30, 30, 20, 4.5, 1),
                'HBLFSNE5': (30, 30, 20, 4.5, 1), 'HBLFSSW5': (38, 45, 20, 5, 0.8), 'HBLFSD5': (30, 30, 40, 4.5, 1), 'HBLFSDK5': (30, 30, 40, 4.5, 1),
                'HBLFSDW5': (38, 45, 40, 5, 0.8)}
        self.assertEqual({k: (r['leg_y'], r['leg_z'], r['width'], r['foot_t'], r['tab_h']) for k, r in cat.CAST.items()}, want)
        slot = cat.NUT_FIXING['HBLFSR5']
        self.assertEqual([slot[k] for k in ('leg_y', 'leg_z', 'width', 'foot_t', 'slot_w', 'foot_in', 'foot_mid', 'foot_out', 'tab_h', 'tab_w')],
                         [28, 28, 20, 4, 5.2, 11.7, 15, 22.3, 4, 6])

    def test_holes_as_printed(self):
        """Diameter, places along the foot, places up the upright, columns."""
        want = {'HBLFSNF5': (5.2, [10], [18], 0), 'HBLFSN5': (5.3, [10, 18], [18], 0), 'HBLFSN5-4': (4.2, [10, 18], [18], 0),
                'HBLFSNK5': (5.2, [10, 18], [18], 0), 'HBLFSNE5': (5.2, [10, 18], [18], 0), 'HBLFSSW5': (5.2, [10, 30], [22, 37], 0),
                'HBLFSD5': (5.2, [10, 18], [18], 10), 'HBLFSDK5': (5.2, [10, 18], [18], 10), 'HBLFSDW5': (5.2, [10, 30], [22, 37], 10)}
        both = lambda r, a: [r[a + n] for n in '12' if r[a + n]]
        self.assertEqual({k: (r['hole_d'], both(r, 'foot_at'), both(r, 'up_at'), r['hole_x']) for k, r in cat.CAST.items()}, want)

    def test_tabs_as_printed(self):
        """2019 US p.2693 and, for HBLFSDK5, 2014 p.2-541."""
        self.assertEqual({k: (r['foot_tabs'], r['up_tabs']) for k, r in cat.TABS.items() if 'no' in (r['foot_tabs'], r['up_tabs'])},
                         {'HBLFSNK5': ('no', 'yes'), 'HBLFSNE5': ('yes', 'no'), 'HBLFSDK5': ('no', 'yes')})
        self.assertEqual(cat.TABS['HBLFSDK5']['source'], 'S3')

    def test_table_values(self):
        got = {k: (t['mass_g'], t['screw'], t['screw_qty'], t['load_n']) for k, t in cat.TYPES.items()}
        self.assertEqual(got['HBLFSNF5'], (13, 'CBM5-10', 2, 1176))
        self.assertEqual(got['HBLFSN5-4'], (15, 'CBM4-10', 2, 1176))
        self.assertEqual(got['HBLFSSW5'], (24, 'CBM5-10', 4, 1470))
        self.assertEqual(got['HBLFSDW5'], (47, 'CBM5-10', 8, 2156))


class Check(unittest.TestCase):
    def test_hole_counts_match_the_page(self):
        """review.toml [[holes]], counted from the page before the recipe was opened: round bores and threads in the recipe."""
        entries = tomllib.loads((GEN.dir / 'review.toml').read_text())['holes']
        for code in CODES:
            _, faces, threads = built(code)
            (entry,) = [e for e in entries if re.fullmatch(e['codes'], code)]
            walls = {(tuple(f['cylinder']['axis']), tuple(f['cylinder']['origin'])) for f in faces
                     if 'cylinder' in f and f['cylinder']['radius'] < 3}
            screws = [w for w in walls if not w[0][0]]
            slots = 2 if GEN.parse(code).design == 'hblfsn5-nut-fixing-bracket' else 0   # an elongated hole is a slot, not a hole
            self.assertEqual(len(screws) - slots + len(threads), entry['holes'], code)

    def test_every_code_passes(self):
        for code in MADE + CODES:
            self.assertEqual(failed(code), [], code)

    def test_swapped_legs_fail(self):
        for code in MADE:
            self.assertTrue(failed(code, swap_legs), code)

    def test_swapped_letters_fail(self):
        """The columns of two printed lengths exchanged in the checker's data must fail on the bracket."""
        for code, a, b in (('HBLFSNF5', 'leg_y', 'leg_z'), ('HBLFSNF5', 'foot_at1', 'up_at1'), ('HBLFSSW5', 'foot_at2', 'up_at2'),
                           ('HBLFSSW5', 'foot_at1', 'foot_t'), ('HBLFSDW5', 'hole_x', 'foot_at2'), ('HBLFSN5', 'cover_at', 'foot_at2')):
            row, given = cat.CAST[code], dict(cat.CAST[code])
            try:
                row[a], row[b] = row[b], row[a]
                self.assertTrue(failed(code + '-C'), (code, a, b))
            finally:
                row.update(given)

    def test_no_bracket_has_a_hand(self):
        for code in MADE + CODES:
            self.assertEqual(failed(code, mirror_x), [], code)

    def test_tabs_on_the_other_leg_fail(self):
        names = failed('HBLFSNK5', measured='HBLFSNE5')
        self.assertIn('foot: no tabs', names)
        self.assertIn('upright: tabs on the hole column x 0', names)
        self.assertIn('foot: no tabs', failed('HBLFSDK5', measured='HBLFSD5'))
        self.assertIn('foot: tabs on the hole column x 10', failed('HBLFSD5', measured='HBLFSDK5'))

    def test_a_missing_or_extra_hole_fails(self):
        def drop(measurement, faces, threads):
            faces.remove(next(f for f in faces if 'cylinder' in f and f['cylinder']['axis'][2]))
        def more(measurement, faces, threads):
            faces.append({'cylinder': {'radius': 2.6, 'origin': [0, 0, 26], 'axis': [0, 1, 0]}, 'centroid': [0, 2, 26]})
        self.assertIn('foot: number of holes', failed('HBLFSN5', drop))
        self.assertIn('upright: number of holes', failed('HBLFSN5', more))

    def test_the_wrong_size_fails(self):
        for code, other in (('HBLFSN5', 'HBLFSN5-4'), ('HBLFSNK5', 'HBLFSN5'), ('HBLFSD5', 'HBLFSDW5'), ('HBLFSNF5', 'HBLFSN5')):
            self.assertTrue(failed(code, measured=other), (code, other))

    def test_cover_threads(self):
        self.assertIn('M5 cover threads', failed('HBLFSN5-C', measured='HBLFSN5'))
        self.assertIn('M5 cover threads', failed('HBLFSN5', measured='HBLFSN5-C'))

        def one_side(measurement, faces, threads):
            threads[1] = dict(threads[0])
        self.assertIn('cover thread, +X side, your left', failed('HBLFSD5-C', one_side))

        def middle(measurement, faces, threads):
            faces.append({'cylinder': {'radius': 2.1, 'origin': [0, 12, 12], 'axis': [1, 0, 0]}, 'centroid': [0, 12, 12]})
        self.assertIn('cover holes in the outer side walls only', failed('HBLFSDW5-C', middle))

    def test_a_cover_thread_ends_at_the_pocket(self):
        """One blind thread fails on its own side only; a thread through both walls is in neither of them."""
        def short(measurement, faces, threads):
            next(t for t in threads if t['axis_point'][0] > 0)['end'] = 1.0
        def through(measurement, faces, threads):
            for t in threads:
                t['end'] = 2 * abs(t['axis_point'][0])
        for code in ('HBLFSN5-C', 'HBLFSDW5-C', 'HBLFSR5-C'):
            self.assertEqual(failed(code, short), ['cover thread, +X side, your left: ends at the inner face of its side wall'], code)
            names = failed(code, through)
            for side, _ in checker.SIDES:
                self.assertIn(f'cover thread, {side}', names, code)
                self.assertIn(f'cover thread, {side}: ends at the inner face of its side wall', names, code)

    def test_slot_of_the_nut_fixing_bracket(self):
        def moved(measurement, faces, threads):
            for f in faces:
                if 'cylinder' in f and f['cylinder']['axis'][2]:
                    f['cylinder']['origin'][1] = 15.0
        names = failed('HBLFSR5', moved)
        self.assertIn('foot: axis of the round slot end, from the back of the upright', names)

        def low(measurement, faces, threads):
            measurement['bodies'][0]['bbox']['min'][2] = -1.0
        self.assertEqual(failed('HBLFSR5', low), ['foot: tip of the long tab under the mounting face'])

    def test_middle_rib_and_free_edge(self):
        def no_rib(measurement, faces, threads):
            faces[:] = [f for f in faces if 'cylinder' in f or abs(f['centroid'][0]) > 4 or not f['plane_normal'][0]]
        self.assertEqual(failed('HBLFSDW5', no_rib), ['middle rib'])

        def other_way(measurement, faces, threads):
            for f in faces:
                if 'cylinder' in f and f['cylinder']['radius'] > 10:
                    f['cylinder']['origin'][1:] = [60.0, 60.0] if f['cylinder']['origin'][1] < 15 else [0.0, 0.0]
        self.assertEqual(failed('HBLFSNF5', other_way), ['free edge curved outward'])
        self.assertEqual(failed('HBLFSSW5', other_way), ['free edge curved inward'])

    def test_unprinted_sizes_are_gaps(self):
        for code in MADE:
            gaps = [r[1] for r in rows_of(code) if label(r[0]) == 'GAP']
            self.assertIn('length and place of the tabs along the leg' if code != 'HBLFSR5' else 'end tabs', gaps, code)
            self.assertEqual('upright thickness' in gaps, code != 'HBLFSNF5', code)


class Recipe(unittest.TestCase):
    def test_cover_threads_run_one_wall_each(self):
        """The two cover bores share one axis: SolidCraft runs a `full` thread along both when nothing stands between them."""
        for design in ('hblfsn5-cast-bracket', 'hblfsn5-nut-fixing-bracket'):
            threads = [c['params'] for c in recipe_of(design) if c['command'] == 'solid.thread']
            self.assertEqual([(t['extent'], t.get('length')) for t in threads], [('length', 'rib')] * 2, design)

    def test_thread_picks(self):
        for design, count in (('hblfsn5-cast-bracket', 2), ('hblfsn5-nut-fixing-bracket', 2)):
            self.assertEqual(thread_picks.check_picks(self, recipe_of(design), design), count)

    def test_the_recipe_is_built_on_the_values_of_its_active_row(self):
        for design in {t['design'] for t in cat.TYPES.values()}:
            commands = recipe_of(design)
            given = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
            row = commands[-1]['params']['row']
            values = next(c['params']['values'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == row)
            for name, value in values.items():
                if name.startswith('param:'):
                    self.assertEqual(given[name[6:]], value, (design, name))

    def test_curved_edges_stay_inside_the_block(self):
        """The free edge may not leave the rectangle of the two legs, or the sketch of the cut crosses itself."""
        for key, row in cat.CAST.items():
            s = cat.CAST_SCALED[key]
            mid = (s['curve_y'] or 14.8, s['curve_z'] or 19.0)
            (ax, ay), (bx, by), (cx, cy) = (row['leg_y'], s['toe_h']), mid, (s['top_t'], row['leg_z'])
            det = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
            sq = [x * x + y * y for x, y in ((ax, ay), (bx, by), (cx, cy))]
            ox = (sq[0] * (by - cy) + sq[1] * (cy - ay) + sq[2] * (ay - by)) / det
            oy = (sq[0] * (cx - bx) + sq[1] * (ax - cx) + sq[2] * (bx - ax)) / det
            radius = math.hypot(ax - ox, ay - oy)
            turn = lambda a: (a + math.pi) % (2 * math.pi) - math.pi
            angles = [math.atan2(y - oy, x - ox) for x, y in ((ax, ay), (bx, by), (cx, cy))]
            first, last = turn(angles[1] - angles[0]), turn(angles[2] - angles[1])
            for i in range(101):
                a = angles[0] + (first + last) * i / 100
                y, z = ox + radius * math.cos(a), oy + radius * math.sin(a)
                self.assertTrue(-0.01 < y < row['leg_y'] + 0.01 and -0.01 < z < row['leg_z'] + 0.01, (key, y, z))


class Codes(unittest.TestCase):
    REFUSED = {
        'HBLFSN5C': 'HBLFSN5C: did you mean HBLFSN5-C?',
        'HBLFSN54': 'HBLFSN54: did you mean HBLFSN5-4?',
        'HBLFSN5-4C': 'HBLFSN5-4C: did you mean HBLFSN5-4-C?',
        'HBLFSN5-C-4': 'HBLFSN5-C-4: did you mean HBLFSN5-4-C?',
        'HBLFSN5-SEP-4': 'did you mean HBLFSN5-4-SEP?',
        'CHBLFSN5-4': 'CHBLFSN5-4: did you mean HBLFSN5-4?',
        'HBLFSNB5-4': 'did you mean HBLFSN5-4?',
        'HBLFSNM5-4': 'did you mean HBLFSN5-4?',
        'HBLFSNB5-SST': 'SST is not one printed alteration code of HBLFSNB5',
        'HBLFSSWB5-SSU': 'SSU is not one printed alteration code of HBLFSSWB5',
        'HBLFSN5-4-SEC': 'SEC is not one printed alteration code of HBLFSN5-4',
        'HBLFSNK5-SEC': 'SEC is not one printed alteration code of HBLFSNK5',
        'HBLFSNE5-SEC': 'SEC is not one printed alteration code of HBLFSNE5',
        'HBLFSSW5-SEC': 'SEC is not one printed alteration code of HBLFSSW5',
        'HBLFSN5-C-SET': 'C-SET is not one printed alteration code of HBLFSN5',
        'HBLFSDK5-C': 'no alteration is printed for HBLFSDK5',
        'HBLFSDK5-SET': 'no alteration is printed for HBLFSDK5',
        'HBLFSL5': 'dia 5.2 (isometric view) and dia 5.3 (side view)',
        'HBLFSLB5-C': 'dia 5.2 (isometric view) and dia 5.3 (side view)',
        'HBLFSLM5': 'dia 5.2 (isometric view) and dia 5.3 (side view)',
        'HBLFSNT5': 'printed 33 long in its own views and 32 when mounted',
        'HABL5-SET': 'a set of two plates and a screw',
        'HBLFUD5': 'its back is hollow',
        'HBLFUD5-C': 'its back is hollow',
        'HBLFUD5-SET': 'its back is hollow',
        'HBLFSN5X': 'is not an ordering code',
        'HBLFSR5-X': 'X is not one printed alteration code of HBLFSR5',
    }

    def test_refusals_give_the_same_words(self):
        for code, words in self.REFUSED.items():
            with self.assertRaises(ValueError, msg=code) as python:
                GEN.parse(code)
            self.assertIn(words, str(python.exception), code)
            self.assertEqual(rhai_reader.read(GEN.dir, code), (None, str(python.exception)), code)

    def test_every_printed_code_reads_alike(self):
        every = MADE + [f'{base}-{alt}' for base in MADE for alt in str(cat.TYPES[base]['alts'] or '').split('|') if alt]
        for code in every + ['hblfsn5-4-c']:
            part, (design, message) = GEN.parse(code), rhai_reader.read(GEN.dir, code)
            self.assertEqual(design, part.design, message)
            reply = READERS[design].parse(code)[0]
            self.assertEqual((reply['properties']['part_number'], reply['configuration']), (code.upper(), part.row))
            self.assertEqual(reply['parameters']['cover'], '1' if part.alteration == 'C' else '0', code)

    def test_every_size_row_is_built(self):
        self.assertEqual({GEN.parse(code).row for code in CODES}, set(cat.CAST) | set(cat.NUT_FIXING))


if __name__ == '__main__':
    unittest.main()

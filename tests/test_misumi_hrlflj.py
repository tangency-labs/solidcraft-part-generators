"""MISUMI panel rails, sheet holders and door extrusions: the printed values, the check, the recipe and the two code readers."""
import csv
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
from runtime.check import GAP
from tests import rhai_reader

ID = 'misumi.hrlflj.panel-profile'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/hrlflj-profile'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['hrlflj-profile']
CMDS = json.loads((PKG / 'hrlflj-profile.recipe.json').read_text())['commands']
AXIS = {'HFHRF5': 10, 'HFHRF6': 15, 'HFHRT6': 15}


def section(key):
    """The lines and arcs of the recipe's own sketch of one profile: lines, arcs (center, radius, mid, a, b), bore diameter."""
    lines, arcs, ends, bore, inside = [], [], {}, None, False
    nl = na = 0
    for c in CMDS:
        name, p = c['command'], c['params']
        if name == 'sketch.create':
            inside, nl, na, ends = p['name'] == 'Profile_' + key, 0, 0, {}
            continue
        if not inside:
            continue
        at = lambda v: ends[v] if isinstance(v, str) else tuple(v)
        if name == 'sketch.line':
            points = [at(v) for v in p['points']]
            if p.get('closed'):
                points.append(points[0])
            for a, b in zip(points, points[1:]):
                nl += 1
                ends[f'l{nl}.start'], ends[f'l{nl}.end'] = a, b
                lines.append((a, b))
        elif name == 'sketch.arc.three_point':
            a, m, b = at(p['start']), tuple(p['through']), at(p['end'])
            na += 1
            ends[f'a{na}.start'], ends[f'a{na}.end'] = a, b
            (ax, ay), (bx, by), (cx, cy) = a, m, b
            det = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
            sq = [x * x + y * y for x, y in (a, m, b)]
            ox = (sq[0] * (by - cy) + sq[1] * (cy - ay) + sq[2] * (ay - by)) / det
            oy = (sq[0] * (cx - bx) + sq[1] * (ax - cx) + sq[2] * (bx - ax)) / det
            arcs.append(((ox, oy), math.dist((ox, oy), a), m, a, b))
        elif name == 'sketch.circle.center':
            bore = p['diameter']
        elif name == 'sketch.finish':
            inside = False
    return lines, arcs, bore


def area(lines, arcs, bore):
    """Area of the sketch (arcs through their middle point): the outer loop less the inner loops and the bore."""
    left = [[a, b] for a, b in lines] + [[a, m, b] for _, _, m, a, b in arcs]
    loops = []
    while left:
        loop = left.pop(0)
        while math.dist(loop[-1], loop[0]) > 1e-3:
            step = next(s for s in left if min(math.dist(s[0], loop[-1]), math.dist(s[-1], loop[-1])) < 1e-3)
            left.remove(step)
            loop += (step if math.dist(step[0], loop[-1]) < 1e-3 else step[::-1])[1:]
        loops.append(abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(loop, loop[1:]))) / 2)
    return 2 * max(loops) - sum(loops) - math.pi * (bore or 0) ** 2 / 4


def measured(key, length, edit=lambda p: p):
    """inspect.measure and model.faces of the extruded sketch; `edit` moves every point of the section."""
    lines, arcs, bore = section(key)
    lines = [(edit(a), edit(b)) for a, b in lines]
    arcs = [(edit(o), r, edit(m), edit(a), edit(b)) for o, r, m, a, b in arcs]
    points = [p for l in lines for p in l] + [p for a in arcs for p in a[2:]]
    ys, zs = [p[0] for p in points], [p[1] for p in points]
    bodies = [{'closed': True, 'bbox': {'min': [0, min(ys), min(zs)], 'max': [length, max(ys), max(zs)]}}]
    faces = []
    for a, b in lines:
        run = math.dist(a, b)
        if run < 1e-9:
            continue
        faces.append({'surface_type': 'plane', 'plane_normal': [0, (b[1] - a[1]) / run, -(b[0] - a[0]) / run],
                      'centroid': [length / 2, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2], 'area': run * length})
    for o, r, m, a, b in arcs:
        faces.append({'surface_type': 'cylinder', 'centroid': [length / 2, *m], 'area': 1,
                      'cylinder': {'radius': r, 'origin': [0, *o], 'axis': [1, 0, 0]}})
    if bore:
        faces.append({'surface_type': 'cylinder', 'centroid': [length / 2, 0, 0], 'area': 1,
                      'cylinder': {'radius': bore / 2, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}})
    for x in (0, length):
        faces.append({'surface_type': 'plane', 'plane_normal': [1, 0, 0], 'centroid': [x, 0, 0], 'area': area(lines, arcs, bore)})
    return {'bodies': bodies}, faces


def threads(part):
    size = part.size
    return [{'designation': size['tap'], 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': start, 'end': start + size['tap_depth']}
            for wanted, start in ((part.tap_left, 0), (part.tap_right, part.length - (size['tap_depth'] or 0))) if wanted]


def failed(code, edit=lambda p: p, key=None, taps=None):
    part = GEN.parse(code)
    measurement, faces = measured(key or part.key, part.length, edit)
    rows = checker.evaluate(part, measurement, faces, threads(part) if taps is None else taps)
    return {r[1] for r in rows.rows if not r[0]}


def moved(axis, at, by):
    """Move every point whose coordinate on `axis` is `at`."""
    def edit(p):
        q = list(p)
        if abs(q[axis] - at) < 1e-6:
            q[axis] += by
        return tuple(q)
    return edit


class Printed(unittest.TestCase):
    """Typed from the page images, apart from data/."""

    def test_overall_sizes_and_lengths(self):
        printed = {'HRLFLJ2': (18, 25, 50, 2000), 'HRLFLJ3': (26, 25, 50, 2000), 'HRLCN5': (13, 10, 50, 2000),
                   'HRLCN6': (13, 12.5, 50, 2000), 'HRLCN8': (13, 16, 50, 2000), 'HRLCS5': (13, 7.2, 50, 2000),
                   'HRLCS6': (13, 9.7, 50, 2000), 'HRLCS8': (14, 13.2, 50, 2000), 'HRLSP': (6, 12, 2000, 2000),
                   'HRLFL': (30, 21, 50, 3000), 'HFHRF5': (20, 36, 50, 4000), 'HFHRF6': (30, 43, 50, 4000), 'HFHRT6': (30, 43, 50, 4000)}
        got = {k: (r['width'], r['height'], r['length_min'], r['length_max']) for k, r in cat.PROFILES.items()}
        self.assertEqual(got, printed)

    def test_masses_and_areas(self):
        got = {k: (r['mass_kg_m'], r['area_mm2']) for k, r in cat.PROFILES.items() if k != 'HRLSP'}
        self.assertEqual(got, {'HRLFLJ2': (.185, None), 'HRLFLJ3': (.277, None), 'HRLCN5': (.045, None), 'HRLCN6': (.064, None),
                               'HRLCN8': (.072, None), 'HRLCS5': (.045, None), 'HRLCS6': (.064, None), 'HRLCS8': (.072, None),
                               'HRLFL': (.716, 265), 'HFHRF5': (.83, 308), 'HFHRF6': (1.43, 528), 'HFHRT6': (1.43, 529)})

    def test_drawn_sections_come_close_to_the_printed_areas(self):
        for key, row in cat.PROFILES.items():
            if row['area_mm2']:
                self.assertAlmostEqual(area(*section(key)) / row['area_mm2'], 1, delta=.015, msg=key)


class Shape(unittest.TestCase):
    def test_sketches_are_the_outline_table(self):
        with (GEN.dir / 'data/outline.csv').open(newline='') as f:
            table = list(csv.DictReader(f))
        for key in cat.PROFILES:
            want = {(float(r['y']), float(r['z'])) for r in table if r['key'] == key}
            lines, arcs, _ = section(key)
            got = {tuple(map(float, p)) for l in lines for p in l} | {tuple(map(float, p)) for a in arcs for p in a[3:]}
            self.assertEqual(got, want, key)

    def test_every_sample_code_passes_its_check(self):
        codes = [line.code for line in GEN.codes() if line.valid]
        self.assertEqual({GEN.parse(c).key for c in codes}, set(cat.PROFILES))
        for code in codes:
            with self.subTest(code=code):
                self.assertEqual(failed(code), set())

    def test_a_mirrored_section_fails(self):
        for code, names in (('HRLFL-300', ('rib 1, out from the left face of its wall', 'outer wall thickness')),
                            ('HFHRF5-2020-300', ('rib in groove 1, out from the wall on its right',)),
                            ('HFHRF6-3030-300', ('rib in groove 2, out from the wall on its right',)),
                            ('HFHRT6-3030-300', ('rib in groove 3, out from the wall on its right',))):
            got = failed(code, lambda p: (-p[0], p[1]))
            for name in names:
                self.assertIn(name, got, code)

    def test_the_left_end_is_the_one_the_drawing_is_seen_from(self):
        """Third angle: looking +X from x = 0 the right of the drawing is -Y. A 2 mm rib nose lies left of its wall, so at +Y of it."""
        def upright(key, run):
            return {a[0] for a, b in section(key)[0] if a[0] == b[0] and abs(abs(a[1] - b[1]) - run) < 1e-6}
        for key, noses in (('HFHRF5', {-7, 2}), ('HFHRF6', {-7, 2}), ('HFHRT6', {-11.5, -2.5, 6.5}), ('HRLFL', {-2, 7})):
            self.assertLessEqual(noses, upright(key, 2), key)
            self.assertFalse({-y for y in noses} & upright(key, 2), key)
        self.assertEqual(min(p[0] for a, b in section('HRLFL')[0] if a[1] == b[1] == 19.25 for p in (a, b)), -13)     # the side slot is toward -Y

    def test_scaled_sizes_are_shown_and_never_pass(self):
        for key in cat.PROFILES:
            part = GEN.parse(next(l.code for l in GEN.codes() if l.valid and GEN.parse(l.code).key == key))
            rows = checker.evaluate(part, *measured(key, part.length), threads(part)).rows
            for name in cat.SCALED[key]:
                found = [r[0] for r in rows if r[1].endswith(name)]
                self.assertTrue(found and all(state == GAP for state in found), (key, name, found))

    def test_one_part_does_not_pass_for_another(self):
        for a, b in (('HRLFLJ2-100', 'HRLFLJ3'), ('HRLCN5-100', 'HRLCS5'), ('HRLCS6-100', 'HRLCN6'), ('HRLCN6-100', 'HRLCN8'),
                     ('HFHRF6-3030-300', 'HFHRT6'), ('HFHRT6-3030-300', 'HFHRF6')):
            self.assertTrue(failed(a, key=b), (a, b))

    def test_wrong_dimensions_fail(self):
        for code, edit, name in (
                ('HRLFLJ2-100', moved(1, 7, .1), 'panel groove 1 floor above the bottom face'),
                ('HRLFLJ2-100', moved(0, 7, -.1), 'wall 1 from the left, thickness'),
                ('HRLFLJ2-100', moved(1, 5, .1), 'connector cavity height'),
                ('HRLFLJ2-100', moved(0, 1.5, .1), 'bottom slot width'),
                ('HRLCN6-100', moved(1, 10, -.1), 'head thickness at its end'),
                ('HRLCN6-100', moved(0, 1, .1), 'stem thickness'),
                ('HRLCN6-100', moved(0, 3.5, .1), 'width across the legs at the bottom'),
                ('HRLCS8-100', moved(1, 11.2, -.1), 'head thickness at its end'),
                ('HRLSP', moved(0, -2, -.1), 'right wall thickness'),
                ('HRLFL-300', moved(0, -6, -.1), 'from panel groove 2 to the slot floor face'),
                ('HRLFL-300', moved(1, 7, .1), 'slot mouth'),
                ('HRLFL-300', moved(1, 19.25, .1), 'slot cavity height'),
                ('HFHRF5-2020-300', moved(1, -3, .1), 'right slot mouth'),
                ('HFHRF5-2020-300', moved(1, 6, .1), 'left slot cavity height'),
                ('HFHRF6-3030-300', moved(1, 15, .1), 'shoulder above the bottom face'),
                ('HFHRF6-3030-300', moved(1, 10, .1), 'panel groove 1 depth')):
            with self.subTest(code=code, name=name):
                self.assertIn(name, failed(code, edit))

    def test_threads_are_checked_on_their_end(self):
        part = GEN.parse('HFHRF6-3030-300-LTP')
        left = threads(part)[0]
        self.assertIn('left end: thread', failed(part.code, taps=[]))
        right = dict(left, start=276, end=300)
        self.assertEqual({'left end: thread', 'left end: thread depth', 'right end: no thread'}, failed(part.code, taps=[right]))
        self.assertIn('left end: thread depth', failed(part.code, taps=[dict(left, end=15)]))

    def test_printed_area_and_mass_are_gaps(self):
        part = GEN.parse('HRLFL-300')
        rows = checker.evaluate(part, *measured('HRLFL', 300), [])
        self.assertEqual({r[0] for r in rows.rows if r[1] in ('sectional area, mm2', 'mass per meter')}, {GAP})


class Codes(unittest.TestCase):
    def python(self, code):
        try:
            return GEN.parse(code).code, None
        except ValueError as error:
            return None, str(error)

    def solidcraft(self, code):
        design, message = rhai_reader.read(GEN.dir, code)
        if design is None:
            return None, message
        return READER.parse(code)[0]['properties']['part_number'], None

    def test_sample_refusals_state_their_reason_in_both_readers(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 10)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.python(code), (None, message))
                self.assertEqual(self.solidcraft(code), (None, message))

    def test_refusals_name_the_right_code(self):
        for code, right in (('HRLSP-500', 'HRLSP '), ('HRLFLJ21000', 'HRLFLJ2-1000'), ('HFHRF5-1000', 'HFHRF5-2020-1000'),
                            ('HFHRF6-3030-500-LTP-RTP', 'TPW')):
            self.assertIn(right, self.python(code)[1], code)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2981)
        lengths = ['', '1000', '50', '49', '4000', '4001', '2000', '2001', '3000', '100.5', '100.0', '100.25', '05', 'SET', '5.', '0']
        for _ in range(1500):
            code = (rng.choice([*cat.PROFILES, 'hrlflj2', 'HRLCN7', 'HFHR']) + rng.choice(['-', '-', '-', '', ' ', '--', '.', '_'])
                    + rng.choice(['', '', '2020-', '3030-', '2020', '3030 ']) + rng.choice(lengths)
                    + rng.choice(['', '', '-LTP', '-RTP', '-TPW', '-XX', 'LTP', '-', '-LTP-RTP']))
            if rng.random() < .2:
                at = rng.randrange(len(code))
                code = code[:at] + rng.choice(['', '-', ' ', '.', 'A', '0']) + code[at + 1:]
            theirs, ours = self.solidcraft(code), self.python(code)
            if theirs[0] is None and (theirs[1] == 'no template' or theirs[1].startswith('`')):
                self.assertIsNone(ours[0], code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        for line in GEN.codes():
            if line.valid:
                reply = READER.parse(line.code)[0]
                fields = READER.call('fields', reply['configuration'], reply['parameters'])
                again = fields['part_type'] + ('-' + fields['rest'] if 'rest' in fields else '')
                self.assertEqual(GEN.parse(again).code, GEN.parse(line.code).code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('HRLFLJ3-1000', 'HRLSP', 'HFHRF6-3030-1500-TPW'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('hrlflj-profile').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_is_sound_and_every_row_shows_one_profile(self):
        self.assertEqual(recipe_static.check(PKG), [])
        rows = [c['params'] for c in CMDS if c['command'] == 'config.row']
        self.assertEqual([r['name'] for r in rows], list(cat.PROFILES))
        for number, row in enumerate(rows, 1):
            values = row['values']
            shown = {k for k, v in values.items() if k.startswith('suppress:') and not v}
            self.assertEqual(shown, {f"suppress:Profile_{row['name']}", f"suppress:Extrude_{row['name']}"})
            self.assertEqual(values['param:kind'], str(number))


if __name__ == '__main__':
    unittest.main()

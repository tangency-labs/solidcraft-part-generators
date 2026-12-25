"""MISUMI small diameter locating pins: the printed values, the check, the recipe rows and the two code readers."""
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
from runtime import recipe_static, registry, rhai_static
from tests import rhai_reader

ID = 'misumi.sfst.locating-pin'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def reply(code):
    """(design, what its code reader gives SolidCraft)"""
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        raise AssertionError(f'{code}: {message}')
    return design, READERS[design].parse(code)[0]


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READERS[design].parse(code)[0]['properties']['part_number'], None


def recipe(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def recipe_rows(design):
    return {c['params']['name']: c['params']['values'] for c in recipe(design) if c['command'] == 'config.row'}


def state(code):
    """(design, every number of the recipe for `code`, the names of its suppressed features)"""
    design, answer = reply(code)
    texts = {c['params']['name'] for c in recipe(design) if c['command'] == 'parameters.add' and c['params']['unit'] == 'text'}
    values = {c['params']['name']: c['params']['expression'] for c in recipe(design) if c['command'] == 'parameters.add'}
    row = recipe_rows(design)[answer['configuration']]
    values.update({k.removeprefix('param:'): v for k, v in row.items() if k.startswith('param:')})
    values.update(answer['parameters'])
    off = {k.removeprefix('suppress:') for k, v in row.items() if k.startswith('suppress:') and v}
    return design, {k: float(v) for k, v in values.items() if k not in texts}, off


def at(value, numbers):
    return float(value) if not isinstance(value, str) else eval(value, {'__builtins__': {}, 'sqrt': math.sqrt}, numbers)


def outline(design, numbers):
    """The half outline of the recipe's turned body: its points, and (start, end, radius) of its arc if it has one."""
    points, arc = [], None
    for c in recipe(design):
        if c['command'] == 'sketch.line' and not points:
            points = [(at(x, numbers), at(r, numbers)) for x, r in c['params']['points']]
        elif c['command'] == 'sketch.arc.three_point':
            end = [at(v, numbers) for v in c['params']['end']]
            through = [at(v, numbers) for v in c['params']['through']]
            start = points[-1]
            # the arc's center lies on the axis: the same distance from its start and from its end
            center = (end[0] ** 2 - start[0] ** 2 - start[1] ** 2) / (2 * (end[0] - start[0]))
            radius = end[0] - center
            assert abs(math.hypot(through[0] - center, through[1]) - radius) < 1e-9, 'the middle point is on the arc'
            arc = (start[0], end[0], radius)
            points.append(tuple(end))
        elif c['command'] == 'solid.revolve':
            break
    return points, arc


def circle(x, r):
    return {'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]}


def built(code):
    """What SolidCraft measures on the recipe for `code`, worked out from the recipe's own expressions."""
    design, numbers, off = state(code)
    points, arc = outline(design, numbers)
    loop = points + points[:1]
    volume = abs(sum(math.pi * (b[0] - a[0]) * (a[1] ** 2 + a[1] * b[1] + b[1] ** 2) / 3 for a, b in zip(loop, loop[1:])))
    if arc:                                                # the arc in place of its chord
        low, high, radius = arc
        height = high - low
        volume += math.pi * height ** 2 * (3 * radius - height) / 3
        volume -= math.pi * height * points[-2][1] ** 2 / 3
    edges = [circle(x, r) for x, r in points if r > 1e-9]
    low, high = min(p[0] for p in points), max(p[0] for p in points)
    outer = max(p[1] for p in points)
    threads = []
    for c in recipe(design):
        p = c['params']
        if c['command'] == 'solid.cylinder' and p['name'] not in off:
            base, height = at(p['base'][0], numbers), at(p['height'], numbers)
            a, b = max(low, base), min(high, base + height)
            r = at(p['diameter'], numbers) / 2
            volume -= math.pi * r * r * (b - a)
            edges += [circle(a, r), circle(b, r)]
            threads += [{'designation': t['params']['designation'], 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': a, 'end': b}
                        for t in recipe(design) if t['command'] == 'solid.thread' and t['params']['name'] not in off
                        and t['params']['name'].startswith(p['name'].replace('Bore', 'Thread'))]
    body = {'closed': True, 'volume_mm3': volume, 'bbox': {'min': [low, -outer, -outer], 'max': [high, outer, outer]}}
    return {'bodies': [body]}, edges, [], threads


def mirrored(shape):
    """The same body with its two ends exchanged."""
    measurement, edges, faces, threads = shape
    body = measurement['bodies'][0]
    total = body['bbox']['min'][0] + body['bbox']['max'][0]
    turn = lambda p: [total - p[0], p[1], p[2]]
    edges = [{k: turn(p) for k, p in edge.items()} for edge in edges]
    threads = [{**t, 'start': total - t['end'], 'end': total - t['start']} for t in threads]
    return measurement, edges, faces, threads


def failed(code, shape=None):
    """The names of the rows that fail when `code` is asked for and `shape` was made."""
    rows = checker.evaluate(GEN.parse(code), *(shape or built(code)))
    return {r[1] for r in rows.rows if not r[0]}


# 2019 US p.1617, typed from the page
SELECT = {'1': ((3, 4, 5, 6, 10), .5), '1.5': ((5, 6, 8), .5), '2': ((5, 6, 8, 10, 12, 15), .5), '3': ((5, 6, 8, 10, 12, 15), 1)}
TYPES = {('flat', 'selectable'): 'SFKT SFKS', ('sphere', 'selectable'): 'SPKT SPKS', ('tapered', 'selectable'): 'SXKT SXKS',
         ('flat', 'configurable'): 'SFST SFSS SFSXC', ('sphere', 'configurable'): 'SPST SPSS SPSXC SPSSG SPSDG', ('taper-r', 'configurable'): 'STST STSS STSXC',
         ('tapered', 'configurable'): 'SXST SXSS SXSXC', ('flat', 'tolerance'): 'SFFPT SFPS SFPXC', ('sphere', 'tolerance'): 'SPPT SPPS SPPXC',
         ('taper-r', 'tolerance'): 'STPT STPS STPXC', ('tapered', 'tolerance'): 'SXFPT SXFPS SXFPXC'}
FROM_050 = {'SFFPT', 'SFPS', 'SPPT', 'SPPS'}
KIND = {t: k for k, listed in TYPES.items() for t in listed.split()}


def code_of(typ, d, l, e=None, tail=''):
    """A configurable code from hundredths (D) and tenths (L, E) of a millimeter."""
    if KIND[typ][1] == 'tolerance':
        return f'{typ}P-D{d / 100:.2f}-L{l / 10:.1f}' + (f'-E{e / 10:.1f}' if e else '') + tail
    return f'{typ}-D{d / 100:.2f}'.removesuffix('0') + f'-L{l / 10:.1f}' + (f'-E{e / 10:.1f}' if e else '') + tail


def offered(typ, d, l, e=None, cc=False):
    """The printed limits once more, in whole numbers."""
    tip, group = KIND[typ]
    step_d, step_l, low = (1, 1, 50 if typ in FROM_050 else 101) if group == 'tolerance' else (10, 5, 100)
    if not low <= d <= 300 or d % step_d or not 30 <= l <= 300 or l % step_l or cc and d < 150:
        return False
    if tip == 'taper-r' and (l - 10) * 1000 < 185 * d - 275 * (20 if d <= 200 else 40):
        return False
    return tip != 'tapered' or 5 <= e <= 25 and e % 5 == 0 and l >= e + 10 and d >= 10 * e


class Printed(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual({k: (tuple(r['L']), r['E']) for k, r in cat.SELECTABLE.items()}, SELECT)
        self.assertEqual({k: (r['R'], r['D_max']) for k, r in cat.NOSES.items()}, {'R0.2': (.2, 2), 'R0.4': (.4, 3)})
        self.assertEqual(cat.CHAMFERS, {'C0.1': .1, 'C0.3': .3})
        self.assertEqual({k: (r['upper'], r['lower']) for k, r in cat.LIMITS.items()},
                         {'fixed': (0, -.005), 'P': (.005, 0), 'Q': (.002, -.002), 'R': (0, -.005), 'H': (0, -.01)})
        self.assertAlmostEqual(cat.DRAWING['tan'], math.tan(math.radians(15)), 11)

    def test_types(self):
        self.assertEqual({k: (t['tip'], t['group']) for k, t in cat.TYPES.items()}, KIND)
        self.assertEqual({k for k, t in cat.TYPES.items() if t['D_min'] == .5}, FROM_050)

    def test_recipe_rows(self):
        for design in ('sfst-flat', 'sfst-sphere'):
            self.assertEqual(recipe_rows(design), {'C0.1': {'param:cham': '0.1'}, 'C0.3': {'param:cham': '0.3'}})
        self.assertEqual(recipe_rows('sfst-taper-r'), {f'R{r}' + tail: {'param:cham': c, 'param:nose_r': r} for r in ('0.2', '0.4') for tail, c in (('', '0.1'), ('-CC', '0.3'))})


class Limits(unittest.TestCase):
    def test_selectable_sizes(self):
        for typ in ('SFKT', 'SFKS', 'SPKT', 'SPKS', 'SXKT', 'SXKS'):
            for d in ('0.5', '1', '1.5', '2', '2.5', '3', '4'):
                for l in range(2, 17):
                    code = f'{typ}-D{d}-L{l}'
                    self.assertEqual(python(code)[1] is None, d in SELECT and l in SELECT[d][0], code)
                    self.assertEqual(solidcraft(code), python(code))
            self.assertEqual(python(f'{typ}-D1.0-L5.0'), (f'{typ}-D1-L5', None))

    def test_every_limit_alone_and_together(self):
        rng = random.Random(1617)
        for typ, (tip, group) in KIND.items():
            if group == 'selectable':
                continue
            for _ in range(120):
                d = rng.choice((49, 50, 90, 100, 101, 110, 140, 149, 150, 200, 201, 210, 240, 250, 290, 299, 300, 301, 310))
                l = rng.choice((25, 29, 30, 31, 35, 40, 45, 50, 53, 54, 55, 60, 295, 300, 301, 305))
                e = rng.choice((4, 5, 7, 10, 15, 20, 25, 30)) if tip == 'tapered' else None
                cc = rng.random() < .3
                code = code_of(typ, d, l, e, '-CC' if cc else '')
                self.assertEqual(python(code)[1] is None, offered(typ, d, l, e, cc), code)
                self.assertEqual(solidcraft(code), python(code))

    def test_the_shortest_taper_r_pin(self):
        for typ in ('STST', 'STPT'):
            for d in range(100, 301, 10 if typ == 'STST' else 3):
                for l in range(30, 60, 5 if typ == 'STST' else 1):
                    code = code_of(typ, d, l)
                    self.assertEqual(python(code)[1] is None, offered(typ, d, l), code)
                    if python(code)[1] is None:
                        self.assertGreater(built(code)[1][2]['start'][0], .3, code)     # the cone starts beyond the back chamfer

    def test_gdc_is_not_modeled(self):
        for code in ('SFST-D2.5-L10.0', 'SPPTP-D2.50-L10.0', 'STST-D2.5-L10.0', 'SXSS-D2.5-L10.0-E1.0'):
            self.assertIn('the alteration GDC is printed but not modeled', python(code + '-GDC')[1])
            self.assertEqual(solidcraft(code + '-GDC'), python(code + '-GDC'))

    def test_the_tolerance_of_d_is_told(self):
        for code, text in (('SPKS-D1-L5', '-0.005 to +0.000 mm'), ('SPPTP-D0.55-L5.0', '+0.000 to +0.005 mm'), ('SFPSQ-D1.50-L4.2', '-0.002 to +0.002 mm'),
                           ('STPTH-D2.00-L10.0', '-0.010 to +0.000 mm')):
            self.assertEqual(reply(code)[1]['properties']['d_tolerance'], text, code)

    def test_one_spelling_per_part(self):
        for code in ('SPST-D1.5-L8.5', 'spst-d1.5-l8.5', 'SPST D1.5-L8.5', 'SPSTD1.5-L8.5'):
            self.assertEqual(python(code), ('SPST-D1.5-L8.5', None))
            self.assertEqual(solidcraft(code), ('SPST-D1.5-L8.5', None))
        self.assertEqual(python('SPPTP-D0.6-L5'), ('SPPTP-D0.60-L5.0', None))
        self.assertEqual(solidcraft('SPPTP-D0.6-L5'), ('SPPTP-D0.60-L5.0', None))

    def test_a_missing_hyphen_is_answered_with_the_code(self):
        self.assertEqual(python('SXST-D1.5L5.0-E1.0')[1], 'SXST-D1.5L5.0-E1.0: did you mean SXST-D1.5-L5.0-E1.0?')
        self.assertEqual(python('SPPTPD0.55-L5.0')[1], 'SPPTPD0.55-L5.0: did you mean SPPTP-D0.55-L5.0?')


class Shape(unittest.TestCase):
    def changed(self, code, **by):
        """The failing rows when the recipe is built with other numbers."""
        design, numbers, _ = state(code)
        numbers.update(by)
        points, arc = outline(design, numbers)
        loop = points + points[:1]
        volume = abs(sum(math.pi * (b[0] - a[0]) * (a[1] ** 2 + a[1] * b[1] + b[1] ** 2) / 3 for a, b in zip(loop, loop[1:])))
        if arc:
            height = arc[1] - arc[0]
            volume += math.pi * height ** 2 * (3 * arc[2] - height) / 3 - math.pi * height * points[-2][1] ** 2 / 3
        high, outer = max(p[0] for p in points), max(p[1] for p in points)
        body = {'closed': True, 'volume_mm3': volume, 'bbox': {'min': [0, -outer, -outer], 'max': [high, outer, outer]}}
        return failed(code, ({'bodies': [body]}, [circle(x, r) for x, r in points if r > 1e-9], [], []))

    def test_a_wrong_dimension_fails(self):
        for code, changes in (
                ('SFST-D2.0-L10.0', (('pin_d', 2.1, 'D diameter'), ('length', 10.1, 'L back end to the end of the tip'), ('cham', .3, 'C chamfer on the back end'),
                                     ('tip_e', .3, 'C0.1 on the tip end'))),
                ('SXST-D1.5-L5.0-E1.0', (('tip_e', 1.1, 'E start of the tip to its end face'), ('tip_d', .9, '30 degrees, included angle of the tip'))),
                ('SPST-D1.5-L8.5', (('pin_d', 1.6, 'SR D/2, start of the tip to its end'), ('length', 9.25, 'L back end to the end of the tip'))),
                ('STST-D2.0-L10.0', (('nose_r', .22, 'R nose, from that circle to the end'), ('nose_r', .22, 'R nose, from the circle where it meets the cone')))):
            self.assertEqual(self.changed(code), set(), code)
            for name, value, row in changes:
                self.assertIn(row, self.changed(code, **{name: value}), (code, name))

    def test_an_l_without_the_tip_fails(self):
        for code, tip in (('SXST-D1.5-L5.0-E1.0', 1), ('SPST-D1.5-L8.5', .75)):
            self.assertIn('L back end to the end of the tip', self.changed(code, length=GEN.parse(code).length + tip))

    def test_the_angle_taken_to_the_axis_fails(self):
        code = 'SXST-D3.0-L15.0-E2.0'
        self.assertIn('30 degrees, included angle of the tip', self.changed(code, tip_d=3 - 4 * math.tan(math.radians(30))))

    def test_the_larger_chamfer_is_on_the_back_end(self):
        code = 'SFST-D2.0-L10.0-CC'
        self.assertEqual(self.changed(code), set())
        self.assertIn('C chamfer on the back end', failed(code, mirrored(built(code))))


class Common(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(self.same(line.code)[1], None)
                    self.assertEqual(failed(line.code), set())

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 8)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_every_row_is_built_by_a_sample_code(self):
        used = {(design, answer['configuration']) for design, answer in (reply(l.code) for l in GEN.codes() if l.valid)}
        self.assertEqual(used, {(design, row) for design in READERS for row in recipe_rows(design)})

    def test_mirrored_parts_fail(self):
        for line in GEN.codes():
            if line.valid and (GEN.parse(line.code).tip, GEN.parse(line.code).chamfer) != ('flat', .1):
                with self.subTest(code=line.code):
                    self.assertTrue(failed(line.code, mirrored(built(line.code))))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(16171)
        good = [l.code for l in GEN.codes()]
        letters = '0123456789.-ABCDEFGHLMNPQRTWXZ '
        for _ in range(900):
            code = rng.choice(good)
            for _ in range(rng.choice([1, 1, 2, 3])):
                i = rng.randrange(len(code))
                code = rng.choice([code[:i] + code[i + 1:], code[:i] + rng.choice(letters) + code[i:],
                                   code[:i] + rng.choice(letters) + code[i + 1:]]) or 'X'
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertIsNone(ours[0], code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_letter_in_any_field_is_refused_alike(self):
        for line in GEN.codes():
            if line.valid:
                for i, c in enumerate(line.code):
                    if c.isdigit():
                        code = line.code[:i] + 'K' + line.code[i + 1:]
                        ours, theirs = python(code), solidcraft(code)
                        self.assertIsNone(ours[0], code)
                        if theirs != (None, 'no template'):
                            self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        """fields() gives the values resolve() stored, so an edited part keeps its code."""
        for line in GEN.codes():
            if line.valid:
                design, answer = reply(line.code)
                got = READERS[design].call('fields', answer['configuration'], answer['parameters'])
                again = ''.join([str(got['part_type']), *([str(got['size_no'])] if 'size_no' in got else []), '-',
                                 str(got['joined'])])
                self.assertEqual(self.same(again), (answer['properties']['part_number'], None), line.code)

    def test_tables_follow_the_data(self):
        for design in READERS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / f'parametric/{design}/tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, (design, name))

    def test_recipes_and_readers_are_sound(self):
        for design in READERS:
            folder = GEN.dir / 'parametric' / design
            self.assertEqual(recipe_static.check(folder), [])
            text = (folder / 'generator.rhai').read_text()
            self.assertEqual(rhai_static.check(text), [])
            for name, depth, limit in rhai_static.nesting(text):
                self.assertLessEqual(depth, limit, name)
            names = [c['params']['name'] for c in recipe(design) if c['command'] == 'parameters.add']
            self.assertNotIn('g', names)
            self.assertLessEqual(len(names), 64)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for line in GEN.codes():
            if line.valid:
                self.assertEqual(registry.find(line.code).id, ID, line.code)


if __name__ == '__main__':
    unittest.main()

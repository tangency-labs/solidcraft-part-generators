"""HIWIN MGW wide miniature guideways: catalog values, the two code readers, and the recipe measured by the checker.

No SolidCraft here: `measure` evaluates the recipe (boxes, cylinders, holes, patterns and the suppression rules) into the replies the
checker reads. The checker then has to pass the recipe and to fail a wrong value.
"""
import importlib
import json
import math
from pathlib import Path
import random
import unittest
from unittest.mock import patch

from runtime.check import GAP
from tests import hiwin_rhai

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT/'vendors/hiwin/mg/rail-set'
DESIGN = GEN/'parametric/mgw-set'
SRC = 'vendors.hiwin.mg.rail-set.src.'
catalogue = importlib.import_module(SRC+'catalogue')
mgw = importlib.import_module(SRC+'mgw')
checker = importlib.import_module(SRC+'check')
proof = importlib.import_module(SRC+'proof')
COMMANDS = json.loads((DESIGN/'mgw-set.recipe.json').read_text())['commands']
READER = hiwin_rhai.Reader(DESIGN)


def codes():
    """-> (valid codes with their options, refused codes with theirs) of codes.txt."""
    valid, refused = [], []
    for line in (GEN/'codes.txt').read_text().splitlines():
        words = line.partition('#')[0].split()
        if words and 'MGW' in words[0]:
            (refused if words[0][0] == '!' else valid).append((words[0].lstrip('!'), 'caps' in words[1:]))
    return valid, refused


def answer(code, caps=False):
    """What the design's reader says: its reply, or the refusal text."""
    found = READER.templates.match(code)
    if found is None:
        return None
    fields = dict(found[1], **({'options': {'caps': True}} if caps else {}))
    READER.operations = 0           # the reader's budget is per code
    try:
        return READER.call('resolve', fields)
    except hiwin_rhai.base.Refused as refusal:
        return refusal.message


def refusal(code, caps=False):
    try:
        catalogue.parse(code, caps=caps)
    except ValueError as error:
        return str(error)
    return None


def measure(reply, changed=None, mirror_groove=False):
    """The recipe with the reader's values, as inspect.measure and model.faces answers: {body: (box, faces)}."""
    values = {c['params']['name']: c['params']['expression'] for c in COMMANDS if c['command'] == 'parameters.add'}
    row = next(c['params']['values'] for c in COMMANDS if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row.items()})
    values.update({k: repr(v) for k, v in reply['parameters'].items()})
    values.update(changed or {})
    env = {}
    for name, text in values.items():
        env[name] = float(eval(text, {'__builtins__': {}}, env))
    number = lambda v: float(eval(str(v), {'__builtins__': {}}, env))
    off = set()
    for c in COMMANDS:
        for rule in c['params'].get('rules', []):
            test, effect = rule['condition'], rule['effect']
            left, right = env[test['parameter']], float(test['expression'])
            if (left > right if test['operator'] == 'gt' else left <= right) and effect['value']:
                off.add(effect['feature'])
    bodies, sketches, holes = {}, {}, {}

    def upright(body, x, y, d, top, floor):
        faces = bodies[body][1]
        faces.append(dict(cylinder=dict(axis=[0, 0, 1], origin=[x, y, top], radius=d/2)))
        if floor is not None:
            faces.append(dict(plane_normal=[0, 0, 1], centroid=[x, y, floor]))

    def drill(name, x, y):
        h = holes[name]
        upright('Rail', x, y, h['d'], h['top'], None)
        upright('Rail', x, y, h['D'], h['top'], h['top']-h['h'])

    for c in COMMANDS:
        p, kind = c['params'], c['command']
        name = p.get('name')
        if name in off:
            continue
        if kind == 'solid.box' and p['operation'] == 'new':
            low = [number(v) for v in p['corner']]
            high = [a+number(p[k]) for a, k in zip(low, ('length', 'width', 'height'))]
            bodies[p['body_name']] = (dict(min=low, max=high), [])
        elif kind == 'solid.box':
            for target in p['targets']:
                assert target in bodies, f'{name} cuts the missing body {target}'
        elif kind == 'sketch.create':
            sketch = sketches[name] = dict(z=number(p['plane']['origin'][2]))
        elif kind == 'sketch.point':
            sketch['at'] = [number(v) for v in p['point']]
        elif kind == 'solid.hole':
            s = sketches[p['sketch']]
            holes[name] = dict(at=s['at'], top=s['z'], d=number(p['diameter']), D=number(p['cb_diameter']), h=number(p['cb_depth']))
            drill(name, *s['at'])
        elif kind == 'solid.cylinder':
            base, d, height = [number(v) for v in p['base']], number(p['diameter']), number(p['height'])
            axis = 'XYZ'.index(p['axis'])
            low = [v-d/2 for v in base]; high = [v+d/2 for v in base]
            low[axis], high[axis] = base[axis], base[axis]+height
            if p['operation'] == 'new':
                bodies[p['body_name']] = (dict(min=low, max=high), [])
                continue
            for target in p['targets']:
                if axis == 2:
                    under_channel = base[2] < env['rail_height'] and abs(base[1])+d/2 < env['rail_width']/2
                    upright(target, base[0], base[1], d, base[2]+height, None if under_channel else base[2])
                else:
                    if mirror_groove and 'Groove' in name:
                        base[1] = -base[1]
                    bodies[target][1].append(dict(cylinder=dict(axis=[1, 0, 0], origin=base, radius=d/2)))
        elif kind == 'solid.pattern.rectangular':
            step = number(p['spacing1'])
            for i in range(1, round(number(p['count1']))):
                for feature in p.get('features', []):
                    x, y = holes[feature]['at']
                    drill(feature, x+i*step, y)
                for body in p.get('bodies', []):
                    box = bodies[body][0]
                    bodies[f'{body} ({i})'] = (dict(min=[box['min'][0]+i*step, *box['min'][1:]], max=[box['max'][0]+i*step, *box['max'][1:]]), [])
    return bodies


def check(code, caps=False, **change):
    """The checker's rows for the evaluated recipe."""
    bodies = measure(answer(code, caps), **change)

    def run(design, commands, out, name):
        measured = dict(bodies=[dict(name=n, bbox=box, volume_mm3=1) for n, (box, _) in bodies.items()])
        return [measured]+[dict(faces=bodies.get(c['params']['body'], (None, []))[1]) for c in commands[1:]]

    with patch.object(checker, 'run_measure', run), patch.object(checker, 'insert_with_caps') as insert:
        rows = checker.check(catalogue.parse(code, caps=caps), None, None).rows
    assert insert.called == caps
    return rows


def failed(rows):
    return [row[1] for row in rows if row[0] is not True and row[0] != GAP]


class Readers(unittest.TestCase):
    def test_reader_and_checker_agree(self):
        generator = random.Random(89)
        pick = generator.choice
        tried = [code for group in codes() for code, _ in group]
        for size in (1, 2, 3, 5, 7, 9, 10, 12, 14, 15):
            for kind in 'CH':
                for _ in range(25):
                    suffix = pick(('', '', '', 'E'))+pick(('', 'ZF', 'Z0', 'Z1', 'Z2'))+pick(('', 'C', 'H', 'P'))+pick(('', 'M', 'HC', 'NC', 'Q'))
                    suffix += pick(('', '', '', 'I', 'II', 'V', '+EL', '+'))
                    length = pick((1, 39, 40, 41, 97, 110, 190, 250, 251, 310, 600, 601, 1800, 1801, 2000, 2001, 9999))
                    tried.append(f"MGW{size}{kind}{pick(('', '', '', 'E'))}{pick((0, 1, 1, 2, 3, 4, 4, 5))}R{length}{suffix}")
        for code in tried:
            for spelling in (code, code.lower()):
                with self.subTest(code=spelling):
                    got, own = answer(spelling), refusal(spelling)
                    self.assertIsNotNone(got)
                    if own is not None:
                        self.assertEqual(got, own)
                        if '; order ' in own:           # a suggested code is itself accepted, by both
                            better = own.split('; order ')[1]
                            self.assertEqual(answer(better)['properties']['part_number'], better)
                            self.assertEqual(catalogue.parse(better).code, better)
                        continue
                    part = catalogue.parse(spelling)
                    self.assertEqual(got['configuration'], part.size+part.block_type)
                    self.assertEqual(got['properties']['part_number'], part.code)
                    self.assertEqual(got['parameters'], dict(rail_length=part.rail_length, block_count=part.n_blocks, hole_count=part.holes,
                                                             end_distance=part.end_distance, caps_fitted=0))

    def test_refusals_name_the_rule_and_the_code_to_order(self):
        for code, rule, better in (
                ('MGW2H1R100Z0CM', 'p.89 table 2-4-19 (2) lists MGW2 with the standard block C only', 'MGW2C1R100Z0CM'),
                ('MGW3C1R100Z1CM', 'p.78 note 7: preload Z1 is unavailable for MGW2 and MGW3', 'MGW3C1R100Z0CM'),
                ('MGW3C1R100Z0C', 'p.85 note 6: MGWR3 is only supplied with stainless steel M', 'MGW3C1R100Z0CM'),
                ('MGW14C1R150Z0CM', 'p.85 note 5: MGWR14 is only supplied with carbon steel', 'MGW14C1R150Z0C'),
                ('MGW7C1R800Z0CM', 'p.85 table 2-4-15: MGWR7 in stainless steel (note 8) max single length is 600 mm', 'MGW7C1R600Z0CM'),
                ('MGW14C1R1810Z0C', 'p.85 table 2-4-15: MGWR14 max single length is 1800 mm', 'MGW14C1R1800Z0C'),
                ('MGW7C1R39Z0C', 'p.79 table 2-4-1: the shortest MGW rail is 40 mm', 'MGW7C1R40Z0C'),
                ('MGW9C1R170ZFH', 'p.81 table 2-4-6: light clearance ZF is offered with normal accuracy C only', 'MGW9C1R170Z0H'),
                ('MGW12H4R110Z0C', 'blocks do not fit on rail (10 mm illustration spacing)', 'MGW12H4R272Z0C'),
                ('MGW12H5R510Z0C', 'supported block count is one to four', 'MGW12H4R510Z0C'),
                ('MGW12HE2R310EZ0CII+EL', mgw.SPECIAL, 'MGW12H2R310Z0C')):
            with self.subTest(code=code):
                self.assertEqual(refusal(code), rule+'; order '+better)
                self.assertEqual(answer(code), rule+'; order '+better)
        self.assertIn('no dimensions for MGW5', refusal('MGW5C1R110Z0CM'))
        self.assertIn('unsupported suffix', refusal('MGW12H2R310Z2'))
        self.assertEqual(catalogue.parse('MGW7C1R800Z0C').rail_length, 800)         # carbon steel, p.85 note 8

    def test_codes_file(self):
        valid, refused = codes()
        self.assertEqual({(p.size, p.block_type) for p in (catalogue.parse(c, caps=k) for c, k in valid)}, set(mgw.BLOCKS))
        for code, caps in refused:
            with self.subTest(code=code):
                self.assertIsNotNone(refusal(code, caps))
                self.assertEqual(answer(code, caps), refusal(code, caps))

    def test_caps_option(self):
        for size in mgw.RAILS:
            code = f"MGW{size}C1R110Z0C{'M' if size in ('2', '3') else ''}"
            if size in ('12', '14', '15'):
                self.assertEqual(answer(code, True)['parameters']['caps_fitted'], 1)
                self.assertTrue(catalogue.parse(code, caps=True).caps)
            else:
                self.assertEqual(answer(code, True), refusal(code, True))
                self.assertIn('p.82 table 2-4-9', refusal(code, True))

    def test_each_series_has_one_design(self):
        self.assertIsNone(READER.templates.match('MGN12H2R300Z0C'))
        self.assertIsNone(hiwin_rhai.Reader(GEN/'parametric/mg-set').templates.match('MGW12H2R310Z0C'))
        self.assertEqual(catalogue.parse('MGN12H2R300Z0C').series, 'MGN')


class Catalog(unittest.TestCase):
    def test_printed_margins_agree(self):
        for (size, kind), block in mgw.BLOCKS.items():
            with self.subTest(size=size, block=kind):
                self.assertAlmostEqual(block['B1'], (block['W']-(block['B'] or 0))/2)
                self.assertAlmostEqual(block['N'], (block['W']-mgw.RAILS[size]['WR'])/2)
                self.assertGreater(block['L'], block['L1'])
                self.assertGreaterEqual(block['Lmax'], block['L'])

    def test_standard_rail_lengths_give_the_printed_hole_count(self):
        twelve = '110:3 150:4 190:5 230:6 270:7 310:8 350:9 390:10 430:11 510:13 590:15 750:19 910:23 1070:27 '
        printed = {'2': '40:4 60:6 70:7 80:8 100:10 250:25', '3': '40:3 55:4 70:5 100:7 130:9 160:11 250:17',
                   '7': '50:2 80:3 110:4 140:5 170:6 200:7 260:9 290:10 590:20',
                   '9': '80:3 110:4 140:5 170:6 200:7 230:8 260:9 290:10 710:24 860:29 1970:66',
                   '12': twelve+'1990:50', '14': twelve+'1790:45', '15': twelve+'1990:50'}
        for size, column in printed.items():
            rail = mgw.RAILS[size]
            self.assertEqual(int(column.split()[-1].split(':')[0]), rail['max_std'])
            for length, holes in (map(int, item.split(':')) for item in column.split()):
                with self.subTest(size=size, length=length):
                    self.assertEqual(catalogue.holes_for(length, rail['P'], rail['Es']), (holes, rail['Es']))
        # p.85 prints 350(14) and 500(19) for MGWR9. That many holes do not fit at P = 30; Eq. 2.4 gives 12 and 17.
        for length, misprint, holes in ((350, 14, 12), (500, 19, 17)):
            self.assertGreater((misprint-1)*30, length)
            self.assertEqual(catalogue.holes_for(length, 30, 10), (holes, 10))

    def test_groove_fit_on_the_drawing(self):
        # Arc of the left wall on p.89 in page points: two ends on the wall and one point between them; block base and wall height.
        for size, scale, top, inner, bottom, base in (('9', 2.0580, 283.541, (.300, 283.842), 284.968, 294.957),
                                                      ('15', 2.0332, 464.010, (.299, 464.308), 465.420, 488.503)):
            half, middle = (bottom-top)/2, (bottom+top)/2
            u, v = inner[0], inner[1]-middle
            center = (u*u+v*v-half*half)/(2*u)
            radius = math.hypot(center, half)
            with self.subTest(size=size):
                look = mgw.DRAWN[size]
                self.assertAlmostEqual(radius/scale, look['groove_r'], delta=.005)
                self.assertAlmostEqual((center+radius)/scale, look['groove_depth'], delta=.005)
                self.assertAlmostEqual((base-middle)/scale, look['groove_z'], delta=.005)
        self.assertEqual([s for s in mgw.RAILS if mgw.DRAWN.get(s, {}).get('groove_r')], ['9', '15'])


class RecipeMeasured(unittest.TestCase):
    def test_every_code_passes_the_checker(self):
        for code, caps in codes()[0]:
            with self.subTest(code=code, caps=caps):
                self.assertEqual(failed(check(code, caps)), [])

    def test_missing_geometry_fails_every_printed_dimension(self):
        for size, kind in mgw.BLOCKS:
            part = catalogue.parse(f"MGW{size}{kind}1R110Z0C{'M' if size in ('2', '3') else ''}")
            empty = lambda design, commands, out, name: [dict(bodies=[])]+[dict(faces=[]) for _ in commands[1:]]
            with patch.object(checker, 'run_measure', empty):
                rows = {row[1]: row for row in checker.check(part, None, None).rows}
            want = {f'Block 1 {k}': part.block[k] for k in ('L', 'L1', 'W', 'H', 'H1', 'N', 'B', 'B1', 'C', 'G') if part.block[k] is not None}
            want.update({'Block 1 L Max': part.block['Lmax'], 'Rail WR': part.rail['WR'], 'Rail HR': part.rail['HR'],
                         'rail d diameter': part.rail['d'], 'rail D diameter': part.rail['D'], 'rail d P 0': part.rail['P'],
                         'rail D E start': part.end_distance})
            for name, value in want.items():
                with self.subTest(size=size, kind=kind, dimension=name):
                    self.assertIs(rows[name][0], False)
                    self.assertAlmostEqual(float(rows[name][2]), value)

    def test_a_wrong_value_fails_its_own_row(self):
        for name, value, row in (
                ('row_spacing', '22', 'rail D WB'), ('second_row', '0', 'rail d hole rows'), ('hole_d', '4.4', 'rail d diameter'),
                ('cb_d', '7.9', 'rail D diameter'), ('cb_depth', '4.4', 'rail h at 15, 11.5'), ('pitch', '39', 'rail d P 0'),
                ('end_distance', '16', 'rail d E start'), ('spacing_b', '44', 'Block 1 B1'), ('spacing_c', '21', 'Block 1 C'),
                ('thread_d', '3', 'Block 1 M nominal end 22.5'), ('thread_depth', '4.1', 'Block 1 M depth start -22.5'),
                ('lube_drop', '3.1', 'Block 1 H2 start'), ('lube_d', '2.9', 'Block 1 Gn nominal end'), ('central_length', '38.1', 'Block 1 L1'),
                ('block_length', '54.9', 'Block 1 L'), ('max_length', '55.5', 'Block 1 L Max'), ('nipple_length', '4.7', 'Block 1 G'),
                ('nipple_d', '4.1', 'Block 1 nipple width'), ('cap_side', '0', 'Block 1 end start width'), ('cap_top', '0', 'Block 1 end end top'),
                ('cap_bottom', '0', 'Block 1 end start bottom'), ('groove_r', '0.5', 'Block 1 side groove radius'),
                ('groove_depth', '0.1', 'Block 1 side groove depth, left side'), ('groove_z', '5.2', 'Block 1 side groove height'),
                ('groove_fitted', '0', 'Block 1 side groove count'), ('top_height', '15.9', 'Block 1 H'), ('bottom_height', '3.5', 'Block 1 H1'),
                ('plug_d', '6.15', 'bolt cap D at 15, -11.5'), ('plug_h', '1.2', 'bolt cap H at 15, 11.5'), ('mount_pairs', '0', 'Block 1 mounting hole count')):
            with self.subTest(parameter=name):
                self.assertIn(row, failed(check('MGW15C2R270Z0C', True, changed={name: value})))

    def test_groove_on_the_right_side_fails(self):
        for code in ('MGW9C1R170ZFC', 'MGW15H1R230Z1HM'):
            self.assertIn('Block 1 side groove depth, left side', failed(check(code, mirror_groove=True)))

    def test_through_thread_of_mgw3(self):
        self.assertIn('Block 1 M through start 0', failed(check('MGW3C1R100Z0CM', changed={'thread_depth': '1.3'})))

    def test_two_hole_blocks_and_missing_features_of_the_small_sizes(self):
        part = catalogue.parse('MGW2C1R100Z0CM')
        self.assertEqual((part.block['B'], part.block['Gn'], part.block['H2'], part.block['G']), (None,)*4)
        self.assertIn('Block 1 mounting hole count', failed(check(part.code, changed={'mount_pairs': '1', 'spacing_b': '4'})))
        self.assertIn('Block 1 lubrication start bore count', failed(check(part.code, changed={'lube_fitted': '1'})))
        self.assertIn('Block 1 seal lip count', failed(check(part.code, changed={'lip_fitted': '1'})))

    def test_sizes_without_their_own_view_borrow_nothing(self):
        for size in ('7', '12'):
            self.assertNotIn(size, mgw.DRAWN)
            row = next(c['params']['values'] for c in COMMANDS if c['command'] == 'config.row' and c['params']['name'] == size+'C')
            self.assertEqual([row['param:'+k] for k in ('cap_side', 'cap_top', 'cap_bottom', 'groove_fitted')], ['0']*4)

    def test_package(self):
        from runtime import recipe_static, recipe_units, rhai_static
        self.assertEqual(recipe_static.check(DESIGN), [])
        self.assertEqual(recipe_units.check(COMMANDS)[0], [])
        self.assertEqual(rhai_static.check((DESIGN/'generator.rhai').read_text()), [])
        names = [c['params']['name'] for c in COMMANDS if c['command'] == 'parameters.add']
        self.assertNotIn('g', names)
        self.assertLessEqual(len(names), 64)


class Proof(unittest.TestCase):
    def test_views(self):
        for size in mgw.RAILS:
            code = f"MGW{size}C1R110Z0C{'M' if size in ('2', '3') else ''}"
            view, rail = proof.drawing(code), mgw.RAILS[size]
            with self.subTest(size=size):
                self.assertEqual((view['page'], view['plane'], view['at']), (89+3-1, 'x', 0))
                self.assertEqual(view['size_mm'], (rail['WR'], rail['HR']))
                self.assertEqual(bool(view['borrowed_drawing']), size in ('7', '12'))
                left, top, right, bottom = view['clip']
                x0, y0, x1, y1 = view['rail']
                self.assertTrue(left < x0 < x1 < right and top < y0 < y1 < bottom)
                notes = proof.notes(code, {}, {'scale_x_vs_y': 1.0, 'stroke_mm': .2})
                self.assertIn('p.89 end view', notes[0])
                self.assertTrue(any(('groove on the left' in n) if size in ('9', '15') else ('GAP: the side groove' in n) for n in notes))


if __name__ == '__main__':
    unittest.main()

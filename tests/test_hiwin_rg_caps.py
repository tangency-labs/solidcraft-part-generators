"""RG end caps and the rail mounted from the bottom, evaluated from the recipes.

No geometry is built. The recipe's own boxes, cylinders and patterns are
evaluated for every configuration row and handed to the real checker as the
bodies, faces and edges that SolidCraft would list.
"""
import dataclasses
import csv
import json
import math
from pathlib import Path
import unittest
from unittest.mock import patch

from test_hiwin_rg_land import evaluate
from test_hiwin_rg_shape import FRONT, REAR, designs, feature
from tests.hiwin_rhai import read
from vendors.hiwin.rg.guideway.src import check
from vendors.hiwin.rg.guideway.src.catalogue import RAILS, NotModelled, cap_dims, holes_for, parse
from vendors.hiwin.rg.guideway.src.tables import block_configurations

ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/rg/guideway'
FITTING = ' grease fitting (appearance, approximate)'
# Printed on S17 p.171, table (6): size: (WR, HR, S, h, P, E, kg/m).
PAGE_171 = {'15': (15, 16.5, 'M5', 8, 30, 20, 1.86), '20': (20, 21, 'M6', 10, 30, 20, 2.76),
            '25': (23, 23.6, 'M6', 12, 30, 20, 3.36), '30': (28, 28, 'M8', 15, 40, 20, 4.82),
            '35': (34, 30.2, 'M8', 17, 40, 20, 6.48), '45': (45, 38, 'M12', 24, 52.5, 22.5, 10.83),
            '55': (53, 44, 'M14', 24, 60, 30, 15.15), '65': (63, 53, 'M20', 30, 75, 35, 21.24)}


def rows_of(path):
    with (ROOT/path).open(newline='') as stream:
        return list(csv.DictReader(stream))


def modeled():
    """(part, commands, parameter values, suppressed features) of every row the catalog dimensions."""
    for design, commands, name, env in designs():
        try:
            part = parse(name)
        except NotModelled:                 # a row kept for the special block E
            continue
        values = next(c['params']['values'] for c in commands
                      if c['command'] == 'config.row' and c['params']['name'] == name)
        yield part, commands, env, {k[9:] for k, v in values.items() if k.startswith('suppress:') and v}


def boxes(commands, env):
    """Boxes of the bodies made by solid.box: the steel bodies and the end caps."""
    bodies = []
    for c in commands:
        p = c['params']
        if c['command'] == 'solid.box' and p['operation'] == 'new':
            low = [evaluate(q, env) for q in p['corner']]
            size = [evaluate(p[k], env) for k in ('length', 'width', 'height')]
            bodies.append(dict(name=p['body_name'], bbox=dict(min=low, max=[a+b for a, b in zip(low, size)])))
    return bodies


def as_before(env):
    """The caps of version 0.1.3: the full W and H of the block."""
    return dict(env, cap_width=env['block_width'], cap_top=env['block_height'])


def cap_rows(part, commands, env):
    found = check.evaluate(part, dict(bodies=boxes(commands, env)), {}).rows
    return {r[1]: r[0] for r in found if ' end cap ' in r[1]}


def circle(x, y, z, radius):
    return dict(start=[x+radius, y, z], mid=[x-radius, y, z], end=[x+radius, y, z])


def rail_holes(commands, env, suppressed):
    """Cylinder faces and rims of the holes that the active row leaves in the rail."""
    faces, edges = [], []
    top = env['rail_height']

    def wall(x, y, low, high, radius):
        faces.append(dict(cylinder=dict(axis=[0, 0, 1], origin=[x, y, low], radius=radius)))
        edges.extend(circle(x, y, z, radius) for z in (low, high))
    for name, pattern in (('RailHoleSeed', 'Rail mounting pattern'), ('RailTapSeed', 'Rail tapped pattern')):
        seed, repeat = feature(commands, name), feature(commands, pattern)
        assert repeat['features'] == [name] and repeat['dir1'] == [1, 0, 0]
        assert (name in suppressed) == (pattern in suppressed)
        if name in suppressed:
            continue
        for i in range(round(evaluate(repeat['count1'], env))):
            step = i*evaluate(repeat['spacing1'], env)
            if name == 'RailHoleSeed':
                x, y = env['rail_end']+step, 0
                floor = top-evaluate(seed['cb_depth'], env)
                wall(x, y, 0, floor, evaluate(seed['diameter'], env)/2)
                wall(x, y, floor, top, evaluate(seed['cb_diameter'], env)/2)
            else:
                assert seed['axis'] == 'Z' and seed['operation'] == 'cut' and seed['targets'] == ['Rail']
                x, y, low = (evaluate(q, env) for q in seed['base'])
                wall(x+step, y, max(low, 0), low+evaluate(seed['height'], env), evaluate(seed['diameter'], env)/2)
    return faces, edges


def rail_rows(part, faces, edges, depth=None):
    r = part.rail
    box = dict(min=[0, -r['WR']/2, 0], max=[part.rail_length, r['WR']/2, r['HR']])
    found = check.evaluate(part, dict(bodies=[dict(name='Rail', bbox=box)]), {'Rail': faces}, depth,
                           edges={'Rail': edges}).rows
    return {x[1]: x[0] for x in found if x[1].startswith('rail ') and isinstance(x[0], bool)}


class EndCaps(unittest.TestCase):
    def test_width_and_height_of_the_size_35_drawings(self):
        width, top = cap_dims('35')
        # Points read on p.168 and p.166, each at the scale of its own page.
        for wide, high, scale in ((252.31-186.88, 385.54-341.04, 94.278/100), (273.20-202.17, 392.02-343.72, 1.0235)):
            self.assertAlmostEqual(width, wide/scale, delta=.05)
            self.assertAlmostEqual(top, high/scale, delta=.05)
        for row in rows_of('data/end-cap.csv'):
            self.assertEqual((row['source'], row['page'], row['status']), ('S17', '166, 168', 'measured'))
            self.assertGreater(float(row['uncertainty']), 0)

    def test_the_tables_print_one_cap_per_size(self):
        blocks = {(r['series'], r['size'], r['load']): r for r in rows_of('data/supplement.csv')}
        for (series, size, load), row in blocks.items():
            if series == 'RGW':
                continue
            other = blocks['RGW', size, load]
            here, there = (parse(f'{s}{size}{load}{m}').block for s, m in (('RGH', 'A'), ('RGW', 'C')))
            with self.subTest(size=size, load=load):
                self.assertEqual((here['L'], here['L1'], row['K2']), (there['L'], there['L1'], other['K2']))
                for key in ('H2', 'H3'):
                    self.assertAlmostEqual(here['H']-float(row[key]), there['H']-float(other[key]))
                width, top = cap_dims(size)
                self.assertLess(width, min(here['W'], there['W']))
                self.assertLess(top, min(here['H'], there['H']))
                self.assertGreater(top, RAILS[size]['HR']+.3)
                self.assertGreater(width, RAILS[size]['WR']+.6)

    def test_every_recipe_row_passes_and_the_old_caps_fail(self):
        seen = set()
        for part, commands, env, _ in modeled():
            if not part.block:
                continue
            with self.subTest(code=part.code):
                rows = cap_rows(part, commands, env)
                self.assertEqual(len(rows), 8*part.n_blocks)
                self.assertEqual({k for k, ok in rows.items() if ok is not True}, set())
                old = cap_rows(part, commands, as_before(env))
                self.assertEqual({k.split(' cap ')[1] for k, ok in old.items() if not ok},
                                 {'width', 'top above the rail base'})
                self.assertEqual(sum(not ok for ok in old.values()), 4*part.n_blocks)
            seen.add((part.series, part.size, part.load, part.dust))
        self.assertEqual(seen, {(p.series, p.size, p.load, p.dust) for p in map(parse, block_configurations())})

    def test_each_cap_dimension_is_measured(self):
        part, commands, env, _ = next(m for m in modeled() if m[0].code == 'RGW35CC')
        bodies = boxes(commands, env)
        for index, (axis, failing) in enumerate(((1, 'offset from the rail axis'), (2, 'top above the rail base'))):
            moved = json.loads(json.dumps(bodies))
            for body in moved:
                if body['name'].endswith(FRONT):
                    for end in ('min', 'max'):
                        body['bbox'][end][axis] += 1
            rows = {r[1]: r[0] for r in check.evaluate(part, dict(bodies=moved), {}).rows if ' end cap ' in r[1]}
            self.assertIs(rows['Block 1 front end cap '+failing], False)
            self.assertIs(rows['Block 1 rear end cap '+failing], True)
        rows = {r[1]: r[0] for r in check.evaluate(part, dict(bodies=[]), {}).rows if ' end cap ' in r[1]}
        self.assertEqual(set(rows.values()), {False})

    def test_ports_and_fittings_lie_on_the_cap(self):
        ports = 0
        for part, commands, env, _ in modeled():
            caps = {b['name']: b['bbox'] for b in boxes(commands, env)}
            for c in commands:
                p = c['params']
                if c['command'] != 'solid.cylinder' or 'Block' not in p['name']:
                    continue
                base = [evaluate(q, env) for q in p['base']]
                length, radius = evaluate(p['height'], env), evaluate(p['diameter'], env)/2
                box = caps[p['name'].removesuffix(FITTING)+FRONT if p['name'].endswith(FITTING) else p['targets'][0]]
                with self.subTest(code=part.code, name=p['name']):
                    if ' top port ' in p['name']:
                        self.assertAlmostEqual(base[2]+length, box['max'][2])
                        across = (0, 1)
                    elif ' side port ' in p['name']:
                        self.assertAlmostEqual(base[1], box['min'][1])
                        across = (0, 2)
                    else:
                        self.assertAlmostEqual(base[0]+length, box['min'][0])
                        across = (1, 2)
                    for axis in across:
                        self.assertGreater(base[axis]-radius, box['min'][axis])
                        self.assertLess(base[axis]+radius, box['max'][axis])
                    ports += 1
        self.assertGreater(ports, 600)

    def test_the_cap_reaches_as_far_as_L(self):
        for part, commands, env, _ in modeled():
            if part.block:
                bodies = {b['name']: b['bbox'] for b in boxes(commands, env)}
                span = bodies['Block 1'+REAR]['max'][0]-bodies['Block 1'+FRONT]['min'][0]
                self.assertAlmostEqual(span, part.block['L'], msg=part.code)


class BottomRail(unittest.TestCase):
    def tapped(self):
        return [m for m in modeled() if m[0].rail_mount == 'T']

    def test_page_171(self):
        rows = {r['size']: r for r in rows_of('data/rails-bottom.csv')}
        self.assertEqual(set(rows), set(PAGE_171))
        for size, printed in PAGE_171.items():
            row, rail = rows[size], RAILS[size]
            self.assertEqual((float(row['WR']), float(row['HR']), row['S'], float(row['hT']), float(row['P']),
                              float(row['Es']), float(row['rail_kg_m'])), printed)
            self.assertEqual((rail['WR'], rail['HR'], rail['S'], rail['hT'], rail['P'], rail['Es']), printed[:6])
            self.assertEqual(rail['tap'], float(printed[2][1:]))
            self.assertEqual((row['source'], row['page'], row['status']), ('S17', 'p.171 table (6)', 'labelled'))

    def test_hole_opens_in_the_flat_middle_of_the_base(self):
        """The drawn relief of the base starts 6 mm from the axis at size 35, outside every thread."""
        for rail in RAILS.values():
            self.assertLess(rail['tap']/2, 6/34*rail['WR'])
            self.assertLess(rail['hT'], rail['HR'])

    def test_reader_and_checker_agree_on_every_code(self):
        codes = [f'RGR{size}T{length}' for size in RAILS for length in ('100', '1000', '3982.5', '4000')]
        codes += [f'{stem}{n}T{length}ZAP' for stem in ('RGH25CA', 'RGW45CC', 'RGH65HA', 'RGW15CC')
                  for n in (1, 2, 3, 4) for length in ('1500', '3999.5')]
        for code in codes+['RGR35T1000H+RC', 'RGW35CC2T1000ZAPII+KK/E2+RC']:
            with self.subTest(code=code):
                part = parse(code)
                self.assertEqual(part.rail_mount, 'T')
                answer, refusal = read(ROOT, code)
                self.assertIsNone(refusal)
                values = {k: float(v) for k, v in answer['parameters'].items()}
                self.assertEqual((values['rail_tap'], values['rail_tap_depth']), (part.rail['tap'], part.rail['hT']))
                self.assertEqual((values['rail_length'], values['rail_holes']), (part.rail_length, part.holes))
                self.assertAlmostEqual(values['rail_end'], part.end_distance)
                self.assertEqual(parse(answer['configuration']).rail_mount, 'T')
                if code == 'RGR65T100':              # too short for two whole counterbores from the top
                    continue
                top = read(ROOT, code.replace('T', 'R', 1))[0]
                self.assertEqual(parse(top['configuration']).rail_mount, 'R')

    def test_rules_of_the_top_mounted_rail_still_apply(self):
        for code in ('RGR20T60', 'RGR20T4500', 'RGR20T640E', 'RGR20T640SP', 'RGR20T640+ZZ', 'RGH25CA1T640ZAPI',
                     'RGH25CA5T2000', 'RGH25CA4T400', 'RGH25CA0T640', 'RGR20B640'):
            with self.subTest(code=code):
                with self.assertRaises(ValueError):
                    parse(code)
                self.assertIsNone(read(ROOT, code)[0])

    def test_reader_names_the_code_it_was_given(self):
        source = (ROOT/'parametric/rg-rail-0/generator.rhai').read_text()
        self.assertIn('let mounting = row.sub_string(5, 1);', source)
        self.assertIn('rail_code = prefix + mounting;', source)

    def test_every_recipe_row_builds_its_own_rail_holes(self):
        mounts = {'R': 0, 'T': 0}
        for part, commands, env, suppressed in modeled():
            if part.kind == 'block':
                continue
            with self.subTest(code=part.code):
                # a row keeps the holes it was released with, also where a new part gets one hole fewer
                count, end = holes_for(part.rail_length, part.rail['P'], part.rail['Es'])
                part = dataclasses.replace(part, holes=count, end_distance=end)
                faces, edges = rail_holes(commands, env, suppressed)
                rows = rail_rows(part, faces, edges, part.rail['h'])
                self.assertEqual({k for k, ok in rows.items() if not ok}, set())
                depths = [k for k in rows if k.endswith('thread depth h from the base')]
                self.assertEqual(len(depths), part.holes if part.rail_mount == 'T' else 0)
                mounts[part.rail_mount] += 1
        self.assertEqual(mounts['T'], 5)
        self.assertGreater(mounts['R'], 20)

    def test_wrong_holes_fail(self):
        for part, commands, env, suppressed in self.tapped():
            def failed(change=None, **new):
                faces, edges = rail_holes(commands, dict(env, **new), suppressed)
                if change:
                    faces, edges = change(faces, edges)
                return {k.split(' ', 3)[-1] if k.startswith('rail S ') else k
                        for k, ok in rail_rows(part, faces, edges, part.rail['h']).items() if not ok}
            depth = {'thread depth h from the base'}
            with self.subTest(code=part.code):
                self.assertEqual(failed(), set())
                self.assertEqual(failed(rail_tap_depth=env['rail_tap_depth']-1), depth)
                self.assertEqual(failed(rail_tap=env['rail_tap']+1), {'diameter'})

                def upside_down(faces, edges):
                    height = env['rail_height']
                    return faces, [{k: [q[0], q[1], height-q[2]] for k, q in e.items()} for e in edges]
                self.assertEqual(failed(upside_down), depth)      # drilled from the top instead
                self.assertEqual(failed(lambda faces, edges: (faces, [])), depth)

                def through(faces, edges):
                    return faces, [e if e['start'][2] == 0 else
                                   {k: [q[0], q[1], env['rail_height']] for k, q in e.items()} for e in edges]
                self.assertEqual(failed(through), depth)
                other = rail_holes(commands, env, {'RailTapSeed', 'Rail tapped pattern'})
                self.assertIn('rail cylindrical walls', failed(lambda *_: other))      # counterbored holes of R

    def test_checker_asks_for_the_edges_of_the_rail(self):
        for code in ('RGR25T640', 'RGH25CA1T640ZAP', 'RGW35CC2T1000ZAP'):
            part = parse(code)
            commands, env, suppressed = next(m[1:] for m in self.tapped() if m[0].code == code)
            faces, edges = rail_holes(commands, env, suppressed)
            asked = []

            def measure(design, wanted, out, name):
                asked.extend(wanted)
                replies = []
                for c in wanted:
                    body = c['params'].get('body')
                    replies.append(dict(faces=faces if body == 'Rail' else []) if c['command'] == 'model.faces' else
                                   dict(edges=edges if body == 'Rail' else []) if c['command'] == 'model.edges' else
                                   dict(distance_mm=part.block['M_depth']) if c['params'].get('items') else
                                   dict(bodies=[dict(name='Rail', bbox=dict(
                                       min=[0, -part.rail['WR']/2, 0],
                                       max=[part.rail_length, part.rail['WR']/2, part.rail['HR']]))]))
                return replies
            with self.subTest(code=code), patch.object(check, 'run_measure', side_effect=measure):
                rows = {r[1]: r[0] for r in check.check(part, None, None).rows}
                self.assertEqual(asked.count({'command': 'model.edges', 'params': {'body': 'Rail'}}), 1)
                depths = [ok for k, ok in rows.items() if k.endswith('thread depth h from the base')]
                self.assertEqual(depths, [True]*part.holes)
                if part.series == 'RGH':
                    bores = [ok for k, ok in rows.items() if k.endswith('nominal bore depth')]
                    self.assertEqual(bores, [True]*6)
                self.assertFalse(any(k.startswith('rail mounting bolt') or k == 'rail h counterbore depth' for k in rows))

    def test_printed_mass_of_the_bottom_rail_is_disclosed(self):
        from vendors.hiwin.rg.guideway.src import proof
        for size, printed in PAGE_171.items():
            rows = check.evaluate(parse(f'RGR{size}T1000'), dict(bodies=[]), {}).rows
            mass = next(r for r in rows if r[1].startswith('RGR rail_kg_m'))
            self.assertEqual((float(mass[2]), mass[5]), (float(f'{printed[6]:.4g}'), 'S17 p.171 table (6)'))
            self.assertIn(f'printed {printed[6]:g} kg/m (S17 p.171', proof.mass_notes(f'RGR{size}T1000')[0])


if __name__ == '__main__':
    unittest.main()

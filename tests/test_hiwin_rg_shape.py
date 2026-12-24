"""Rail base width, channel clearance and RGW underside, evaluated from the recipes.

No geometry is built: the sketches are evaluated for every configuration row
and turned into the faces and edges that SolidCraft would list, and the real
checker reads those.
"""
import copy
import csv
import json
import math
from pathlib import Path
import unittest

from test_hiwin_rg_land import evaluate
from vendors.hiwin.rg.guideway.src import check
from vendors.hiwin.rg.guideway.src.catalogue import RAILS, NotModelled, parse

ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/rg/guideway'
FRONT, REAR = ' front end envelope (appearance, approximate)', ' rear end envelope (appearance, approximate)'
# Right half of the outline of version 0.1.1, scaled to the end seal, per WR and HR.
OLD_RAIL = [(0.446663552, 0.046021960), (0.446663552, 0.243916388), (0.5, 0.217536852), (0.5, 0.280464471),
            (0.342388319, 0.464270850), (0.342388319, 0.636142060), (0.5, 0.820017307), (0.5, 0.920591908),
            (0.431972091, 1.0)]


def designs(prefix='rg-'):
    """(design, commands, row name, parameter values) for every configuration row."""
    for path in sorted((ROOT/'parametric').glob(prefix+'*/*.recipe.json')):
        commands = json.loads(path.read_text())['commands']
        for row in (c['params'] for c in commands if c['command'] == 'config.row'):
            given = {k[6:]: float(v) for k, v in row['values'].items() if k.startswith('param:')}
            env = {}
            for c in commands:
                if c['command'] == 'parameters.add':
                    p = c['params']
                    env[p['name']] = given.get(p['name'], None)
                    if env[p['name']] is None:
                        env[p['name']] = evaluate(p['expression'], env)
            yield path.parent.name, commands, row['name'], env


def sketch(commands, name, env):
    """The point lists of one sketch: each line command, and each arc as its through point."""
    start = next(i for i, c in enumerate(commands) if c['command'] == 'sketch.create' and c['params'].get('name') == name)
    found = []
    for c in commands[start+1:]:
        if c['command'] == 'sketch.finish':
            return found
        points = c['params'].get('points') or [c['params']['through']]
        found.append([tuple(evaluate(q, env) for q in p) for p in points])


def feature(commands, name):
    return next(c['params'] for c in commands if c['command'].startswith('solid.') and c['params'].get('name') == name)


def walls(points, solid, floor=-math.inf):
    """Planar faces of a closed (y, z) outline along the rail; solid or cut out of a solid."""
    area = sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(points, points[1:]+points[:1]))
    turn = (1 if area > 0 else -1)*(1 if solid else -1)
    faces = []
    for a, b in zip(points, points[1:]+points[:1]):
        if max(a[1], b[1]) <= floor:
            continue
        a, b = ((p if p[1] >= floor else (p[0]+(q[0]-p[0])*(floor-p[1])/(q[1]-p[1]), floor)) for p, q in ((a, b), (b, a)))
        dy, dz = b[0]-a[0], b[1]-a[1]
        size = math.hypot(dy, dz)
        faces.append(dict(plane_normal=[0, turn*dz/size, -turn*dy/size], centroid=[0, (a[0]+b[0])/2, (a[1]+b[1])/2]))
    return faces


def evidence(commands, env, center=0.0):
    """Faces and edges of Rail and Block 1 as the recipe defines them, and the block's box."""
    faces = {}
    names = {c['params'].get('name') for c in commands}
    if 'Rail measured section' in names:
        faces['Rail'] = walls(sketch(commands, 'Rail measured section', env)[0], True)
    if 'Block 1' not in names:
        return faces, [], None
    low, high, w = env['block_bottom'], env['block_height'], env['block_width']
    for body, cut in (('Block 1', ' rail channel'), ('Block 1'+FRONT, ' rail clearance'), ('Block 1'+REAR, ' rail clearance')):
        faces[body] = walls(sketch(commands, body+cut+' drawn clearance', env)[0], False, low)
    steel, edges = faces['Block 1'], []
    lower, step = w/2-env['side_in'], high-env['side_t']
    box = dict(min=[center-env['body_length']/2, -w/2, low], max=[center+env['body_length']/2, w/2, high])
    for side, word in ((-1, 'left'), (1, 'right')):
        steel += [dict(plane_normal=[0, side, 0], centroid=[center, side*w/2, (step+high)/2]),
                  # seen from the nipple end (-X) only the left wall (+Y) steps in below T
                  dict(plane_normal=[0, side, 0], centroid=[center, side*(lower if side > 0 else w/2), (low+step)/2]),
                  *([dict(plane_normal=[0, 0, -1], centroid=[center, (lower+w/2)/2, step])] if side > 0 else []),
                  dict(plane_normal=[0, 0, -1], centroid=[center, side*(env['rail_width']+w)/4, low])]
        slope = sketch(commands, f'Block 1 {word} flange underside drawn slope', env)[0]
        cut = [f for f in walls(slope, False) if abs(f['plane_normal'][1]) > .1 and abs(f['plane_normal'][2]) > .1][0]
        n, q = cut['plane_normal'], cut['centroid']
        if n[1]*side*(lower if side > 0 else w/2)+n[2]*low > n[1]*q[1]+n[2]*q[2]:     # the plane cuts the block's lower corner
            steel.append(cut)
    radius = env['thread_d']/2

    def arc(z, start, middle, end):
        edges.append(dict(start=[*start, z], mid=[*middle, z], end=[*end, z]))
    for x in (center-env['hole_c']/2, center+env['hole_c']/2):
        for y in (-env['hole_b']/2, env['hole_b']/2):
            steel.append(dict(cylinder=dict(axis=[0, 0, 1], radius=radius, origin=[x, y, high])))
            for z in (high, env['pocket_roof']) if env['flange_in'] else ():
                arc(z, (x+radius, y), (x-radius, y), (x+radius, y))
    for x in (center-env['hole_axis']/2, center+env['hole_axis']/2):
        steel.append(dict(cylinder=dict(axis=[0, 0, 1], radius=radius, origin=[x, 0, high])))
    roof = env['pocket_roof']
    loops = sketch(commands, 'Block 1 bolt head pockets outline', env)
    for (a, b, c, d), (through,) in zip(loops[::2], loops[1::2]):
        if roof <= low:
            continue                                           # RGH: the cut stays below the block
        side = 1 if a[1] > 0 else -1
        x, r = (a[0]+d[0])/2, abs(d[0]-a[0])/2
        outer = side*min(abs(b[1]), lower if side > 0 else w/2)
        steel += [dict(plane_normal=[0, 0, -1], centroid=[x, (a[1]+outer)/2, roof]),
                  dict(cylinder=dict(axis=[0, 0, 1], radius=r, origin=[x, a[1], roof]))]
        arc(roof, d, through, a)
        for p, q in ((a, (a[0], outer)), ((a[0], outer), (d[0], outer)), ((d[0], outer), d)):
            edges.append(dict(start=[*p, roof], mid=[(p[0]+q[0])/2, (p[1]+q[1])/2, roof], end=[*q, roof]))
        corner = w/2-env['flange_in']                          # the slope meets the underside here
        reach = abs(a[1])-corner
        if abs(reach) < r:
            half = math.sqrt(r*r-reach*reach)
            arc(low, (x+half, side*corner), through, (x-half, side*corner))
    return faces, edges, box


def shape_rows(part, commands, env, center=0.0, change=lambda faces, edges: None):
    faces, edges, box = evidence(commands, env, center)
    change(faces, edges)
    bodies = [dict(name='Block 1', bbox=box)] if box else []
    measurement = dict(bodies=bodies)
    depths = check.mounting_rim_depths(part, measurement, faces, {'Block 1': edges}) if box else ()
    rows = check.evaluate(part, measurement, faces, mounting_depths=depths, edges={'Block 1': edges}).rows
    words = ('WR at the rail base', 'channel clearance', ' pocket ', 'underside slope', 'mounting hole count')
    if part.series == 'RGW':
        words += (' M nominal diameter', ' center X', ' center Y', 'nominal bore depth')
    return {r[1]: r[0] for r in rows if not r[1].startswith('rail ') and any(word in r[1] for word in words)}


def distance(p, a, b):
    length = (b[0]-a[0])**2+(b[1]-a[1])**2
    t = max(0, min(1, ((p[0]-a[0])*(b[0]-a[0])+(p[1]-a[1])*(b[1]-a[1]))/length))
    return math.dist(p, (a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1])))


def inside(p, points):
    odd = False
    for a, b in zip(points, points[1:]+points[:1]):
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < a[0]+(p[1]-a[1])*(b[0]-a[0])/(b[1]-a[1]):
            odd = not odd
    return odd


class RailOutline(unittest.TestCase):
    def test_base_and_head_are_WR_wide_in_every_recipe_row(self):
        seen = set()
        for design, commands, name, env in designs():
            if design == 'rg-block-1':
                continue
            points = sketch(commands, 'Rail measured section', env)[0]
            with self.subTest(design=design, row=name):
                width = env['rail_width']
                self.assertAlmostEqual(check.side_wall_width(walls(points, True)), width, 9)
                vertical = [(a, b) for a, b in zip(points, points[1:]) if abs(a[0]-b[0]) < 1e-9 and a[0] > 0]
                self.assertAlmostEqual(vertical[-1][0][0], width/2)
                # The base side face covers the mounting edge up to a quarter of HR.
                self.assertLess(vertical[0][0][1], .06*env['rail_height'])
                self.assertGreater(vertical[0][1][1], .25*env['rail_height'])
                seen.add(width)
        self.assertEqual(seen, {r['WR'] for r in RAILS.values()})

    def test_outline_scaled_to_the_end_seal_fails(self):
        for size, rail in RAILS.items():
            right = [(u*rail['WR'], w*rail['HR']) for u, w in OLD_RAIL]
            old = walls(right+[(-u, w) for u, w in reversed(right)], True)
            self.assertAlmostEqual(check.side_wall_width(old), .893327*rail['WR'], 3)
            rows = check.evaluate(parse(f'RGR{size}R1020'), dict(bodies=[]), dict(Rail=old)).rows
            self.assertIs(next(r[0] for r in rows if r[1] == 'WR at the rail base'), False)

    def test_missing_side_face_gives_no_width(self):
        _, commands, _, env = next(designs('rg-rail-0'))
        faces = walls(sketch(commands, 'Rail measured section', env)[0], True)
        self.assertIsNone(check.side_wall_width([f for f in faces if f['centroid'][1] > 0]))
        self.assertIsNone(check.side_wall_width([]))


class Clearance(unittest.TestCase):
    def test_channel_never_touches_the_rail(self):
        """Exact distance between both outlines, for the steel and both end pieces."""
        sizes = set()
        for design, commands, name, env in designs('rg-set-'):
            rail = sketch(commands, 'Rail measured section', env)[0]
            blocks = [c['params']['name'] for c in commands if c['command'] == 'sketch.create'
                      and c['params'].get('name', '').endswith('drawn clearance')]
            self.assertEqual(len(blocks), 3*(1 if design == 'rg-set-1' else int(design[-1])))
            sizes.add(env['rail_width'])
            for block in {tuple(sketch(commands, b, env)[0]) for b in blocks}:
                channel = list(block)
                walls_ = list(zip(channel, channel[1:]))        # the last side is the open bottom
                with self.subTest(design=design, row=name):
                    self.assertTrue(all(inside(p, channel) for p in rail if p[1] > 0))
                    gaps = [distance(p, a, b) for p in rail for a, b in walls_]
                    gaps += [distance(p, a, b) for p in channel[1:-1] for a, b in zip(rail, rail[1:]+rail[:1])]
                    self.assertGreaterEqual(min(gaps), .3-1e-6)
        self.assertEqual(sizes, {r['WR'] for r in RAILS.values()})

    def test_blocks_and_fittings_never_overlap_along_the_rail(self):
        for design, commands, name, env in designs('rg-set-'):
            spans = []
            for c in commands:
                p = c['params']
                if c['command'] == 'solid.box' and p['operation'] == 'new':
                    start, size = evaluate(p['corner'][0], env), evaluate(p['length'], env)
                elif c['command'] == 'solid.cylinder' and p['operation'] == 'new':
                    start, size = evaluate(p['base'][0], env), evaluate(p['height'], env)
                else:
                    continue
                spans.append((start, start+size))
            spans.sort()
            with self.subTest(design=design, row=name):
                self.assertEqual(len(spans), 4*int(design[-1]))
                self.assertGreaterEqual(spans[0][0], 0)
                self.assertLessEqual(spans[-1][1], env['rail_length'])
                for (_, end), (start, _) in zip(spans, spans[1:]):
                    self.assertGreaterEqual(start, end-1e-9)

    def test_checker_reports_an_overlap(self):
        _, commands, _, env = next(designs('rg-set-1'))
        faces, _, _ = evidence(commands, env)
        gap = check.channel_clearance(faces['Rail'], faces['Block 1'])
        self.assertAlmostEqual(gap, .3, 9)
        for axis, move in ((1, .5), (1, -.5), (2, -.5)):
            moved = copy.deepcopy(faces['Block 1'])
            for face in moved:
                if 'centroid' in face:
                    face['centroid'][axis] += move
            self.assertLess(check.channel_clearance(faces['Rail'], moved), 0)
        self.assertIsNone(check.channel_clearance([], faces['Block 1']))
        self.assertIsNone(check.channel_clearance(faces['Rail'], []))


class Underside(unittest.TestCase):
    def blocks(self):
        for design, commands, name, env in designs('rg-[bs]'):
            try:
                part = parse(name)
            except NotModelled:                                # the catalog does not dimension block E
                continue
            center = 0.0 if part.kind == 'block' else env['rail_length']/2
            if part.n_blocks == 1:
                yield part, commands, env, center

    def test_every_block_passes_its_own_shape_rows(self):
        flanged = 0
        for part, commands, env, center in self.blocks():
            with self.subTest(code=part.code):
                rows = shape_rows(part, commands, env, center)
                self.assertEqual({k for k, ok in rows.items() if ok is not True}, set())
                pockets = [k for k in rows if ' pocket ' in k]
                self.assertEqual(len(pockets), 20 if part.series == 'RGW' else 0)
                flanged += part.series == 'RGW'
        self.assertGreater(flanged, 50)

    def test_pockets_stay_in_the_steel_and_clear_of_the_channel(self):
        for part, commands, env, center in self.blocks():
            loops = sketch(commands, 'Block 1 bolt head pockets outline', env)
            height = evaluate(feature(commands, 'Block 1 bolt head pockets')['distance'], env)
            with self.subTest(code=part.code):
                self.assertGreater(height, 0)
                if part.series == 'RGH':
                    self.assertLess(env['pocket_roof'], env['block_bottom'])
                    slope = sketch(commands, 'Block 1 right flange underside drawn slope', env)[0]
                    self.assertGreater(slope[2][0]-(slope[2][1]-env['block_bottom']), env['block_width']/2)
                    continue
                self.assertAlmostEqual(env['pocket_roof'], part.block['H']-part.block['M_depth'])
                self.assertGreater(env['pocket_d'], env['thread_d'])
                self.assertGreater(part.block['H']-env['side_t'], env['pocket_roof'])
                for (a, b, c, d), (through,) in zip(loops[::2], loops[1::2]):
                    self.assertAlmostEqual(d[0]-a[0], env['pocket_d'])
                    self.assertLess(max(abs(a[0]-center), abs(d[0]-center)), env['body_length']/2)
                    self.assertGreater(abs(through[1]), env['rail_width']/2+.3)
                    self.assertGreater(abs(b[1]), env['block_width']/2)

    def test_land_along_the_whole_body_fails(self):
        """The underside of version 0.1.1: one flat land at H-T1 per side, then a steep slope."""
        part, commands, env, center = next(b for b in self.blocks() if b[0].series == 'RGW')

        def land(faces, edges):
            steel = faces['Block 1']
            roof, low, w = env['pocket_roof'], env['block_bottom'], env['block_width']
            keep = [f for f in steel if not (
                f.get('plane_normal') and abs(f['plane_normal'][2]) > .5 and abs(f['centroid'][1]) > w/3
                and f['centroid'][2] <= roof)
                and not (f.get('cylinder') and f['cylinder']['radius'] > env['thread_d']/2)]
            half = env['body_length']/2
            edges[:] = [e for e in edges if e['start'][2] > low and math.dist(e['start'], e['end']) < 1e-9]
            for side in (-1, 1):
                a, b = side*(w/2-env['flange_in']), side*(w/2-(env['side_in'] if side > 0 else 0))
                rise, size = roof-low, math.hypot(roof-low, env['flange_in'])
                keep += [dict(plane_normal=[0, 0, -1], centroid=[center, (a+b)/2, roof]),
                         dict(plane_normal=[0, side*rise/size, -env['flange_in']/size],
                              centroid=[center, a-side*env['flange_in']/2, (roof+low)/2])]
                ring = [(center-half, a), (center+half, a), (center+half, b), (center-half, b)]
                for p, q in zip(ring, ring[1:]+ring[:1]):
                    edges.append(dict(start=[*p, roof], mid=[(p[0]+q[0])/2, (p[1]+q[1])/2, roof], end=[*q, roof]))
            steel[:] = keep
        rows = shape_rows(part, commands, env, center, land)
        shape = {k: ok for k, ok in rows.items() if ' pocket ' in k or 'slope' in k}
        self.assertEqual(len(shape), 22)
        self.assertEqual({k for k, ok in shape.items() if ok}, set())

    def test_each_pocket_dimension_is_measured(self):
        part, commands, env, center = next(b for b in self.blocks() if b[0].series == 'RGW')
        base = shape_rows(part, commands, env, center)

        def failed(**new):
            rows = shape_rows(part, commands, dict(env, **new), center)
            return {k.split(' ', 4)[-1] if ' pocket ' in k or ' hole ' in k else k for k, ok in base.items() if ok and not rows[k]}
        self.assertEqual(failed(pocket_roof=env['pocket_roof']-.5), {'roof depth T1', 'nominal bore depth'})
        self.assertEqual(failed(pocket_d=env['pocket_d']*1.2), {'width along the rail', 'reach past the bore axis'})
        self.assertIn('Block 1 left 45 degree underside slope, depth at full width', failed(flange_in=env['flange_in']*1.1))

        def closed(faces, edges):
            for edge in edges:
                for key in ('start', 'mid', 'end'):
                    side = 1 if edge[key][1] > 0 else -1
                    edge[key][1] = side*min(abs(edge[key][1]), env['block_width']/2-1.5)
        rows = shape_rows(part, commands, env, center, closed)
        self.assertEqual({k.split(' ', 4)[-1] for k, ok in rows.items() if not ok}, {'opens through the side face'})

        def floor(faces, edges):
            edges[:] = [e for e in edges if e['start'][2] > env['block_bottom']]
        rows = shape_rows(part, commands, env, center, floor)
        self.assertEqual({k.split(' ', 4)[-1] for k, ok in rows.items() if not ok}, {'opens through the underside'})


class MeasuredData(unittest.TestCase):
    def test_underside_rows_are_cited_measurements(self):
        with (ROOT/'data/underside.csv').open() as stream:
            rows = {r['name']: r for r in csv.DictReader(stream)}
        self.assertEqual(set(rows), {'slope_run_per_width', 'pocket_width_per_thread'})
        for row in rows.values():
            self.assertEqual((row['source'], row['page'], row['status']), ('S17', '168', 'measured'))
            self.assertGreater(float(row['uncertainty']), 0)


if __name__ == '__main__':
    unittest.main()

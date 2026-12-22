"""Offline QH checks: the recipe's geometry for every code, the configuration
rows, the reader's names and the independent checker on ideal geometry.

SolidCraft is not run here. `params` mirrors the Rhai reader's formulas so that
the recipe's expressions can be evaluated; CI proves the reader itself.
"""
from runtime.preview_fit import PREVIEW_BYTE_LIMIT
import ast
from functools import lru_cache
import csv
import importlib.util
import json
import math
from pathlib import Path
import re
import sys
import tomllib
import types
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/hiwin/qh/guideway'
DESIGN = GEN / 'parametric/qh-guideway'
sys.path.insert(0, str(ROOT))
from tests.shape_revision import at
PACKAGE = '_qh_recipe_test'
pkg = types.ModuleType(PACKAGE)
pkg.__path__ = [str(GEN / 'src')]
sys.modules[PACKAGE] = pkg


def load(name):
    spec = importlib.util.spec_from_file_location(PACKAGE+'.'+name, GEN/'src'/f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


catalogue = load('catalogue')
guideway = load('guideway')
check = load('check')
tables = load('tables')
proof = load('proof')

# The newest shape; tests/test_hiwin_qh_shape_revision.py holds the released one.
COMMANDS = at(json.loads((DESIGN/'qh-guideway.recipe.json').read_text())['commands'], 2)
CODES = [line.strip() for line in (GEN/'codes.txt').read_text().splitlines()
         if line.strip() and not line.startswith('#')]
VALID = [c for c in CODES if not c.startswith('!')]
DRAWN = guideway.DRAWN


def params(part):
    """The values generator.rhai sets, for a parsed code."""
    size = part.size
    rail = catalogue.RAILS[size]
    key = part.block or f'QHH{size}CA'
    row = {k: (None if v == 'NONE' else v) for k, v in catalogue.BLOCKS[key].items()}
    f = lambda label: float(row[label])
    width, height = f('W'), f('H')
    p = dict(relief_extension=1, rail_w=float(rail['WR']), rail_h=float(rail['HR']), bore_d=float(rail['d']),
             cb_d=float(rail['D']), cb_h=float(rail['h']), pitch=float(rail['P']),
             end_dist=float(rail['E']), block_w=width, block_h=height, h1=f('H1'), l1=f('L1'),
             t_step=f('T'), hole_b=f('B'), hole_c=f('C'), k1=f('K1'), k2=f('K2'), g_len=f('G'),
             nipple_z=height-f('H2'), side_z=height-f('H3'),
             seal_t=float(guideway.SEALS[size]['end_seal_t']),
             port_d=float(catalogue.read('lubrication.csv')[size]['o_ring_d']),
             port_depth=DRAWN['port_depth'], side_d=DRAWN['side_port_d'],
             nipple_d=DRAWN['nipple_ratio']*float(rail['WR']))
    if part.kind != 'block':
        p.update(rail_length=part.length, hole_count=part.holes)
    else:
        p.update(rail_length=640, hole_count=11)
    if key.startswith('QHH'):
        inset = DRAWN['notch_h']*width
        p.update(notch_in=inset, cap_half=width/2-DRAWN['cap_inset_h']*width,
                 cap_top=height-DRAWN['cap_drop_h']*height, flange_t=f('T')+1,
                 body_top=width/2-inset-.5, body_bot=width/2-inset-1,
                 hole_d=f('nominal_hole'), hole_depth=f('thread_depth'),
                 pocket_d=f('nominal_hole')+1, pocket_h=f('T'), hole_ext=0)
    else:
        inset = DRAWN['notch_w']*width
        hole, flange = f('nominal_hole'), f('T1')
        top = min(DRAWN['body_top_w']*width/2, f('B')/2-hole/2-.5)
        bottom = min(DRAWN['body_bot_w']*width/2, top-.1)
        depth = flange if key[6] == 'A' else f('T2')
        p.update(notch_in=inset, cap_half=DRAWN['cap_ratio_w']*width/2,
                 cap_top=height-DRAWN['cap_drop_w']*height, flange_t=flange, body_top=top,
                 body_bot=bottom, hole_d=hole, hole_depth=depth,
                 pocket_d=min(DRAWN['pocket_ratio']*hole, 2*(f('B1')-inset-.5)),
                 pocket_h=depth, hole_ext=1)
    p['l_over'] = part.overall or float(catalogue.BLOCKS[key]['L'])
    p.update({f'xc{i+1}': x for i, x in enumerate(part.centers)})
    for i in range(1, 5):
        p.setdefault(f'xc{i}', 60+110*(i-1))
    return p


@lru_cache(maxsize=1024)
def expression(expr):
    return ast.parse(expr, mode='eval').body


def value(expr, p):
    """Evaluate a recipe expression: numbers, parameter names and + - * /."""
    if isinstance(expr, (int, float)):
        return float(expr)

    def walk(node):
        if isinstance(node, ast.Constant):
            return float(node.value)
        if isinstance(node, ast.Name):
            return float(p[node.id])
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -walk(node.operand)
        ops = {ast.Add: lambda a, b: a+b, ast.Sub: lambda a, b: a-b,
               ast.Mult: lambda a, b: a*b, ast.Div: lambda a, b: a/b}
        return ops[type(node.op)](walk(node.left), walk(node.right))

    return walk(expression(expr))


def rows():
    return {c['params']['name']: c['params']['values'] for c in COMMANDS
            if c['command'] == 'config.row'}


def features(configuration):
    values = rows()[configuration]
    return {k.removeprefix('suppress:') for k, v in values.items() if not v}


def loops(p):
    return _loops(tuple(sorted(p.items())))


@lru_cache(maxsize=512)
def _loops(items):
    """sketch name -> closed point loops in sketch coordinates (arcs through their mid point)."""
    p = dict(items)
    result, ends, points, name = {}, {}, [], None
    counts = {}

    def resolve(q):
        if isinstance(q, str):
            return ends[q]
        return (value(q[0], p), value(q[1], p))

    for c in COMMANDS:
        kind, q = c['command'], c['params']
        if kind == 'sketch.create':
            name, ends, points, counts = q['name'], {}, [], {'l': 0, 'a': 0}
            result[name] = []
        elif kind == 'sketch.line':
            path = [resolve(x) for x in q['points']]
            for a, b in zip(path, path[1:]+(path[:1] if q.get('closed') else [])):
                counts['l'] += 1
                ends[f"l{counts['l']}.start"], ends[f"l{counts['l']}.end"] = a, b
            if q.get('closed'):
                result[name].append(path)
            else:
                points += path if not points else path[1:]
        elif kind == 'sketch.arc.three_point':
            counts['a'] += 1
            start, mid, end = resolve(q['start']), resolve(q['through']), resolve(q['end'])
            ends[f"a{counts['a']}.start"], ends[f"a{counts['a']}.end"] = start, end
            points += [mid, end]
        elif kind == 'sketch.finish' and points:
            if math.dist(points[0], points[-1]) < 1e-9:
                points = points[:-1]
            result[name].append(points)
    return result


def edges(loop):
    return list(zip(loop, loop[1:]+loop[:1]))


def crosses(a, b, c, d):
    def side(p, q, r):
        return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    return side(a, b, c)*side(a, b, d) < -1e-12 and side(c, d, a)*side(c, d, b) < -1e-12


def self_intersects(loop):
    e = edges(loop)
    return any(crosses(*e[i], *e[j]) for i in range(len(e)) for j in range(i+2, len(e)))


class RecipeGeometryTests(unittest.TestCase):
    def test_every_activation_names_an_existing_row(self):
        recipes = list((GEN/'parametric').rglob('*.recipe.json'))
        self.assertTrue(recipes)
        for path in recipes:
            commands = json.loads(path.read_text())['commands']
            defined = set()
            activations = 0
            for command in commands:
                args = command['params']
                if command['command'] == 'config.row':
                    defined.add(args['name'])
                elif command['command'] == 'config.activate':
                    with self.subTest(recipe=path.name, params=args):
                        self.assertIn('row', args)
                        self.assertNotIn('name', args)
                        self.assertIn(args['row'], defined)
                    activations += 1
            self.assertGreater(activations, 0)

    def test_every_loop_of_every_code_is_simple(self):
        for code in VALID:
            part = guideway.parse(code)
            on = features(part.configuration)
            sketches = loops(params(part))
            used = {'RailSection'} if 'RailSteel' in on else set()
            used |= {name+'Section' for name in on if re.match(r'B\d(Steel|Relief|Cap|Seal)', name)}
            for name in used:
                with self.subTest(code=code, sketch=name):
                    self.assertTrue(sketches[name])
                    for loop in sketches[name]:
                        self.assertGreater(min(math.dist(a, b) for a, b in edges(loop)), .01)
                        self.assertFalse(self_intersects(loop))

    def test_printed_extents_and_clearance(self):
        for code in VALID:
            part = guideway.parse(code)
            p = params(part)
            sketches = loops(p)
            with self.subTest(code=code):
                rail = sketches['RailSection'][0]
                self.assertAlmostEqual(max(y for y, z in rail)-min(y for y, z in rail), p['rail_w'])
                self.assertAlmostEqual(max(z for y, z in rail)-min(z for y, z in rail), p['rail_h'])
                if not part.block:
                    continue
                steel = sketches['B1SteelSection'][0]
                self.assertAlmostEqual(max(y for y, z in steel), p['block_w']/2)
                self.assertAlmostEqual(min(z for y, z in steel), p['h1'])
                self.assertAlmostEqual(max(z for y, z in steel), p['block_h'])
                for body in (steel, sketches['B1CapASection'][0]):
                    self.assertFalse(any(crosses(*a, *b) for a in edges(rail) for b in edges(body)))

    def test_holes_ports_and_counterbores_fit(self):
        for code in VALID:
            part = guideway.parse(code)
            p = params(part)
            with self.subTest(code=code):
                if part.kind != 'block':
                    # The counterbore stays on the rail's flat top (8.41 of 23/2 as drawn).
                    self.assertLess(p['cb_d']/2, 8.41*p['rail_w']/23)
                    self.assertGreater(p['end_dist'], p['cb_d']/2)
                if not part.block:
                    continue
                top_of_channel = 23.4*p['rail_h']/22
                channel_half = 12.9*p['rail_w']/23
                r = p['port_d']/2
                port = p['hole_c']/2+p['k1']
                self.assertGreater(port-r, p['l1']/2)
                self.assertLess(port+r, p['l_over']/2-p['seal_t'])
                self.assertGreater(p['cap_top']-p['port_depth'], top_of_channel)
                side = p['l1']/2+p['k2']
                self.assertGreater(side-p['side_d']/2, p['l1']/2)
                self.assertLess(side+p['side_d']/2, p['l_over']/2-p['seal_t'])
                self.assertLess(p['side_z']+p['side_d']/2, p['cap_top'])
                self.assertLess(p['nipple_z'], p['cap_top'])
                self.assertLess(p['h1'], 7.74*p['rail_h']/22)
                self.assertLess(top_of_channel, p['cap_top'])
                edge = p['hole_b']/2+p['hole_d']/2
                self.assertLess(edge, p['block_w']/2-p['notch_in'])
                self.assertLess(p['hole_c']/2+p['hole_d']/2, p['l1']/2)
                if part.family == 'H':
                    bottom = p['block_h']-p['hole_depth']
                    self.assertTrue(bottom > top_of_channel
                                    or p['hole_b']/2-p['hole_d']/2 > channel_half)
                    self.assertLess(p['t_step'], p['block_h']-p['h1'])
                else:
                    self.assertGreaterEqual(p['hole_b']/2-p['hole_d']/2, p['body_top']+.5-1e-9)
                    self.assertGreater(p['body_bot'], channel_half)
                    self.assertLess(p['t_step'], p['flange_t'])
                if part.family == 'WP':
                    self.assertGreater(p['pocket_d'], p['hole_d'])
                    self.assertLess(p['pocket_h'], p['flange_t'])
                    self.assertLess(p['hole_b']/2+p['pocket_d']/2, p['block_w']/2-p['notch_in'])

    def test_drawn_profiles_match_data(self):
        with (GEN/'data/profiles.csv').open() as stream:
            data = list(csv.DictReader(stream))
        unit = dict(rail_w=23, rail_h=22, h1=5.5)
        for sketch, profile in (('RailSection', 'rail'), ('B1CapASection', 'channel')):
            p = dict(unit, cap_half=23, cap_top=35)
            drawn = {(round(float(r['y']), 3), round(float(r['z']), 3)) for r in data
                     if r['profile'] == profile}
            drawn |= {(-y, z) for y, z in drawn}
            built = {(round(y, 3), round(z, 3)) for y, z in loops(dict(params_base(), **p))[sketch][0]}
            self.assertLessEqual(drawn, built)

    def test_relief_endpoints_have_a_length_factor(self):
        defaults = {c['params']['name']: float(c['params']['expression'])
                    for c in COMMANDS if c['command'] == 'parameters.add'
                    and c['params'].get('unit') != 'text'}
        configurations = [('defaults', defaults)]
        configurations += [(name, dict(defaults, **{k: v for k, v in row.items()
                                                   if not k.startswith('suppress:')}))
                           for name, row in rows().items()]
        reliefs = [c['params']['points'] for c in COMMANDS
                   if c['command'] == 'sketch.line'
                   and 'body_bot-' in str(c)]
        self.assertEqual(len(reliefs), 8)
        for name, p in configurations:
            for i, points in enumerate(reliefs):
                with self.subTest(row=name, relief=i):
                    self.assertIn('*relief_extension/', points[3][0])
                    y, z = (value(e, p) for e in points[3])
                    sign = 1 if i % 2 == 0 else -1
                    slope = (p['body_top']-p['body_bot']) / (
                        p['block_h']-p['flange_t']-p['h1'])
                    self.assertAlmostEqual(z, p['h1']-1)
                    self.assertAlmostEqual(y, sign*(p['body_bot']-slope))
                    # The extrapolated line must pass through the drawn bottom.
                    self.assertAlmostEqual(y+sign*slope*(p['h1']-z),
                                           sign*p['body_bot'])

    def test_center_roof_steel_and_mounting_hole_separation(self):
        for key in catalogue.BLOCKS:
            p = params(guideway.parse(key+'ZAC'))
            with self.subTest(block=key):
                self.assertGreater(p['block_h']-p['h1']-p['rail_h']-.3, 0)
                # Conservative rectangular bound encloses the existing channel.
                roof = max(p['rail_h']+.3, 23.4*p['rail_h']/22)
                half = max(p['rail_w']/2+.3, 12.9*p['rail_w']/23)
                self.assertTrue(p['block_h']-p['hole_depth'] > roof
                                or p['hole_b']/2-p['hole_d']/2 > half)
                if p['hole_ext']:
                    self.assertGreater(p['hole_b']/2-p['pocket_d']/2, half)

    def test_no_rounds_to_fit(self):
        self.assertFalse(any('fillet' in c['command'] for c in COMMANDS))


def params_base():
    return params(guideway.parse('QHH25CAZAC'))


class ConfigurationTests(unittest.TestCase):
    def test_rows_are_declared_and_cover_every_code(self):
        manifest = tomllib.loads((DESIGN/'generator.toml').read_text())
        self.assertEqual(set(manifest['rows']), set(rows()))
        self.assertEqual({guideway.parse(c).configuration for c in VALID}-set(rows()), set())
        columns = next(c['params']['features'] for c in COMMANDS if c['command'] == 'config.configure')
        self.assertLess(len(columns), 500)
        for name, row in rows().items():
            self.assertEqual(set(row), {'suppress:'+f for f in columns}, name)

    def test_unsuppressed_features_have_their_targets(self):
        made = {c['params']['name']: c['params'].get('body_name') for c in COMMANDS
                if c['command'].startswith('solid.') and c['params'].get('name')}
        targets = {c['params']['name']: c['params'].get('targets', []) for c in COMMANDS
                   if c['command'].startswith('solid.') and c['params'].get('name')}
        for name in rows():
            on = features(name)
            bodies = {made[f] for f in on if made.get(f)}
            for feature in on:
                with self.subTest(configuration=name, feature=feature):
                    self.assertLessEqual(set(targets.get(feature, [])), bodies)

    def test_bodies_match_the_checker(self):
        made = {c['params']['name']: c['params'].get('body_name') for c in COMMANDS
                if c['command'].startswith('solid.') and c['params'].get('body_name')}
        for code in VALID:
            part = guideway.parse(code)
            with self.subTest(code=code):
                built = {made[f] for f in features(part.configuration) if f in made}
                self.assertEqual(built, set(check.body_names(part)))

    def test_the_code_field_accepts_every_code(self):
        # SolidCraft text fields take letters and digits plus the `escape` set.
        field = tomllib.loads((DESIGN/'generator.toml').read_text())['parameters']['ordering_code']
        extra = field['escape'].strip('[]')
        for code in VALID+['QHW25CAE2R1600EZAPMII+KK/E2+RC']:
            self.assertLessEqual(len(code), field['max'])
            self.assertTrue(all(c.isalnum() or c in extra for c in code), code)

    def test_reader_names_exist(self):
        source = (DESIGN/'generator.rhai').read_text()
        declared = tomllib.loads((DESIGN/'generator.toml').read_text())['parameters']
        recipe = {c['params']['name'] for c in COMMANDS if c['command'] == 'parameters.add'}
        # `series` is a template field only: it gives the code dialog its prefixes; the design keeps the whole code.
        # The template reads only QH; HGR stays a value so a 0.1.6 design's HGR rail is refused naming HG.
        self.assertEqual(set(declared) - {'series'}, recipe)
        self.assertEqual(declared['series']['values'], ['QH', 'HGR'])
        used = set(re.findall(r'params\.(\w+)', source)) | {'ordering_code'}
        used |= {f'xc{i}' for i in range(1, 5)}
        self.assertEqual(used, recipe)
        self.assertNotIn('"not_modeled"', source)
        for name, _ in re.findall(r'tnum\("blocks", [\w.]+, "(\w+)"\)()', source):
            self.assertIn(name, catalogue.BLOCKS['QHH25CA'])

    def test_tables_are_reproducible(self):
        for name, expected in tables.tables('qh-guideway').items():
            with (DESIGN/'tables'/name).open(newline='') as stream:
                self.assertEqual(list(csv.reader(stream)), expected, name)


def ideal(part, side=-1, steps=(1,)):
    """Measurement replies of a part built exactly to the recipe, for the checker.

    `side` is the Y sign of the face with the side ports: -1 drawn, +1 as first released.
    `steps` are the Y signs with the side step: (1,) drawn, (1, -1) as first released.
    """
    p = params(part)
    bodies, faces = [], {}

    def body(name, lo, hi):
        bodies.append(dict(name=name, closed=True, bbox=dict(min=list(lo), max=list(hi))))
        faces[name] = []

    def cylinder(name, axis, origin, diameter, **more):
        faces[name].append(dict(cylinder=dict(axis=axis, origin=origin, radius=diameter/2), **more))

    def plane(name, normal, point):
        faces[name].append(dict(plane_normal=[0, 0, normal], point=point))

    if part.kind != 'block':
        w = p['rail_w']/2
        body('Rail', (0, -w, 0), (part.length, w, p['rail_h']))
        for i in range(part.holes):
            x = p['end_dist']+i*p['pitch']
            cylinder('Rail', [0, 0, 1], [x, 0, 0], p['bore_d'])
            cylinder('Rail', [0, 0, -1], [x, 0, 9], p['cb_d'])
            plane('Rail', 1, [x+p['cb_d']/2-.5, 0, p['rail_h']-p['cb_h']])
        plane('Rail', 1, [1, 0, p['rail_h']])
    for i in range(1, part.count+1):
        names = check.block_names(i)
        x, half = p[f'xc{i}'], p['block_w']/2
        steel = names['steel']
        h, t = p['block_h'], p['t_step']
        body(steel, (x-p['l1']/2, -half, p['h1']), (x+p['l1']/2, half, h))
        plane(steel, 1, [x, 0, h])
        plane(steel, -1, [x, 0, 23.4*p['rail_h']/22])
        for s in steps:
            plane(steel, -1, [x, s*(half-p['notch_in']/2), h-t])
        if part.family != 'H':
            plane(steel, -1, [x, p['body_top']+.1, h-p['flange_t']])
        for sx in (-1, 1):
            for sy in (-1, 1):
                at = [x+sx*p['hole_c']/2, sy*p['hole_b']/2]
                cylinder(steel, [0, 0, 1], at+[0], p['hole_d'])
                if part.family == 'H':
                    plane(steel, 1, at+[h-p['hole_depth']])
                if part.family == 'WP':
                    cylinder(steel, [0, 0, 1], at+[0], p['pocket_d'])
                    ring = (p['pocket_d']+p['hole_d'])/4
                    plane(steel, -1, [at[0]+ring, at[1], h-p['pocket_h']])
        for end, sign in (('A', -1), ('B', 1)):
            cap, seal = names['cap'+end], names['seal'+end]
            outer, inner = p['l_over']/2, p['l1']/2
            body(cap, *[(x+min(sign*inner, sign*(outer-p['seal_t'])), -p['cap_half'], p['h1']),
                        (x+max(sign*inner, sign*(outer-p['seal_t'])), p['cap_half'], p['cap_top'])])
            body(seal, (x+min(sign*(outer-p['seal_t']), sign*outer), -p['cap_half'], p['h1']),
                 (x+max(sign*(outer-p['seal_t']), sign*outer), p['cap_half'], p['cap_top']))
            cylinder(cap, [0, 0, 1], [x+sign*(p['hole_c']/2+p['k1']), 0, 0], p['port_d'])
            at_x = x+sign*(p['l1']/2+p['k2'])
            cylinder(cap, [0, 1, 0], [at_x, 0, p['side_z']], p['side_d'],
                     centroid=[at_x, side*(p['cap_half']-1), p['side_z']])
        nipple, face, r = names['nipple'], x-p['l_over']/2, p['nipple_d']/2
        body(nipple, (face-p['g_len'], -r, p['nipple_z']-r), (face, r, p['nipple_z']+r))
        cylinder(nipple, [1, 0, 0], [0, 0, p['nipple_z']], p['nipple_d'])
    return dict(bodies=bodies), faces


class CheckerTests(unittest.TestCase):
    def test_ideal_geometry_passes_every_row(self):
        for code in VALID:
            part = guideway.parse(code)
            result = check.evaluate(part, *ideal(part))
            with self.subTest(code=code):
                self.assertEqual([r[1:4] for r in result.rows if not r[0]], [])

    def test_every_printed_value_has_a_row(self):
        for key, row in catalogue.BLOCKS.items():
            part = guideway.parse(f'{key}1R{4*105+45 if key[3:5] == "45" else 360 if key[3:5] in ("30", "35") else 340}ZAC')
            names = {r[1] for r in check.evaluate(part, *ideal(part)).rows}
            for label, value_ in row.items():
                if label not in ('key', 'size', 'source', 'page', 'status') and value_ != 'NONE':
                    side = ', left side seen from the nipple end (+Y)' if label == 'T' else ''
                    self.assertIn('block 1 '+label+side, names, key)
            for label in ('WR', 'HR', 'D', 'h', 'd', 'P', 'E', 'rail_kg_m'):
                self.assertIn('rail '+label, names, key)

    def test_wrong_geometry_fails_the_right_row(self):
        part = guideway.parse('QHW25CC1R340ZAC')

        def failed(change):
            measurement, faces = ideal(part)
            change({b['name']: b['bbox'] for b in measurement['bodies']}, faces)
            return {r[1] for r in check.evaluate(part, measurement, faces).rows if not r[0]}

        def taller(boxes, faces):
            boxes['Block 1']['max'][2] += 1
        self.assertIn('block 1 H', failed(taller))

        def shifted_hole(boxes, faces):
            next(f for f in faces['Block 1'] if 'cylinder' in f)['cylinder']['origin'][0] += .5
        self.assertIn('block 1 C', failed(shifted_hole))

        def no_nipple_axis(boxes, faces):
            faces[check.block_names(1)['nipple']].clear()
        self.assertIn('block 1 H2', failed(no_nipple_axis))

    def test_translated_mounting_pattern_fails_even_with_correct_pitch(self):
        for code in ('QHH25CAZAC', 'QHW25CAZAC', 'QHW25CCZAC'):
            part = guideway.parse(code)
            measurement, faces = ideal(part)
            for face in faces['Block 1']:
                cylinder = face.get('cylinder')
                if cylinder:
                    cylinder['origin'][0] += .5
            result = check.evaluate(part, measurement, faces)
            by_name = {r[1]: r for r in result.rows}
            with self.subTest(code=code):
                self.assertTrue(by_name['block 1 C'][0])
                self.assertFalse(by_name['block 1 mounting pattern centered along L1'][0])

    def test_rail_depth_requires_a_floor_at_every_counterbore(self):
        part = guideway.parse('QHH25CA2R640ZAC')
        for mode in ('missing', 'displaced'):
            measurement, faces = ideal(part)
            floor = next(f for f in faces['Rail'] if 'point' in f)
            if mode == 'missing':
                faces['Rail'].remove(floor)
            else:
                floor['point'][1] += 100
            by_name = {r[1]: r for r in check.evaluate(part, measurement, faces).rows}
            with self.subTest(mode=mode):
                self.assertFalse(by_name['rail h'][0])
                self.assertTrue(by_name['rail D'][0])
                self.assertTrue(by_name['rail P'][0])

    def test_rail_depth_accepts_ring_centroids(self):
        part = guideway.parse('QHH25CA2R640ZAC')
        p = params(part)
        inner, outer = p['bore_d']/2, p['cb_d']/2
        half = 4*(outer**3-inner**3)/(3*math.pi*(outer**2-inner**2))
        for offsets in ((0,), (half, -half)):
            measurement, faces = ideal(part)
            floors = [f for f in faces['Rail'] if 'point' in f and f['point'][2] < p['rail_h']]
            for floor in floors:
                faces['Rail'].remove(floor)
                axis = floor['point'][0]-p['cb_d']/2+.5
                faces['Rail'] += [dict(floor, point=[axis, dy, floor['point'][2]]) for dy in offsets]
            by_name = {r[1]: r for r in check.evaluate(part, measurement, faces).rows}
            with self.subTest(offsets=offsets):
                self.assertTrue(by_name['rail h'][0])

    def test_blind_depth_requires_a_floor_at_every_mounting_hole(self):
        codes = [code for code in VALID if guideway.parse(code).family == 'H']
        for code in codes:
            for mode in ('missing', 'displaced', 'duplicate', 'wrong_depth'):
                measurement, faces = ideal(guideway.parse(code))
                floors = [f for f in faces['Block 1']
                          if f.get('plane_normal') == [0, 0, 1]
                          and f['point'][2] < params(guideway.parse(code))['block_h']]
                floor = floors[0]
                if mode in ('missing', 'duplicate'):
                    faces['Block 1'].remove(floor)
                    if mode == 'duplicate':
                        faces['Block 1'].append(dict(floors[1]))
                elif mode == 'displaced':
                    floor['point'][1] += 100
                else:
                    floor['point'][2] += .5
                by_name = {r[1]: r for r in check.evaluate(
                    guideway.parse(code), measurement, faces).rows}
                with self.subTest(code=code, mode=mode):
                    self.assertFalse(by_name['block 1 thread_depth'][0])
                    self.assertTrue(by_name['block 1 B'][0])
                    self.assertTrue(by_name['block 1 C'][0])

    def test_relief_depth_requires_a_roof_at_every_mounting_hole(self):
        codes = [code for code in VALID
                 if guideway.parse(code).family == 'WP']
        self.assertTrue(codes)
        for code in codes:
            part = guideway.parse(code)
            p = params(part)
            for mode in ('missing', 'displaced', 'duplicate', 'wrong_depth'):
                measurement, faces = ideal(part)
                roofs = [f for f in faces['Block 1']
                         if f.get('plane_normal') == [0, 0, -1]
                         and abs(f['point'][2]-(p['block_h']-p['pocket_h'])) < 1e-6]
                self.assertEqual(len(roofs), 4)
                roof = roofs[0]
                if mode in ('missing', 'duplicate'):
                    faces['Block 1'].remove(roof)
                    if mode == 'duplicate':
                        faces['Block 1'].append(dict(roofs[1]))
                elif mode == 'displaced':
                    roof['point'][0] += 100
                else:
                    roof['point'][2] += .5
                by_name = {r[1]: r for r in check.evaluate(part, measurement, faces).rows}
                with self.subTest(code=code, mode=mode):
                    self.assertFalse(by_name['block 1 T2'][0])
                    self.assertTrue(by_name['block 1 B'][0])
                    self.assertTrue(by_name['block 1 C'][0])

    def test_declared_gaps_are_exact_for_every_code(self):
        for code in VALID:
            part = guideway.parse(code)
            rows = check.evaluate(part, *ideal(part)).rows
            expected = {'rail rail_kg_m'} if part.kind != 'block' else set()
            for i in range(1, part.count+1):
                expected.add(f'block {i} block_kg')
                if part.kind == 'block':
                    expected.add(f'block {i} N')
            with self.subTest(code=code):
                gaps = [r for r in rows if r[0] == 'GAP']
                self.assertEqual({r[1] for r in gaps}, expected)
                self.assertEqual(len(gaps), len(expected))
                for row in gaps:
                    self.assertEqual(row[3], '-')
                    self.assertTrue(row[5])  # A source even for an unmeasured mass.
                    self.assertIn('DECLARED GAP', row[6])

    def test_package_discloses_each_kind_of_measurement_gap(self):
        manifest = tomllib.loads((GEN/"generator.toml").read_text())
        limitations = manifest["guarantee"]["not_guaranteed"]
        self.assertTrue(any("Masses" in text and "GAP" in text and "density" in text
                            for text in limitations))
        self.assertTrue(any("N (" in text and "GAP" in text and "standalone blocks" in text
                            and "assemblies" in text for text in limitations))

    def test_specifications_cite_registered_printed_pages(self):
        sources = {s['id']: s for s in tomllib.loads(
            (GEN/'sources.toml').read_text())['source']}
        for code in VALID:
            part = guideway.parse(code)
            specs = check.specifications(part)
            with self.subTest(code=code):
                names = [(s.component, s.label) for s in specs]
                self.assertEqual(len(names), len(set(names)))
                for spec in specs:
                    source_id, page = spec.source.split(' p.', 1)
                    printed = page.split()[0]
                    self.assertIn(source_id, sources)
                    self.assertTrue(sources[source_id]['pages'].startswith(printed+' '))
                    self.assertIn(spec.unit, ('mm', 'kg', 'kg/m'))

    def test_missing_geometry_fails(self):
        part = guideway.parse('QHH25CA2R640ZAC')
        result = check.evaluate(part, dict(bodies=[]), {})
        self.assertFalse(next(r for r in result.rows if r[1] == 'block 2 H')[0])


class ReaderTests(unittest.TestCase):
    def test_codes_file_matches_the_design_boundary(self):
        for code in CODES:
            with self.subTest(code=code):
                if code.startswith('!'):
                    with self.assertRaisesRegex(ValueError, r'p\.|pp\.'):
                        guideway.parse(code[1:])
                else:
                    guideway.parse(code)

    def test_every_block_row_and_size_has_codes(self):
        parts = [guideway.parse(c) for c in VALID]
        for kind in ('block', 'assembly'):
            self.assertEqual({p.block for p in parts if p.kind == kind}, set(catalogue.BLOCKS))
        self.assertEqual({p.kind for p in parts}, {'block', 'assembly'})        # a rail alone is ordered as HGR
        self.assertEqual({p.size for p in parts if p.kind == 'assembly'}, set(catalogue.RAILS))

    def test_dust_protection_sets_the_length(self):
        self.assertEqual(guideway.parse('QHH25CAZAC').overall, 83.4)
        self.assertEqual(guideway.parse('QHH25CAZAC+ZZ').overall, 89.4)
        self.assertEqual(guideway.parse('QHH25CAZAC+KK').overall, 94.4)

    def test_blocks_fit_and_stay_apart(self):
        for code in VALID:
            part = guideway.parse(code)
            if part.kind != 'assembly':
                continue
            nipple = float(catalogue.BLOCKS[part.block]['G'])
            with self.subTest(code=code):
                self.assertGreaterEqual(part.centers[0]-part.overall/2-nipple, 0)
                self.assertLessEqual(part.centers[-1]+part.overall/2, part.length)


class PackageLimitTests(unittest.TestCase):
    """SolidCraft limits that CI enforces, checked offline."""

    def test_reader_nesting_budget(self):
        spec = importlib.util.spec_from_file_location('qh_reader_depth', GEN/'src'/'reader_depth.py')
        guard = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(guard)
        for name, depth, limit in guard.budgets((DESIGN/'generator.rhai').read_text()):
            with self.subTest(function=name):
                self.assertLessEqual(depth, limit)

    def test_file_sizes_and_parameter_count(self):
        # the SolidCraft package is the design folders under parametric/; shots/ and PROOF pages are not in it
        for path in (GEN/'parametric').rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts:
                with self.subTest(path=path.name):
                    self.assertLess(path.stat().st_size, PREVIEW_BYTE_LIMIT)
        manifest = tomllib.loads((DESIGN/'generator.toml').read_text())
        self.assertLessEqual(len(manifest['parameters']), 64)

    def test_expressions_name_declared_parameters(self):
        declared = set(tomllib.loads((DESIGN/'generator.toml').read_text())['parameters'])
        used = set()

        def walk(value):
            if isinstance(value, dict):
                for item in value.values():
                    walk(item)
            elif isinstance(value, list):
                for item in value:
                    walk(item)
            elif isinstance(value, str) and re.fullmatch(r'[\w\s.+*/()-]+', value):
                used.update(re.findall(r'\b[a-z][a-z0-9]*_[a-z0-9_]+\b|\b(?:xc\d|h1|l1|k1|k2|pitch)\b', value))

        for command in COMMANDS:
            if command['command'].startswith(('sketch.', 'solid.')):
                walk({key: item for key, item in command['params'].items()
                      if key not in ('name', 'body_name', 'sketch', 'features', 'targets', 'type', 'operation')})
        self.assertLessEqual(used, declared)

    def test_parameter_types_and_unit_names(self):
        manifest = tomllib.loads((DESIGN/'generator.toml').read_text())
        units = {'m', 'mm', 'cm', 'km', 'in', 'ft', 'deg', 'rad'}
        for name, field in manifest['parameters'].items():
            with self.subTest(parameter=name):
                self.assertNotIn(name, units)
                self.assertIn(field['type'], {'choice', 'map', 'int', 'decimal', 'text'})

    def test_table_names_and_cell_limits(self):
        for path in (DESIGN/'tables').glob('*.csv'):
            with self.subTest(table=path.name):
                self.assertRegex(path.stem, r'^[A-Za-z][A-Za-z0-9_]*$')
                with path.open(newline='') as stream:
                    for line, row in enumerate(csv.reader(stream), 1):
                        self.assertTrue(all(len(cell) <= 512 for cell in row),
                                        f'{path.name}:{line}')

    def test_configuration_targets_exist(self):
        declared = set(tomllib.loads((DESIGN/'generator.toml').read_text())['parameters'])
        made = {c['params']['name'] for c in COMMANDS
                if c['command'].startswith('solid.') and 'name' in c['params']}
        for command in COMMANDS:
            args = command['params']
            if command['command'] == 'config.configure':
                self.assertLessEqual(set(args.get('features', [])), made)
                self.assertLessEqual(set(args.get('parameters', [])), declared)
            elif command['command'] == 'config.column':
                target = args['target']
                if target.startswith('suppress:'):
                    self.assertIn(target.removeprefix('suppress:'), made)
                else:
                    self.assertIn(target, declared)

    def test_reader_identifiers_are_not_reserved_words(self):
        reserved = set('thread fn let const import export private static shared go spawn '
                       'sync async await yield package super module default void null case '
                       'public protected new use with is var match goto exit print debug eval'.split())
        from runtime.rhai_depth import _strip
        source = _strip((DESIGN/'generator.rhai').read_text())
        variables = re.findall(r'\b(?:let|const|for)\s+(\w+)', source)
        keys = re.findall(r'(?:#\{|,)\s*(\w+)\s*:', source)
        self.assertFalse((set(variables) | set(keys)) & reserved)

    def test_reader_has_no_chained_in_place_string_methods(self):
        source = (DESIGN/'generator.rhai').read_text()
        # Mutating calls must be separate statements: their result is not text.
        methods = r'(?:trim|make_upper|make_lower|pad|truncate)'
        for line in source.splitlines():
            if re.search(r'\.'+methods+r'\s*\(', line):
                self.assertRegex(line.strip(),
                                 r'^\w+\.'+methods+r'\([^;]*\);(?:\s*//.*)?$')

    def test_entry_modules_exist(self):
        entry = tomllib.loads((GEN/'generator.toml').read_text())['entry']
        for value in entry.values():
            self.assertTrue((GEN/'src'/(value.split(':')[0]+'.py')).is_file(), value)

    def test_check_entry_imports_run_measure_at_top_level(self):
        # The packaged runner discovers this name before invoking the checker.
        entry = tomllib.loads((GEN/'generator.toml').read_text())['entry']['check']
        module = GEN/'src'/(entry.split(':')[0]+'.py')
        tree = ast.parse(module.read_text())
        imports = [node for node in tree.body if isinstance(node, ast.ImportFrom)
                   and node.level == 0 and node.module == 'runtime.check']
        self.assertTrue(any(alias.name == 'run_measure' and alias.asname in (None, 'run_measure')
                            for node in imports for alias in node.names),
                        'The check entry must expose runtime.check.run_measure at module scope')


class ProofDefinitionTests(unittest.TestCase):
    def test_a_drawing_for_every_size_and_family(self):
        for code in VALID:
            spec = proof.drawing(code)
            with self.subTest(code=code):
                x0, y0, x1, y1 = spec['clip']
                self.assertTrue(x0 < x1 and y0 < y1)
                self.assertEqual(spec['page'], spec['printed']+2)
                self.assertGreater(min(spec['size_mm']), 0)
        self.assertEqual(len(proof.DRAWINGS), 30)

    def test_sections_use_the_printed_end_view_datums(self):
        for code in VALID:
            part = guideway.parse(code)
            spec = proof.drawing(code)
            with self.subTest(code=code):
                self.assertEqual(spec['plane'], 'x')
                if part.kind != 'block':
                    rail = catalogue.RAILS[part.size]
                    width, height = float(rail['WR']), float(rail['HR'])
                    self.assertEqual(spec['at'], 0.0)
                    self.assertTrue(spec['rail_only'])
                    self.assertFalse(spec['block_only'])
                    center = height/2
                else:
                    block = catalogue.BLOCKS[part.block]
                    width, height = float(block['W']), float(block['H'])
                    bottom = float(block['H1'])
                    self.assertEqual(spec['at'], -float(block['L1'])/2)
                    center = (height+bottom)/2
                    height -= bottom
                    self.assertFalse(spec['rail_only'])
                    self.assertEqual(spec['block_only'], part.kind == 'block')
                self.assertEqual(spec['size_mm'], (width, height))
                self.assertEqual(spec['origin_mm'], (0, center))

    def test_notes_disclose_rescaled_reference_for_every_size(self):
        for code in VALID:
            with self.subTest(code=code):
                part = guideway.parse(code)
                notes = proof.notes(code, {}, {'scale_x_vs_y': 1.0, 'stroke_mm': .36})
                self.assertIn(f'rescaled to size {part.size}', notes[0])
                self.assertIn('does not independently establish', notes[0])
                self.assertTrue(any('scale ratio' in note for note in notes))
                self.assertTrue(any('Mass GAP' in note for note in notes))

    def test_proof_discloses_undimensioned_corner_chamfers(self):
        for code, maximum in (('QHH25CAZAC', '1.22'), ('QHW25CAZAC', '0.97')):
            with self.subTest(code=code):
                notes = proof.notes(code, {}, {'scale_x_vs_y': 1.0, 'stroke_mm': .36})
                self.assertIn('The catalog draws block corner chamfers but does not dimension '
                              'them; the model has sharp corners; this accounts for the '
                              f'{maximum} mm maximum.', notes)
                self.assertTrue(any('mating mounting surfaces' in note for note in notes))

    def test_proof_discloses_published_masses_and_standalone_gap(self):
        for code in VALID:
            with self.subTest(code=code):
                part = guideway.parse(code)
                notes = proof.notes(code, {}, {'scale_x_vs_y': 1.0, 'stroke_mm': .36})
                masses = [note for note in notes if note.startswith('Mass GAP:')]
                self.assertEqual(len(masses), 2 if part.kind == 'assembly' else 1)
                expected = []
                if part.kind != 'block':
                    row = catalogue.RAILS[part.size]
                    expected.append((row, row['rail_kg_m'] + ' kg/m'))
                if part.kind != 'rail':
                    row = catalogue.BLOCKS[part.block]
                    expected.append((row, row['block_kg'] + ' kg per block'))
                for row, figure in expected:
                    self.assertTrue(any(figure in note and f'p.{row["page"]}' in note
                                        and f'({row["source"]})' in note
                                        and 'no mass is compared' in note for note in masses))
                self.assertEqual(any(note.startswith('N GAP:') for note in notes),
                                 part.kind == 'block')

    def test_block_selection_excludes_internal_catalog_paths(self):
        paths = [dict(items=[('l', (0, 320), (1, 321))]) for _ in range(1300)]
        for view, excluded in [('H', (575, 689, 790, 866)),
                               ('WA', (1015, 1120, 1197))]:
            selected = proof.block_paths(paths, view)
            self.assertEqual(len(selected), len(proof.BLOCK_PATHS[view]))
            for index in excluded:
                self.assertNotIn(index, proof.BLOCK_PATHS[view])

    def test_rail_selection_follows_the_drawn_outline(self):
        polyline = proof.rail_polyline()
        self.assertTrue(proof.near_rail(polyline[0], polyline))
        self.assertFalse(proof.near_rail((142.375, 300.0), polyline))


if __name__ == '__main__':
    unittest.main()

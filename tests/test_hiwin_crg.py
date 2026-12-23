"""HIWIN CRG guideway: grammar, recipe, fit and checker tests (no SolidCraft, no PDF packages).

The last group reads each design recipe with a small interpreter (bounds,
cylinders and horizontal faces only), then runs the generator's checker on
the result, so a recipe that disagrees with the catalog tables fails here.
"""
import ast
import csv
import importlib
import json
import operator
import math
import random
import re
import sys
import types
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/hiwin/crg/guideway'
sys.path.insert(0, str(ROOT))
package = types.ModuleType('crg_under_test')
package.__path__ = [str(GEN / 'src')]
sys.modules[package.__name__] = package
reader, layout, check, proof, depth, tables = (
    importlib.import_module('crg_under_test.' + name)
    for name in ('guideway', 'layout', 'check', 'proof', 'reader_depth', 'tables'))
from runtime.check import GAP  # noqa: E402

DESIGNS = {'block': 'crg-block', 'rail': 'crg-rail', 'assembly': 'crg-set'}


def codes():
    accepted, refused = [], []
    for line in (GEN / 'codes.txt').read_text().splitlines():
        code = line.split('#')[0].strip()
        if code:
            (refused if code.startswith('!') else accepted).append(code.lstrip('!'))
    return accepted, refused


def exhaustive_codes():
    """All printed model/grade/protection combinations, without geometry."""
    for model in reader.BLOCKS:
        for preload in ('Z0', 'ZA'):
            for accuracy in ('H', 'P'):
                for option in ('', '+ZZ', '+DD', '+KK'):
                    yield model + preload + accuracy + option + '+CS'
        size = reader.BLOCKS[model]['size']
        # Use a long symmetric rail so four blocks fit, including size 65.
        pitch, end = (float(reader.RAILS[size][k]) for k in ('P', 'E'))
        length = max(n for n in range(100, 4001) if (n-2*end) % pitch == 0)
        for count in range(1, 5):
            for preload in ('Z0', 'ZA', 'ZB'):
                for accuracy in ('H', 'P', 'SP', 'UP'):
                    for option in ('', '+ZZ', '+DD', '+KK'):
                        yield f'{model}{count}R{length}{preload}{accuracy}II{option}+CS'
    for size in reader.RAILS:
        pitch, end = (float(reader.RAILS[size][k]) for k in ('P', 'E'))
        for length in range(100, 4001):
            if (length-2*end) % pitch == 0:
                for accuracy in ('H', 'P'):
                    for cover in ('', '+CS'):
                        yield f'CRGR{size}R{length}{accuracy}{cover}'


def recipe(design):
    path = GEN / 'parametric' / design / f'{design}.recipe.json'
    return json.loads(path.read_text())['commands']


def row_of(part):
    shape = 'W' if part.model[3:4] == 'W' else 'H'
    if part.kind == 'rail':
        return 'CS' if part.cover else 'NC'
    return (shape if part.kind == 'block' else f'{shape}{part.count}') + part.protection


OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv}


def value(expression, names):
    """Arithmetic over declared parameters; an unknown name raises KeyError."""
    if isinstance(expression, (int, float)):
        return float(expression)

    def walk(node):
        if isinstance(node, ast.Constant):
            return float(node.value)
        if isinstance(node, ast.Name):
            return float(names[node.id])
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -walk(node.operand)
        if isinstance(node, ast.Call):
            args = [walk(a) for a in node.args]
            return {'ge': lambda a, b: float(a >= b), 'IF': lambda test, a, b: a if test else b}[node.func.id](*args)
        return OPS[type(node.op)](walk(node.left), walk(node.right))
    source = re.sub(r'\bif\(', 'IF(', re.sub(r'(?<=\d)\s+mm\b', '', expression))
    return walk(ast.parse(source, mode='eval').body)


def holds(condition, names):
    """A config.rule condition over the resolved parameters."""
    if condition['type'] == 'all':
        return all(holds(c, names) for c in condition['conditions'])
    if condition['type'] == 'not':
        return not holds(condition['condition'], names)
    return {'eq': operator.eq, 'gt': operator.gt}[condition['operator']](
        float(names[condition['parameter']]), value(condition['expression'], names))


def ruled_off(commands, names):
    """The features the recipe's rules suppress for these parameters."""
    return {r['effect']['feature'] for c in commands if c['command'] == 'config.rule'
            for r in c['params']['rules'] if r['effect']['value'] and holds(r['condition'], names)}


def mirrored(value):
    """Measurement and face replies mirrored in Y: what was on the left of the block is on the right."""
    if isinstance(value, list):
        return [mirrored(v) for v in value]
    if not isinstance(value, dict):
        return value
    out = {k: mirrored(v) for k, v in value.items()}
    for key in ('centroid', 'point', 'origin', 'center_of_mass', 'plane_normal', 'axis'):
        if isinstance(value.get(key), list):
            out[key] = [value[key][0], -value[key][1], value[key][2]]
    box = value.get('bbox', value)
    if isinstance(box.get('min'), list) and isinstance(box.get('max'), list):
        lo, hi = box['min'], box['max']
        turned = {'min': [lo[0], -hi[1], lo[2]], 'max': [hi[0], -lo[1], hi[2]]}
        if 'bbox' in value:
            out['bbox'] = dict(value['bbox'], **turned)
        else:
            out.update(turned)
    return out


def released_parameters(part):
    """What a part inserted with 0.1.0 has stored: the 0.007 W insets and no shape revision."""
    names = dict(layout.parameters(part), shape_revision=1)
    names['foot_z'] = .238                  # the recipe default, not on the saved link
    if not part.model.startswith('CRGL'):
        names['ld'] = names['ls']           # 0.1.0 drew the step square at T on CRGH and CRGW
    if part.model[3] != 'W':
        width = float(part.spec['W'])
        names.update(inset=(.007 if part.model[3] == 'H' else .00715)*width, inset_r=.007*width)
        names.update(wing=names['inset'], wing_z=names['inset'])
    return names


def interpret(part, names=None):
    """-> (measurement, faces per body, section polygons) of a part's recipe."""
    commands = recipe(DESIGNS[part.kind])
    names = names or layout.parameters(part)
    off = ruled_off(commands, names)
    row = next(c['params']['values'] for c in commands
               if c['command'] == 'config.row' and c['params']['name'] == row_of(part))
    boxes, faces, polygons = {}, {}, {}
    sketch, plane, points = None, None, None

    def v(x):
        return value(x, names)

    def grow(body, low, high):
        old = boxes.setdefault(body, [list(low), list(high)])
        for i in range(3):
            old[0][i] = min(old[0][i], low[i])
            old[1][i] = max(old[1][i], high[i])

    def planar(body, center, normal, area=1.):
        faces.setdefault(body, []).append({'plane_normal': normal, 'centroid': center,
                                          'area': area, 'surface_type': 'plane',
                                          'exact': True, 'point': list(center)})

    def level(body, z, x, y):
        planar(body, [x, y, z], [0, 0, 1])

    def profile(body, x0, length, points, cut=False):
        # Every profile segment supplies a face, including sloped chamfers,
        # bottom surfaces and the walls of the rail tunnel.
        for a, b in zip(points, points[1:] + points[:1]):
            dy, dz = b[0]-a[0], b[1]-a[1]
            size = math.hypot(dy, dz)
            if size == 0:
                continue
            center = [x0+length/2, (a[0]+b[0])/2, (a[1]+b[1])/2]
            if cut and center[2] < boxes[body][0][2]:
                continue
            sign = -1 if cut else 1
            planar(body, center, [0, sign*dz/size, -sign*dy/size], size*length)
        if not cut:
            for x, normal in ((x0, [-1, 0, 0]), (x0+length, [1, 0, 0])):
                planar(body, [x, sum(q[0] for q in points)/len(points),
                              sum(q[1] for q in points)/len(points)], normal)


    def cylinder(body, origin, axis, radius):
        faces.setdefault(body, []).append(
            {'cylinder': {'origin': origin, 'axis': axis, 'radius': radius}})

    for command in commands:
        kind, p = command['command'], command['params']
        if row.get('suppress:' + p.get('name', ''), False) or p.get('name') in off:
            continue
        if kind == 'sketch.create':
            sketch, plane = p['name'], p['plane']
        elif kind == 'sketch.line':
            points = [(v(y), v(z)) for y, z in p['points']]
        elif kind == 'sketch.point':
            points = [(v(p['point'][0]), v(p['point'][1]))]
        elif kind == 'solid.extrude':
            x0, length = v(plane['origin'][0]), v(p['distance'])
            polygons[p['name']] = (p.get('body_name'), points)
            if p['operation'] != 'new':
                for body in p['targets']:
                    if body in boxes:
                        profile(body, x0, length, points, cut=True)
                continue
            ys, zs = [q[0] for q in points], [q[1] for q in points]
            body = p['body_name']
            grow(body, (x0, min(ys), min(zs)), (x0 + length, max(ys), max(zs)))
            profile(body, x0, length, points)
        elif kind == 'solid.box':
            x, y, z = (v(c) for c in p['corner'])
            size = [v(p['length']), v(p['width']), v(p['height'])]
            if p['operation'] == 'new':
                grow(p['body_name'], (x, y, z), (x + size[0], y + size[1], z + size[2]))
            else:
                body = p['targets'][0]
                planar(body, [x + size[0]/2, y + size[1]/2, z + size[2]], [0, 0, -1])
        elif kind == 'solid.cylinder':
            base = [v(c) for c in p['base']]
            radius, height = v(p['diameter'])/2, v(p['height'])
            axis = {'X': 0, 'Y': 1, 'Z': 2}[p['axis']]
            if p['operation'] == 'new':
                low = [base[i] - (0 if i == axis else radius) for i in range(3)]
                high = [base[i] + (height if i == axis else radius) for i in range(3)]
                grow(p['body_name'], low, high)
                cylinder(p['body_name'], base, [float(i == axis) for i in range(3)], radius)
                for at, sign in ((0, -1), (height, 1)):
                    center = list(base)
                    center[axis] += at
                    planar(p['body_name'], center, [sign*float(i == axis) for i in range(3)], math.pi*radius**2)
                continue
            body = p['targets'][0]
            cylinder(body, base, [float(i == axis) for i in range(3)], radius)
            if axis == 2 and p['name'].startswith(('OuterHole', 'MidHole')):
                if base[2] > boxes[body][0][2] and not (p['name'].startswith('OuterHole') and part.model[3] == 'W'):
                    level(body, base[2], base[0], base[1])
            elif p['name'].startswith('MidPocket'):
                # The pocket swallows the end of the thread above it and stops at a flat ceiling.
                faces[body] = [f for f in faces[body] if not (
                    f.get('plane_normal') == [0, 0, 1] and base[2] < f['centroid'][2] < base[2] + height
                    and math.dist(f['centroid'][:2], base[:2]) < radius)]
                planar(body, [base[0], base[1], base[2] + height], [0, 0, -1])
            elif p['name'].startswith(('FPort', 'RPort')):
                planar(body, base, [-float(i == axis) for i in range(3)], math.pi*radius**2)
        elif kind == 'solid.hole':
            z = v(plane['origin'][2])
            pitch = next(c['params'] for c in commands
                         if c['command'] == 'solid.pattern.rectangular')
            for k in range(int(v(pitch['count1']))):
                x = points[0][0] + k*v(pitch['spacing1'])
                for diameter in (p['diameter'], p['cb_diameter']):
                    cylinder('Rail', [x, 0, z], [0, 0, 1], v(diameter)/2)
                level('Rail', z - v(p['cb_depth']), x, 0)
    for body, items in faces.items():
        for index, face in enumerate(items):
            face.update(index=index, name=f'face-{index}', exact=True)
            if 'cylinder' in face:
                face.update(surface_type='cylinder', area=1., centroid=list(face['cylinder']['origin']))
        random.Random(71).shuffle(items)
    measurement = {'bodies': [{'name': n, 'closed': True, 'bbox': {'min': b[0], 'max': b[1]}}
                              for n, b in boxes.items()]}
    return measurement, faces, polygons


def rail_code(size):
    """A standard rail code of this size, long enough for one block."""
    pitch, end = (float(reader.RAILS[size][k]) for k in ('P', 'E'))
    length = next(int(2*end + n*pitch) for n in range(8, 40)
                  if (2*end + n*pitch).is_integer())
    return f'CRGR{size}R{length}P+CS'


def failures(rows):
    return [(r[1], r[2], r[3]) for r in rows.rows if r[0] is False]


class Grammar(unittest.TestCase):
    def test_printed_sizes_and_families(self):
        self.assertEqual({r['size'] for r in reader.BLOCKS.values()},
                         {'15', '20', '25', '30', '35', '45', '55', '65'})
        for family, count in [('CRGH', 15), ('CRGL', 13), ('CRGW', 15)]:
            self.assertEqual(sum(m.startswith(family) for m in reader.BLOCKS), count)

    def test_codes_file_covers_every_model_and_size(self):
        accepted, refused = codes()
        parts = [reader.parse(code) for code in accepted]
        self.assertEqual({p.model for p in parts if p.kind == 'block'}, set(reader.BLOCKS))
        for kind in ('rail', 'assembly'):
            self.assertEqual({p.size for p in parts if p.kind == kind}, set(reader.RAILS))
        self.assertEqual({p.count for p in parts if p.kind == 'assembly'}, {1, 2, 3, 4})
        self.assertGreater(len(refused), 15)

    def test_exhaustive_assemblies_cover_every_model_and_protection(self):
        parts = [reader.parse(code) for code in exhaustive_codes()]
        combinations = {(part.model, part.protection) for part in parts
                        if part.kind == 'assembly'}
        self.assertEqual(combinations,
                         {(model, protection) for model in reader.BLOCKS
                          for protection in ('SS', 'ZZ', 'DD', 'KK')})

    def test_exhaustive_blocks_cover_every_model_grade_and_protection(self):
        parts = [reader.parse(code) for code in exhaustive_codes()]
        combinations = {(p.model, p.preload, p.accuracy, p.protection)
                        for p in parts if p.kind == 'block'}
        self.assertEqual(combinations,
                         {(model, preload, accuracy, protection)
                          for model in reader.BLOCKS
                          for preload in ('Z0', 'ZA')
                          for accuracy in ('H', 'P')
                          for protection in ('SS', 'ZZ', 'DD', 'KK')})

    def test_every_refused_code_names_a_rule(self):
        for code in codes()[1]:
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, r'p\.|model'):
                reader.parse(code)

    def test_preload_accuracy_and_protection(self):
        for model in reader.BLOCKS:
            for grade in ('Z0H', 'Z0P', 'ZAH', 'ZAP'):
                for seal in ('', '+ZZ', '+DD', '+KK'):
                    part = reader.parse(f'{model}{grade}{seal}+CS')
                    self.assertEqual((part.kind, part.protection), ('block', seal[1:] or 'SS'))

    def test_matched_count_is_canonical(self):
        for bad in ('IIII', 'VX', 'IC', 'M', 'L', 'C', 'D', 'XXXX'):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, 'matched rails are counted'):
                reader.parse(f'CRGW35CC2R440ZAP{bad}+CS')
        for good in ('', 'II', 'IV', 'XI'):
            self.assertEqual(reader.parse(f'CRGW35CC2R440ZAP{good}+CS').count, 2)

    def test_search_pattern_takes_the_same_numerals_as_the_reader(self):
        text = (GEN / 'generator.toml').read_text()
        pattern = next(p for p in re.findall(r"pattern = '(.*)'", text) if '[1-4]R' in p)
        for numeral in ('', 'I', 'II', 'III', 'IIII', 'IV', 'V', 'VIII', 'IX', 'X', 'XI', 'XIV', 'XXXIX', 'XXXX', 'M', 'L'):
            code = f'CRGW35CC2R440ZAP{numeral}+CS'
            with self.subTest(code=code):
                try:
                    accepted = bool(reader.parse(code))
                except ValueError:
                    accepted = False
                self.assertEqual(bool(re.match(pattern, code)), accepted)

    def test_single_rail_has_no_numeral(self):
        with self.assertRaisesRegex(ValueError, 'a single rail has no numeral.*leave out the I$'):
            reader.parse('CRGW35CC2R440ZAPI+CS')

    def test_unsupported_block_counts_are_refused_before_configuration(self):
        for count in range(5, 11):
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, '1 to 4'):
                reader.parse(f'CRGW35CC{count}R1640ZAPII+CS')
        for design in DESIGNS.values():
            source = (GEN / 'parametric' / design / 'generator.rhai').read_text()
            body = source.split('fn read_count(', 1)[1].split('fn read_grade(', 1)[0]
            self.assertIn('if out.count > 4 { absent(', body)
            self.assertLess(body.index('if out.count > 4'), body.index('number_after_r(rest,'))

    def test_rail_suffix_refusals_name_the_field(self):
        for suffix in ('+ZZ', '+DD+CS', '+KK+CS', '+CS+CS', 'II+CS', '+CSjunk'):
            with self.subTest(suffix=suffix), self.assertRaisesRegex(
                    ValueError, 'rail code ends after the accuracy or with'):
                reader.parse('CRGR25R640P' + suffix)

    def test_ci_refuses_length_range_for_every_size(self):
        refused = set(codes()[1])
        for size in reader.RAILS:
            for length in (99, 4001):
                code = f'CRGR{size}R{length}P+CS'
                with self.subTest(code=code):
                    with self.assertRaisesRegex(ValueError, 'p.174: rail length'):
                        reader.parse(code)

    def test_special_requests_decode_but_never_claim_standard_geometry(self):
        for model in reader.BLOCKS:
            code = f'{model}EZAP+CS'
            with self.subTest(code=code):
                self.assertTrue(reader.ordering(code).special_block)
                with self.assertRaisesRegex(ValueError, 'E special block'):
                    reader.parse(code)
        for size in reader.RAILS:
            for code in (f'CRGR{size}R1200EP+CS',
                         f'CRGW{size}CC1R1200EZAP+CS'):
                with self.subTest(code=code):
                    self.assertTrue(reader.ordering(code).special_rail)
                    with self.assertRaisesRegex(ValueError, 'E special rail'):
                        reader.parse(code)

    def test_standard_rail_layout(self):
        layout_ = reader.standard_rail_layout(reader.ordering('CRGR45R150H'))
        self.assertEqual(layout_.centers, (22.5, 75.0, 127.5))
        for code in ('CRGR45R151H', 'CRGR25R1200P'):
            with self.assertRaisesRegex(ValueError, '2E'):
                reader.standard_rail_layout(reader.ordering(code))

    def test_routing_patterns(self):
        manifest = (GEN / 'generator.toml').read_text()
        patterns = [re.compile(p, re.I) for p in re.findall(r"^pattern = '(.*)'$", manifest, re.M)]
        for code in codes()[0]:
            with self.subTest(code=code):
                self.assertEqual(sum(bool(p.search(code)) for p in patterns), 1)

    def test_ci_covers_symmetric_length_boundaries(self):
        from decimal import Decimal
        parts = [reader.parse(code) for code in codes()[0]]
        for size, rail in reader.RAILS.items():
            pitch, end = Decimal(rail['P']), Decimal(rail['E'])
            # Ordering codes express integer millimeters. Fractional-pitch
            # rails must retain both printed ends even at the range limits.
            lengths = [length for length in range(100, 4001)
                       if (Decimal(length) - 2 * end) % pitch == 0]
            for length in (min(lengths), max(lengths)):
                for cover in (False, True):
                    with self.subTest(size=size, length=length, cover=cover):
                        self.assertTrue(any(p.kind == 'rail' and p.size == size
                                            and p.length == length and p.cover == cover
                                            for p in parts))
            for length in (min(lengths) - 1, max(lengths) + 1):
                with self.subTest(size=size, refused_length=length):
                    with self.assertRaisesRegex(ValueError, r'p\.174|2E'):
                        reader.parse(f'CRGR{size}R{length}H')

    def test_ci_covers_all_matched_grades(self):
        parts = [reader.parse(code) for code in codes()[0]]
        self.assertEqual({(p.preload, p.accuracy) for p in parts
                          if p.kind == 'assembly'},
                         {(preload, accuracy) for preload in ('Z0', 'ZA', 'ZB')
                          for accuracy in ('H', 'P', 'SP', 'UP')})

    def test_ci_budget_and_configuration_coverage(self):
        self.assertLessEqual(len(codes()[0]), 200)
        self.assertLessEqual(len(codes()[1]), 60)
        for kind, design in DESIGNS.items():
            rows = {c['params']['name'] for c in recipe(design) if c['command'] == 'config.row'}
            self.assertEqual({row_of(reader.parse(c)) for c in codes()[0]
                              if reader.parse(c).kind == kind}, rows)

    def test_exhaustive_reader_mirror_against_checker(self):
        # Compare the mirror's outputs with independently loaded design tables.
        directory = GEN / 'parametric/crg-set/tables'
        def load(name, key):
            with (directory / name).open() as stream:
                return {r[key]: r for r in csv.DictReader(stream)}
        blocks = load('blocks.csv', 'model')
        rails = load('rails.csv', 'size')
        lengths = load('lengths.csv', 'key')
        for code in exhaustive_codes():
            part = reader.parse(code)
            values = layout.parameters(part)
            self.assertEqual(values['rail_w'], float(rails[part.size]['WR']), code)
            if part.kind != 'rail':
                self.assertEqual(values['blk_w'], float(blocks[part.model]['W']), code)
                key = 'CRG' + part.size + part.model[-2]
                self.assertEqual(values['blk_len'], float(lengths[key[3:]+'_'+part.protection]['L']), code)
            if part.kind != 'block':
                self.assertEqual(values['hole_count'], len(reader.standard_rail_layout(part).centers), code)


class Data(unittest.TestCase):
    def test_every_row_cites_a_source_and_page(self):
        for path in (GEN / 'data').glob('*.csv'):
            with path.open(newline='') as stream:
                for row in csv.DictReader(stream):
                    self.assertTrue(row['source'] and row['page'], path.name)

    def test_printed_overhang_agrees_with_widths(self):
        for spec in reader.BLOCKS.values():
            width = float(reader.RAILS[spec['size']]['WR'])
            self.assertAlmostEqual(float(spec['N']), (float(spec['W']) - width)/2)
            self.assertAlmostEqual(float(spec['B1']), (float(spec['W']) - float(spec['B']))/2)

    def test_standard_protection_length_is_the_table_length(self):
        for model, spec in reader.BLOCKS.items():
            key = 'CRG' + spec['size'] + model[-2], 'SS'
            self.assertEqual(float(reader.PROTECTION_LENGTHS[key]['L']), float(spec['L']))


class Package(unittest.TestCase):
    def test_reader_depth_and_design_names(self):
        for kind, design in DESIGNS.items():
            source = (GEN / 'parametric' / design / 'generator.rhai').read_text()
            for name, measured, limit in depth.budgets(source):
                self.assertLessEqual(measured, limit, f'{design} {name}')
            expected = {'block': 'block', 'rail': 'rail', 'assembly': 'assembly'}[kind]
            self.assertIn(f'fn design_name() {{ "{expected}" }}', source)

    def test_readers_differ_only_in_the_design_name(self):
        bodies = {(GEN / 'parametric' / d / 'generator.rhai').read_text().rsplit('fn design_name', 1)[0]
                  for d in DESIGNS.values()}
        self.assertEqual(len(bodies), 1)

    def test_reader_sets_exactly_the_python_parameters(self):
        source = (GEN / 'parametric/crg-set/generator.rhai').read_text()
        written = set(re.findall(r'put\(values, "(\w+)"', source))
        expected = set()
        for code in ('CRGW35CC2R440ZAPII+CS', 'CRGR25R640P+CS'):
            expected |= set(layout.parameters(reader.parse(code)))
        self.assertEqual(written, expected - set(layout.FORMULAS) - set(layout.CENTER_FORMULAS))
        self.assertLessEqual(len(written | {'ordering'}), 64)        # more are refused: "sets at most 64 parameters"

    def test_the_recipe_formulas_are_the_python_ones(self):
        for design in ('crg-block', 'crg-set'):
            expressions = {c['params']['name']: c['params']['expression'] for c in recipe(design) if c['command'] == 'parameters.add'}
            for name, (factor, source) in layout.FORMULAS.items():
                self.assertEqual(expressions[name], f'{factor}*{source}', (design, name))
                self.assertLess(list(expressions).index(source), list(expressions).index(name), (design, name))
        numbers = layout.parameters(reader.parse('CRGW35CC2R440ZAPII+CS'))
        for name, (factor, source) in layout.FORMULAS.items():
            self.assertAlmostEqual(numbers[name], factor * numbers[source], places=9)

    def test_resolved_parameters_are_declared_for_each_code(self):
        # The insertion host rejects extra keys even when geometry ignores them.
        for code in codes()[0]:
            part = reader.parse(code)
            design = DESIGNS[part.kind]
            declared = {c['params']['name'] for c in recipe(design)
                        if c['command'] == 'parameters.add'}
            with self.subTest(code=code):
                self.assertEqual(set(layout.parameters(part)) | {'ordering'}, declared)

    def test_rhai_placement_only_sets_step_for_assemblies(self):
        for design in DESIGNS.values():
            source = (GEN / 'parametric' / design / 'generator.rhai').read_text()
            placement = source.split('fn placement(', 1)[1].split('fn resolve(', 1)[0]
            self.assertRegex(placement, r'if item.kind == "assembly" \{\s*'
                             r'values = put\(values, "blk_step", overall \+ gap\);\s*\}')
            self.assertEqual(placement.count('"blk_step"'), 1)

    def test_parameters_rows_and_features(self):
        for design in DESIGNS.values():
            with self.subTest(design=design):
                commands = recipe(design)
                declared = [c['params']['name'] for c in commands if c['command'] == 'parameters.add']
                configure = next(c['params'] for c in commands if c['command'] == 'config.configure')
                self.assertLessEqual(len(configure['params']), 64)
                # A shape revision adds no column to the released configuration table.
                added = set() if design == 'crg-rail' else {'shape_revision', 'foot_z', 'mid_large', 'mid_thread'}
                self.assertEqual(set(configure['params']) | added, set(declared))
                featured = {c['params'].get('name') for c in commands if c['command'].startswith('solid.')}
                self.assertLessEqual(set(configure['features']), featured)
                manifest = (GEN / 'parametric' / design / 'generator.toml').read_text()
                rows = [c['params'] for c in commands if c['command'] == 'config.row']
                for row in rows:
                    self.assertIn(f'[rows."{row["name"]}"]', manifest)
                    self.assertLessEqual(set(row['values']),
                                         {'param:' + n for n in declared} |
                                         {'suppress:' + n for n in configure['features']})
                    self.assertTrue(all('suppress:' + n in row['values']
                                        for n in configure['features']))

    def test_every_named_parameter_is_declared(self):
        keys = ('distance', 'points', 'point', 'corner', 'base', 'diameter', 'height', 'length',
                'width', 'depth', 'cb_diameter', 'cb_depth', 'count1', 'spacing1')

        def strings(x):
            if isinstance(x, str):
                yield x
            elif isinstance(x, list):
                for item in x:
                    yield from strings(item)
        for design in DESIGNS.values():
            commands = recipe(design)
            declared = {c['params']['name'] for c in commands if c['command'] == 'parameters.add'}
            for command in commands:
                params = command['params']
                if command['command'] == 'parameters.add':
                    continue
                used = [params[k] for k in keys if k in params]
                if isinstance(params.get('plane'), dict):
                    used.append(params['plane']['origin'])
                for expression in strings(used):
                    self.assertLessEqual(set(re.findall(r'[A-Za-z_]\w*', expression)) - {'mm', 'if', 'ge'}, declared,
                                         (design, expression))

    def test_package_files_are_small(self):
        for path in GEN.rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts:
                self.assertLess(path.stat().st_size, 200*1024, path.name)

    def test_entry_modules_exist(self):
        metadata = tomllib.loads((GEN / 'generator.toml').read_text())
        for entry in metadata['entry'].values():
            module = entry.split(':', 1)[0]
            self.assertTrue((GEN / 'src' / (module + '.py')).is_file(), module)

    def test_check_entry_imports_run_measure_at_module_scope(self):
        metadata = tomllib.loads((GEN / 'generator.toml').read_text())
        module = metadata['entry']['check'].split(':', 1)[0]
        tree = ast.parse((GEN / 'src' / (module + '.py')).read_text())
        self.assertTrue(any(isinstance(node, ast.ImportFrom)
                            and node.module == 'runtime.check'
                            and any(alias.name == 'run_measure' for alias in node.names)
                            for node in tree.body))

    def test_host_parameter_and_table_limits(self):
        allowed = {'choice', 'map', 'int', 'decimal', 'text'}
        for design in DESIGNS.values():
            folder = GEN / 'parametric' / design
            manifest = tomllib.loads((folder / 'generator.toml').read_text())
            for parameter in manifest['parameters'].values():
                self.assertIn(parameter['type'], allowed)
            for path in (folder / 'tables').glob('*.csv'):
                self.assertRegex(path.stem, r'^[A-Za-z][A-Za-z0-9_]*$')
                with path.open(newline='') as stream:
                    self.assertTrue(all(len(cell) <= 512 for row in csv.reader(stream) for cell in row))
            for command in recipe(design):
                if command['command'] == 'parameters.add':
                    self.assertNotIn(command['params']['name'], {'m', 'mm', 'in', 'deg'})
            source = (folder / 'generator.rhai').read_text()
            self.assertNotRegex(source, r'\.(?:trim|make_upper|pad|truncate)\s*\(')

    def test_configuration_targets_exist(self):
        for design in DESIGNS.values():
            commands = recipe(design)
            rows = {c['params']['name'] for c in commands if c['command'] == 'config.row'}
            configured = next(c['params'] for c in commands
                              if c['command'] == 'config.configure')
            targets = set(configured['params']) | set(configured['features'])
            for command in commands:
                params = command['params']
                if command['command'] == 'config.activate':
                    self.assertIn(params['row'], rows, design)
                elif command['command'] == 'config.column':
                    self.assertIn(params['target'], targets, design)

    def test_tables_match_the_data(self):
        for design in DESIGNS.values():
            for name, rows in tables.tables(design).items():
                with (GEN / 'parametric' / design / 'tables' / name).open(newline='') as stream:
                    self.assertEqual(list(csv.reader(stream)), rows)

    def test_recipe_profile_points_come_from_the_data(self):
        with (GEN / 'data/profile.csv').open(newline='') as stream:
            points = list(csv.DictReader(stream))
        _, _, polygons = interpret(reader.parse('CRGR25R640P+CS'))
        outline = polygons['Rail steel'][1]
        width, height = 23, 23.6
        for row in points:
            if row['part'] == 'rail':
                wanted = (float(row['u'])*width/2, float(row['v'])*height)
                self.assertTrue(any(abs(y - wanted[0]) < .002 and abs(z - wanted[1]) < .002
                                    for y, z in outline), wanted)


def within(point, polygon):
    y, z = point
    inside = False
    for (y1, z1), (y2, z2) in zip(polygon, polygon[1:] + polygon[:1]):
        if (z1 > z) != (z2 > z) and y < y1 + (z - z1)*(y2 - y1)/(z2 - z1):
            inside = not inside
    return inside


class Fit(unittest.TestCase):
    """Every size: features stay inside their bodies and clear of each other."""

    def test_recipe_byte_limit(self):
        for design in DESIGNS.values():
            self.assertLess((GEN / 'parametric' / design / f'{design}.recipe.json').stat().st_size, 200*1024)

    def test_no_fillets(self):
        for design in DESIGNS.values():
            self.assertFalse(any(c['command'] == 'sketch.fillet' for c in recipe(design)))

    def test_drawn_flange_side_walls(self):
        for model, spec in reader.BLOCKS.items():
            if model.startswith('CRGW'):
                n = layout.block(model)
                self.assertAlmostEqual(n['inset'], .005*float(spec['W']))
                self.assertEqual(n['inset_r'], 0)
                _, _, polys = interpret(reader.parse(model + 'ZAP+CS'))
                points = polys['Body1'][1]
                # The flush wall is on the right seen from the nipple end (-Y).
                self.assertTrue(any(abs(y + n['blk_w']/2) < 1e-8 and
                                    abs(z - n['blk_bot'] - n['wing_z']) < 1e-8
                                    for y, z in points))

    def test_drawn_flange_channel_roof(self):
        for model, spec in reader.BLOCKS.items():
            part = reader.parse(model + 'ZAP+CS')
            names = layout.parameters(part)
            height = float(reader.RAILS[part.size]['HR'])
            rise = height * .6/30.2 if model.startswith('CRGW') else 0
            self.assertAlmostEqual(names['cz5'], height + .3 + rise)
            _, _, polygons = interpret(part)
            roof = max(z for _, z in polygons['ChannelCut1'][1])
            self.assertAlmostEqual(roof, names['cz5'])
            if model.startswith('CRGW'):
                steel = polygons['Body1'][1]
                width, height = float(spec['W']), float(spec['H'])
                for sign in (-1, 1):
                    for y_flat in (.1*width + names['td'], .3*width - names['td']):
                        self.assertTrue(any(abs(y-sign*y_flat) < 1e-8 and
                                            abs(z-height*(1-.010416667)) < 1e-8
                                            for y, z in steel))

    def test_channel_clears_the_rail(self):
        for size in reader.RAILS:
            pitch, end = (float(reader.RAILS[size][k]) for k in ('P', 'E'))
            length = next(int(2*end + n*pitch) for n in range(8, 40)
                          if (2*end + n*pitch).is_integer())
            _, _, polygons = interpret(reader.parse(f'CRGW{size}CC1R{length}ZAP+CS'))
            channel = polygons['ChannelCut1'][1]
            rail = polygons['Rail steel'][1]
            bottom = min(z for _, z in channel)
            for a, b in zip(rail, rail[1:] + rail[:1]):
                for i in range(21):
                    y = a[0] + (b[0] - a[0])*i/20
                    z = a[1] + (b[1] - a[1])*i/20
                    if z > bottom:
                        self.assertTrue(within((y, z), channel), (size, y, z))

    def test_features_fit_every_block(self):
        for model, spec in reader.BLOCKS.items():
            for seal in ('SS', 'ZZ', 'DD', 'KK'):
                with self.subTest(model=model, seal=seal):
                    self.fits(model, seal, spec)

    def fits(self, model, seal, spec):
        n = layout.block(model, seal)
        rail = reader.RAILS[spec['size']]
        rail_width, rail_height, strip = (float(rail[k]) for k in ('WR', 'HR', 'HC'))
        channel_top = rail_height + .3
        channel_half = rail_width/2 + .3
        self.assertGreater(n['blk_top'] - n['blk_bot'] - channel_top, 0)
        cap = (n['blk_len'] - n['body_len'])/2
        self.assertGreater(cap - n['stack_t'], n['port_l'] + n['port_dia']/2)
        self.assertGreater(channel_top, strip)
        self.assertGreater(n['cap_top'] - 1, channel_top)
        for pitch, depth_ in ((n['pitch_c'], n['outer_depth']), (n['pitch_mid'], n['mid_depth'])):
            self.assertGreater(depth_, 0)
            self.assertLess((pitch + n['tap_dia'])/2, n['body_len']/2)
        self.assertGreater(n['blk_top'] - n['mid_depth'], channel_top)
        port = n['blk_len']/2 - n['pitch_c']/2 - n['port_c']
        self.assertGreater(port, n['port_dia']/2)
        self.assertLess(port, cap - n['port_dia']/2)
        self.assertGreater(port - n['port_dia']/2, n['stack_t'])
        self.assertGreater(n['blk_top'] - n['nip_h'] - n['nip_dia']/2, strip)
        self.assertLess(n['blk_top'] - n['port_h'] + n['port_dia']/2, n['cap_top'])
        self.assertGreater(n['blk_top'] - n['side_t'], n['blk_bot'] + n['wing_z'])
        if model[3] == 'W':
            self.assertGreater(n['flange_t'], n['side_t'])
            self.assertGreater((n['pitch_b'] - n['relief_dia'])/2, channel_half)
            self.assertLess((n['pitch_c'] + n['relief_dia'])/2, n['body_len']/2)
        else:
            self.assertGreater(n['blk_top'] - n['outer_depth'], channel_top)


class Commands(unittest.TestCase):
    def test_every_sketch_is_finished_before_it_is_used(self):
        for design in DESIGNS.values():
            open_sketch = None
            for command in recipe(design):
                kind, name = command['command'], command['params'].get('name')
                if kind == 'sketch.create':
                    self.assertIsNone(open_sketch, (design, name))
                    open_sketch = name
                elif kind == 'sketch.finish':
                    open_sketch = None
                elif kind.startswith('solid.'):
                    self.assertIsNone(open_sketch, (design, name))

    def test_no_row_cuts_a_suppressed_body(self):
        for design in DESIGNS.values():
            # Features that a rule turns on are checked per code (test_hiwin_crg_shape_revision.py).
            ruled = {r['effect']['feature'] for c in recipe(design) if c['command'] == 'config.rule'
                     for r in c['params']['rules']}
            commands = [c for c in recipe(design) if c['params'].get('name') not in ruled]
            for row in (c['params'] for c in commands if c['command'] == 'config.row'):
                bodies = set()
                for command in commands:
                    params = command['params']
                    if not command['command'].startswith('solid.') or \
                            row['values'].get('suppress:' + params.get('name', ''), False):
                        continue
                    if params.get('operation') == 'new':
                        bodies.add(params['body_name'])
                    self.assertLessEqual(set(params.get('targets', [])), bodies,
                                         (design, row['name'], params.get('name')))

    def test_optional_layers_are_drawn_clear_of_the_rail(self):
        for model in reader.BLOCKS:
            with self.subTest(model=model):
                part = reader.parse(model + 'ZAP+KK+CS')
                names = layout.parameters(part)
                _, _, polygons = interpret(part)
                layers = [p for body, p in polygons.values()
                          if body and (' second seal ' in body or ' scraper ' in body)]
                self.assertEqual(len(layers), 4)
                rail = reader.RAILS[part.size]
                half, height = float(rail['WR'])/2, float(rail['HR'])
                # The notch starts on the underside, within the channel's vertical side.
                self.assertLess(names['blk_bot'], .282*height)
                self.assertGreater(names['cap_w']/2 - 2*names['inset'], 1.028*half)
                _, _, rail_polygons = interpret(reader.parse(rail_code(part.size)))
                outline = rail_polygons['Rail steel'][1]
                for polygon in layers:
                    for a, b in zip(outline, outline[1:] + outline[:1]):
                        for i in range(21):
                            y = a[0] + (b[0] - a[0])*i/20
                            z = a[1] + (b[1] - a[1])*i/20
                            if z > names['blk_bot'] + .01:
                                self.assertFalse(within((y, z), polygon), (y, z))
                    self.assertTrue(within((0, 1.028*height + .5), polygon))


class Citations(unittest.TestCase):
    def test_every_printed_column_is_cited(self):
        document = tomllib.loads((GEN / 'sources.toml').read_text())
        rows = {d['item']: d for d in document['dimension']}
        self.assertEqual([d['id'] for d in document['dimension']],
                         list(range(1, len(rows) + 1)))

        def listed(text):
            found = {}
            for group in text.split('; '):
                keys, value_ = group.split(' = ')
                found.update({key: value_ for key in keys.split(', ')})
            return found
        for model, spec in reader.BLOCKS.items():
            for column in ('H', 'H1', 'N', 'W', 'B', 'B1', 'C', 'L1', 'L', 'K1', 'K2',
                           'G', 'T', 'H2', 'H3'):
                item = rows[f'{model[:4]} {column}']
                self.assertEqual(listed(item['value'])[model], spec[column], (model, column))
        for size, spec in reader.RAILS.items():
            for column in ('WR', 'HR', 'HC', 'D', 'h', 'd', 'P', 'E'):
                self.assertEqual(listed(rows[f'rail {column}']['value'])[size], spec[column])
        for (model, option), spec in reader.PROTECTION_LENGTHS.items():
            self.assertEqual(listed(rows[f'{option} overall length L']['value'])[model], spec['L'])


class Checker(unittest.TestCase):
    @staticmethod
    def family_rows(model):
        """Rows only some models have. CRGL has no edge at T (p.184), so its T is a declared gap."""
        chamfers = {f'{side} bottom chamfer, distance from the drawn line' for side in ('left (+Y)', 'right (-Y)')}
        if model[3] == 'W':
            return {'C1', 'T1', 'T'} | chamfers | ({'center thread depth', 'center pocket diameter'} if '35' in model else set())
        return {'thread depth l'} | chamfers | ({'T'} if model[3] == 'H' else set())

    def test_every_model_emits_all_printed_dimensions_and_mass_gaps(self):
        assemblies = [reader.parse(code) for code in codes()[0]
                      if reader.parse(code).kind == 'assembly']
        by_model = {part.model: part for part in assemblies}
        self.assertEqual(set(by_model), set(reader.BLOCKS))
        common = {'L', 'L1', 'W', 'H', 'H1', 'N', 'mounting nominal M',
                  'B', 'C', 'B1', 'K1', 'K2', 'H3', 'G', 'H2',
                  'right side wall from the center plane, seen from the nipple end (-Y)',
                  'left side wall inset below T, seen from the nipple end (+Y)'}
        rail = {'rail length', 'WR', 'HR', 'HC', 'D', 'd', 'h',
                'E first (d)', 'E last (d)', 'P (d, worst step)',
                'E first (D)', 'E last (D)', 'P (D, worst step)'}
        for model, part in by_model.items():
            with self.subTest(model=model):
                measurement, faces, _ = interpret(part)
                rows = check.evaluate(part, measurement, faces).rows
                passed = {row[1] for row in rows if row[0] is True}
                self.assertLessEqual(rail, passed)
                extra = self.family_rows(model)
                for index in range(1, part.count + 1):
                    tag = f'block {index} '
                    self.assertLessEqual({tag + label for label in common | extra}, passed)
                    if model.startswith('CRGL'):
                        steps = [row for row in rows if row[1] == tag + 'T']
                        self.assertEqual([row[0] for row in steps], [GAP])
                        self.assertIn('no edge of the block lies at T', steps[0][6])
                    masses = [row for row in rows if row[1] == tag + 'block mass kg']
                    self.assertEqual(len(masses), 1)
                    self.assertEqual(masses[0][0], GAP)
                    self.assertEqual(masses[0][3], '-')
                    self.assertIn('density', masses[0][6])
                masses = [row for row in rows if row[1] == 'rail mass kg/m']
                self.assertEqual(len(masses), 1)
                self.assertEqual(masses[0][0], GAP)
                self.assertEqual(masses[0][3], '-')
                self.assertIn('density', masses[0][6])

    def test_standalone_blocks_emit_all_printed_dimensions(self):
        required = {'L', 'L1', 'W', 'H', 'H1', 'mounting nominal M', 'B', 'C',
                    'B1', 'K1', 'K2', 'H3', 'G', 'H2',
                    'maximum L with screw heads and seal lips',
                    'front end seal t1', 'rear end seal t1'}
        for model in reader.BLOCKS:
            with self.subTest(model=model):
                part = reader.parse(model + 'ZAP+CS')
                measured, faces, _ = interpret(part)
                rows = check.evaluate(part, measured, faces).rows
                extra = self.family_rows(model)
                self.assertLessEqual(required | extra,
                                     {r[1] for r in rows if r[0] is True})
                self.assertNotIn('N', {r[1] for r in rows})
                masses = [r for r in rows if r[1] == 'block mass kg']
                self.assertEqual(len(masses), 1)
                self.assertEqual(masses[0][0], GAP)
                self.assertEqual(masses[0][3], '-')
                self.assertIn('density', masses[0][6])

    def test_standalone_rail_rows_and_defects_for_every_size(self):
        import copy
        required = {'rail length', 'WR', 'HR', 'D', 'd', 'h',
                    'E first (d)', 'E last (d)', 'P (d, worst step)',
                    'E first (D)', 'E last (D)', 'P (D, worst step)'}
        for size in reader.RAILS:
            for cover in (False, True):
                code = rail_code(size)
                if not cover:
                    code = code.removesuffix('+CS')
                with self.subTest(code=code):
                    part = reader.parse(code)
                    measured, faces, _ = interpret(part)
                    rows = check.evaluate(part, measured, faces).rows
                    self.assertLessEqual(required | ({'HC'} if cover else set()),
                                         {r[1] for r in rows if r[0] is True})
                    self.assertEqual('HC' in {r[1] for r in rows}, cover)
                    mass = [r for r in rows if r[1] == 'rail mass kg/m']
                    self.assertEqual(len(mass), 1)
                    self.assertEqual(mass[0][0], GAP)
                    self.assertEqual(mass[0][3], '-')
                    self.assertIn('density', mass[0][6])
                    for defect in ('position', 'depth', 'missing'):
                        changed = copy.deepcopy(faces)
                        cylinders = [f for f in changed['Rail'] if 'cylinder' in f]
                        if defect == 'position':
                            cylinders[0]['cylinder']['origin'][0] += 1
                        elif defect == 'missing':
                            changed['Rail'].remove(cylinders[0])
                        else:
                            floor = next(f for f in changed['Rail']
                                         if f.get('plane_normal') and
                                         f['plane_normal'][2] > .999999 and
                                         0 < f['centroid'][2] < float(reader.RAILS[size]['HR']))
                            floor['centroid'][2] += .1
                        self.assertTrue(failures(check.evaluate(part, measured, changed)), defect)

    def test_every_code_built_from_its_recipe_passes(self):
        for code in codes()[0]:
            with self.subTest(code=code):
                part = reader.parse(code)
                measurement, faces, _ = interpret(part)
                rows = check.evaluate(part, measurement, faces)
                self.assertEqual(failures(rows), [])

    def test_split_floors_and_nearby_planes_for_every_model(self):
        import copy
        for model in reader.BLOCKS:
            part = reader.parse(model + 'ZAP+CS')
            measurement, faces, _ = interpret(part)
            body = faces['Block 1']
            holes = check.along(body, 2)
            radius = min(c['radius'] for c in holes)
            # Split blind floors have centroids away from the axis. An
            # upward facing shelf near the top must not become T or T1.
            for face in list(body):
                if face.get('plane_normal', [0, 0, 0])[2] > .999999:
                    x, y, z = face['centroid']
                    if any(abs(x-c['origin'][0]) < .005 and
                           abs(y-c['origin'][1]) < .005 for c in holes):
                        face['centroid'][0] -= radius/4
                        other = copy.deepcopy(face)
                        other['centroid'][0] += radius/2
                        body.append(other)
            box = next(b['bbox'] for b in measurement['bodies'] if b['name'] == 'Block 1')
            body.insert(0, {'plane_normal': [0, 0, 1],
                            'centroid': [box['max'][0]-.1, box['max'][1]-.1,
                                         box['max'][2]-.1]})
            self.assertEqual(failures(check.evaluate(part, measurement, faces)), [], model)

    def test_split_rail_floor_patches_and_independent_missing_floor(self):
        import copy
        for size in reader.RAILS:
            part = reader.parse(rail_code(size))
            measurement, faces, _ = interpret(part)
            floors = [f for f in faces['Rail'] if f.get('plane_normal') == [0, 0, 1]
                      and 0 < f['centroid'][2] < float(reader.RAILS[size]['HR'])]
            for floor in floors:
                other = copy.deepcopy(floor)
                floor['centroid'][0] -= .2
                other['centroid'][0] += .2
                faces['Rail'].append(other)
            self.assertEqual(failures(check.evaluate(part, measurement, faces)), [])
            missing = copy.deepcopy(faces)
            x = floors[0]['centroid'][0]+.2
            missing['Rail'] = [f for f in missing['Rail']
                               if not (f.get('plane_normal') == [0, 0, 1]
                                       and abs(f['centroid'][0]-x) < .3)]
            rows = check.evaluate(part, measurement, missing).rows
            self.assertIs(next(r[0] for r in rows if r[1] == 'counterbore floors'), False)

    def test_extra_rail_bore_fails_even_when_printed_diameters_pass(self):
        import copy
        for size, spec in reader.RAILS.items():
            part = reader.parse(rail_code(size))
            measurement, faces, _ = interpret(part)
            self.assertEqual(failures(check.evaluate(part, measurement, faces)), [])
            for axis in ([0., 0., 1.], [1., 0., 0.]):
                with self.subTest(size=size, axis=axis):
                    changed = copy.deepcopy(faces)
                    changed['Rail'].append({'cylinder': {
                        'origin': [part.length/2, 0., 0.], 'axis': axis,
                        'radius': (float(spec['d']) + float(spec['D']))/4}})
                    rows = check.evaluate(part, measurement, changed).rows
                    self.assertIs(next(r[0] for r in rows
                                       if r[1] == 'rail cylindrical surface count'), False)
                    self.assertTrue(all(r[0] is True for r in rows if r[1] in ('D', 'd')))

    def test_displaced_mounting_corner_fails_despite_correct_spans(self):
        import copy
        for model in reader.BLOCKS:
            with self.subTest(model=model):
                part = reader.parse(model + 'ZAP+CS')
                measurement, faces, _ = interpret(part)
                moved = copy.deepcopy(faces)
                holes = [f['cylinder'] for f in moved['Block 1']
                         if 'cylinder' in f and f['cylinder']['axis'] == [0., 0., 1.]]
                corner = min((h for h in holes if h['origin'][1] != 0 and abs(h['radius'] - float(reader.BLOCKS[model]['nominal_M'])/2) < .001),
                             key=lambda h: h['origin'][0])
                corner['origin'][0] += 1
                rows = check.evaluate(part, measurement, moved)
                failed = {r[1] for r in rows.rows if r[0] is False}
                self.assertTrue(any('axis position' in label for label in failed))
                self.assertTrue(all(r[0] is True for r in rows.rows
                                    if r[1] in ('B', 'C', 'C1', 'B1', 'six mounting holes')))

    def test_seal_thickness_is_measured_for_every_size_and_option(self):
        import copy
        for model in reader.BLOCKS:
            for option in ('', '+ZZ', '+DD', '+KK'):
                part = reader.parse(model + 'ZAP' + option + '+CS')
                measured, faces, _ = interpret(part)
                for end in ('front', 'rear'):
                    label = end + ' end seal t1'
                    rows = check.evaluate(part, measured, faces).rows
                    self.assertIs(next(r[0] for r in rows if r[1] == label), True)
                    changed = copy.deepcopy(measured)
                    seal = next(b for b in changed['bodies']
                                if end + ' end seal' in b['name'])
                    seal['bbox']['max'][0] += .1
                    rows = check.evaluate(part, changed, faces).rows
                    self.assertIs(next(r[0] for r in rows if r[1] == label), False)

    def test_optional_layer_thicknesses_are_independent(self):
        import copy
        for model in reader.BLOCKS:
            for option in ('ZZ', 'DD', 'KK'):
                part = reader.parse(model + 'ZAP+' + option + '+CS')
                measured, faces, _ = interpret(part)
                self.assertEqual(failures(check.evaluate(part, measured, faces)), [])
                for kind, label, options in (('scraper', 't2', ('ZZ', 'KK')),
                                              ('second seal', 't1', ('DD', 'KK'))):
                    if option not in options:
                        continue
                    for end in ('front', 'rear'):
                        changed = copy.deepcopy(measured)
                        body = next(b for b in changed['bodies']
                                    if end + ' ' + kind in b['name'])
                        body['bbox']['max'][0] += .1
                        rows = check.evaluate(part, changed, faces).rows
                        name = end + ' ' + kind + ' ' + label
                        self.assertIs(next(r[0] for r in rows if r[1] == name), False)

    def test_detached_protection_layers_fail_even_with_correct_thickness(self):
        import copy
        for option in ('ZZ', 'DD', 'KK'):
            part = reader.parse('CRGW35CCZAP+' + option + '+CS')
            measurement, faces, _ = interpret(part)
            self.assertFalse(failures(check.evaluate(part, measurement, faces)))
            for body in measurement['bodies']:
                if not any(kind in body['name'] for kind in ('second seal', 'scraper')):
                    continue
                with self.subTest(option=option, body=body['name']):
                    moved = copy.deepcopy(measurement)
                    target = next(b for b in moved['bodies'] if b['name'] == body['name'])
                    for bound in ('min', 'max'):
                        target['bbox'][bound][0] += .1
                    rows = check.evaluate(part, moved, faces).rows
                    contact = [r for r in rows if 'meets previous seal' in r[1]]
                    self.assertTrue(any(r[0] is False for r in contact))

    def test_every_model_protection_length_is_measured(self):
        accepted = set(codes()[0])
        for model in reader.BLOCKS:
            for protection in ('SS', 'ZZ', 'DD', 'KK'):
                suffix = '+CS' if protection == 'SS' else '+' + protection + '+CS'
                code = model + 'ZAP' + suffix
                with self.subTest(code=code):
                    part = reader.parse(code)
                    measurement, faces, _ = interpret(part)
                    rows = check.evaluate(part, measurement, faces).rows
                    length = next(r for r in rows if r[1] == 'L')
                    self.assertIs(length[0], True)
                    expected = reader.PROTECTION_LENGTHS[
                        'CRG' + part.size + model[-2], protection]['L']
                    self.assertAlmostEqual(float(length[2]), float(expected))
                    self.assertFalse(failures(check.evaluate(part, measurement, faces)))

    def test_ci_examples_cover_each_rail_size_with_and_without_strip(self):
        rails = [reader.parse(code) for code in codes()[0] if code.startswith('CRGR')]
        self.assertEqual({(part.size, part.cover) for part in rails},
                         {(size, cover) for size in reader.RAILS for cover in (False, True)})

    def test_every_measured_label_and_gap(self):
        part = reader.parse('CRGW35CC2R440ZAPII+CS')
        measurement, faces, _ = interpret(part)
        rows = check.evaluate(part, measurement, faces).rows
        passed = {r[1] for r in rows if r[0] is True}
        for label in ('rail length', 'WR', 'HR', 'HC', 'D', 'd', 'h', 'E first (d)', 'P (d, worst step)'):
            self.assertIn(label, passed)
        for label in ('L', 'L1', 'W', 'H', 'H1', 'N', 'mounting nominal M', 'B', 'C', 'C1', 'B1',
                      'T', 'T1', 'K1', 'K2', 'H3', 'G', 'H2'):
            self.assertIn('block 2 ' + label, passed)
        gaps = [r for r in rows if r[0] == GAP]
        self.assertTrue(all(r[3] == '-' for r in gaps))
        self.assertTrue(any(r[1] == 'rail mass kg/m' for r in gaps))
        part = reader.parse('CRGL25CAZAP+CS')
        measurement, faces, _ = interpret(part)
        passed = {r[1] for r in check.evaluate(part, measurement, faces).rows if r[0] is True}
        self.assertIn('thread depth l', passed)

    def test_a_wrong_model_fails(self):
        part = reader.parse('CRGW35CC2R440ZAPII+CS')
        measurement, faces, _ = interpret(part)
        other = reader.parse('CRGW35HC2R440ZAPII+CS')
        self.assertTrue(failures(check.evaluate(other, measurement, faces)))
        for body in check.face_names(part):
            with self.subTest(removed=body):
                reduced = dict(faces)
                reduced[body] = []
                self.assertTrue(failures(check.evaluate(part, measurement, reduced)))
        for index, body in enumerate(measurement['bodies']):
            with self.subTest(moved=body['name']):
                moved = json.loads(json.dumps(measurement))
                box = moved['bodies'][index]['bbox']
                for axis in (0, 2):
                    box['min'][axis] -= 1
                    box['max'][axis] += 1
                self.assertTrue(failures(check.evaluate(part, moved, faces)))
        missing = {'bodies': measurement['bodies'][1:]}
        self.assertTrue(failures(check.evaluate(part, missing, faces)))


class Proof(unittest.TestCase):
    def test_a_drawing_for_every_code(self):
        for code in codes()[0]:
            spec = proof.drawing(code)
            self.assertIn(spec['page'], (185, 186, 187))
            self.assertEqual(spec['plane'], 'x')
        self.assertEqual(len(proof.DRAWINGS), 24)

    def test_borrowed_views_follow_the_drawn_size(self):
        for code in codes()[0]:
            part = reader.parse(code)
            spec = proof.drawing(code)
            borrowed = spec['borrowed_drawing']
            if part.size == '35':
                self.assertIsNone(borrowed, code)
            else:
                family = part.model[:4] if part.model else 'CRGH'
                self.assertEqual(borrowed, dict(vendor='HIWIN', drawn=family + '35',
                                               requested=family + part.size,
                                               page=spec['printed_page']), code)

    def test_borrowed_view_does_not_change_the_distance(self):
        from runtime.proof.compare import outline_failure, distance_text
        comparison = dict(reverse_max=1.143, stroke_mm=.24, fill=False,
                          max_kept=5.091, samples=38994)
        self.assertTrue(outline_failure(comparison, proof.drawing('CRGH35CAZAP+CS')))
        self.assertEqual(outline_failure(comparison, proof.drawing('CRGH15CAZAP+CS')), '')
        self.assertIn('Ours to source: max 1.143', distance_text(comparison))
        self.assertIn('Catalog lines not modeled: max 5.091', distance_text(comparison))

    def test_the_drawing_left_is_plus_y(self):
        """The catalog looks from the grease nipple end, the X section from the other end."""
        spec = dict(stroke_pt=.5, clip=(0, 0, 100, 100), size_mm=(10., 10.), origin_mm=(0., 5.))
        paths = [dict(op='stroke', width=.5, items=[['l', (10, 10), (30, 30)]])]
        to_mm = proof.frame(paths, 'assembly', spec)[3]
        self.assertEqual((to_mm((10, 30))[0], to_mm((30, 30))[0]), (5.0, -5.0))

    def test_proof_uses_an_existing_face_of_the_first_body(self):
        # The shared runner reads only the first body's edges, not a slice of
        # all bodies. Verify the selected plane is an actual extrusion end.
        for code in codes()[0]:
            part = reader.parse(code)
            spec = proof.drawing(code)
            commands = recipe(DESIGNS[part.kind])
            names = layout.parameters(part)
            plane = next(c['params']['plane'] for c in commands
                         if c['command'] == 'sketch.create')
            self.assertAlmostEqual(spec['at'], value(plane['origin'][0], names), msg=code)
            rail = part.kind != 'block'
            self.assertEqual(proof.comparison_kind(code), 'rail' if rail else 'block')
            row = reader.RAILS[part.size] if rail else part.spec
            self.assertEqual(spec['size_mm'],
                             tuple(float(row[k]) for k in (('WR', 'HR') if rail else ('W', 'H'))))

    def test_rail_height_is_a_span_not_an_absolute_coordinate(self):
        # A displaced rail must not hide a short section by keeping its top
        # at the catalog height. The spec checker handles the base datum.
        for size, rail in reader.RAILS.items():
            code = next(code for code in codes()[0]
                        if reader.parse(code).kind == 'rail'
                        and reader.parse(code).size == size)
            width, height = float(rail['WR']), float(rail['HR'])
            props = {'bbox': (-width/2, width/2, 1, height)}
            rows = proof.dimensions(code, props, {})
            hr = next(row for row in rows if row['item'] == 'HR')
            self.assertEqual(hr['ours'], height - 1, size)
            self.assertGreater(abs(hr['printed'] - hr['ours']), hr['tol'], size)

    def test_assembly_proof_does_not_claim_to_measure_block_or_strip(self):
        code = 'CRGW35CC2R440ZAPII+CS'
        rail = reader.RAILS['35']
        props = {'bbox': (-float(rail['WR'])/2, float(rail['WR'])/2, 0, float(rail['HR']))}
        rows = proof.dimensions(code, props, {})
        self.assertEqual([r['item'] for r in rows], ['WR', 'HR'])
        self.assertTrue(all(abs(r['printed'] - r['ours']) < .005 for r in rows))
        self.assertTrue(any('only the rail' in note for note in proof.notes(code, props, {})))

    def test_the_rail_outline_is_the_chain_from_the_lowest_stroke(self):
        def stroke(a, b):
            return {'op': 'stroke', 'width': .5, 'items': [('l', a, b)]}
        rail = [stroke((2, 10), (8, 10)), stroke((8, 10), (8, 5))]
        block = [stroke((0, 7), (5, 3)), stroke((5, 3), (10, 7))]
        spec = {'stroke_pt': .5, 'clip': [0, 0, 20, 20]}
        self.assertEqual(proof.select(rail + block, 'rail', spec), rail)
        self.assertEqual(proof.select(rail + block, 'block', spec), block)
        self.assertEqual(proof.select(rail + block, 'assembly', spec), rail + block)


class AssemblyEndProjectionTests(unittest.TestCase):
    @staticmethod
    def rectangle(at, half_width, low, high):
        import math
        points = [(at, -half_width, low), (at, half_width, low),
                  (at, half_width, high), (at, -half_width, high)]
        return {'edges': [dict(index=i, start=a, end=b,
                               mid=[(x+y)/2 for x, y in zip(a, b)],
                               length=math.dist(a, b))
                          for i, (a, b) in enumerate(zip(points, points[1:]+points[:1]))]}

    def test_existing_end_planes_for_every_assembly_example(self):
        accepted, _ = codes()
        for code in accepted:
            part = reader.parse(code)
            if part.kind != 'assembly':
                continue
            with self.subTest(code=code):
                values = layout.parameters(part)
                at = values['blk_start'] + (values['blk_len']-values['body_len'])/2
                rail = self.rectangle(0, values['rail_w']/2, 0, values['rail_h'])
                block = self.rectangle(at, values['blk_w']/2, values['blk_bot'], values['blk_top'])
                rp, bp = proof.assembly_sections(code, rail, block)
                self.assertEqual(rp['bbox'], [-values['rail_w']/2, values['rail_w']/2, 0, values['rail_h']])
                self.assertEqual(bp['bbox'], [-values['blk_w']/2, values['blk_w']/2,
                                              values['blk_bot'], values['blk_top']])
                with self.assertRaisesRegex(ValueError, 'no edges'):
                    proof.assembly_sections(code, rail, self.rectangle(at+1, 1, 0, 1))

    def test_assembly_hook_reuses_repository_catalog_cache(self):
        from unittest.mock import Mock, patch
        # Stub for the whole invocation: importing this hook must not need pypdf.
        drawing = types.ModuleType('runtime.proof.drawing')
        pdf = ROOT / '.proof' / 'sources' / 'catalog.pdf'
        drawing.fetch = Mock(return_value=pdf)
        host = ROOT / '.lane' / 'proof-hook-test' / 'host.sc'
        build = {'host': str(host)}
        code = 'CRGW35CC2R440ZAPII+CS'
        with patch.dict(sys.modules, {'runtime.proof.drawing': drawing}), \
                patch.object(Path, 'is_file', return_value=False), \
                patch.object(proof, 'write_assembly_overlay') as write:
            self.assertEqual(proof.independent(code, {}, build), [])
            write.assert_not_called()
        with patch.dict(sys.modules, {'runtime.proof.drawing': drawing}), \
                patch.object(Path, 'is_file', return_value=True), \
                patch.object(proof, 'write_assembly_overlay') as write:
            self.assertEqual(proof.independent(code, {}, build), [])
            drawing.fetch.assert_called_once_with(proof.URL, ROOT / '.proof' / 'sources')
            write.assert_called_once_with(code, build, pdf, host.parent)
            drawing.fetch.reset_mock()
            write.reset_mock()
            self.assertEqual(proof.independent('CRGH15CAZAP+CS', {}, build), [])
            drawing.fetch.assert_not_called()
            write.assert_not_called()

    def test_standalone_code_cannot_claim_an_assembly_projection(self):
        with self.assertRaisesRegex(ValueError, 'requires a rail with blocks'):
            proof.assembly_sections('CRGH15CAZAP+CS', {}, {})


class AssemblyCoverageTests(unittest.TestCase):
    def test_every_model_has_an_assembly_case(self):
        # N (rail side to block side) is only measurable with a rail present.
        accepted, _ = codes()
        parts = [reader.parse(code) for code in accepted]
        covered = {part.model for part in parts if part.kind == 'assembly'}
        self.assertEqual(covered, set(reader.BLOCKS))

if __name__ == '__main__':
    unittest.main()

class DrawnSteelSteps(unittest.TestCase):
    def test_top_flats_preserve_printed_height(self):
        for model in reader.BLOCKS:
            v = layout.block(model)
            self.assertGreater(v['blk_top'] - v['td'] - v['blk_bot'], 0)
            if model.startswith('CRGW'):
                self.assertAlmostEqual(v['td'], v['blk_top']*.010416667)
            else:
                self.assertGreater(v['td'], 0)
        self.assertAlmostEqual(layout.block('CRGH35CA')['td'], .5, places=3)
        self.assertAlmostEqual(layout.block('CRGL35CA')['td'], .5, places=3)

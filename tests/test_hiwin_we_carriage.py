"""Recipe-driven geometry test for the WE block and rail-with-blocks design.

A small box-and-cylinder evaluator runs the committed recipe for a
configuration and feeds the resulting bounds and faces to the independent
checker. It makes no SolidCraft claim; it keeps the recipe, the design tables,
the configuration rows and the checker consistent with each other.
"""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GENERATOR = ROOT / 'vendors/hiwin/we/guideway'
NAME = 'hiwin_we_carriage_test'
SPEC = importlib.util.spec_from_file_location(
    NAME, GENERATOR / 'src/__init__.py', submodule_search_locations=[str(GENERATOR / 'src')])
PKG = importlib.util.module_from_spec(SPEC)
sys.modules[NAME] = PKG
SPEC.loader.exec_module(PKG)
catalogue = importlib.import_module(NAME + '.catalogue')
check = importlib.import_module(NAME + '.check')
tables = importlib.import_module(NAME + '.tables')

DESIGN = GENERATOR / 'parametric/we-carriage'
COMMANDS = json.loads((DESIGN / 'we-carriage.recipe.json').read_text())['commands']
CONFIGS = {}
for command in COMMANDS:
    if command['command'] == 'config.row':
        row = command['params']
        CONFIGS[row['name']] = dict(CONFIGS.get(row.get('from'), {}), **row['values'])


def configuration(part):
    model = f"WE{part.fields['shape']}{part.size}C{part.fields['mount']}"
    if part.kind == 'block':
        return model + '_block'
    return f"{model}_{part.fields['rail_mount']}{'1' if part.fields['count'] == '1' else 'n'}"


def parameters(part):
    """The configuration row, then what the code reader sets for this code."""
    key = configuration(part)
    if set(part.options) & {'ZZ', 'KK'}:
        key += '_scraper'
    values = CONFIGS[key]
    result = {k[6:]: float(v) for k, v in values.items() if k.startswith('param:')}
    result.update(total_l=float(part.spec['L']), block_y=0)
    if part.kind == 'assembly':
        count = int(part.fields['count'])
        result.update(rail_length=part.length, end_distance=part.end, hole_count=part.stations,
                      block_count=count, block_pitch=part.length / count, block_y=part.length / (2 * count))
    suppressed = {k[9:] for k, v in values.items() if k.startswith('suppress:') and v}
    return result, suppressed


def plane(axis, at):
    normal = [0, 0, 0]
    normal[axis] = 1
    return {'plane_normal': normal, 'centroid': at}


def run(part):
    """-> (bodies, faces by body) of the recipe for one code."""
    values, suppressed = parameters(part)
    bodies = {}

    def ev(expression):
        return float(eval(str(expression), {'__builtins__': {}}, values))

    def face(body, item):
        bodies[body]['faces'].append(item)

    def floors(name, target, base, height):
        """A hole end inside the body leaves a planar floor or step on its axis,
        except below a flange, where the hole passes through."""
        body = bodies[target]
        if name.endswith('ShoulderClearance'):
            # This joins the same-radius threaded flange bore above and
            # exits below the body; neither end leaves a planar floor.
            return
        through_flange = (name.endswith('Hole') and 'Center' not in name
                          and part.kind != 'rail' and part.fields['shape'] == 'W')
        for z in (base[2], base[2] + height):
            if body['low'][2] + 1e-9 < z < body['high'][2] - 1e-9 and not (through_flange and z == base[2]):
                level = plane(2, [base[0], base[1], round(z, 9)])
                if level not in body['faces']:
                    face(target, level)

    sketch = None
    points = []
    holes = []
    for command in COMMANDS:
        p = command['params']
        if command['command'] == 'sketch.create':
            sketch = p['plane']
        elif command['command'] == 'sketch.line':
            points = [[ev(q) for q in point] for point in p['points']]
        if not command['command'].startswith('solid.') or p.get('name') in suppressed:
            continue
        if command['command'] == 'solid.extrude':
            origin = [ev(q) for q in sketch['origin']]
            polygon = [(x + origin[0], -y + origin[2]) for x, y in points]
            depth = ev(p['distance'])
            if p.get('body_name'):
                low = [min(x for x,z in polygon), origin[1], min(z for x,z in polygon)]
                high = [max(x for x,z in polygon), origin[1]+depth, max(z for x,z in polygon)]
                bodies[p['body_name']] = dict(low=low, high=high, faces=[])
            else:
                for target in p['targets']:
                    body = bodies[target]
                    if p['name'].startswith('UpperCorner'):
                        for f in body['faces']:
                            if f.get('area') and abs(f['plane_normal'][0]) == 1:
                                edge = f['centroid'][0]
                                levels = [z for x, z in polygon if abs(x-edge) < 1e-9]
                                if levels:
                                    removed = body['high'][2] - min(levels)
                                    f['centroid'][2] -= removed / 2
                                    f['area'] -= removed * (body['high'][1]-body['low'][1])
                    y = (body['low'][1]+body['high'][1])/2
                    for a,b in zip(polygon, polygon[1:]+polygon[:1]):
                        if max(a[1], b[1]) <= body['low'][2]:
                            continue
                        if a[0] == b[0] and body['low'][0] <= a[0] <= body['high'][0]:
                            face(target, plane(0, [a[0], y, (a[1]+b[1])/2]))
                        elif a[1] == b[1]:
                            face(target, plane(2, [(a[0]+b[0])/2, y, a[1]]))
        elif command['command'] == 'solid.box':
            low = [ev(v) for v in p['corner']]
            high = [low[0] + ev(p['length']), low[1] + ev(p['width']), low[2] + ev(p['height'])]
            if p['operation'] == 'new':
                bodies[p['body_name']] = dict(low=low, high=high, faces=[])
                face(p['body_name'], plane(2, [0, (low[1] + high[1]) / 2, high[2]]))
                continue
            for target in p['targets']:
                body = bodies[target]
                if p['name'].startswith('SideStep'):
                    edge = body['low'][0] if p['name'].endswith('Left') else body['high'][0]
                    level = plane(0, [edge, (low[1]+high[1])/2, (high[2]+body['high'][2])/2])
                    level['area'] = (body['high'][2]-high[2]) * (body['high'][1]-body['low'][1])
                    face(target, level)
                elif p['name'] == 'RailChannel':
                    y = (body['low'][1] + body['high'][1]) / 2
                    face(target, plane(0, [low[0], y, (body['low'][2] + high[2]) / 2]))
                    face(target, plane(0, [high[0], y, (body['low'][2] + high[2]) / 2]))
                    face(target, plane(2, [0, y, high[2]]))
                else:
                    inner = [max(low[0], body['low'][0]), min(high[0], body['high'][0])]
                    y = (body['low'][1] + body['high'][1]) / 2
                    face(target, plane(2, [sum(inner) / 2, y, high[2]]))
        elif command['command'] == 'solid.cylinder':
            base = [ev(v) for v in p['base']]
            radius, height = ev(p['diameter']) / 2, ev(p['height'])
            axis = 'XYZ'.index(p['axis'])
            direction = [int(i == axis) for i in range(3)]
            wall = {'centroid': [base[i] + (height / 2 if i == axis else 0) for i in range(3)], 'cylinder': {'radius': radius, 'origin': base, 'axis': direction}}
            if p['operation'] == 'new':
                low = [v if i == axis else v - radius for i, v in enumerate(base)]
                high = [v + height if i == axis else v + radius for i, v in enumerate(base)]
                bodies[p['body_name']] = dict(low=low, high=high, faces=[wall])
                continue
            for target in p['targets']:
                face(target, wall)
                if axis == 2:
                    holes.append((p['name'], target, base, height))
                    floors(p['name'], target, base, height)
        elif command['command'] == 'solid.pattern.rectangular':
            count, spacing = int(ev(p['count1'])), ev(p['spacing1'])
            for i in range(1, count):
                if 'bodies' in p:
                    for name in p['bodies']:
                        clone = copy.deepcopy(bodies[name])
                        clone['low'][1] += i * spacing
                        clone['high'][1] += i * spacing
                        for item in clone['faces']:
                            key = 'centroid' if 'centroid' in item else None
                            target = item[key] if key else item['cylinder']['origin']
                            target[1] += i * spacing
                            if key and item.get('cylinder'): item['cylinder']['origin'][1] += i * spacing
                        bodies[f'{name} ({i + 1})'] = clone
                else:
                    for name, target, base, height in [h for h in holes if h[0] in p['features']]:
                        original = next(c['params'] for c in COMMANDS if c['params'].get('name') == name)
                        moved = [base[0], base[1] + i * spacing, base[2]]
                        face(target, {'cylinder': {'radius': ev(original['diameter']) / 2,
                                                   'origin': moved, 'axis': [0, 0, 1]}})
                        floors(name, target, moved, height)
    listed = [{'name': name, 'closed': True, 'bbox': {'min': b['low'], 'max': b['high']}}
              for name, b in bodies.items()]
    return listed, {name: b['faces'] for name, b in bodies.items()}


def rows(code, edit=None):
    part = catalogue.parse(code)
    bodies, faces = run(part)
    if edit:
        edit(bodies, faces)
    return check.evaluate_carriage(part, bodies, faces).rows


def failures(result):
    return [r for r in result if r[0] is False]


MODELS = list(catalogue.BLOCKS)


def plane_down(at):
    return {'plane_normal': [0, 0, -1], 'centroid': at}


class Recipe(unittest.TestCase):
    def test_every_block_model_and_protection_option_measures_as_printed(self):
        for model in MODELS:
            for option in ('', '+ZZ', '+KK', '+DD'):
                with self.subTest(code=model + option):
                    self.assertEqual(failures(rows(model + 'Z0C' + option)), [])

    def test_beveled_side_face_measures_land_to_step_and_rejects_displacement(self):
        # Real model.faces fields: the upper bevel ends at 26.5, while
        # the top land is 27 and the step is 17 (S1 p.73, S2 corners).
        for sign in (-1, 1):
            for shift in (0, .1):
                def edit(bodies, faces):
                    for f in faces['Block']:
                        if f.get('plane_normal') and abs(f['centroid'][0]-sign*31) < .005:
                            f.update(area=492.1-shift*51.8,
                                     centroid=[sign*31, 0, 21.75+shift/2])
                result = rows('WEH27CAZAP', edit)
                label = 'T left' if sign < 0 else 'T right'
                row = next(r for r in result if r[1] == label)
                self.assertEqual(row[0], shift == 0)

    def test_side_step_and_thread_depth_are_independent(self):
        for model in MODELS:
            for side, sign in (('left', -1), ('right', 1)):
                def no_step(bodies, faces):
                    edge = sign * float(catalogue.BLOCKS[model]['W']) / 2
                    faces['Block'][:] = [f for f in faces['Block']
                        if not (f.get('plane_normal') and abs(f['plane_normal'][0]) > .99
                                and abs(f['centroid'][0] - edge) < .005)]
                result = rows(model + 'ZAP', no_step)
                self.assertIs(next(r for r in result if r[1] == 'T ' + side)[0], False)
                self.assertFalse(any(r[0] is False and 'hole' in r[1] for r in result))
            if model.startswith('WEH'):
                def bad_thread(bodies, faces):
                    for f in faces['Block']:
                        if f.get('plane_normal') and abs(f['plane_normal'][2]) > .99 and abs(f['centroid'][0]) > 1:
                            f['centroid'][2] += .2
                result = rows(model + 'ZAP', bad_thread)
                self.assertTrue(any(r[0] is False and 'Mxl length' in r[1] for r in result))
                self.assertTrue(all(r[0] is True for r in result if r[1] in ('T left', 'T right')))

    def test_every_step_is_inside_the_body(self):
        for model in MODELS:
            values = tables.block_values(model)
            top, under, depth = (float(values[k]) for k in ('block_h', 'under_h', 'side_t'))
            self.assertLess(under, top - depth, model)
            self.assertLess(top - depth, top, model)
            self.assertGreater(float(values['side_setback']), 0, model)

    def test_every_model_as_rail_with_blocks_in_both_mountings(self):
        for model in MODELS:
            for mounting in 'RT':
                for count in (1, 3):
                    for option in ('', '+ZZ', '+KK', '+DD'):
                        code = f'{model}{count}{mounting}1000ZAP{option}'
                        with self.subTest(code=code):
                            self.assertEqual(failures(rows(code)), [])

    def test_every_printed_cell_has_a_row(self):
        names = {'Mxl': ('front left hole Mxl diameter', 'front left hole Mxl length'), 'M': ('front left hole M',),
                 'T': ('T left', 'T right'), 'WR': ('rail: WR',), 'HR': ('rail: HR',),
                 'WB': ('rail: station 1 WB',), 'P': ('rail: station 2 P',), 'E': ('rail: first E',),
                 'D': ('rail: station 1 left D',), 'd': ('rail: station 1 left d',),
                 'h': ('rail: station 1 left h',), 'H': ('assembly H',), 'H1': ('assembly H1',),
                 'N': ('assembly N left',), 'B1': ('B1 left',), 'K1': ('front K1',), 'K2': ('front K2',),
                 'H3': ('front H3',), 'rail_kg_m': ('rail: rail kg/m',), 'block_kg': ('block kg',),
                 'bolt': ('mounting bolt',)}
        ratings = {'model', 'source', 'page', 'status', 'load_dynamic', 'load_static', 'MR', 'MP', 'MY'}
        for model in MODELS:
            labels = {r[1] for r in rows(model + '1R1000ZAP')}
            for column, value in catalogue.BLOCKS[model].items():
                if column in ratings or value == '-':
                    continue
                for label in names.get(column, (column,)):
                    self.assertIn(label, labels, f'{model} {column}')

    def test_protection_table_cells_keep_independent_rows_and_citations(self):
        # Cover every option cell on p.69, rather than checking only the
        # default L on the main block table. Maximum envelopes and missing
        # accessories must remain explicit gaps until geometry exists.
        protection = {int(r['size']): r for r in catalogue.read('protection')}
        seals = {int(r['size']): r for r in catalogue.read('seals')}
        for model in MODELS:
            size = int(model[3:5])
            for option in ('SS', 'ZZ', 'DD', 'KK'):
                for mounting in ('', '1R1000', '1T1000'):
                    code = model + mounting + 'ZAP' + ('' if option == 'SS' else '+' + option)
                    with self.subTest(code=code):
                        measured = rows(code)
                        by_name = {r[1]: r for r in measured}
                        length = by_name['L']
                        self.assertIs(length[0], True)
                        self.assertEqual(float(length[2]), float(protection[size][option]))
                        for label, expected, page in (
                                ('L maximum', protection[size][option + '_max'], 69),):
                            row = by_name[label]
                            self.assertEqual(row[0], 'GAP')
                            self.assertEqual(float(row[2]), float(expected))
                            self.assertIn('S1', row[5])
                            self.assertIn(f'p.{page}', row[5])
                            self.assertIn('DECLARED GAP:', row[6])
                        for side in ('front', 'back'):
                            seal = by_name[side + ' seal_t1']
                            self.assertIs(seal[0], True)
                            self.assertEqual(float(seal[2]), float(seals[size]['seal_t1']))
                            self.assertIn('p.68', seal[5])


    def test_extra_body_without_bounds_cannot_escape_classification(self):
        # A closed body with no bounds used to be skipped by classify(), so
        # every expected group count and dimension could still pass.
        for suffix in ('ZAP', '1R1000ZAP', '3T1000ZAP'):
            with self.subTest(suffix=suffix):
                def extra(bodies, faces):
                    bodies.append({'name': 'Unexpected', 'closed': True})
                result = rows('WEH17CA' + suffix, extra)
                self.assertEqual([r[1] for r in failures(result)], ['total body count'])

    def test_masses_are_gaps_and_never_passes(self):
        for row in rows('WEW35CC2R1000ZAP'):
            if 'kg' in row[1]:
                self.assertEqual(row[0], 'GAP')

    def test_scraper_thickness_and_seating_are_independent(self):
        for model in MODELS:
            for option in ('ZZ', 'KK'):
                for side in ('Front', 'Back'):
                    code = model + 'Z0C+' + option
                    baseline = rows(code)
                    self.assertEqual(failures(baseline), [])
                    label = side.lower() + ' scraper_t2'
                    self.assertIs(next(r for r in baseline if r[1] == label)[0], True)
                    def thin(bodies, faces):
                        body = next(b for b in bodies if b['name'] == 'Scraper' + side)
                        body['bbox']['max'][1] -= .1
                    self.assertIn(label, [r[1] for r in failures(rows(code, thin))])
                    def shift(bodies, faces):
                        body = next(b for b in bodies if b['name'] == 'Scraper' + side)
                        for bound in ('min', 'max'):
                            body['bbox'][bound][1] += .1
                    result = rows(code, shift)
                    self.assertIn(side.lower() + ' scraper seating', [r[1] for r in failures(result)])
                    self.assertIs(next(r for r in result if r[1] == label)[0], True)

    def test_seal_thickness_and_seating_fail_independently(self):
        for model in MODELS:
            for side in ('Front', 'Back'):
                with self.subTest(model=model, side=side):
                    def thin(bodies, faces):
                        seal = next(b for b in bodies if b['name'] == 'Seal' + side)
                        seal['bbox']['max'][1] -= .1
                    labels = [r[1] for r in failures(rows(model + 'ZAP', thin))]
                    self.assertIn(side.lower() + ' seal_t1', labels)

                    def shift(bodies, faces):
                        seal = next(b for b in bodies if b['name'] == 'Seal' + side)
                        for bound in ('min', 'max'):
                            seal['bbox'][bound][1] += .1
                    result = rows(model + 'ZAP', shift)
                    self.assertIn(side.lower() + ' seal seating', [r[1] for r in failures(result)])
                    self.assertIs(next(r for r in result if r[1] == side.lower() + ' seal_t1')[0], True)

    def test_wrong_geometry_fails(self):
        def move(name, axis, delta, kind):
            def edit(bodies, faces):
                for item in sorted(faces[name], key=lambda f: f.get('centroid', [0, 0, 0])[axis], reverse=True):
                    if kind == 'cylinder' and 'cylinder' in item and abs(item['cylinder']['axis'][axis]) == 1:
                        item['cylinder']['radius'] += delta
                        return
                    if kind == 'plane' and 'centroid' in item and item['plane_normal'][axis] == 1:
                        item['centroid'][axis] += delta
                        return
                raise AssertionError('nothing to alter')
            return edit

        def widen(bodies, faces):
            next(b for b in bodies if b['name'] == 'Block')['bbox']['max'][0] += .1

        def short_nipple(bodies, faces):
            next(b for b in bodies if b['name'] == 'Nipple')['bbox']['min'][1] += .1

        def no_cap(bodies, faces):
            bodies[:] = [b for b in bodies if b['name'] != 'CapBack']

        for code in ('WEH27CA1R1000ZAP', 'WEW17CC1T1000ZAP'):
            for edit in (move('Block', 2, .1, 'cylinder'), move('Block', 0, .1, 'plane'),
                         move('CapFront', 0, .1, 'cylinder'), widen, short_nipple, no_cap):
                self.assertTrue(failures(rows(code, edit)), code)

    def test_each_flange_shoulder_thickness_is_independent(self):
        for size in (17, 21, 27, 35, 50):
            for suffix in ('ZAP', '1R1000ZAP', '1T1000ZAP'):
                code = f'WEW{size}CC{suffix}'
                for side, sign in (('left', -1), ('right', 1)):
                    for delta in (-.1, .1):
                        def edit(bodies, faces):
                            spec = catalogue.BLOCKS[f'WEW{size}CC']
                            height = float(spec['H']) - float(spec['T1'])
                            block = next(b for b in bodies if b['name'] == 'Block')
                            center = sum(block['bbox'][edge][1] for edge in ('min', 'max')) / 2
                            shoulder = next(f for f in faces['Block']
                                            if f.get('plane_normal', [0, 0, 0])[2]
                                            and abs(f['centroid'][2] - height) < 1e-8
                                            and sign * f['centroid'][0] > 0
                                            and abs(f['centroid'][1] - center) < 1e-8)
                            shoulder['centroid'][2] += delta
                        with self.subTest(code=code, side=side, delta=delta):
                            result = rows(code, edit)
                            self.assertTrue(any(r[0] is False and r[1] == 'T1 ' + side
                                                for r in result))

    def test_block_bottom_faces_are_not_taken_for_the_flange(self):
        for size in (17, 21, 27, 35, 50):
            def bottoms(bodies, faces):
                box = next(b for b in bodies if b['name'] == 'Block')['bbox']
                y = (box['min'][1] + box['max'][1]) / 2
                for sign in (-1, 1):
                    faces['Block'].append(plane_down([sign * box['max'][0] * .5, y, box['min'][2]]))
            with self.subTest(size=size):
                self.assertEqual(failures(rows(f'WEW{size}CCZ0H', bottoms)), [])

    def test_detached_or_overlapping_caps_fail_even_with_correct_overall_length(self):
        for model in MODELS:
            for cap_name, edge, label in (('CapFront', 'max', 'front'),
                                          ('CapBack', 'min', 'back')):
                for delta in (-.1, .1):
                    def edit(bodies, faces):
                        cap = next(b for b in bodies if b['name'] == cap_name)
                        cap['bbox'][edge][1] += delta
                    with self.subTest(model=model, cap=cap_name, delta=delta):
                        result = rows(model + 'Z0C', edit)
                        self.assertFalse(next(r for r in result if r[1] ==
                                              label + ' cap seated on steel body')[0])
                        self.assertTrue(next(r for r in result if r[1] == 'L')[0])

    def test_asymmetric_end_extensions_fail_even_with_correct_overall_length(self):
        for model in MODELS:
            for option in ('SS', 'ZZ', 'DD', 'KK'):
                code = model + 'ZAP' + ('' if option == 'SS' else '+' + option)
                for delta in (-.1, .1):
                    def edit(bodies, faces):
                        for name, edge in (('CapFront', 'min'), ('CapBack', 'max')):
                            cap = next(b for b in bodies if b['name'] == name)
                            cap['bbox'][edge][1] += delta
                    with self.subTest(code=code, delta=delta):
                        result = rows(code, edit)
                        self.assertTrue(next(r for r in result if r[1] == 'L')[0])
                        for end in ('front', 'back'):
                            row = next(r for r in result if r[1] == end + ' end extension (L-L1)/2')
                            self.assertFalse(row[0])
                            self.assertIn('derived from L and L1', row[6])

    def test_displaced_middle_mounting_column_fails_for_every_six_hole_model(self):
        # Keep the outer B/C spans and every bore diameter/depth unchanged.
        # Move the middle bores and their floors together to isolate position.
        def shift_middle(bodies, faces):
            for item in faces['Block']:
                if 'cylinder' in item and abs(item['cylinder']['axis'][2]) == 1:
                    point = item['cylinder']['origin']
                elif item.get('plane_normal', [0, 0, 0])[2] == 1:
                    point = item['centroid']
                else:
                    continue
                if abs(point[0]) < 1e-6:
                    point[0] += .2

        for model in MODELS:
            if model[2] == 'H' and int(model[3:5]) < 27:
                continue
            for suffix in ('ZAP', '1R1000ZAP', '2T1000ZAP'):
                code = model + suffix
                with self.subTest(code=code):
                    failed = failures(rows(code, shift_middle))
                    self.assertTrue(any('center hole transverse position' in r[1] for r in failed))
                    self.assertFalse(any(r[1].endswith((' B', ' C')) for r in failed))

    def test_extra_mounting_hole_floors_fail_for_every_model(self):
        def extra_floor(bodies, faces):
            # Preserve the existing nominal bores and their printed depths.
            # Insert an extra coaxial floor below the highest real shoulder.
            holes = check.cylinders_along(faces['Block'], 2)
            x, y, _ = holes[0]['origin']
            floors = check.on_axis_depths(faces['Block'], [(x, y)])[0]
            faces['Block'].append(plane(2, [x, y, min(floors, default=holes[0]['origin'][2]) - .1]))

        for model in MODELS:
            for suffix in ('ZAP', '1R1000ZAP', '2T1000ZAP'):
                code = model + suffix
                with self.subTest(code=code):
                    self.assertEqual(failures(rows(code)), [])
                    failed = failures(rows(code, extra_floor))
                    self.assertTrue(any('internal floor count' in r[1] for r in failed))

    def test_unintended_cross_drilled_steel_holes_fail(self):
        def cross_hole(bodies, faces):
            hole = copy.deepcopy(check.cylinders_along(faces['Block'], 2)[0])
            hole['axis'] = [1, 0, 0]
            faces['Block'].append({'cylinder': hole})

        for model in MODELS:
            for suffix in ('ZAP', '1R1000ZAP', '2T1000ZAP'):
                code = model + suffix
                with self.subTest(code=code):
                    result = rows(code, cross_hole)
                    self.assertTrue(any(r[0] is False and
                                        r[1].endswith('other steel body cylindrical walls')
                                        for r in result))

    def test_assembly_fit_uses_measured_positions(self):
        def translate(names, delta):
            def edit(bodies, faces):
                for body in bodies:
                    if body['name'] not in names:
                        continue
                    for edge in ('min', 'max'):
                        body['bbox'][edge][1] += delta
                    for face in faces[body['name']]:
                        point = face.get('centroid')
                        if point is None:
                            point = face['cylinder']['origin']
                        point[1] += delta
            return edit

        for model in MODELS:
            for mounting in 'RT':
                code = model + '2' + mounting + '1000ZAP'
                first = ['Block', 'CapFront', 'CapBack', 'Nipple']
                for delta, label in ((-500, 'rail start clearance'),
                                     (1000, 'rail end clearance'),
                                     (500, 'previous block clearance')):
                    with self.subTest(code=code, delta=delta):
                        result = rows(code, translate(first, delta))
                        self.assertTrue(any(r[0] is False and label in r[1] for r in result))
                        self.assertFalse(any(r[0] is False and r[1].endswith('assembly H') for r in result))

    def test_body_names_are_not_assumed(self):
        def rename(bodies, faces):
            for index, body in enumerate(bodies):
                faces[f'Body {index}'] = faces.pop(body['name'])
                body['name'] = f'Body {index}'

        self.assertEqual(failures(rows('WEW50CC2R1000ZAP', rename)), [])


class PrintedGapCoverage(unittest.TestCase):
    def test_bolt_cap_dimensions_belong_to_top_rails_including_assemblies(self):
        for model in catalogue.BLOCKS:
            for mounting in ('R', 'T'):
                for option in ('', '+RC'):
                    code = model + '2' + mounting + '1000ZAP' + option
                    with self.subTest(code=code):
                        result = rows(code)
                        caps = [r for r in result if r[1].startswith('rail: bolt cap ') and r[1].endswith((': cap_D', ': cap_H'))]
                        self.assertEqual(len(caps), 4 * catalogue.parse(code).stations if mounting == 'R' else 0)
                        printed = catalogue.PROTECTION[catalogue.parse(code).size]
                        for row in caps:
                            self.assertIs(row[0], True)
                            self.assertEqual(float(row[2]), float(printed[row[1].rsplit(': ', 1)[1]]))
                            self.assertIn('p.69 Table 2-3-13', row[5])
                            self.assertAlmostEqual(float(row[2]), float(row[3]))
                        standalone = rows(model + 'ZAP')
                        self.assertFalse(any(r[1] in ('cap_D', 'cap_H') for r in standalone))

    def test_caps_reject_missing_moved_thin_and_wrong_diameter_bodies(self):
        for model in catalogue.BLOCKS:
            for count in (1, 3):
                code = model + str(count) + 'R1000ZAP'
                for fault in ('missing', 'moved', 'thin', 'diameter', 'open'):
                    def mutate(bodies, faces):
                        cap = next(b for b in bodies if check.is_bolt_cap(b))
                        if fault == 'missing':
                            bodies.remove(cap)
                        elif fault == 'open':
                            cap['closed'] = False
                        elif fault == 'thin':
                            cap['bbox']['min'][2] += .1
                        else:
                            for edge in ('min', 'max'):
                                delta = .2 if fault == 'moved' or edge == 'max' else -.2
                                cap['bbox'][edge][0] += delta
                                if fault == 'diameter':
                                    cap['bbox'][edge][1] += delta
                    with self.subTest(code=code, fault=fault):
                        self.assertTrue(failures(rows(code, mutate)))

    def test_protection_dimensions_remain_cited_gaps_for_every_option(self):
        from runtime.check import Rows
        for model in catalogue.BLOCKS:
            for option in ('SS', 'ZZ', 'DD', 'KK'):
                code = model + 'ZAP' + ('' if option == 'SS' else '+' + option)
                with self.subTest(code=code):
                    part = catalogue.parse(code)
                    result = Rows()
                    check.block_gaps(part, result)
                    gaps = {r[1]: r for r in result.rows}
                    self.assertEqual(gaps['bottom seals'][0], 'GAP')
                    self.assertIn('printed p.68', gaps['bottom seals'][5])
                    self.assertIn('not modeled', gaps['bottom seals'][6])
                    printed = catalogue.PROTECTION[part.size]
                    for label, value, page in (
                            ('L maximum', printed[option + '_max'], '69'),
                            ('block kg', part.spec['block_kg'], part.spec['page'])):
                        row = gaps[label]
                        self.assertEqual(row[0], 'GAP')
                        self.assertEqual(row[2], value)
                        self.assertIn('printed p.' + page, row[5])
                        self.assertIn('DECLARED GAP:', row[6])
                    self.assertEqual(part.spec['L'], printed[option])


class Design(unittest.TestCase):
    def test_reader_parameters_exist_and_rows_match_the_manifest(self):
        import tomllib
        manifest = tomllib.loads((DESIGN / 'generator.toml').read_text())
        self.assertEqual(set(manifest['rows']), set(CONFIGS))
        self.assertEqual(len(CONFIGS), len(MODELS) * 10)
        added = {c['params']['name'] for c in COMMANDS if c['command'] == 'parameters.add'}
        reader = (DESIGN / 'generator.rhai').read_text()
        for column in (*tables.BLOCK_COLUMNS, *tables.RAIL_COLUMNS):
            self.assertIn(column, added)
            self.assertIn(f'"{column}"', reader)
        for name in ('total_l', 'block_y', 'block_pitch', 'block_count', 'rail_length', 'end_distance',
                     'hole_count', 'shape', 'code_tail'):
            self.assertIn(name, added)
            self.assertIn(f'params.{name}', reader)

    def test_committed_tables_and_values(self):
        import csv
        for name, expected in tables.tables('we-carriage').items():
            with (DESIGN / 'tables' / name).open(newline='') as stream:
                self.assertEqual(list(csv.reader(stream)), [[str(v) for v in row] for row in expected])
        for model in MODELS:
            values = tables.block_values(model)
            self.assertGreater(float(values['lower_len']), 0)
            # The nipple clears the rail and stays on the end cap face.
            top = float(values['block_h']) - float(values['nipple_drop'])
            self.assertLessEqual(top + tables.NIPPLE_D / 2, float(values['block_h']))
            self.assertGreaterEqual(top - tables.NIPPLE_D / 2, float(values['rail_h']))
            # Mounting holes end above the rail channel.
            self.assertGreater(float(values['block_h']) - float(values['thread_len']) - float(values['lower_len']),
                               float(values['rail_h']))

    def test_every_cut_of_the_unconfigured_recipe_reaches_its_target(self):
        # SolidCraft builds the recipe before any configuration suppresses a
        # feature, so the default values must give every cut some material.
        values = {c['params']['name']: c['params']['expression'] for c in COMMANDS
                  if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
        values = {k: float(v) for k, v in values.items()}

        def ev(expression):
            return float(eval(str(expression), {'__builtins__': {}}, values))

        bodies = {}
        sketch = None
        points = []
        for command in COMMANDS:
            p = command['params']
            if command['command'] == 'sketch.create':
                sketch = p['plane']
                continue
            elif command['command'] == 'sketch.line':
                points = [[ev(q) for q in point] for point in p['points']]
                continue
            elif command['command'] == 'solid.extrude':
                origin = [ev(q) for q in sketch['origin']]
                low = [min(x for x,z in points), origin[1], min(-z for x,z in points)]
                high = [max(x for x,z in points), origin[1]+ev(p['distance']), max(-z for x,z in points)]
                if p.get('body_name'):
                    bodies[p['body_name']] = (low, high)
                    continue
            elif command['command'] == 'solid.box':
                low = [ev(v) for v in p['corner']]
                high = [low[i] + ev(p[k]) for i, k in enumerate(('length', 'width', 'height'))]
            elif command['command'] == 'solid.cylinder':
                base, radius = [ev(v) for v in p['base']], ev(p['diameter']) / 2
                axis = 'XYZ'.index(p['axis'])
                low = [base[i] - (0 if i == axis else radius) for i in range(3)]
                high = [base[i] + (ev(p['height']) if i == axis else radius) for i in range(3)]
            else:
                continue
            if p.get('operation') == 'new':
                bodies[p['body_name']] = (low, high)
                continue
            for target in p['targets']:
                lo, hi = bodies[target]
                self.assertTrue(all(min(high[i], hi[i]) - max(low[i], lo[i]) > 1e-6 for i in range(3)),
                                f"{p['name']} misses {target}")


class ThroughHoles(unittest.TestCase):
    def test_body_below_the_flange_leaves_the_through_holes_open(self):
        models = [m for m in catalogue.BLOCKS if m.startswith('WEW')]
        self.assertEqual(len(models), 5)
        for model in models:
            values = tables.block_values(model)
            rows = [v for k, v in CONFIGS.items() if k.startswith(model + '_')]
            self.assertTrue(rows)
            for steel_w in {float(values['steel_w'])} | {float(v['param:steel_w']) for v in rows}:
                with self.subTest(model=model, steel_w=steel_w):
                    self.assertLessEqual(steel_w / 2, (float(values['row_b']) - float(values['thread_d'])) / 2 - .5 + 1e-9)


if __name__ == '__main__':
    unittest.main()

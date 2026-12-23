"""MISUMI rack gears: the printed values, the two code readers, the recipe's switches and the check."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry, rhai_depth, rhai_static
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.rgea.rack-gear')
PKG = GEN.dir / 'parametric/rack'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['rack']
RECIPE = json.loads((PKG / 'rack.recipe.json').read_text())['commands']

# 2019 US p.1505, typed from the page: module -> nominal: (teeth, L, economy teeth, economy L)
STEEL = {'1.0': {100: (30, 98.43, 29, 98), 300: (95, 298.45, 94, 303), 500: (159, 499.51, 159, 505)},
         '1.5': {100: (21, 97.64, 20, 101), 300: (63, 296.88, 62, 303), 500: (106, 499.51, 105, 505)},
         '2.0': {100: (15, 96.85, 14, 98), 300: (47, 296.85, 46, 303), 500: (79, 496.37, 79, 505)},
         '2.5': {100: (12, 96, 11, 100), 300: (38, 296, 37, 303), 500: (63, 494.8, 63, 505)},
         '3.0': {100: (10, 95.29, 9, 101), 300: (31, 295.29, 30, 303), 500: (53, 499.51, 52, 505)}}


def read(code):
    """(part number, message) from the checker's reading and from SolidCraft's."""
    try:
        python = GEN.parse(code).code, None
    except ValueError as error:
        python = None, str(error)
    design, message = rhai_reader.read(GEN.dir, code)
    rhai = (None, message) if design is None else (READER.parse(code)[0]['properties']['part_number'], None)
    return python, rhai


def values_of(code):
    reply = READER.parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in RECIPE if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items() if k.startswith('param:')})
    values.update(reply['parameters'])
    done = {}

    def number(value):
        if not isinstance(value, str):
            return value
        return eval(value.replace(' mm', ''), {'__builtins__': {}, 'pi': math.pi}, done)

    for name, value in values.items():                  # in the recipe's order: a parameter uses only earlier ones
        done[name] = float(number(value))
    return done, number


def holds(condition, values):
    if condition['type'] == 'not':
        return not holds(condition['condition'], values)
    return values[condition['parameter']] == float(condition['expression'])


def built(code):
    """What the check would measure: the gaps, holes and threads the recipe leaves switched on for `code`."""
    values, at = values_of(code)
    rules = next(c['params']['rules'] for c in RECIPE if c['command'] == 'config.rule')
    off = {r['effect']['feature'] for r in rules if r['effect']['value'] and holds(r['condition'], values)}
    features = {c['params']['name']: c for c in RECIPE if c['command'].startswith('solid.')}
    L, H, W = values['bar_l'], values['tip_h'], values['wid']

    front, edges = [], []
    sketch = next(c['params'] for c in RECIPE if c['command'] == 'sketch.line')['points']
    profile = [(at(u), at(v)) for u, v in sketch]
    pitch = math.pi * values['mod_m']
    gaps = int(values['gaps'])
    for i in range(gaps):
        for a, b in ((profile[1], profile[2]), (profile[3], profile[0])):
            (u0, v0), (u1, v1) = sorted((a, b), key=lambda p: p[1])
            u = lambda v: i * pitch + u0 + (u1 - u0) * (v - v0) / (v1 - v0)
            low, high = v0, H
            crossings = sorted(v0 + (x - i * pitch - u0) * (v1 - v0) / (u1 - u0) for x in (0, L))
            low, high = max(low, crossings[0]), min(high, crossings[1])
            if high - low > 1e-6:
                front.append(((u(low), low), (u(high), high)))
    top = at(sketch[2][0])
    at_tip = profile[1][0] + (top - profile[1][0]) * (H - profile[1][1]) / (profile[2][1] - profile[1][1])
    ends = [i * pitch for i in range(gaps)]
    for k, center in enumerate(ends):
        low, high = max(center + at_tip, 0), min(center + pitch - at_tip if k + 1 < gaps else L, L)
        if high - low > 1e-6:
            front.append(((low, H), (high, H)))
    for (x0, z0), (x1, z1) in front:
        edges.append({'start': [x0, 0, z0], 'mid': [(x0 + x1) / 2, 0, (z0 + z1) / 2], 'end': [x1, 0, z1]})

    def shifts(name):
        out = [0.0]
        for c in RECIPE:
            p = c['params']
            if c['command'] == 'solid.pattern.rectangular' and name in p['features'] and p['name'] not in off and name != 'Gap':
                out += [k * at(p['spacing1']) for k in range(1, int(at(p['count1'])))]
        return out

    faces, threads = [], []
    for name, c in features.items():
        p = c['params']
        if name in off:
            continue
        if c['command'] == 'solid.cylinder' and name in ('Through', 'Counterbore'):
            x, _, z = [at(v) for v in p['base']]
            radius = at(p['diameter']) / 2
            y0, y1 = (values['cb_z'], W) if name == 'Through' else (0.0, values['cb_z'])
            for dx in shifts(name):
                faces.append({'cylinder': {'radius': radius, 'origin': [x + dx, 0, z], 'axis': [0, 1, 0]}})
                for y in (y0, y1):
                    edges.append({'start': [x + dx + radius, y, z], 'mid': [x + dx - radius, y, z], 'end': [x + dx, y, z + radius]})
        if c['command'] == 'solid.cylinder' and 'Drill' in name:
            base = [at(v) for v in p['base']]
            axis = [1 if a == p['axis'] else 0 for a in 'XYZ']
            for dx in shifts(name):
                radius = at(p['diameter']) / 2
                faces.append({'cylinder': {'radius': radius, 'origin': [base[0] + dx, base[1], base[2]], 'axis': axis}})
                if axis[0]:
                    continue
                for station in (0.0, at(p['height']) - 1):     # the mouth and the end of the drill
                    center = [base[0] + dx, base[1], base[2]]
                    center[axis.index(1)] = station
                    side = 2 if axis[1] else 1
                    other = [center[0], center[1], center[2]]
                    other[side] += radius
                    edges.append({'start': [center[0] + radius, center[1], center[2]],
                                  'mid': [center[0] - radius, center[1], center[2]], 'end': other})
        if c['command'] == 'solid.thread':
            for prefix, drill, axis in (('BotTap', 'BotDrill', 2), ('SideTap', 'SideDrill', 1), ('LeftTap', 'LeftDrill', 0),
                                        ('RightTap', 'RightDrill', 0)):
                if not name.startswith(prefix):
                    continue
                if prefix in ('BotTap', 'SideTap'):
                    drill += name[len(prefix)]                  # one drill and one thread per hole
                assert drill not in off, (name, 'thread without its hole')
                base = [at(v) for v in features[drill]['params']['base']]
                depth = at(p['length'])
                low = L - depth if prefix == 'RightTap' else 0.0
                for dx in shifts(name):
                    point = list(base)
                    point[0] += dx
                    point[axis] = low
                    direction = [1 if i == axis else 0 for i in range(3)]
                    threads.append({'designation': p['designation'], 'axis': direction, 'axis_point': point, 'start': 0, 'end': depth})
    body = {'closed': True, 'bbox': {'min': [0, 0, 0], 'max': [L, W, H]}}
    return {'bodies': [body]}, faces, edges, threads


def failed(code, model=None):
    rows = checker.evaluate(GEN.parse(code), *(model or built(code)))
    return [r[1] for r in rows.rows if r[0] is False]


class Printed(unittest.TestCase):
    def test_steel_lengths_and_teeth(self):
        for module, rows in STEEL.items():
            for nominal, (teeth, length, economy_teeth, economy_length) in rows.items():
                a, b = cat.STANDARD[f'RGEA{module}-{nominal}'], cat.STANDARD[f'RGEAR{module}-{nominal}']
                self.assertEqual((int(a['teeth']), float(a['L'])), (teeth, length), (module, nominal))
                self.assertEqual((int(b['teeth']), float(b['L'])), (economy_teeth, economy_length), (module, nominal))

    def test_pitch_line_is_one_module_below_the_tips(self):
        for key, row in cat.SECTIONS.items():
            self.assertAlmostEqual(float(row['H']) - float(row['h']), float(row['module']), msg=key)
            self.assertAlmostEqual(float(row['P']), math.pi * float(row['module']), delta=0.001, msg=key)

    def test_holes_stay_below_the_modeled_root(self):
        for table in (cat.STANDARD, cat.CONFIGURABLE):
            for key, row in table.items():
                section = cat.SECTIONS[row['section']]
                if 'Z' in row['holes']:
                    self.assertLess(float(row['Z1']), float(section['W']), key)
                if 'ST' in row['holes']:
                    self.assertLess(1.5 * int(row['M'][1:]), float(section['W']), key)

    def test_a_counterbore_never_just_touches_the_root(self):
        codes = [f"{r['type']}{r['module']}-{r['nominal']}-Z" for r in cat.STANDARD.values() if 'Z' in r['holes']]
        codes += [f"{r['type']}{r['module']}Z-{r['l_max']}{'-K2-B200' if r['type'].startswith('LRGEA') else '-A30'}"
                  for r in cat.CONFIGURABLE.values() if 'Z' in r['holes']]
        lowered = set()
        for code in codes:
            values = values_of(code)[0]
            wall = values['root_z'] - values['pitch_h'] / 2 - values['cb_d2'] / 2
            self.assertGreater(wall, 0.009, code)
            if values['ded'] != 1.25:
                lowered.add(code)
        self.assertEqual(lowered, {'RGEAS1.0-300-Z', 'RGEAS1.0-500-Z'})
        self.assertEqual(values_of('RGEAS1.0-300-ST')[0]['ded'], 1.25)

    def test_the_standard_lengths_cite_page_1505(self):
        for table, page in ((cat.STANDARD, '1505'), (cat.CONFIGURABLE, '1506')):
            self.assertEqual({r['page'] for r in table.values()}, {page})
        self.assertEqual({r['page'] for r in cat.TYPES.values()}, {'1505', '1506'})


class Readers(unittest.TestCase):
    def agree(self, code, message=None):
        python, rhai = read(code)
        self.assertEqual(python, rhai, code)
        if message is None:
            self.assertIsNone(python[1], code)
        else:
            self.assertIn(message, python[1] or '', code)

    def test_every_standard_row_and_hole(self):
        for row in cat.STANDARD.values():
            for holes in row['holes'].split('|'):
                self.agree(f"{row['type']}{row['module']}-{row['nominal']}-{holes}")

    def test_every_configurable_row_and_hole(self):
        for row in cat.CONFIGURABLE.values():
            stem = f"{row['type']}{row['module']}"
            for holes in row['holes'].split('|'):
                if holes == 'N':
                    self.agree(f"{stem}N-{row['l_min']}")
                    self.agree(f"{stem}N-{row['l_max']}")
                elif row['type'].startswith('LRGEA'):
                    self.agree(f'{stem}{holes}-{row["l_max"]}-K{row["k_min"]}-B200')
                else:
                    self.agree(f'{stem}{holes}-{row["l_max"]}-A30-B100-C100')

    def test_the_printed_examples(self):
        for code in ('RGEA1.0-500-A', 'RGEAR1.0-500-N', 'RGEAS1.5-500-N-MC4', 'RGEAML1.0Z-450-A50-B150-C150',
                     'RGEAL2.0Z-300-A50-B100-C100-MC4'):
            self.agree(code)
        # p.1506 prints this example at 1800 mm, but its table ends at 980 mm
        for text in ('outside the printed range 500 to 980 mm', 'the drawing heading says 980 or 1980'):
            self.agree('LRGEA2.0ST-1800-K8-B200', text)

    def test_refusals(self):
        for code, message in (
                ('RGEA1-500-A', 'the module is written 1.0'),
                ('RGEA4.0-300-N', 'the module is not listed'),
                ('RGEAB1.0-300-N', 'RGEAB is not offered in module 1.0; offered: 0.5, 0.8'),
                ('RGEAS2.0-300-N', 'listed: 500, 1000'),
                ('RGEA1.0-300', 'write RGEA1.0-<nominal>'),
                ('RGEA1.0-500-HT', 'written A on this page'),
                ('RGEA1.0-100-A', 'offered: N'),
                ('RGEAR1.0-300-A', 'offered: N'),
                ('RGEAM1.5-500-N', 'RGEAM is not offered in module 1.5'),
                ('RGEAMR1.0-300-N', 'listed: 500'),
                ('RGEAL1.0A-300', 'written HT on this page'),
                ('RGEASL1.0Z-300-A50', 'one of N, HT, ST for RGEASL1.0'),
                ('LRGEAS1.0N-600', 'LRGEAS is not offered in module 1.0'),
                ('RGEAL2.0N-481', 'range 20 to 480'),
                ('RGEABL0.5N-281', 'range 20 to 280'),
                ('LRGEA1.0N-499', 'range 500 to 980'),
                ('RGEAL2.0N-0300', 'whole mm'),
                ('RGEAL2.0N-300-A50', 'ends at L'),
                ('RGEAL2.0HT-300', 'write the hole positions'),
                ('RGEAL2.0HT-300-A50-C50', 'write the hole positions'),
                ('RGEAL2.0HT-480-A4', 'range 5 to 475'),
                ('RGEAL2.0HT-300-A100-B100-C96', 'at most L less 5 mm'),
                ('RGEAL3.0Z-100-A5', "open an end face or run into the next hole; our own limit, not the catalog's"),
                ('RGEAL3.0N-20-WMC6', "our own limit, not the catalog's"),
                ('RGEAL3.0Z-300-A50-B10', 'into the next hole'),
                ('LRGEA1.0ST-600-K7-B50', 'range 2 to 6'),
                ('LRGEA2.0ST-600-K2-B49', 'range 50 to 500'),
                ('LRGEA2.0ST-600-K12-B54', 'at least 15 mm'),
                ('LRGEA2.0ST-600-B200-K3', 'write the number of holes'),
                ('RGEAS0.5-300-N-MC3', 'module 1.0 to 3.0 only'),
                ('RGEA1.0-300-N-MC5', 'takes M 3, 4'),
                ('RGEA2.0-300-N-WMC3', 'takes M 4, 5, 6'),
                ('RGEAS1.0-300-N-MC4', 'M4 is not available'),
                ('RGEASL1.0N-300-WMC4', 'M4 is not available'),
                ('RGEAL2.0HT-300-A29-MC4', 'requires A of at least 30'),
                ('RGEAL2.0HT-300-A100-B100-C71-WMC4', 'requires L - A - B - C of at least 30'),
                ('LRGEA2.0HT-600-K3-B272-MC4', 'requires F of at least 30'),
                ('RGEAL3.0N-20-WMC6', 'the two end taps would meet')):
            self.agree(code, message)

    def test_limits_at_the_boundary_are_accepted(self):
        for code in ('RGEAL2.0HT-300-A30-MC4', 'RGEAL2.0HT-300-A100-B100-C70-WMC4', 'RGEAL2.0HT-300-A100-B100-C95',
                     'LRGEA2.0HT-600-K3-B270-MC4', 'LRGEA2.0ST-600-K12-B50', 'RGEAL1.0N-20'):
            self.agree(code)

    def test_one_thread_per_hole_up_to_three_and_plain_holes_beyond(self):
        for code, holes, threads in (('RGEA1.0-500-A', 3, 3), ('RGEAL2.0ST-300-A50-B100-C90', 3, 3),
                                     ('RGEA1.0-300-ST', 2, 2), ('RGEAS3.0-1000-A', 6, 0), ('LRGEA3.0HT-980-K12-B80', 12, 0)):
            model = built(code)
            self.assertEqual(len(GEN.parse(code).positions), holes, code)
            self.assertEqual(len(model[3]), threads, code)
            self.assertEqual(sum(1 for f in model[1] if f['cylinder']['axis'][0] == 0), holes, code)
            text = READER.parse(code)[0]['properties']['description']
            self.assertEqual('without thread features' in text, holes > 3, code)

    def test_no_thread_feature_is_patterned(self):
        threads = {c['params']['name'] for c in RECIPE if c['command'] == 'solid.thread'}
        for c in RECIPE:
            if c['command'] == 'solid.pattern.rectangular':
                self.assertFalse(threads & set(c['params']['features']), c['params']['name'])

    def test_reader_budgets(self):
        source = (PKG / 'generator.rhai').read_text()
        self.assertEqual(rhai_static.check(source), [])


class Model(unittest.TestCase):
    CODES = ('RGEA1.0-100-N', 'RGEA1.0-500-A', 'RGEA2.0-300-ST', 'RGEA3.0-500-Z', 'RGEAS1.5-500-N-MC4', 'RGEAS3.0-1000-Z-WMC6',
             'RGEAS1.0-300-ST', 'RGEAR2.5-300-N', 'RGEAMR3.0-500-N', 'RGEAB0.5-300-N', 'RGEAM1.0-500-A',
             'RGEAL2.0Z-300-A50-B100-C100-MC4', 'RGEAL2.5HT-300-A50-B100-C100', 'RGEAL1.0ST-200-A40-B90', 'RGEASL1.0HT-100-A35',
             'RGEAML0.8N-280', 'RGEAL3.0N-20', 'RGEAL3.0N-477', 'LRGEA3.0Z-980-K12-B80', 'LRGEA1.0HT-600-K3-B200-WMC3',
             'LRGEAS2.0ST-500-K2-B100', 'RGEAS1.0-300-Z', 'RGEAS3.0-1000-A', 'RGEAS2.5-1000-ST', 'LRGEA3.0HT-980-K12-B80',
             'RGEAL2.0ST-300-A50-B100-C90')

    def test_the_recipe_passes_the_check(self):
        for code in self.CODES:
            self.assertEqual(failed(code), [], code)

    def test_a_mirrored_rack_fails(self):
        for code in ('RGEAL2.0Z-300-A50-B100-C100-MC4', 'RGEAL3.0N-477', 'RGEA1.0-100-N'):
            measurement, faces, edges, threads = built(code)
            L = GEN.parse(code).length
            mirrored = [{k: [L - p[0], p[1], p[2]] for k, p in e.items()} for e in edges]
            faces = [{'cylinder': dict(f['cylinder'], origin=[L - f['cylinder']['origin'][0], *f['cylinder']['origin'][1:]])}
                     for f in faces]
            threads = [dict(t, axis_point=[L - t['axis_point'][0] - (t['end'] if t['axis'][0] else 0), *t['axis_point'][1:]])
                       for t in threads]
            self.assertTrue(failed(code, (measurement, faces, mirrored, threads)), code)

    def test_side_holes_from_the_back_face_fail(self):
        code = 'RGEA2.0-300-Z'
        measurement, faces, edges, threads = built(code)
        W = GEN.parse(code).width
        back = [{k: [p[0], W - p[1] if p[1] not in (0,) or p[2] < 10 else p[1], p[2]] for k, p in e.items()}
                if e['start'][2] < 15 else e for e in edges]
        self.assertTrue(any('counterbore' in name for name in failed(code, (measurement, faces, back, threads))))

    def test_swapped_widths_and_missing_holes_fail(self):
        measurement, faces, edges, threads = built('RGEA2.0-300-A')
        swapped = {'bodies': [{'closed': True, 'bbox': {'min': [0, 0, 0], 'max': [296.85, 25, 20]}}]}
        self.assertIn('W width', failed('RGEA2.0-300-A', (swapped, faces, edges, threads)))
        self.assertIn('tapped holes', failed('RGEA2.0-300-A', (measurement, faces, edges, threads[:-1])))

    def test_a_plain_hole_in_the_wrong_place_or_depth_fails(self):
        for code in ('LRGEA3.0HT-980-K12-B80', 'RGEAS3.0-1000-ST'):
            measurement, faces, edges, threads = built(code)
            x = GEN.parse(code).positions[0]
            moved = [{k: [p[0] + 1 if abs(p[0] - x) < 9 and p[2] < 30 and e['start'][2] < 20 else p[0], p[1], p[2]]
                      for k, p in e.items()} for e in edges]
            self.assertTrue(any('plain hole' in n for n in failed(code, (measurement, faces, moved, threads))), code)

    def test_the_far_end_is_a_declared_gap_where_the_length_is_no_whole_number_of_pitches(self):
        rows = checker.evaluate(GEN.parse('RGEA1.0-100-N'), *built('RGEA1.0-100-N')).rows
        names = [r[1] for r in rows]
        self.assertIn('printed number of effective teeth and the far end', names)
        self.assertNotIn('P/2 from the last crest to the far end', names)
        names = [r[1] for r in checker.evaluate(GEN.parse('RGEA1.0-500-N'), *built('RGEA1.0-500-N')).rows]
        self.assertIn('P/2 from the last crest to the far end', names)


if __name__ == '__main__':
    unittest.main()

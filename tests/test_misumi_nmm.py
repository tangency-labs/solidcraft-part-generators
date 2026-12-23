"""MISUMI plastic knobs: the printed values, the refusals, the two code readers, the recipe rows and the check."""
import copy
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry, row_check
from runtime.check import GAP
from tests import rhai_reader

ID = 'misumi.nmm.plastic-knob'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READERS[design].parse(code)[0]['properties']['part_number'], None


# ---- a measurement made from the recipe's own features, with the row and the parameters the reader gives ----

def commands(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def holds(condition, values):
    if condition['type'] == 'all':
        return all(holds(c, values) for c in condition['conditions'])
    if condition['type'] == 'not':
        return not holds(condition['condition'], values)
    return str(values[condition['parameter']]) == condition['expression']


def built(code, **override):
    """(bodies, faces, edges, threads) of the features that are on for `code`; `override` replaces parameter values."""
    design = rhai_reader.read(GEN.dir, code)[0]
    reply = READERS[design].parse(code)[0]
    cmds = commands(design)
    values = {c['params']['name']: c['params']['expression'] for c in cmds if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in cmds if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items()})
    values.update(reply['parameters'])
    values.update(override)
    numbers = {}
    for name, value in values.items():
        try:
            numbers[name] = float(value)
        except ValueError:
            pass
    off = set()
    for rule in next(c['params']['rules'] for c in cmds if c['command'] == 'config.rule'):
        if rule['effect']['value'] and holds(rule['condition'], values):
            off.add(rule['effect']['feature'])

    def at(v):
        return float(eval(v, {'__builtins__': {}, 'sqrt': math.sqrt}, numbers)) if isinstance(v, str) else float(v)

    faces, edges, threads, extent, sketch = [], [], [], [], None
    cylinder_spans = []

    def ring(x, radius, y=0.0, z=0.0):
        edges.append({'start': [x, y + radius, z], 'mid': [x, y - radius, z], 'end': [x, y + radius, z]})

    def face(radius, x, y=0.0, z=0.0):
        faces.append({'cylinder': {'radius': radius, 'origin': [x, y, z], 'axis': [1, 0, 0]}})

    for c in cmds:
        p, kind = c['params'], c['command']
        if p.get('name') in off and kind.startswith('solid.'):
            continue
        if kind == 'solid.cylinder':
            r, h, (x, y, z) = at(p['diameter']) / 2, at(p['height']), [at(v) for v in p['base']]
            face(r, x, y, z)
            if p['operation'] == 'cut' and p['name'].startswith('Notch'):
                continue
            ring(x, r, y, z)
            ring(x + h, r, y, z)
            if abs(y) + abs(z) < 1e-9:
                cylinder_spans.append((r, x, x + h))
            if p['operation'] != 'cut':
                extent += [(x, y - r, z - r), (x + h, y + r, z + r)]
        elif kind == 'solid.box':
            x, y, z = [at(v) for v in p['corner']]
            extent += [(x, y, z), (x + at(p['length']), y + at(p['width']), z + at(p['height']))]
        elif kind == 'sketch.create':
            sketch = p
        elif kind == 'sketch.line':
            points = [(at(a), at(b)) for a, b in p['points']]
            if sketch['plane'] == 'XY' and 'offset' not in sketch:          # revolved about X
                for (x0, r0), (x1, r1) in zip(points, points[1:] + points[:1]):
                    if r0 == r1 and r0 > 0:
                        face(r0, x0)
                        cylinder_spans.append((r0, min(x0, x1), max(x0, x1)))
                for x, r in points:
                    if r > 0:
                        ring(x, r)
                    extent += [(x, -r, -r), (x, r, r)]
            else:                                                           # a plate extruded along Z
                z0 = at(sketch['offset'])
                for z in (z0, z0 + numbers['thick']):
                    for x, y in points:
                        edges.append({'start': [x, y, z], 'mid': [x, y, z], 'end': [x, y, z]})
                        extent.append((x, y, z))
        elif kind == 'solid.thread':
            x, y, z = p['face']
            radius = math.hypot(y, z)
            spans = [(a, b) for r, a, b in cylinder_spans if abs(r - radius) < 0.051 and a - 1e-9 <= x <= b + 1e-9]
            a, b = spans[-1]
            threads.append({'designation': p['designation'], 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': a, 'end': b})
    low = [min(p[i] for p in extent) for i in range(3)]
    high = [max(p[i] for p in extent) for i in range(3)]
    return {'bodies': [{'closed': True, 'bbox': {'min': low, 'max': high}}]}, faces, edges, threads


def failures(code, measurement=None, **override):
    rows = checker.evaluate(GEN.parse(code), *(measurement or built(code, **override)))
    return [r[1] for r in rows.rows if not r[0]]


def mirrored(measurement, axis):
    measurement = copy.deepcopy(measurement)
    body, faces, edges, threads = measurement
    box = body['bodies'][0]['bbox']
    box['min'][axis], box['max'][axis] = -box['max'][axis], -box['min'][axis]
    for f in faces:
        f['cylinder']['origin'][axis] *= -1
    for e in edges:
        for p in e.values():
            p[axis] *= -1
    if axis == 0:
        for t in threads:
            t['start'], t['end'] = -t['end'], -t['start']
    return body, faces, edges, threads


VALID = [c.code for c in GEN.codes() if c.valid]


class Printed(unittest.TestCase):
    """Typed again from the page images of 2019 US pp.3220-3221."""

    def size(self, name):
        s = cat.SIZES[name]
        return s['D'], s['d'], s['H'], s['S'], s['lf']

    def test_butterfly_outline_is_the_printed_plate_with_one_notch(self):
        text = (GEN.dir / 'parametric/butterfly-knob/butterfly-knob.recipe.json').read_text()
        sketch = next(c['params'] for c in json.loads(text)['commands'] if c['command'] == 'sketch.line')
        notch = f"-head_h+{cat.APPEARANCE['butterfly_notch']:g}"
        self.assertEqual(sketch['points'], [[notch, 0], ['-head_h', 'span/4'], ['-head_h', 'span/2'], ['-boss_s', 'span/2'],
                                            ['-boss_s', '-span/2'], ['-head_h', '-span/2'], ['-head_h', '-span/4']])

    def test_rows(self):
        self.assertEqual(self.size('NMF5-17'), (17, 10, 15, None, 7))
        self.assertEqual(self.size('NMF6-21'), (21, 12, 18, None, 11))
        self.assertEqual(self.size('NMF8-33'), (33, 18, 30, None, 12))
        self.assertEqual(self.size('NWGF6-40'), (40, 16, 28, 8, 19))
        self.assertEqual(self.size('NWGF5-30'), (30, 14, 20, 5, 10))
        self.assertEqual((cat.SIZES['NWGM8-65']['B'], cat.SIZES['NWGM8-65']['lengths']), (11, ['25']))
        self.assertEqual(self.size('NTLF10'), (49, 22, 23, 14, 14))
        self.assertEqual(self.size('NKPF10'), (45, 20, 20, 8, 12))
        self.assertEqual(self.size('NCRF12'), (63, 26, 40, 25, 22))
        self.assertEqual(self.size('NHF8'), (42, 26, 17, 7, 9))
        self.assertEqual([cat.SIZES[f'NHM{m}']['D1'] for m in (5, 6, 8, 10, 12)], [31.5, 31.5, 37.5, 40.5, 44.5])
        self.assertEqual(cat.SIZES['NHM8']['lengths'], ['15', '20', '25', '30', '40', '50'])
        self.assertEqual(cat.SIZES['NHMS6']['lengths'], ['20', '30'])
        self.assertNotIn('NHMS5', cat.SIZES)
        self.assertEqual(cat.SIZES['NCRM10']['lengths'], ['25', '30', '35'])

    def test_npef_boss_is_the_smaller_scaling_of_the_tapped_figure(self):
        boss, h1_line, lf_line = 1018.68 - 1011.63, 1018.68 - 1002.51, 1018.68 - 1009.66       # points on the page
        for m in (5, 6, 8, 10):
            row = cat.FAMILIES['five'][str(m)]
            smallest = min(boss / h1_line * float(row['H1']), boss / lf_line * float(row['Lf']))
            self.assertEqual(cat.NPEF_BOSS[str(m)], math.floor(smallest * 10) / 10)
            self.assertEqual(cat.SIZES[f'NPEF{m}']['H'], float(row['H1']))

    def test_properties(self):
        self.assertEqual(GEN.parse('NKPF8-R').color, 'red')
        self.assertEqual(GEN.parse('NHM5-10').rohs, 'not RoHS compliant')
        self.assertEqual(GEN.parse('NHMS8-40').screw_material, '304 stainless steel')


class Refusals(unittest.TestCase):
    CASES = {
        'NHMS5-20': 'NHM5 is the type it offers at M5', 'NHM8-10': 'the nearest is NHM8-15', 'NTM6-15': 'the nearest is NTM6-10',
        'NCRM12-35': 'printed: 30, 40', 'NKPM5': 'order NKPM5-B (black) or NKPM5-R (red)', 'NKPF8-W': 'knob color W is not printed',
        'NKPM5-B-25': 'order NKPM5-B', 'NMM5-19': 'the nearest is NMM5-17', 'NMM5': 'NMM<M>-<D>', 'NWGM4-30-15': 'order NWGM4-30',
        'NMM5-17-10': 'order NMM5-17', 'NCRF6-10': 'order NCRF6', 'NPEM12-30': 'M12 is not offered', 'NWGMC6-10': 'printed M: 3, 4, 5',
        'NWGMC3-15': 'the nearest is NWGMC3-10', 'NTM6': 'needs a length', 'NTM6-10-5': 'order NTM6-10', 'NHF7': 'M7 is not offered',
        'NMM517': 'did you mean NMM5-17?', 'NTM610': 'did you mean NTM6-10?', 'NKPM5B': 'did you mean NKPM5-B?',
        'NHM1230': 'did you mean NHM12-30?', 'NTMX-10': 'is not a MISUMI plastic knob ordering code',
    }

    def test_both_readers_refuse_with_the_same_words(self):
        for code, words in self.CASES.items():
            with self.subTest(code=code):
                number, message = python(code)
                self.assertIsNone(number)
                self.assertIn(words, message)
                self.assertEqual(solidcraft(code), (None, message))

    def test_valid_codes_read_alike(self):
        for code in VALID + ['nhm8-30', 'NMM-5-17', 'NKPM 5-b']:
            with self.subTest(code=code):
                self.assertIsNone(python(code)[1])
                self.assertEqual(solidcraft(code), python(code))

    def test_every_offered_code_reads_alike(self):
        for name, size in cat.SIZES.items():
            form = cat.TYPES[size['type']]['form']
            tails = {'D': [''], 'plain': [''], 'color': ['-B', '-R'], 'L': ['-' + x for x in size['lengths']]}[form]
            for tail in tails:
                with self.subTest(code=name + tail):
                    self.assertEqual(python(name + tail), (name + tail, None))
                    self.assertEqual(solidcraft(name + tail), (name + tail, None))

    def test_every_negative_of_codes_txt_is_refused(self):
        for line in GEN.codes():
            if not line.valid:
                self.assertIsNone(python(line.code)[0], line.code)


class Recipe(unittest.TestCase):
    def test_static(self):
        for design in READERS:
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [], design)

    def test_rows_match_the_data(self):
        result = row_check.check(GEN)
        self.assertEqual((result.findings, result.unmapped, result.unbuilt), ([], [], []))

    def test_appearance_in_the_rows(self):
        for c in commands('lobed-knob'):
            if c['command'] == 'config.row':
                values = c['params']['values']
                size = cat.SIZES[c['params']['name']]
                self.assertEqual(float(values['param:notch_k']), cat.APPEARANCE[size['family'] + '_notch'])
                want = size['D1'] or round(cat.APPEARANCE[size['family'] + '_bottom'] * size['D'], 4)
                self.assertAlmostEqual(float(values['param:bottom_d']), want, places=4)


class Check(unittest.TestCase):
    def test_every_code_of_codes_txt_passes(self):
        for code in VALID:
            with self.subTest(code=code):
                self.assertEqual(failures(code), [])

    def test_swapped_letters_fail(self):
        swaps = {'NMM6-21': [('boss_d', 'outer_d'), ('head_h', 'stud_l')], 'NMF6-21': [('lf', 'head_h'), ('boss_d', 'outer_d')],
                 'NWGM6-40': [('boss_s', 'wing_b'), ('head_h', 'outer_d'), ('boss_d', 'wing_b')], 'NWGF8-50': [('lf', 'boss_s')],
                 'NWGMC4-15': [('boss_s', 'boss_d'), ('head_h', 'span')], 'NTM8-30': [('boss_d', 'outer_d'), ('head_h', 'stud_l')],
                 'NHM8-50': [('bottom_d', 'outer_d'), ('boss_s', 'stud_l')], 'NCRF10': [('lf', 'boss_s')],
                 'NPEF5': [('head_h', 'lf')], 'NKPM6-R': [('stud_l', 'outer_d')]}
        for code, pairs in swaps.items():
            design = rhai_reader.read(GEN.dir, code)[0]
            reply = READERS[design].parse(code)[0]
            row = next(c['params'] for c in commands(design) if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
            values = {**{k.removeprefix('param:'): v for k, v in row['values'].items()}, **reply['parameters']}
            for a, b in pairs:
                with self.subTest(code=code, swapped=(a, b)):
                    self.assertTrue(failures(code, **{a: values[b], b: values[a]}))

    def test_boss_drawn_as_the_head_thickness_fails(self):
        for code in ('NTM8-30', 'NHM8-50', 'NCRM12-40'):
            size = cat.SIZES[GEN.parse(code).size]
            with self.subTest(code=code):
                self.assertIn('S boss, mounting face to the back of the head (-X)', failures(code, boss_s=str(size['H'] - size['S'])))

    def test_the_mirror_image_fails(self):
        for code in VALID:
            with self.subTest(code=code):
                self.assertTrue(failures(code, mirrored(built(code), 0)))

    def test_upside_down_notches_fail(self):
        for code in ('NTM5-10', 'NTLF8', 'NPEM5-10', 'NPEF10'):
            with self.subTest(code=code):
                self.assertIn('notch directions from +Y (drawing up) toward +Z, degrees', failures(code, mirrored(built(code), 1)))

    def test_missing_or_uneven_notches_fail(self):
        """The notches are found by their place off the axis, so the unprinted radius is shown and never counted."""
        for code in ('NHM8-30', 'NTM5-10', 'NTLF8'):
            body, faces, edges, threads = built(code)
            notches = [f for f in faces if math.hypot(*f['cylinder']['origin'][1:]) > 1e-6]
            rows = checker.evaluate(GEN.parse(code), body, faces, edges, threads).rows
            radius = next(r for r in rows if r[1] == 'notch radius (appearance, approximate)')
            with self.subTest(code=code):
                self.assertEqual(radius[0], GAP)
                self.assertIn('lobe notches', failures(code, (body, [f for f in faces if f is not notches[0]], edges, threads)))
                uneven = copy.deepcopy(faces)
                next(f for f in uneven if f == notches[0])['cylinder']['radius'] += .5
                self.assertIn('notch radius (appearance, approximate)', failures(code, (body, uneven, edges, threads)))

    def test_missing_or_wrong_thread_fails(self):
        body, faces, edges, threads = built('NHM8-30')
        self.assertTrue(failures('NHM8-30', (body, faces, edges, [])))
        self.assertTrue(failures('NHM8-30', (body, faces, edges, [dict(threads[0], designation='M6')])))


if __name__ == '__main__':
    unittest.main()

"""MISUMI pillow blocks and diamond flange units (PBT to PDRCP): the printed values, the check, the recipes and the two code readers."""
import copy
import csv
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from runtime.check import GAP
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.pbt.pillow-block')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
SMALL, LARGE = [10, 12, 15, 17, 20, 25, 30], [12, 15, 17, 20, 25, 30, 35, 40, 45, 50]
TYPES = {'PBT': SMALL, 'PBR': SMALL, 'PBRS': SMALL, 'PBRSX': SMALL[:6], 'HBT': SMALL, 'HBR': [8] + SMALL, 'HBRS': SMALL, 'HBRSX': SMALL[:6],
         'PDR': LARGE, 'PDRCP': LARGE[:6], 'PDB': LARGE}
DESIGN = {**dict.fromkeys(('PBT', 'PBR', 'PBRS', 'PBRSX'), 'pbt-pillow'), **dict.fromkeys(('HBT', 'HBR', 'HBRS', 'HBRSX'), 'pbt-diamond'),
          'PDR': 'pbt-slotted', 'PDRCP': 'pbt-slotted', 'PDB': 'pbt-tapped'}
DESIGNS = sorted(set(DESIGN.values()))
CODES = [(t, d) for t, sizes in TYPES.items() for d in sizes]
DRILL = {'M3x0.35': 2.65, 'M4x0.5': 3.5, 'M5x0.5': 4.5, 'M3x0.5': 2.5, 'M4x0.7': 3.3, 'M5x0.8': 4.2, 'M6x0.75': 5.25, 'M8x1': 7, 'M10x1.25': 8.8,
         'M10x1.5': 8.5, 'M14x2.0': 12, 'M16x2.0': 14}

# Typed from 2019 US p.1050 and p.1051, one line per size, apart from data/.
PRINTED = {
    'PBT15': dict(height_h=22, length_l=80, pitch_l1=63, depth_a=16, hole_d=7, foot_t=7, height_h1=43, ring_b=16.5, ring_s=4.5, m1='M4x0.5'),
    'PBR30': dict(height_h=36, length_l=132, pitch_l1=106, depth_a=26, hole_d=13, foot_t=11, height_h1=70, ring_b=26.5, ring_s=6.5, m1='M5x0.8'),
    'PBRS12': dict(height_h=19, length_l=71, pitch_l1=56, depth_a=16, hole_d=7, foot_t=6, height_h1=38, ring_b=17.5, ring_s=4, m1='M4x0.7'),
    'PBRSX20': dict(height_h=28, length_l=100, pitch_l1=80, depth_a=20, hole_d=10, foot_t=8, height_h1=53.5, ring_b=24.5, ring_s=6, m1='M5x0.8'),
    'HBT10': dict(length_l=60, pitch_l1=45, flange_t=5.5, center_z=5.5, depth_a1=11.5, hole_d=7, width_w=36, depth_a=15.5, ring_b=14, ring_s=4,
                  m1='M3x0.35'),
    'HBR8': dict(length_l=48, pitch_l1=37, flange_t=4, center_z=4.5, depth_a1=8.5, hole_d=4.8, width_w=27, depth_a=16, ring_b=15, ring_s=3.5,
                 m1='M3x0.5'),
    'HBRSX25': dict(length_l=95, pitch_l1=75, flange_t=8, center_z=8, depth_a1=16, hole_d=10, width_w=60, depth_a=27.5, ring_b=25.5, ring_s=6,
                    m1='M5x0.8'),
    'PDR45': dict(height_h=54, length_l=190, pitch_l1=146, depth_a=54, slot_l=22, slot_w=17, foot_t=20, height_h1=108, ring_b=49.2, ring_s=19,
                  m1='M8x1', jis='UCP209'),
    'PDB45': dict(height_h=54.2, length_l=120, pitch_l1=90, depth_a=54, thread_l=25, foot_t=12, height_h1=108, ring_b=49.2, ring_s=19, m1='M8x1',
                  tap_m='M14x2.0'),
    'PDB20': dict(height_h=30.2, length_l=76, pitch_l1=52, depth_a=38, thread_l=12, foot_t=8, height_h1=62, ring_b=31, ring_s=12.7, m1='M6x0.75',
                  tap_m='M10x1.5'),
    'PDRCP25': dict(height_h=36.5, length_l=130, pitch_l1=100, depth_a=29, slot_l=16, slot_w=12, foot_t=13, height_h1=70, ring_b=27, ring_s=7.5,
                    m1='M6x0.75'),
}


def split(code):
    typ = code.rstrip('0123456789')
    return typ, int(code[len(typ):])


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


def commands(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


COMMANDS = {design: commands(design) for design in DESIGNS}


def value(x, env):
    if isinstance(x, list):
        return [value(v, env) for v in x]
    return eval(x.replace(' mm', ''), {'__builtins__': {}, 'sqrt': math.sqrt}, env) if isinstance(x, str) else x


def defaults(design):
    return {c['params']['name']: float(c['params']['expression']) for c in COMMANDS[design]
            if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}


def evaluated(typ, d):
    """The recipe's solid commands of one row, expressions worked out, suppressed features left out. Sketches come under their own name."""
    cmds = COMMANDS[DESIGN[typ]]
    row = next(c['params']['values'] for c in cmds if c['command'] == 'config.row' and c['params']['name'] == f'{typ}{d}')
    env = {**defaults(DESIGN[typ]), **{k[6:]: float(v) for k, v in row.items() if k.startswith('param:')}}
    out, sketch = {}, None
    for c in cmds:
        p = c['params']
        if c['command'] == 'sketch.create':
            sketch = out[p['name']] = {'offset': value(p.get('offset', 0), env), 'curves': []}
            if isinstance(sketch['offset'], str):
                sketch['offset'] = float(sketch['offset'])
        elif c['command'] == 'sketch.line':
            sketch['curves'].append(value(p['points'], env))
        elif c['command'] == 'sketch.arc.three_point':
            sketch['curves'].append([value(p[k], env) for k in ('start', 'through', 'end')])
        elif c['command'] in ('solid.cylinder', 'solid.box', 'solid.extrude', 'solid.thread') and not row.get('suppress:' + p['name'], False):
            out[p['name']] = {k: value(v, env) if k in ('diameter', 'height', 'base', 'corner', 'length', 'width', 'distance') else v
                              for k, v in p.items()}
    return out


class Model:
    """What model.faces, model.edges, model.threads and inspect.measure answer for a part with exactly the given printed values."""

    def __init__(self, code, v):
        self.faces, self.edges, self.threads = {'Housing': [], 'Bearing': []}, {'Housing': [], 'Bearing': []}, []
        typ, d = split(code)
        self.diamond = DESIGN[typ] == 'pbt-diamond'
        eccentric = typ[:3] in ('PBR', 'HBR')
        self.ax = 2 if self.diamond else 0
        self.at = [0, 0, 0] if self.diamond else [0, 0, v['height_h']]
        center = v['center_z'] if self.diamond else 0
        low, high = center - v['ring_s'], center - v['ring_s'] + v['ring_b']
        shell = .9 * d                                                              # the outside of the bearing, any diameter
        for body, radius in (('Bearing', d / 2), ('Bearing', shell), ('Housing', shell)):
            self.cyl(body, radius, self.ax, self.at)
        for radius, x in ((d / 2, low), (d / 2, high), (shell, center - 2), (shell, center + 2)):
            self.ring('Bearing', radius, x)
        turned = [90] if eccentric else [90, 210] if typ in ('PBT', 'HBT') else [90, 225]
        for angle in turned:
            u = [math.cos(math.radians(angle)), math.sin(math.radians(angle))]
            place = list(self.at)
            place[self.ax] = high - 1.5
            axis = [u[0], u[1], 0] if self.diamond else [0, u[0], u[1]]
            self.threads.append({'designation': v['m1'], 'axis': axis, 'axis_point': place, 'start': d / 2, 'end': .7 * d})
        ends = v['length_l'] / 2
        if self.diamond:
            self.box = [[-v['width_w'] / 2, v['width_w'] / 2], [-ends, ends], [0, v['depth_a1']]]
            half, top = v['width_w'] / 8, v['flange_t']
            for radius, z in ((v['width_w'] / 2, 0), (v['width_w'] / 2, top), (.48 * v['width_w'], v['depth_a1'])):
                self.ring('Housing', radius, z)
        else:
            half, top = v['depth_a'] / 2, v['foot_t']
            self.box = [[-half, half], [-ends, ends], [0, v['height_h1']]]
        for x in (-half, half):
            for y in (-ends, ends):
                self.edges['Housing'].append({'start': [x, y, 0], 'mid': [x, y, top / 2], 'end': [x, y, top]})
        for s in (-1, 1):
            y = s * v['pitch_l1'] / 2
            if 'slot_l' in v:
                for e in (-1, 1):
                    self.cyl('Housing', v['slot_w'] / 2, 2, [0, y + e * (v['slot_l'] - v['slot_w']) / 2, 0])
            elif 'tap_m' in v:
                self.cyl('Housing', 4, 2, [0, y, 0])
                for z in (0, v['thread_l']):
                    self.circle('Housing', 4, y, z)
                self.threads.append({'designation': v['tap_m'], 'axis': [0, 0, 1], 'axis_point': [0, y, 0], 'start': 0, 'end': v['thread_l']})
            else:
                self.cyl('Housing', v['hole_d'] / 2, 2, [0, y, 0])

    def cyl(self, body, radius, axis, origin):
        self.faces[body].append({'cylinder': {'radius': radius, 'axis': [float(i == axis) for i in range(3)], 'origin': list(origin)}})

    def ring(self, body, radius, along):
        out = {}
        for name, angle in (('start', 0), ('mid', math.pi), ('end', 0)):            # a closed edge: start and end are one point
            u = [radius * math.cos(angle), radius * math.sin(angle)]
            p = [u[0], u[1], 0] if self.diamond else [0, u[0], u[1]]
            p = [a + b for a, b in zip(p, self.at)]
            p[self.ax] = along
            out[name] = p
        self.edges[body].append(out)

    def circle(self, body, radius, y, z):
        """A full circle around an upright hole at (0, y)."""
        near, far = [radius, y, z], [-radius, y, z]
        self.edges[body].append({'start': list(near), 'mid': far, 'end': list(near)})

    def mirrored(self, axis):
        other = copy.deepcopy(self)
        for faces in other.faces.values():
            for f in faces:
                f['cylinder']['origin'][axis] *= -1
        for edges in other.edges.values():
            for e in edges:
                for p in e.values():
                    p[axis] = -p[axis]
        for t in other.threads:
            t['axis'][axis] *= -1
            t['axis_point'][axis] *= -1
        low, high = other.box[axis]
        other.box[axis] = [-high, -low]
        return other

    def rows(self, code):
        box = {'min': [s[0] for s in self.box], 'max': [s[1] for s in self.box]}
        measurement = {'bodies': [{'name': 'Housing', 'closed': True, 'bbox': box}, {'name': 'Bearing', 'closed': True, 'bbox': box}]}
        return checker.evaluate(GEN.parse(code), measurement, self.faces, self.edges, self.threads).rows

    def failed(self, code):
        return [r[1] for r in self.rows(code) if r[0] != GAP and not r[0]]


class Data(unittest.TestCase):
    def test_printed_rows(self):
        for code, values in PRINTED.items():
            part = GEN.parse(code)
            for name, wanted in values.items():
                with self.subTest(code=code, name=name):
                    self.assertEqual(getattr(part, name), wanted)

    def test_offered_sizes(self):
        self.assertEqual({t: [int(d) for d in s] for t, s in cat.SIZES.items()}, TYPES)
        self.assertEqual(len(CODES), 81)

    def test_every_flange_row_satisfies_a_equals_a2_plus_b_minus_s(self):
        for typ in ('HBT', 'HBR', 'HBRS', 'HBRSX'):
            for d in TYPES[typ]:
                p = GEN.parse(f'{typ}{d}')
                with self.subTest(code=p.code):
                    self.assertAlmostEqual(p.center_z + p.ring_b - p.ring_s, p.depth_a, 6)

    def test_scaled_values_are_the_smallest_scaling_rounded_down(self):
        data = GEN.dir / 'data'
        with open(data / 'drawing.csv') as f:
            drawing = list(csv.DictReader(f))
        with open(data / 'scaled.csv') as f:
            scaled_rows = list(csv.DictReader(f))
        self.assertEqual([r['key'] for r in scaled_rows], [f'{t}{d}' for t in cat.SIZES for d in cat.SIZES[t]])
        down = lambda v: math.floor(v * 10 + 1e-9) / 10
        for row in scaled_rows:
            part = GEN.parse(row['key'])
            figure = [r for r in drawing if r['figure'] == part.figure]

            def scaled(name):
                drawn = next(r for r in figure if r['kind'] == 'drawn' and r['name'] == name)
                return down(float(drawn['points']) * min((part.d if r['name'] == 'D' else getattr(part, r['name'])) / float(r['points'])
                                                         for r in figure if r['kind'] == 'printed' and set(r['direction']) & set(drawn['direction'])))
            wanted = {r['name']: 0 for r in figure if r['kind'] == 'drawn'}
            for name in wanted:
                wanted[name] = scaled(name)
            wanted['insert_d'] = part.d + 2 * wanted.pop('shell')
            wanted['collar_d'] = part.d + 2 * wanted.pop('wall')
            wanted['insert_w'] = min(wanted['insert_w'], 2 * part.ring_s - .2)
            got = {k: float(v) for k, v in row.items() if v and k not in ('key', 'source', 'page', 'status')}
            with self.subTest(code=row['key']):
                self.assertEqual(sorted(got), sorted(wanted))
                for name in got:
                    self.assertAlmostEqual(got[name], wanted[name], 6, name)


class Readers(unittest.TestCase):
    def test_every_size_of_every_type_reads(self):
        for typ, d in CODES:
            code = f'{typ}{d}'
            with self.subTest(code=code):
                self.assertEqual(python(code), (code, None))
                self.assertEqual(solidcraft(code), (code, None))
                self.assertEqual(READERS[DESIGN[typ]].parse(code)[0]['configuration'], code)

    def test_one_separator_and_any_case(self):
        for code in ('pbrsx20', 'PBRSX-20', 'PBRSX 20'):
            self.assertEqual(python(code), ('PBRSX20', None))
            self.assertEqual(solidcraft(code), ('PBRSX20', None))

    def test_the_reader_names_screw_material_and_jis_number(self):
        for code, screw, jis in (('PBT10', '2 x M3x0.35', '-'), ('HBR8', '1 x M3x0.5', '-'), ('PDR50', '2 x M10x1.25', 'UCP210'),
                                 ('PDB50', '2 x M10x1.25', '-'), ('PDRCP12', '2 x M5x0.8', '-')):
            properties = READERS[DESIGN[split(code)[0]]].parse(code)[0]['properties']
            with self.subTest(code=code):
                self.assertEqual((properties['set_screw'], properties['jis_number']), (screw, jis))
                self.assertEqual(properties['material'], GEN.parse(code).material)

    def test_a_type_has_only_the_letters_its_drawing_shows(self):
        self.assertFalse({'slot_l', 'slot_w'} & set(vars(GEN.parse('PDB20'))))
        self.assertFalse({'tap_m', 'thread_l'} & set(vars(GEN.parse('PDR20'))))

    def test_refusals_name_the_reason_and_the_near_code(self):
        none, suffix = 'is not printed for', 'no alteration or suffix is printed for'
        for code, *words in (('HBT8', none, 'did you mean HBR8?'), ('HBRS8', none, 'did you mean HBR8?'), ('HBRSX8', none, 'did you mean HBR8?'),
                             ('HBRSX30', none, 'did you mean HBRS30?'), ('PBRSX30', none, '(2019 US catalog p.1050); did you mean PBRS30?'),
                             ('PDRCP35', none, 'did you mean PDR35?'), ('PDRCP50', none, '(2019 US catalog p.1051); did you mean PDR50?'),
                             ('PBR8', 'not a listed size', 'did you mean PBR10?'), ('PBT8', 'did you mean PBT10?'),
                             ('PBR22', 'listed: 10, 12, 15, 17, 20, 25, 30; did you mean PBR20 or PBR25?'), ('PBR015', 'did you mean PBR15?'),
                             ('HBT35', 'did you mean HBT30?'), ('PDR10', 'did you mean PDR12?'), ('PDB55', 'did you mean PDB50?'),
                             ('PDRCP60', 'did you mean PDRCP30?'), ('PBR15-LTP', suffix, 'did you mean PBR15?'), ('PDR15X', suffix),
                             ('PBTX15', 'is not a MISUMI pillow block or diamond flange unit ordering code')):
            with self.subTest(code=code):
                accepted, message = python(code)
                self.assertIsNone(accepted)
                for word in words:
                    self.assertIn(word, message)
                self.assertEqual(solidcraft(code), (None, message))

    def test_every_hint_is_a_code_that_reads(self):
        for typ in TYPES:
            for d in range(1, 61):
                message = python(f'{typ}{d}')[1]
                if message:
                    for hint in message.split('did you mean ')[1].rstrip('?').split(' or '):
                        with self.subTest(code=f'{typ}{d}'):
                            self.assertEqual(python(hint), (hint, None))


class Recipes(unittest.TestCase):
    def test_each_design_has_one_row_per_size(self):
        for design in DESIGNS:
            names = [c['params']['name'] for c in COMMANDS[design] if c['command'] == 'config.row']
            self.assertEqual(names, [f'{t}{d}' for t, d in CODES if DESIGN[t] == design])
            self.assertLessEqual(sum(c['command'] == 'parameters.add' for c in COMMANDS[design]), 64)

    def test_the_set_screws_of_every_row(self):
        """Count, size, collar side, and clear of the outer ring and of the collar end."""
        for typ, d in CODES:
            part, got = GEN.parse(f'{typ}{d}'), evaluated(typ, d)
            axis = 2 if DESIGN[typ] == 'pbt-diamond' else 0
            center = part.center_z if axis == 2 else 0
            holes = [c for n, c in got.items() if n.startswith('ScrewHole')]
            threads = [c for n, c in got.items() if n.startswith('ScrewThread')]
            with self.subTest(code=part.code):
                self.assertEqual(len(holes), 1 if typ[:3] in ('PBR', 'HBR') else 2)
                self.assertEqual([t['designation'] for t in threads], [part.m1] * len(holes))
                for hole in holes:
                    self.assertEqual(hole['diameter'], DRILL[part.m1])
                    self.assertGreater(hole['base'][axis] - hole['diameter'] / 2, center + got['OuterRing (appearance, approximate)']['height'] / 2 + .1)
                    self.assertLess(hole['base'][axis] + hole['diameter'] / 2, center - part.ring_s + part.ring_b - .5)
                if len(holes) == 2:
                    turned = math.degrees(math.acos(sum(a * b for a, b in zip(holes[0]['axis'], holes[1]['axis']))))
                    self.assertAlmostEqual(turned, 120 if part.page == '1050' else 135, 3)

    def test_the_rows_put_the_printed_features_where_the_letters_end(self):
        for typ, d in CODES:
            got, p = evaluated(typ, d), GEN.parse(f'{typ}{d}')
            diamond = DESIGN[typ] == 'pbt-diamond'
            axis, center = (2, p.center_z) if diamond else (0, 0)
            with self.subTest(code=p.code):
                self.assertAlmostEqual(got['InnerRing']['base'][axis], center - p.ring_s)
                self.assertAlmostEqual(got['InnerRing']['height'], p.ring_b)
                self.assertAlmostEqual(got['Bore']['diameter'], d)
                if diamond:
                    self.assertAlmostEqual(max(y for _, y in got['FlangeOutline']['curves'][0]), p.length_l / 2)
                    self.assertAlmostEqual(got['RoundFlange']['diameter'], p.width_w)
                    self.assertAlmostEqual(got['RoundFlange']['height'], p.flange_t)
                    self.assertAlmostEqual(got['Ears']['distance'], p.flange_t)
                    self.assertAlmostEqual(got['RaisedHousing']['height'], p.depth_a1)
                    holes = ('HoleLow', 'HoleHigh')
                else:
                    self.assertAlmostEqual(got['HousingBore']['base'][2], p.height_h)
                    self.assertAlmostEqual(got['HousingOutline']['curves'][1][1][1], p.height_h1)
                    self.assertAlmostEqual(got['HousingOutline']['offset'], -got['HousingBody']['distance'] / 2)
                    feet = [got[n] for n in (('PadLeft', 'PadRight') if typ == 'PDB' else ('Foot', 'Foot'))]
                    self.assertAlmostEqual(feet[0]['corner'][1], -p.length_l / 2)
                    self.assertAlmostEqual(feet[1]['corner'][1] + feet[1]['width'], p.length_l / 2)
                    for foot in feet:
                        self.assertAlmostEqual(foot['length'], p.depth_a)
                        self.assertAlmostEqual(foot['height'], p.foot_t)
                    holes = ('HoleLeft', 'HoleRight')
                if hasattr(p, 'hole_d'):
                    for name, sign in zip(holes, (-1, 1)):
                        self.assertAlmostEqual(got[name]['base'][1], sign * p.pitch_l1 / 2)
                        self.assertAlmostEqual(got[name]['diameter'], p.hole_d)
                if hasattr(p, 'slot_l'):
                    for name, sign in (('SlotLeftOutline', -1), ('SlotRightOutline', 1)):
                        at = [q for curve in got[name]['curves'] for q in curve]
                        self.assertAlmostEqual(min(y for _, y in at), sign * p.pitch_l1 / 2 - p.slot_l / 2)
                        self.assertAlmostEqual(max(y for _, y in at), sign * p.pitch_l1 / 2 + p.slot_l / 2)
                        self.assertAlmostEqual(max(x for x, _ in at), p.slot_w / 2)
                if typ == 'PDB':
                    base = [c for n, c in got.items() if n.startswith('BaseHole')]
                    self.assertEqual([c['base'][1] for c in base], [-p.pitch_l1 / 2, p.pitch_l1 / 2])
                    self.assertEqual([(c['height'], c['diameter'], c['base'][2]) for c in base], [(p.thread_l, DRILL[p.tap_m], 0)] * 2)
                    self.assertEqual([c['designation'] for n, c in got.items() if n.startswith('BaseThread')], [p.tap_m] * 2)

    def test_every_outline_is_closed(self):
        for typ, d in CODES:
            for name, item in evaluated(typ, d).items():
                if 'curves' not in item or len(item['curves']) == 1:
                    continue
                curves = item['curves']
                for a, b in zip(curves, curves[1:] + curves[:1]):
                    with self.subTest(code=f'{typ}{d}', sketch=name):
                        self.assertAlmostEqual(math.dist(a[-1], b[0]), 0, 9)

    def test_the_housing_keeps_its_walls(self):
        """Around the bearing bore, beside the holes and slots, and between the base holes and the bearing bore."""
        for typ, d in CODES:
            got, p = evaluated(typ, d), GEN.parse(f'{typ}{d}')
            bore = got['HousingBore']['diameter'] / 2
            with self.subTest(code=p.code):
                self.assertGreater(bore, got['InnerRing']['diameter'] / 2 + 1)
                if DESIGN[typ] == 'pbt-diamond':
                    self.assertGreater(got['RaisedHousing']['diameter'] / 2, bore + 1.5)
                    self.assertGreater(p.width_w / 2, got['RaisedHousing']['diameter'] / 2 + .2)
                    self.assertGreater(p.pitch_l1 / 2 - p.hole_d / 2, got['RaisedHousing']['diameter'] / 2)
                    (x1, y1), (x2, y2) = got['FlangeOutline']['curves'][0][:2]
                    side = abs((x2 - x1) * (y1 - p.pitch_l1 / 2) - x1 * (y2 - y1)) / math.dist((x1, y1), (x2, y2))
                    self.assertGreater(side, p.hole_d / 2 + 1)                          # the ear beside the hole
                    self.assertLess(math.hypot(x2, y2), p.width_w / 2 - .2)             # the ear sides end inside the round flange
                    self.assertGreater(math.hypot(x1, y1), p.width_w / 2 + .2)
                    continue
                half = got['HousingOutline']['curves'][0][2][0]
                self.assertGreater(half, bore + 1.5)
                self.assertGreater(p.height_h1 - p.height_h, bore + 1.5)
                self.assertGreater(p.height_h, bore + 1.5)
                self.assertGreater(p.height_h1 - half, 0)
                self.assertLess(half, p.length_l / 2)
                self.assertLess(got['HousingBody']['distance'], p.depth_a)
                if typ == 'PDB':
                    drill = DRILL[p.tap_m] / 2
                    y, z = p.pitch_l1 / 2 - drill, p.thread_l
                    self.assertGreater(math.hypot(y, p.height_h - z), bore + 1.5)
                    self.assertLess(p.pitch_l1 / 2 + drill, half - 1)
                    self.assertLess(z, p.height_h1 - half)                              # the hole stays below the round top, inside the body
                    self.assertGreater(got['HousingBody']['distance'] / 2, drill + 1)
                else:
                    reach = (p.slot_l if hasattr(p, 'slot_l') else p.hole_d) / 2
                    self.assertGreater(p.pitch_l1 / 2 - reach, half + .2)               # clear of the housing above the foot
                    self.assertLess(p.pitch_l1 / 2 + reach, p.length_l / 2 - 1)

    def test_every_thread_is_picked_on_its_own_wall(self):
        """With every size of one of its own rows in force, on a wall no earlier hole has cut away, and `from` beyond the part on that side."""
        for design in DESIGNS:
            base, seen = defaults(design), []
            rows = {c['params']['name']: c['params']['values'] for c in COMMANDS[design] if c['command'] == 'config.row'}
            rows = {k: {n[6:]: float(x) for n, x in v.items() if n.startswith('param:')} for k, v in rows.items()}
            env, off, holes = dict(base), set(), {}
            for c in COMMANDS[design]:
                p = c['params']
                if c['command'] == 'parameters.change':
                    self.assertEqual(set(p['changes']), set(base))
                    env = {k: float(v) for k, v in p['changes'].items()}
                elif c['command'] == 'timeline.suppress':
                    self.assertTrue(p['suppressed'])
                    off.add(p['feature'])
                elif c['command'] == 'solid.cylinder' and p['name'].startswith(('ScrewHole', 'BaseHole')):
                    holes[p['name']] = p
                elif c['command'] == 'solid.thread':
                    seen.append(p['name'])
                    hole = holes[p['name'].replace('Thread', 'Hole')]
                    own = [k for k, v in rows.items() if v == env]
                    direction = [float(a == hole['axis']) for a in 'XYZ'] if isinstance(hole['axis'], str) else hole['axis']
                    bottom, pick = value(hole['base'], env), p['faces'][0]['point']
                    delta = [a - b for a, b in zip(pick, bottom)]
                    reach = sum(a * b for a, b in zip(delta, direction))
                    base_hole = p['name'].startswith('Base')
                    with self.subTest(design=design, thread=p['name']):
                        self.assertTrue(own)
                        self.assertTrue(any(p['designation'] == getattr(GEN.parse(k), 'tap_m' if base_hole else 'm1') for k in own))
                        self.assertEqual(hole['diameter'], DRILL[p['designation']])
                        self.assertAlmostEqual(math.dist(delta, [reach * a for a in direction]), hole['diameter'] / 2, 4)
                        self.assertTrue(all(isinstance(x, (int, float)) for x in pick + p['from']))
                        if base_hole:
                            self.assertTrue(0 < reach < env['thread_l'])
                            self.assertEqual(p['from'][:2], bottom[:2])
                            self.assertLess(p['from'][2], -1000)
                        else:
                            place = bottom[2] if design == 'pbt-diamond' else env['height_h']
                            line = [0, 0, place] if design == 'pbt-diamond' else [bottom[0], 0, place]
                            radial = math.dist([a - b for a, b in zip(pick, line)], [0, 0, 0])
                            self.assertTrue(env['bore_d'] / 2 + .5 < math.sqrt(radial ** 2 - (hole['diameter'] / 2) ** 2) < env['collar_d'] / 2 - .5)
                            outward = [(a - b) / 2000 for a, b in zip(p['from'], line)]
                            self.assertLess(math.dist(outward, direction), 1e-5)
                        same = [n for n, h in holes.items() if n not in off and h['axis'] == hole['axis'] and h['base'] == hole['base']]
                        self.assertEqual(same, [p['name'].replace('Thread', 'Hole')])
            self.assertEqual(env, base)
            self.assertEqual({n for n in off if 'Thread' in n} | {n for n in seen if n not in off}, set(seen))
            rest = next(k for k, v in rows.items() if v == base)
            active = {n for n in seen if n not in off}
            self.assertEqual(active, {n for n in evaluated(*split(rest)) if 'Thread' in n})


class Check(unittest.TestCase):
    def test_the_printed_part_passes(self):
        for code, v in PRINTED.items():
            with self.subTest(code=code):
                self.assertEqual(Model(code, v).failed(code), [])

    def test_swapped_letters_fail(self):
        swaps = {'PBT15': [('height_h', 'ring_b'), ('length_l', 'pitch_l1'), ('depth_a', 'ring_b'), ('hole_d', 'ring_s'), ('foot_t', 'ring_s'),
                           ('height_h1', 'height_h'), ('ring_b', 'ring_s')],
                 'HBR8': [('flange_t', 'center_z'), ('center_z', 'ring_s'), ('depth_a1', 'flange_t'), ('depth_a1', 'depth_a'), ('length_l', 'pitch_l1'),
                          ('width_w', 'pitch_l1'), ('hole_d', 'flange_t'), ('ring_b', 'ring_s'), ('ring_b', 'depth_a')],
                 'PDR45': [('slot_l', 'slot_w'), ('foot_t', 'ring_s'), ('length_l', 'pitch_l1'), ('depth_a', 'ring_b'),
                           ('height_h', 'height_h1')],
                 'PDB45': [('thread_l', 'foot_t'), ('m1', 'tap_m'), ('length_l', 'pitch_l1'), ('height_h', 'depth_a')],
                 'PDRCP25': [('slot_l', 'foot_t'), ('slot_w', 'foot_t'), ('depth_a', 'ring_b'), ('ring_s', 'slot_w')]}
        for code, pairs in swaps.items():
            for a, b in pairs:
                v = dict(PRINTED[code])
                v[a], v[b] = v[b], v[a]
                with self.subTest(code=code, swap=(a, b)):
                    self.assertNotEqual(v, PRINTED[code])
                    self.assertTrue(Model(code, v).failed(code))

    def test_each_printed_letter_is_checked(self):
        """Every single value 0.1 mm off fails the check (A of the flanges follows from A2, B and S)."""
        for code, printed in PRINTED.items():
            for name, wanted in printed.items():
                if isinstance(wanted, str) or (name == 'depth_a' and code.startswith('HB')):
                    continue
                with self.subTest(code=code, name=name):
                    self.assertTrue(Model(code, {**printed, name: wanted + .1}).failed(code))

    def test_the_mirror_image_fails(self):
        for code, v in PRINTED.items():
            axis = 2 if DESIGN[split(code)[0]] == 'pbt-diamond' else 0
            with self.subTest(code=code):
                failed = Model(code, v).mirrored(axis).failed(code)
                self.assertTrue(any(f.startswith('S bearing center') for f in failed), failed)
                self.assertTrue(any(f.startswith('set screws in the collar') for f in failed), failed)

    def test_the_left_right_mirror_image_fails(self):
        """The second set screw is to the lower left seen from the collar; to the lower right is another part."""
        for code, v in PRINTED.items():
            if code.startswith(('PBR', 'HBR')):
                continue                                                            # one screw, straight up: no left or right
            with self.subTest(code=code):
                failed = Model(code, v).mirrored(0 if code.startswith('HB') else 1).failed(code)
                self.assertIn('set screws to the lower left seen from the collar', failed)

    def test_set_screws_turned_away_from_the_drawn_directions_fail(self):
        for code, v in PRINTED.items():
            model = Model(code, v)
            up = 1 if code.startswith('HB') else 2
            for thread in model.threads:
                thread['axis'][up] *= -1
            with self.subTest(code=code):
                self.assertIn('set screws straight up (away from the base, or toward an ear)', model.failed(code))

    def test_a_base_hole_through_the_shaft_bore_or_shallow_fails(self):
        for top in (30.2, 11):
            model = Model('PDB20', PRINTED['PDB20'])
            for edge in model.edges['Housing']:
                if edge['start'][2] == 12:
                    for point in edge.values():
                        point[2] = top
            with self.subTest(top=top):
                self.assertEqual(model.failed('PDB20'), [f'base hole at y {s}: closed below the shaft bore, at least l deep' for s in '-+'])

    def test_threads_of_the_wrong_size_place_or_number_fail(self):
        for code, change, row in (('PBT15', lambda t: t[0].update(designation='M4x0.7'), 'set screw thread M4x0.5'),
                                  ('PBR30', lambda t: t.append(copy.deepcopy(t[0])), 'set screws'),
                                  ('PBT15', lambda t: t[1].update(axis=[0, -math.sqrt(.5), -math.sqrt(.5)]), 'angle between the set screws, degrees'),
                                  ('PBT15', lambda t: t[0]['axis_point'].__setitem__(0, -3), 'set screws in the collar (+x of the bearing center)'),
                                  ('PDB45', lambda t: t[2].update(end=12), 'l base thread at y -: end of the thread'),
                                  ('PDB45', lambda t: t[2]['axis_point'].__setitem__(2, 3), 'base thread at y -: starts at the base'),
                                  ('PDB45', lambda t: t[3].update(designation='M14x1.5'), 'M base thread at y +: M14x2.0, upright')):
            model = Model(code, PRINTED[code])
            change(model.threads)
            with self.subTest(code=code, row=row):
                self.assertIn(row, model.failed(code))

    def test_a_coarse_thread_may_be_named_without_its_pitch(self):
        for code, name in (('PBR30', 'M5'), ('PBRS12', 'M4'), ('HBR8', 'M3')):
            model = Model(code, PRINTED[code])
            model.threads[0]['designation'] = name
            self.assertEqual(model.failed(code), [])
        model = Model('HBT10', PRINTED['HBT10'])
        model.threads[0]['designation'] = 'M3'
        self.assertEqual(model.failed('HBT10'), ['set screw thread M3x0.35'])

    def test_a_missing_body_or_reply_fails_and_does_not_stop(self):
        model = Model('PDB45', PRINTED['PDB45'])
        model.faces, model.edges, model.threads = {'Housing': [], 'Bearing': []}, {'Housing': [], 'Bearing': []}, []
        self.assertGreater(len(model.failed('PDB45')), 15)
        for code in ('HBR8', 'PDR45'):
            model = Model(code, PRINTED[code])
            model.faces, model.edges, model.threads = {'Housing': [], 'Bearing': []}, {'Housing': [], 'Bearing': []}, []
            self.assertGreater(len(model.failed(code)), 10)

    def test_appearance_is_never_counted(self):
        source = (GEN.dir / 'src/check.py').read_text()
        for name in ('scaled.csv', 'collar_d', 'insert_d', 'insert_w', 'drum_d', 'body_d', 'body_w', 'pad_w', 'ear_w', 'root_w', 'screw_pos'):
            self.assertNotIn(name, source)
        for code, words in (('PBR30', 'through hole of the eccentric ring'), ('PDR45', 'angle between the set screws'),
                            ('PDB45', 'drill runout behind the base threads')):
            gaps = [r[1] for r in Model(code, PRINTED[code]).rows(code) if r[0] == GAP]
            self.assertIn(words, gaps)


if __name__ == '__main__':
    unittest.main()

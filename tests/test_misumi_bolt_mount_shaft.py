import csv
import importlib.util
import json
import re
import sys
import unittest
from math import acos, pi, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import rhai_reader  # noqa: E402
import thread_picks  # noqa: E402
from runtime import rhai_static  # noqa: E402

GEN = ROOT / 'vendors/misumi/fxhc/cantilever-shaft'
spec = importlib.util.spec_from_file_location('fxhc_src', GEN / 'src/__init__.py', submodule_search_locations=[str(GEN / 'src')])
package = importlib.util.module_from_spec(spec)
sys.modules['fxhc_src'] = package
spec.loader.exec_module(package)
from fxhc_src import catalogue, check  # noqa: E402

READERS = rhai_reader.readers(GEN)


def offered():
    return [line.split()[0] for line in (GEN / 'codes.txt').read_text().splitlines() if line and line[0] not in '#!']


def rejected():
    return [line.split()[0][1:] for line in (GEN / 'codes.txt').read_text().splitlines() if line.startswith('!')]


def read(code):
    """(design, reply) or (None, message) from the rhai readers."""
    for design, reader in READERS.items():
        found = reader.parse(code)
        if found is not None:
            return (design, found[0]) if found[0] is not None else (None, found[1])
    return None, None


def rows(name):
    with (GEN / 'data' / (name + '.csv')).open(newline='') as stream:
        return {row['key']: row for row in csv.DictReader(stream)}


def built(code):
    """What the recipe leaves for a code: the reader's parameters, the configuration row, the rules, then the cylinders, the flats, the
    hex prism and the threads that are not suppressed. Returns (faces, measurement, threads) as the checker takes them."""
    design, reply = read(code)
    commands = json.loads((GEN / f'parametric/{design}/{design}.recipe.json').read_text())['commands']
    params = {}
    for c in commands:
        if c['command'] == 'parameters.add' and c['params']['unit'] != 'text':
            params[c['params']['name']] = c['params']['expression']
        if c['command'] == 'config.row' and c['params']['name'] == reply['configuration']:
            params.update({k.split(':')[1]: v for k, v in c['params']['values'].items()})
    params.update({k: str(v) for k, v in reply['parameters'].items() if k not in ('part_type', 'rest')})
    values = {k: float(v) for k, v in params.items()}
    value = lambda text: float(eval(str(text), {'sqrt': sqrt}, values))
    off = set()
    for c in commands:
        if c['command'] == 'timeline.suppress':
            off.add(c['params']['feature'])
    for rule in next(c['params']['rules'] for c in commands if c['command'] == 'config.rule'):
        condition, met = rule['condition'], None
        inner = condition.get('condition', condition)
        met = values[inner['parameter']] == float(inner['expression'])
        if met != (condition['type'] == 'not'):
            (off.add if rule['effect']['value'] else off.discard)(rule['effect']['feature'])
    outer, bores, threads, flats, hexed = [], [], [], [], None
    for c in commands:
        name, p = c['params'].get('name'), c['params']
        if name in off:
            continue
        if c['command'] == 'solid.cylinder':
            a = value(p['base'][0])
            (bores if p['operation'] == 'cut' else outer).append((a, a + value(p['height']), value(p['diameter'])))
        elif c['command'] == 'solid.revolve':
            d = values['shaft_d']
            outer += [(-5, -4.5, d - 1), (-4.5, 0, d)]
        elif c['command'] == 'solid.box':
            flats.append((value(p['length']), abs(value(p['corner'][2 if name in ('FlatTop', 'FlatBottom') else 1])), name))
        elif c['command'] == 'solid.extrude':
            hexed = (value(p['distance']), values['af'])
        elif c['command'] == 'solid.thread':
            threads.append(p)
    wsc = any(name == 'FlatLeft' for _, _, name in flats)
    sides = 4 if wsc else 2
    flat_len = flats[0][0] if flats else 0
    w = values.get('flats_w')
    cuts = sorted({x for a, b, _ in outer + bores for x in (a, b)} | ({flat_len} if flats else set())
                  | ({0, hexed[0]} if hexed else set()))

    def section(x):
        """(outer diameter, area inside it, bore diameter) at x."""
        bore = max((d for a, b, d in bores if a < x < b), default=0)
        d = max((d for a, b, d in outer if a < x < b), default=0)
        if hexed and 0 < x < hexed[0]:
            return 'hex', sqrt(3) / 2 * hexed[1] ** 2, bore
        area = check.disk(d)
        if 0 < x < flat_len:
            area -= sides * check.segment(d, w)
        return d, area, bore

    faces, across = [], {}
    pieces = [(None, None, (0, 0, 0))] + [(a, b, section((a + b) / 2)) for a, b in zip(cuts, cuts[1:])] + [(None, None, (0, 0, 0))]
    for i, x in enumerate(cuts):
        (_, left, lb), (_, right, rb) = pieces[i][2], pieces[i + 1][2]
        if x == -4.5:
            continue
        outside = i == 0 or i == len(cuts) - 1
        for sign, area in ((1, max(left - right, 0)), (-1, max(right - left, 0))):
            across[sign, x] = across.get((sign, x), 0) + area
        if not outside:
            across[1, x] += check.disk(rb) - check.disk(lb) if rb > lb else 0
            across[-1, x] += check.disk(lb) - check.disk(rb) if lb > rb else 0
        else:
            sign = -1 if i == 0 else 1
            across[sign, x] -= check.disk(rb if i == 0 else lb)
    for (sign, x), area in across.items():
        if area > 1e-6:
            faces.append({'plane_normal': [sign, 0, 0], 'centroid': [x, 0, 0], 'area': area})
    volume, along = 0, {}
    for a, b, (d, area, bore) in pieces[1:-1]:
        volume += (area - check.disk(bore)) * (b - a)
        if d == 'hex':
            half = sqrt(3) / 2
            for n in ((0, 1), (0, -1), (half, .5), (half, -.5), (-half, .5), (-half, -.5)):
                key = (round(n[0], 6), round(n[1], 6))
                along[key] = (hexed[1] / 2, along.get(key, (0, 0))[1] + hexed[1] / sqrt(3) * (b - a))
        elif 0 < (a + b) / 2 < flat_len and check.chord(d, w):
            for key in [(0, 1), (0, -1)] + ([(1, 0), (-1, 0)] if wsc else []):
                along[key] = (w / 2, along.get(key, (0, 0))[1] + check.chord(d, w) * (b - a))
    for (ny, nz), (distance, area) in along.items():
        faces.append({'plane_normal': [0, ny, nz], 'centroid': [0, ny * distance, nz * distance], 'area': area})
    if (-5, -4.5) in [(a, b) for a, b in zip(cuts, cuts[1:])]:        # the chamfer of the added pilot is a cone, not a step
        d = values['shaft_d']
        volume += pi * .5 / 12 * (d * d + d * (d - 1) + (d - 1) ** 2) - check.disk(d - 1) * .5
    made = []
    for t in threads:
        radius = t['faces'][0]['point'][1]
        length = value(t['length'])
        if t['name'].startswith('Tap'):
            low = min(a for a, _, d in bores if abs(d - 2 * radius) < 1e-9)
        else:
            low = max(b for _, b, d in outer if d == 2 * radius) - length
        made.append({'designation': t['designation'], 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': low, 'end': low + length})
    wide = max(d for _, _, d in outer) if outer else 0
    box = {'min': [cuts[0], -wide / 2, -wide / 2], 'max': [cuts[-1], wide / 2, wide / 2]}
    return faces, {'bodies': [{'closed': True, 'volume_mm3': volume, 'bbox': box}]}, made


def failed(part, faces, measurement, threads):
    return [r[1] for r in check.evaluate(part, measurement, faces, threads).rows if r[0] is False]


class CurvedPieces(unittest.TestCase):
    def test_a_cylinder_left_between_two_flats_is_no_flat(self):
        left = {'surface_type': 'cylinder', 'plane_normal': [0, .845, .535], 'centroid': [5, 9.7, 6.1], 'area': 11.1}
        across, along = check.flat_faces([left])
        self.assertEqual((across, along), ({}, {}))
        _, along = check.flat_faces([dict(left, surface_type='plane')])
        self.assertEqual(list(along), [(.845, .535)])


class Data(unittest.TestCase):
    def test_rows_by_the_page(self):
        std, stp, hexed = rows('standard'), rows('stepped'), rows('hex')
        self.assertEqual((len(std), len(stp), len(hexed)), (20, 20, 15))
        self.assertEqual([std['22'][c] for c in ('M', 'H', 'W')], ['16', '28', '26'])
        self.assertEqual([stp['22'][c] for c in ('M', 'V', 'H', 'W')], ['12', '26', '28', '26'])
        self.assertEqual([hexed['13'][c] for c in ('M', 'B', 'C')], ['8', '17', '19.6'])
        self.assertEqual([r['key'] for r in std.values() if r['PF'] == '-'], ['6A', '8A', '10A', '20A', '22A'])
        self.assertEqual([r['key'] for r in stp.values() if r['PF'] == 'yes'], ['6', '8'])
        self.assertEqual(std['30']['MA'], '12 (15) 16 20 24 (25) 30')
        self.assertEqual({k: v['yf_min'] for k, v in rows('holes').items()},
                         {'3': '10', '4': '12', '6': '15.5', '8': '19.5', '10': '23.5', '12': '29.5', '16': '37', '20': '45'})


class Codes(unittest.TestCase):
    def test_every_offered_code_in_both_readers(self):
        for code in offered():
            part = catalogue.parse(code)
            design, reply = read(code)
            self.assertEqual(design, part.design, code)
            self.assertEqual(reply['properties']['part_number'], part.code, code)
            self.assertEqual(reply['configuration'], part.no, code)
            self.assertEqual(int(reply['parameters']['thread_sel']), part.MA * 100 + part.fine * 10 + part.relieved, code)
            if part.shape != 'hex':
                self.assertEqual(float(reply['parameters']['flat_len']), part.flats, code)

    def test_every_size_row_has_a_code(self):
        seen = {(catalogue.parse(code).shape, catalogue.parse(code).no) for code in offered()}
        for shape, sizes in catalogue.SIZES.items():
            self.assertEqual({no for s, no in seen if s == shape}, set(sizes))

    def test_refusals_are_the_same_words(self):
        for code in rejected():
            with self.assertRaises(ValueError, msg=code) as caught:
                catalogue.parse(code)
            self.assertEqual(read(code), (None, str(caught.exception)), code)

    def test_suggestions(self):
        for code, near in (('FXHC15-20-F30-MA15', 'FXHC15-20-F30-MSC15'), ('LXHC6A-20-F30-MA4', 'LXHC6'),
                           ('FXHC12-20F30-MA8', 'FXHC12-20-F30-MA8')):
            with self.assertRaises(ValueError) as caught:
                catalogue.parse(code)
            self.assertIn(f'did you mean {near}?', str(caught.exception))

    def test_flats(self):
        flats = lambda code: catalogue.parse(code).flats
        self.assertEqual((flats('FXHC12-16-F30-MA8'), flats('FXHC12-17-F30-MA8')), (16, 15))
        self.assertEqual((flats('FXJC12-16-F30-MA8'), flats('FXJC12-40-F30-MA8')), (16, 15))     # W 14 < V 15
        self.assertEqual(flats('FXJC10-40-F30-MA8'), 5)                                          # W = V = 13


class Checker(unittest.TestCase):
    def test_what_the_recipe_leaves_passes(self):
        for code in offered():
            self.assertEqual(failed(catalogue.parse(code), *built(code)), [], code)

    def test_a_missing_extra_or_turned_flat_fails_beside_a_curved_piece(self):
        row = 'wrench flats: sides'
        code = 'FXHC12-20-F30-MA8'
        part = catalogue.parse(code)
        faces, measurement, threads = built(code)
        flat = next(f for f in faces if f['plane_normal'] == [0, 0, 1])
        rest = [f for f in faces if f is not flat]
        left = {'surface_type': 'cylinder', 'plane_normal': [0, .845, .535], 'centroid': [5, 9.7, 6.1], 'area': 11.1}
        self.assertEqual(failed(part, faces + [left], measurement, threads), [])
        self.assertIn(row, failed(part, rest + [left], measurement, threads))
        self.assertIn(row, failed(part, faces + [dict(left, surface_type='plane')], measurement, threads))
        turned = dict(flat, plane_normal=[0, .174, .985])
        self.assertIn(row, failed(part, rest + [turned, left], measurement, threads))

    def test_the_mirror_image_fails(self):
        for code in ('FXHC12-20-F30-MA8', 'LXHC10-20-F35-MA6-APC'):
            faces, measurement, threads = built(code)
            flipped = [{**f, 'plane_normal': [-f['plane_normal'][0], *f['plane_normal'][1:]],
                        'centroid': [-f['centroid'][0], *f['centroid'][1:]]} for f in faces]
            self.assertTrue(failed(catalogue.parse(code), flipped, measurement, threads), code)

    def test_swapped_letters_fail(self):
        for code, pairs in (('FXHC12-20-F30-MA10', (('Y', 'F'), ('H', 'W'), ('MA', 'M'))),
                            ('FXJC12-20-F30-MA8', (('H', 'V'), ('Y', 'F'))),
                            ('LXHC10-20-F35-MA8', (('MA', 'M'), ('B', 'D')))):
            made = built(code)
            for a, b in pairs:
                part = catalogue.parse(code)
                first, second = getattr(part, a), getattr(part, b)
                setattr(part, a, second)
                setattr(part, b, first)
                self.assertTrue(failed(part, *made), (code, a, b))


    def test_an_undercut_outside_the_printed_range_fails(self):
        code = 'FXHC6-20-F40-MSC4'
        made = built(code)
        for key, limit, name in (('g_max', 1.3, 'width g'), ('g_min', 1.4, 'width g'),
                                 ('f_max', 3.0, 'diameter f'), ('f_min', 3.1, 'diameter f')):
            part = catalogue.parse(code)
            printed = part.thread

            class Narrowed(type(part)):
                thread = property(lambda self, narrowed={**printed, key: str(limit)}: narrowed)
            part.__class__ = Narrowed
            self.assertTrue(any(row.startswith(f'undercut {name} within') for row in failed(part, *made)), key)


class Recipe(unittest.TestCase):
    def test_studs_and_bores_match_the_data(self):
        for design in catalogue.DESIGNS:
            commands = json.loads((GEN / f'parametric/{design}/{design}.recipe.json').read_text())['commands']
            made = {c['params']['name']: c['params'] for c in commands if c['command'] in ('solid.cylinder', 'solid.thread')}
            for key, thread in catalogue.THREADS.items():
                tag = ('F' if key.startswith('MSC') else 'C') + thread['dia']
                if 'Neck' + tag in made:
                    g, f = made['Neck' + tag]['height'], made['Neck' + tag]['diameter']
                    self.assertTrue(float(thread['g_min']) <= g <= float(thread['g_max']), (design, key))
                    self.assertTrue(float(thread['f_min']) <= f <= float(thread['f_max']), (design, key))
                for name in ('Thread' + tag, 'Thread' + tag + 'P'):
                    if name in made:
                        self.assertEqual(made[name]['designation'], thread['designation'], (design, key))
            for m, drill in catalogue.TAP_DRILL.items():
                self.assertEqual((made[f'Bore{m}']['diameter'], made[f'Tap{m}']['designation']), (drill, f'M{m}'), design)


class ReaderDepth(unittest.TestCase):
    def test_readers_stay_under_solidcrafts_expression_depth(self):
        # SolidCraft 0.55.0 refused a function this estimate puts at its limit of 16.
        for path in GEN.glob('parametric/*/generator.rhai'):
            self.assertEqual([x for x in rhai_static.nesting(path.read_text()) if x[1] >= x[2]], [], path.parent.name)


class ThreadPicks(unittest.TestCase):
    def test_a_stud_without_undercut_is_picked_with_the_shaft_at_its_size(self):
        # D = MA: stud and shaft are one face. Picked while they differ, the face is gone in the configuration that merges them.
        for design in READERS:
            commands = json.loads((GEN / f'parametric/{design}/{design}.recipe.json').read_text())['commands']
            self.assertGreater(thread_picks.check_picks(self, commands, design), 39)
            merged = 0
            for thread, params, live in thread_picks.picks(commands):
                if not thread['name'].startswith('Thread'):
                    continue
                on = {c['name']: 2 * c['radius'] for c in thread_picks.walls(thread_picks.pick_of(thread), live)}
                size = float(re.match(r'M(\d+)', thread['designation'])[1])
                if thread['name'].endswith('P'):
                    merged += 1
                    self.assertEqual((params['shaft_d'], on.get('Stud' + thread['name'][6:])), (size, size), thread['name'])
                else:
                    self.assertNotEqual(params['shaft_d'], size, thread['name'])
            self.assertTrue(merged)

if __name__ == '__main__':
    unittest.main()

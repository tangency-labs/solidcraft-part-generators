import csv
import importlib.util
import json
import re
import sys
import unittest
from math import pi, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import rhai_reader  # noqa: E402
import thread_picks  # noqa: E402
from runtime import rhai_static  # noqa: E402

GEN = ROOT / 'vendors/misumi/fxac/cantilever-shaft'
spec = importlib.util.spec_from_file_location('fxac_src', GEN / 'src/__init__.py', submodule_search_locations=[str(GEN / 'src')])
package = importlib.util.module_from_spec(spec)
sys.modules['fxac_src'] = package
spec.loader.exec_module(package)
from fxac_src import catalogue, check  # noqa: E402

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


def recipe(design):
    return json.loads((GEN / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def built(code):
    """What the recipe leaves for a code: the reader's parameters, the configuration row, the rules, then the cylinders, the flats, the
    hex prism and the threads that are not suppressed. Returns (faces, measurement, threads) as the checker takes them."""
    design, reply = read(code)
    commands = recipe(design)
    params = {}
    for c in commands:
        if c['command'] == 'parameters.add' and c['params']['unit'] != 'text':
            params[c['params']['name']] = c['params']['expression']
        if c['command'] == 'config.row' and c['params']['name'] == reply['configuration']:
            params.update({k.split(':')[1]: v for k, v in c['params']['values'].items()})
    params.update({k: str(v) for k, v in reply['parameters'].items() if k not in ('part_type', 'rest')})
    values = {k: float(v) for k, v in params.items()}
    value = lambda text: float(eval(str(text), {'sqrt': sqrt}, values))
    off = {c['params']['feature'] for c in commands if c['command'] == 'timeline.suppress'}
    for rule in next(c['params']['rules'] for c in commands if c['command'] == 'config.rule'):
        condition = rule['condition']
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
            flats.append((value(p['length']), name))
        elif c['command'] == 'solid.extrude':
            hexed = (value(p['distance']), values['af'])
        elif c['command'] == 'solid.thread':
            threads.append(p)
    first, last = min(a for a, _, _ in outer), max(b for _, b, _ in outer)
    bores = [(max(a, first), min(b, last), d) for a, b, d in bores]
    wsc = any(name == 'FlatLeft' for _, name in flats)
    sides = 4 if wsc else 2
    flat_len = flats[0][0] if flats else 0
    w = values.get('flats_w')
    cuts = sorted({round(x, 6) for a, b, _ in outer + bores for x in (a, b)} | ({flat_len} if flats else set())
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
        if x == -4.5 and any(a == -5 for a in cuts):
            continue                                                  # the chamfer of the added pilot, no step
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
    made = []
    for t in threads:
        radius, length = t['faces'][0]['point'][1], value(t['length'])
        near = [(a, b) for a, b, d in (bores if 'Tap' in t['name'] else outer) if abs(d - 2 * radius) < 1e-9]
        low = min(a for a, _ in near) if t['from'][0] < 0 else max(b for _, b in near) - length
        made.append({'designation': t['designation'], 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': low, 'end': low + length})
    wide = max(d for _, _, d in outer)
    box = {'min': [cuts[0], -wide / 2, -wide / 2], 'max': [cuts[-1], wide / 2, wide / 2]}
    return faces, {'bodies': [{'closed': True, 'volume_mm3': volume, 'bbox': box}]}, made


def failed(part, faces, measurement, threads):
    return [r[1] for r in check.evaluate(part, measurement, faces, threads).rows if r[0] is False]


class Data(unittest.TestCase):
    def test_rows_by_the_page(self):
        standard, stepped, hexed = rows('standard'), rows('stepped'), rows('hex')
        self.assertEqual((len(standard), len(stepped), len(hexed)), (26, 26, 20))
        self.assertEqual([standard['10A'][c] for c in ['D', 'D_lower', 'M', 'MA', 'H', 'W', 'y_min', 'y_max', 'f_min', 'f_max', 'n_min', 'n_max']],
                         ['10', '-0.014', '10', '6 8 10', '20', '17', '2', '60', '5', '100', '10', '20'])
        self.assertEqual([standard['20A'][c] for c in ['D', 'D_lower', 'M', 'MA', 'H', 'W', 'y_min', 'y_max', 'f_min', 'f_max', 'n_min', 'n_max']],
                         ['20', '-0.020', '16', '10 12 (15) 16 20', '26', '24', '4', '60', '10', '100', '20', '40'])
        self.assertEqual([standard['30'][c] for c in ['D', 'D_lower', 'M', 'MA', 'H', 'W', 'y_min', 'y_max', 'f_min', 'f_max', 'n_min', 'n_max']],
                         ['30', '-0.020', '20', '12 (15) 16 20 24 (25) 30', '36', '32', '4', '60', '10', '100', '20', '40'])
        self.assertEqual([stepped['12'][c] for c in ['D', 'D_lower', 'M', 'MA', 'V', 'H', 'W', 'y_min', 'y_max', 'f_min', 'f_max']],
                         ['12', '-0.017', '12', '6 8 10 12', '15', '17', '14', '7', '60', '10', '100'])
        self.assertEqual([stepped['22A'][c] for c in ['D', 'D_lower', 'M', 'MA', 'V', 'H', 'W', 'y_min', 'y_max', 'f_min', 'f_max']],
                         ['22', '-0.020', '16', '10 12 (15) 16 20', '26', '28', '24', '7', '60', '10', '100'])
        self.assertEqual([hexed['13'][c] for c in ['D', 'D_lower', 'M', 'MA', 'B', 'C', 'y_min', 'y_max', 'f_min', 'f_max', 'n_min', 'n_max']],
                         ['13', '-0.017', '12', '6 8 10 12', '17', '19.6', '2', '60', '10', '75', '12', '24'])
        self.assertEqual([hexed['25A'][c] for c in ['D', 'D_lower', 'M', 'MA', 'B', 'C', 'y_min', 'y_max', 'f_min', 'f_max', 'n_min', 'n_max']],
                         ['25', '-0.020', '16', '10 12 (15) 16 20 24 (25)', '27', '31.2', '4', '60', '10', '75', '20', '40'])

    def test_every_row_cites_its_page(self):
        for path in sorted((GEN / 'data').glob('*.csv')):
            for key, row in rows(path.stem).items():
                self.assertEqual(row['source'], 'S1', (path.stem, key))
                self.assertRegex(row['page'], r'^(918|919|918-919)$', (path.stem, key))


class Codes(unittest.TestCase):
    def test_every_offered_code_in_both_readers(self):
        for code in offered():
            part = catalogue.parse(code)
            design, reply = read(code)
            self.assertEqual(design, part.design, code)
            self.assertEqual(reply['properties']['part_number'], part.code, code)
            self.assertEqual(reply['configuration'], part.no, code)
            params = reply['parameters']
            self.assertEqual((float(params['y_len']), float(params['f_len'])), (part.Y, part.F), code)
            self.assertEqual(float(params['mount_len']), part.L, code)
            self.assertEqual(int(params['thread_sel']), part.MA * 100 + part.fine * 10 + part.relieved, code)
            if part.shape != 'hex':
                self.assertEqual((float(params['flat_len']), params['wsc']), (part.flats, int(part.four)), code)

    def test_every_size_row_has_a_code(self):
        seen = {(catalogue.parse(code).shape, catalogue.parse(code).no) for code in offered()}
        for shape, sizes in catalogue.SIZES.items():
            self.assertEqual({no for s, no in seen if s == shape}, set(sizes))

    def test_the_catalogs_own_examples(self):
        for code in ('FXAC12-25-F22-MA8', 'LXNAC10-30-F50-N10-MA6', 'FXAC10-53-F30-MSC10-WSC'):
            self.assertEqual(catalogue.parse(code).code, code)

    def test_refusals_are_the_same_words(self):
        for code in rejected():
            with self.assertRaises(ValueError, msg=code) as caught:
                catalogue.parse(code)
            self.assertEqual(read(code), (None, str(caught.exception)), code)

    def test_the_refusal_names_what_is_wrong(self):
        for code, words in (
                ('FXAC12-20F30-MA8', 'did you mean FXAC12-20-F30-MA8?'),
                ('LXAC12A-20-F30-MA8', 'did you mean LXAC12?'),
                ('FXAC12-61-F30-MA8', 'Y must be 2 to 60 for FXAC12 (2019 US catalog p.918)'),
                ('FXAC7-20-F30-MA8', 'No. 7 is not listed for FXAC (2019 US catalog p.918)'),
                ('LXAC12-20-F30-MA8-WSC', 'WSC applies to the standard and stepped types only'),
                ('FXAC12-20-F30-N20-MA8', 'did you mean FXNAC12-20-F30-N20-MA8?'),
                ('FXNAC12-20-F30-MA8', 'needs the thread length, -N<N> after'),
                ('FXAC15-20-F30-MA15', 'did you mean FXAC15-20-F30-MSC15?')):
            with self.assertRaises(ValueError, msg=code) as caught:
                catalogue.parse(code)
            self.assertIn(words, str(caught.exception), code)

    def test_flats(self):
        flats = lambda code: catalogue.parse(code).flats
        self.assertEqual([flats(code) for code in ('FXAC12-16-F30-MA8', 'FXAC12-17-F30-MA8', 'FXBC12-16-F30-MA8', 'FXBC12-17-F30-MA8', 'FXBC10-30-F30-MA6')], [16, 15, 16, 15, 5])


class Checker(unittest.TestCase):
    def test_what_the_recipe_leaves_passes(self):
        for code in offered():
            self.assertEqual(failed(catalogue.parse(code), *built(code)), [], code)

    def test_a_missing_extra_or_turned_flat_fails_beside_a_curved_piece(self):
        row = 'wrench flats: sides'
        code = 'FXAC12-20-F30-MA8'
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
        for code in ('FXAC12-20-F30-MA8', 'FXBC12-20-F30-MA8', 'LXAC10-20-F30-MA6'):
            faces, measurement, threads = built(code)
            faces = [{**f, 'plane_normal': [-f['plane_normal'][0], *f['plane_normal'][1:]],
                      'centroid': [-f['centroid'][0], *f['centroid'][1:]]} for f in faces]
            box = measurement['bodies'][0]['bbox']
            box['min'][0], box['max'][0] = -box['max'][0], -box['min'][0]
            threads = [dict(t, start=-t['end'], end=-t['start']) for t in threads]
            self.assertTrue(failed(catalogue.parse(code), faces, measurement, threads), code)

    def test_swapped_letters_fail(self):
        for code, pairs in (
                ('FXAC12-20-F30-MA8', (('Y', 'F'), ('H', 'W'), ('L', 'Y'), ('M', 'MA'))),
                ('FXBC12-20-F30-MA8', (('H', 'V'), ('Y', 'F'))),
                ('LXAC10-20-F30-MA6', (('B', 'D'), ('Y', 'F'))),
                ('FXAC20A-20-F30-MA10', (('D', 'M'),))):
            made = built(code)
            for a, b in pairs:
                part = catalogue.parse(code)
                first, second = getattr(part, a), getattr(part, b)
                self.assertNotEqual(first, second, (code, a, b))
                setattr(part, a, second)
                setattr(part, b, first)
                self.assertTrue(failed(part, *made), (code, a, b))

    def test_a_missing_or_extra_thread_fails(self):
        for code in ('FXAC12-20-F30-MA8', 'FXBC12-20-F30-MA8', 'LXAC10-20-F30-MA6'):
            part = catalogue.parse(code)
            faces, measurement, threads = built(code)
            self.assertIn('threads, and no other', failed(part, faces, measurement, threads[1:]), code)
            self.assertIn('threads, and no other', failed(part, faces, measurement, threads + threads[:1]), code)

    def test_a_mount_undercut_outside_the_printed_range_fails(self):
        code = 'FXAC12-20-F30-MA8'
        made = built(code)
        for key, limit, letter in (('g_max', 2.0, 'g'), ('g_min', 2.5, 'g'), ('f_max', 9.9, 'f'), ('f_min', 10.0, 'f')):
            part = catalogue.parse(code)

            class Narrowed(type(part)):
                undercut = property(lambda self, narrowed={**part.undercut, key: str(limit)}: narrowed)
            part.__class__ = Narrowed
            self.assertTrue(any(row == f'mount thread: undercut {letter} within the printed {narrowed(part, letter)}'
                                for row in failed(part, *made)), key)

    def test_an_end_undercut_outside_the_printed_range_fails(self):
        code = 'FXAC12-20-F30-MA8'                                       # MA8: g 1.5 to 2.5, f 6.3 to 6.6
        made = built(code)
        for key, limit, letter in (('g_max', 1.9, 'g'), ('g_min', 2.1, 'g'), ('f_max', 6.4, 'f'), ('f_min', 6.5, 'f')):
            part = catalogue.parse(code)

            class Narrowed(type(part)):
                thread = property(lambda self, narrowed={**part.thread, key: str(limit)}: narrowed)
            part.__class__ = Narrowed
            self.assertTrue(any(row.startswith(f'end thread: undercut {letter} within') for row in failed(part, *made)), key)


def narrowed(part, letter):
    return f"{float(part.undercut[letter + '_min']):g} to {float(part.undercut[letter + '_max']):g}"


class Recipe(unittest.TestCase):
    def test_rows_hold_every_size(self):
        for design, shape in catalogue.DESIGNS.items():
            commands = recipe(design)
            self.assertEqual([c['params']['name'] for c in commands if c['command'] == 'config.row'], list(catalogue.SIZES[shape]), design)
            self.assertLessEqual(sum(c['command'] == 'parameters.add' for c in commands), 64, design)
            self.assertEqual(commands[-1], {'command': 'config.activate', 'params': {'row': '30'}}, design)

    def test_the_undercut_lies_inside_the_printed_range(self):
        for design, shape in catalogue.DESIGNS.items():
            for c in recipe(design):
                if c['command'] != 'config.row':
                    continue
                cut = catalogue.UNDERCUTS[int(catalogue.SIZES[shape][c['params']['name']]['M'])]
                for key, name in (('neck_len', 'g'), ('neck_d', 'f')):
                    got = float(c['params']['values']['param:' + key])
                    self.assertTrue(float(cut[name + '_min']) <= got <= float(cut[name + '_max']), (design, c['params']['name'], key))

    def test_end_studs_match_the_data(self):
        for design in catalogue.DESIGNS:
            made = {c['params']['name']: c['params'] for c in recipe(design) if c['command'] in ('solid.cylinder', 'solid.thread')}
            for key, thread in catalogue.THREADS.items():
                tag = ('F' if key.startswith('MSC') else 'C') + thread['dia']
                if 'EndNeck' + tag in made:
                    g, f = made['EndNeck' + tag]['height'], made['EndNeck' + tag]['diameter']
                    self.assertTrue(float(thread['g_min']) <= g <= float(thread['g_max']), (design, key))
                    self.assertTrue(float(thread['f_min']) <= f <= float(thread['f_max']), (design, key))
                names = [n for n in ('EndThread' + tag, 'EndThread' + tag + 'P') if n in made]
                self.assertTrue(names, (design, key))
                for name in names:
                    self.assertEqual(made[name]['designation'], thread['designation'], (design, key))


class ReaderDepth(unittest.TestCase):
    def test_readers_stay_under_solidcrafts_expression_depth(self):
        for path in GEN.glob('parametric/*/generator.rhai'):
            self.assertEqual([x for x in rhai_static.nesting(path.read_text()) if x[1] >= x[2]], [], path.parent.name)


class ThreadPicks(unittest.TestCase):
    def test_every_thread_is_picked_on_its_own_wall_at_its_own_size(self):
        for design in READERS:
            commands = recipe(design)
            self.assertGreater(thread_picks.check_picks(self, commands, design), 8)
            for thread, params, live in thread_picks.picks(commands):
                on = {c['name']: 2 * c['radius'] for c in thread_picks.walls(thread_picks.pick_of(thread), live)}
                self.assertTrue(on, (design, thread['name']))
                if thread['name'].startswith('MountThread'):
                    self.assertEqual(on, {'MountStud': float(thread['designation'][1:])}, (design, thread['name']))
                if thread['name'].startswith('EndThread'):      # D = MA: stud and shaft are one face, picked while they are one
                    size = float(re.match(r'M(\d+)', thread['designation'])[1])
                    self.assertEqual(params['shaft_d'] == size, thread['name'].endswith('P'), (design, thread['name']))


if __name__ == '__main__':
    unittest.main()

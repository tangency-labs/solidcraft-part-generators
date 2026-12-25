import csv
import importlib.util
import json
import re
import sys
import unittest
from math import sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import rhai_reader  # noqa: E402
import thread_picks  # noqa: E402
from runtime import rhai_static  # noqa: E402

GEN = ROOT / 'vendors/misumi/fxkb/cantilever-shaft'
spec = importlib.util.spec_from_file_location('fxkb_src', GEN / 'src/__init__.py', submodule_search_locations=[str(GEN / 'src')])
package = importlib.util.module_from_spec(spec)
sys.modules['fxkb_src'] = package
spec.loader.exec_module(package)
from fxkb_src import catalogue, check  # noqa: E402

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
    """What the recipe leaves for a code: the reader's parameters, the configuration row, the rules, then the cylinders, the hexagon and the
    threads that are not suppressed. Returns (faces, measurement, threads) as the checker takes them."""
    design, reply = read(code)
    commands = recipe(design)
    values = {}
    for c in commands:
        p = c['params']
        if c['command'] == 'parameters.add' and p['unit'] != 'text':
            values[p['name']] = float(p['expression'])
        if c['command'] == 'config.row' and p['name'] == reply['configuration']:
            values.update({k.split(':')[1]: float(v) for k, v in p['values'].items()})
    values.update({k: float(v) for k, v in reply['parameters'].items() if k not in ('part_type', 'rest')})
    value = lambda text: float(eval(str(text), {'sqrt': sqrt}, values))
    off = {c['params']['feature'] for c in commands if c['command'] == 'timeline.suppress'}
    for rule in next(c['params']['rules'] for c in commands if c['command'] == 'config.rule'):
        condition = rule['condition']
        inner = condition.get('condition', condition)
        met = values[inner['parameter']] == float(inner['expression'])
        if met != (condition['type'] == 'not'):
            (off.add if rule['effect']['value'] else off.discard)(rule['effect']['feature'])
    solid, bores, made = [], [], []                       # (from, to, area)
    for c in commands:
        p = c['params']
        if p.get('name') in off:
            continue
        if c['command'] == 'solid.cylinder':
            a = value(p['base'][0])
            (bores if p['operation'] == 'cut' else solid).append((a, a + value(p['height']), check.disk(value(p['diameter']))))
        elif c['command'] == 'solid.extrude':
            solid.append((0, value(p['distance']), check.hexagon(values['af'])))
        elif c['command'] == 'solid.thread':
            area, length = check.disk(2 * p['faces'][0]['point'][1]), value(p['length'])
            near = [(a, b) for a, b, size in (bores if 'Tap' in p['name'] else solid) if abs(size - area) < 1e-9]
            low = min(a for a, _ in near) if p['from'][0] < 0 else max(b for _, b in near) - length
            made.append({'designation': p['designation'], 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': low, 'end': low + length})
    stations = sorted({round(x, 6) for a, b, _ in solid + bores for x in (a, b)})
    filled = lambda items, x: max((size for a, b, size in items if a < x < b), default=0)
    faces, volume = [], 0
    for i, x in enumerate(stations):
        before, behind = stations[i - 1] if i else x - 1, stations[i + 1] if i + 1 < len(stations) else x + 1
        left, right = ((filled(solid, m), filled(bores, m)) for m in ((before + x) / 2, (x + behind) / 2))
        if i + 1 < len(stations):
            volume += (right[0] - right[1]) * (behind - x)
        out = {1: max(0, left[0] - right[0]) + max(0, right[1] - left[1]), -1: max(0, right[0] - left[0]) + max(0, left[1] - right[1])}
        if right[0] == 0:
            out[1], out[-1] = left[0] - left[1], 0        # the end face, less the hole that opens in it
        for sign, area in out.items():
            if area > 1e-6:
                faces.append({'plane_normal': [sign, 0, 0], 'centroid': [x, 0, 0], 'area': area})
    long = next(b for a, b, size in solid if abs(size - check.hexagon(values['af'])) < 1e-9)
    half = sqrt(3) / 2
    for y, z in ((0, 1), (0, -1), (half, .5), (half, -.5), (-half, .5), (-half, -.5)):
        faces.append({'plane_normal': [0, y, z], 'centroid': [long / 2, y * values['af'] / 2, z * values['af'] / 2], 'area': long * values['af'] / sqrt(3)})
    wide = values['af'] / sqrt(3)
    box = {'min': [stations[0], -wide, -values['af'] / 2], 'max': [stations[-1], wide, values['af'] / 2]}
    return faces, {'bodies': [{'closed': True, 'volume_mm3': volume, 'bbox': box}]}, made


def failed(part, faces, measurement, threads):
    return [r[1] for r in check.evaluate(part, measurement, faces, threads).rows if r[0] is False]


class Data(unittest.TestCase):
    def test_rows_by_the_page(self):
        sizes = rows('sizes')
        self.assertEqual(list(sizes), ['6', '8', '10', '12', '13', '15', '16', '18', '20', '20A', '22', '22A', '25', '25A', '30', '30A'])
        columns = ['D', 'D_lower', 'P', 'M', 'N', 'MA', 'V', 'B', 'C', 'y_max', 'f_min', 'f_max', 'g_max', 'n_min', 'n_max']
        self.assertEqual([sizes['12'][c] for c in columns],
                         ['12', '-0.017', '12', '12', '18', '5 6 8', '15', '17', '19.6', '60', '10', '120', '15', '12', '24'])
        self.assertEqual([sizes['20A'][c] for c in columns],
                         ['20', '-0.020', '16', '16', '30', '6 8 10 12', '24', '27', '31.2', '75', '10', '120', '20', '20', '40'])
        self.assertEqual([sizes['6'][c] for c in columns],
                         ['6', '-0.012', '6', '6', '9', '3', '8', '10', '11.5', '60', '5', '100', '10', '6', '12'])

    def test_every_row_cites_its_page(self):
        for path in sorted((GEN / 'data').glob('*.csv')):
            for key, row in rows(path.stem).items():
                self.assertEqual((row['source'], row['page']), ('S1', '936'), (path.stem, key))

    def test_the_corners_fit_the_flats(self):
        for key, row in catalogue.SIZES.items():
            self.assertAlmostEqual(row['B'] * 2 / sqrt(3), row['C'], delta=.06, msg=key)


class Codes(unittest.TestCase):
    def test_every_offered_code_in_both_readers(self):
        for code in offered():
            part = catalogue.parse(code)
            design, reply = read(code)
            self.assertEqual((design, part.code), (part.design, code))
            self.assertEqual((reply['properties']['part_number'], reply['configuration']), (part.code, part.no), code)
            params = reply['parameters']
            self.assertEqual([float(params[k]) for k in ('y_len', 'f_len', 'pilot_len', 'thread_len')], [part.Y, part.F, part.G, part.N], code)

    def test_every_size_and_type_has_a_code(self):
        parts = [catalogue.parse(code) for code in offered()]
        self.assertEqual({(p.stepped, p.no) for p in parts}, {(s, no) for s in (False, True) for no in catalogue.SIZES})
        self.assertEqual({p.part_type for p in parts}, set(catalogue.TYPES))

    def test_the_catalogs_own_examples(self):
        for code in ('FXKB20A-20-F12-G8-MA10', 'FXNKB12-15-F21-G5-N14-MA6'):
            self.assertEqual(catalogue.parse(code).code, code)

    def test_refusals_are_the_same_words(self):
        for code in rejected():
            with self.assertRaises(ValueError, msg=code) as caught:
                catalogue.parse(code)
            self.assertEqual(read(code), (None, str(caught.exception)), code)

    def test_the_refusal_names_what_is_wrong(self):
        for code, words in (
                ('FXKB12-20F30-G6-MA6', 'did you mean FXKB12-20-F30-G6-MA6?'),
                ('FXKB12A-20-F30-G6-MA6', 'did you mean FXKB12?'),
                ('FXLB17-20-F30-G6-MA6', 'B 22 with (C) 27.5'),
                ('FXKB12-61-F30-G6-MA6', 'Y must be 5 to 60 for FXKB12'),
                ('FXKB12-20-F30-G6-N20-MA6', 'did you mean FXNKB12-20-F30-G6-N20-MA6?'),
                ('FXKB12-20-F30-G6-N20-MA6', 'fixed thread length N 18'),
                ('FXNKB12-20-F30-G6-MA6', 'needs the thread length, -N<N> after -G<G>'),
                ('FXKB12-20-F30-G6-MA6-MTC', 'the alteration MTC is printed but not modeled'),
                ('FXKB12-20-F30-G6-MA6-YKC-YKC', 'duplicate YKC'),
                ('FXKB12-5-F15-G6-MA8', 'Y + F must be 23.5 or more for MA8, Table 1'),
                ('FXKB12-20-F30-G6-MA10', 'takes the end hole MA 5, 6 or 8')):
            with self.assertRaises(ValueError, msg=code) as caught:
                catalogue.parse(code)
            self.assertIn(words, str(caught.exception), code)
            self.assertEqual(read(code), (None, str(caught.exception)), code)

    def test_the_thread_length(self):
        self.assertEqual([catalogue.parse(code).N for code in ('FXKB12-20-F30-G6-MA6', 'FXKB20-20-F30-G6-MA6', 'FXLB30A-20-F30-G6-MA8', 'FXNKB12-15-F21-G5-N14-MA6')], [18, 30, 30, 14])


class Checker(unittest.TestCase):
    CODES = ('FXKB12-20-F30-G6-MA6', 'FXLB20A-20-F30-G7-MA6')

    def test_what_the_recipe_leaves_passes(self):
        for code in offered():
            self.assertEqual(failed(catalogue.parse(code), *built(code)), [], code)

    def test_the_mirror_image_fails(self):
        for code in self.CODES:
            faces, measurement, threads = built(code)
            faces = [{**f, 'plane_normal': [-f['plane_normal'][0], *f['plane_normal'][1:]],
                      'centroid': [-f['centroid'][0], *f['centroid'][1:]]} for f in faces]
            box = measurement['bodies'][0]['bbox']
            box['min'][0], box['max'][0] = -box['max'][0], -box['min'][0]
            threads = [dict(t, start=-t['end'], end=-t['start']) for t in threads]
            self.assertTrue(failed(catalogue.parse(code), faces, measurement, threads), code)

    def test_swapped_letters_fail(self):
        for code in self.CODES:
            made = built(code)
            for a, b in (('Y', 'F'), ('G', 'N'), ('B', 'V'), ('D', 'B'), ('M', 'MA')):
                part = catalogue.parse(code)
                first, second = getattr(part, a), getattr(part, b)
                if first is None or second is None:                   # no boss in the standard type
                    continue
                self.assertNotEqual(first, second, (code, a, b))
                setattr(part, a, second)
                setattr(part, b, first)
                self.assertTrue(failed(part, *made), (code, a, b))

    def test_a_boss_on_the_mount_side_fails(self):
        code = self.CODES[1]
        part = catalogue.parse(code)
        faces, measurement, threads = built(code)
        step = next(f for f in faces if abs(f['centroid'][0] - part.hexagon) < 1e-6 and f['plane_normal'][0] == 1)
        step['centroid'], step['plane_normal'] = [part.Y - part.hexagon, 0, 0], [-1, 0, 0]
        self.assertTrue(failed(part, faces, measurement, threads))

    def test_a_missing_or_extra_thread_fails(self):
        for code in self.CODES:
            part = catalogue.parse(code)
            faces, measurement, threads = built(code)
            self.assertIn('threads, and no other', failed(part, faces, measurement, threads[1:]), code)
            self.assertIn('threads, and no other', failed(part, faces, measurement, threads + threads[:1]), code)


class Recipe(unittest.TestCase):
    def test_rows_hold_every_size(self):
        for design in catalogue.DESIGNS:
            commands = recipe(design)
            self.assertEqual([c['params']['name'] for c in commands if c['command'] == 'config.row'], list(catalogue.SIZES), design)
            self.assertEqual(commands[-1], {'command': 'config.activate', 'params': {'row': '30'}}, design)

    def test_holes_have_the_tap_drill_and_thread_of_their_size(self):
        for design in catalogue.DESIGNS:
            made = {c['params']['name']: c['params'] for c in recipe(design) if c['command'] in ('solid.cylinder', 'solid.thread')}
            holes = [name for name in made if 'Bore' in name]
            self.assertEqual(len(holes), len(catalogue.TAP_DRILL), design)
            for name in holes:
                m = int(re.search(r'\d+$', name)[0])
                self.assertEqual((made[name]['diameter'], made[name.replace('Bore', 'Tap')]['designation']), (catalogue.TAP_DRILL[m], f'M{m}'),
                                 (design, name))


class ReaderDepth(unittest.TestCase):
    def test_readers_stay_under_solidcrafts_expression_depth(self):
        for path in GEN.glob('parametric/*/generator.rhai'):
            self.assertEqual([x for x in rhai_static.nesting(path.read_text()) if x[1] >= x[2]], [], path.parent.name)


class ThreadPicks(unittest.TestCase):
    def test_every_thread_is_picked_on_its_own_wall(self):
        for design in READERS:
            self.assertEqual(thread_picks.check_picks(self, recipe(design), design), 15)


if __name__ == '__main__':
    unittest.main()

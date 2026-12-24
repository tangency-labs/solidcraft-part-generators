import csv
import importlib.util
import json
import sys
import unittest
from math import sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import rhai_reader  # noqa: E402
import thread_picks  # noqa: E402
from runtime import rhai_static  # noqa: E402

GEN = ROOT / 'vendors/misumi/sfmrps/tension-shaft'
spec = importlib.util.spec_from_file_location('sfmrps_src', GEN / 'src/__init__.py', submodule_search_locations=[str(GEN / 'src')])
package = importlib.util.module_from_spec(spec)
sys.modules['sfmrps_src'] = package
spec.loader.exec_module(package)
from sfmrps_src import catalogue, check  # noqa: E402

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
    """What the recipe leaves for a code, as the checker takes it: (faces, measurement, threads). The sizes are read off the points of the
    sketches and the holes that are not suppressed, with the reader's parameters."""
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
    value = lambda text: float(eval(str(text), {}, values))
    off = {c['params']['feature'] for c in commands if c['command'] == 'timeline.suppress'}
    for rule in next((c['params']['rules'] for c in commands if c['command'] == 'config.rule'), []):
        condition = rule['condition']
        inner = condition.get('condition', condition)
        met = values[inner['parameter']] == float(inner['expression'])
        if met != (condition['type'] == 'not'):
            (off.add if rule['effect']['value'] else off.discard)(rule['effect']['feature'])
    outline, *cuts = [[[value(v) for v in point] for point in c['params']['points']] for c in commands if c['command'] == 'sketch.line']
    end, d = outline[4][0], 2 * outline[2][1]
    small = 2 * outline[1][1]
    faces, volume = [], check.disk(d) * end
    ends = {0: [], end: []}
    for slope, start, stop, corner, _ in cuts:
        side = 1 if start[1] > 0 else -1
        away = 1 if stop[0] > start[0] else -1
        face = 0 if away > 0 else end
        w = 2 * abs(start[1])
        run = abs(stop[0] - start[0])
        assert abs(corner[1]) > d / 2
        assert abs(abs(start[1] - slope[1]) - abs(start[0] - slope[0])) < 1e-9        # 45 degrees
        faces.append({'plane_normal': [0, side, 0], 'centroid': [(start[0] + stop[0]) / 2, start[1], 0], 'area': run * check.chord(d, w)})
        reach = abs(start[0] - face)                                                   # the slope meets the end face `reach` further in
        faces.append({'plane_normal': [-away * sqrt(.5), side * sqrt(.5), 0], 'area': 1,
                      'centroid': [face + away * reach / 2, side * (w - reach) / 2, 0]})
        ends[face].append((w, reach, abs(stop[0] - face)))
    for face, found in ends.items():
        (w, reach, long), other = found
        assert other == (w, reach, long)
        away = 1 if face == 0 else -1
        lost = check.disk(d) - check.section(d, w)
        faces.append({'plane_normal': [-away, 0, 0], 'centroid': [face, 0, 0], 'area': check.section(small, w - 2 * reach)})
        faces.append({'plane_normal': [-away, 0, 0], 'centroid': [face + away * long, 0, 0], 'area': lost})
        steps = 1000
        tip = sum(check.section(small + (d - small) * (i + .5) / steps, w - 2 * reach * (1 - (i + .5) / steps)) for i in range(steps)) * reach / steps
        volume -= lost * (long - reach) + check.disk(d) * reach - tip
    made = []
    for c in commands:
        p = c['params']
        if p.get('name') in off:
            continue
        if c['command'] == 'solid.cylinder':
            x, bore = value(p['base'][0]), value(p['diameter'])
            assert p['axis'] == 'Z' and value(p['base'][2]) < -d / 2 and value(p['base'][2]) + value(p['height']) > d / 2
            faces.append({'surface_type': 'cylinder', 'cylinder': {'origin': [x, 0, 0], 'axis': [0, 0, 1], 'radius': bore / 2}, 'area': 1})
            volume -= check.crossing(bore, d)
        if c['command'] == 'solid.thread':
            near = p['name'].startswith('Near')
            x = values['t_len'] if near else end - values['t_len']
            made.append({'designation': p['designation'], 'axis': [0, 0, 1], 'axis_point': [x, 0, 0], 'start': -d / 2, 'end': value(p['length']) - d / 2})
    box = {'min': [0, -d / 2, -d / 2], 'max': [end, d / 2, d / 2]}
    return faces, {'bodies': [{'closed': True, 'volume_mm3': volume, 'bbox': box}]}, made


def failed(part, faces, measurement, threads):
    return [r[1] for r in check.evaluate(part, measurement, faces, threads).rows if r[0] is False]


class Data(unittest.TestCase):
    def test_rows_by_the_page(self):
        sizes = rows('sizes')
        self.assertEqual(list(sizes), ['6', '8', '10', '12', '15', '20', '25', '30', '35'])
        columns = ['D_lower', 'l_min', 'l_max', 'f_min', 'f_max', 't_min', 't_max', 'M', 'W', 'y_max']
        self.assertEqual([sizes['6'][c] for c in columns], ['-0.030', '15', '486', '7', '15', '3', '8', '2.6', '4.5', '500'])
        self.assertEqual([sizes['12'][c] for c in columns], ['-0.043', '15', '882', '9', '20', '5', '10', '5', '9', '900'])
        self.assertEqual([sizes['25'][c] for c in columns], ['-0.052', '20', '976', '12', '30', '8', '15', '8', '20', '1000'])
        self.assertEqual([sizes['35'][c] for c in columns], ['-0.062', '70', '648', '16', '45', '12', '23', '12', '30', '1000'])

    def test_every_row_cites_its_page(self):
        for path in sorted((GEN / 'data').glob('*.csv')):
            for key, row in rows(path.stem).items():
                self.assertEqual((row['source'], row['page']), ('S1', '896'), (path.stem, key))


class Codes(unittest.TestCase):
    def test_every_offered_code_in_both_readers(self):
        for code in offered():
            part = catalogue.parse(code)
            design, reply = read(code)
            self.assertEqual((design, part.code), (part.design, code))
            self.assertEqual((reply['properties']['part_number'], reply['configuration']), (part.code, part.no), code)
            params = reply['parameters']
            self.assertEqual((float(params['l_len']), float(params['f_len'])), (part.L, part.F), code)
            self.assertEqual(float(params['t_len']) if 't_len' in params else None, part.T, code)

    def test_every_size_has_a_code_of_every_type(self):
        seen = {(catalogue.parse(code).part_type, catalogue.parse(code).no) for code in offered()}
        want = {(name, no) for name, kind in catalogue.TYPES.items() for no in catalogue.SIZES if int(no) >= int(kind['d_least'])}
        self.assertEqual(seen, want)

    def test_refusals_are_the_same_words(self):
        for code in rejected():
            with self.assertRaises(ValueError, msg=code) as caught:
                catalogue.parse(code)
            self.assertEqual(read(code), (None, str(caught.exception)), code)

    def test_the_refusal_names_what_is_wrong(self):
        for code, words in (
                ('SFMRPS7-100-F10', 'the page lists 6, 8, 10, 12, 15, 20, 25, 30 and 35'),
                ('SSFMRPL6-100-F10-T5', 'D 6 is not available for SSFMRPL, which starts at D 8'),
                ('SFMRPS20-976.1-F12', 'L must be 20 to 976 for SFMRPS20'),
                ('SFMRPS20-250-F11.9', 'F must be 12 to 30 for SFMRPS20'),
                ('SFMRPL12-300-F15-T10.1', 'T must be 5 to 10 for SFMRPL12'),
                ('SFMRPS8-480-F20', 'L + 2F is 520; (Y) is at most 500 for D 8'),
                ('SFMRPS8-479.5-F19.9', 'L + 2F is 519.3; (Y) is at most 500 for D 8'),
                ('SFMRPS20-250.55-F30', 'L takes 0.1 mm steps'),
                ('SFMRPS20-250.0-F30', 'L is written without a trailing zero'),
                ('SFMRPS20-0250-F30', 'L is written without a leading zero'),
                ('SFMRPS20-250-F30-T10', 'did you mean SFMRPS20-250-F30?'),
                ('SFMRPL12-300-F15', 'SFMRPL is ordered as SFMRPL<D>-<L>-F<F>-T<T>'),
                ('SFMRPS20250-F30', 'did you mean SFMRPS20-250-F30?'),
                ('SFMRPS20-250-F30-FC10-G3', 'the alteration FC is printed but not modeled')):
            with self.assertRaises(ValueError, msg=code) as caught:
                catalogue.parse(code)
            self.assertIn(words, str(caught.exception), code)
            self.assertEqual(read(code), (None, str(caught.exception)), code)


class Checker(unittest.TestCase):
    """The shaft is its own mirror image in all three planes, so there is no mirrored part to refuse."""

    def test_what_the_recipe_leaves_passes(self):
        for code in offered():
            self.assertEqual(failed(catalogue.parse(code), *built(code)), [], code)

    def test_swapped_letters_fail(self):
        for code, pairs in (('SFMRPS20-250-F30', (('L', 'F'), ('D', 'W'))), ('SFMRPL12-300-F15-T7', (('L', 'F'), ('F', 'T'), ('M', 'T')))):
            made = built(code)
            for a, b in pairs:
                part = catalogue.parse(code)
                first, second = getattr(part, a), getattr(part, b)
                self.assertNotEqual(first, second)
                setattr(part, a, second)
                setattr(part, b, first)
                try:
                    wrong = failed(part, *made)
                except ValueError:              # flats wider than the shaft have no section at all
                    continue
                self.assertTrue(wrong, (code, a, b))

    def test_holes_across_the_flats_fail(self):
        faces, measurement, threads = built('SFMRPL12-300-F15-T7')
        for face in faces:
            if 'cylinder' in face:
                face['cylinder']['axis'] = [0, 1, 0]
        self.assertIn('near hole: along Z, parallel to the flats, through the shaft axis',
                      failed(catalogue.parse('SFMRPL12-300-F15-T7'), faces, measurement, threads))

    def test_holes_in_a_push_type_and_missing_holes_fail(self):
        push, pull = built('SFMRPS12-300-F15'), built('SFMRPL12-300-F15-T7')
        self.assertIn('push type: no hole', failed(catalogue.parse('SFMRPS12-300-F15'), *pull))
        self.assertIn('two holes, and no other', failed(catalogue.parse('SFMRPL12-300-F15-T7'), *push))
        self.assertIn('threads, and no other', failed(catalogue.parse('SFMRPL12-300-F15-T7'), *pull[:2], pull[2][:1]))

    def test_a_missing_flat_or_chamfer_fails(self):
        code = 'SFMRPS20-250-F30'
        faces, measurement, threads = built(code)
        part = catalogue.parse(code)
        flat = next(f for f in faces if f['plane_normal'] == [0, 1, 0])
        self.assertIn('flats: four, and no other plane along the axis', failed(part, [f for f in faces if f is not flat], measurement, threads))
        sloped = next(f for f in faces if abs(f['plane_normal'][0]) == sqrt(.5))
        self.assertIn('chamfer planes along the flats', failed(part, [f for f in faces if f is not sloped], measurement, threads))


class Recipe(unittest.TestCase):
    def test_rows_hold_every_size(self):
        for design in catalogue.DESIGNS:
            commands = recipe(design)
            self.assertEqual([c['params']['name'] for c in commands if c['command'] == 'config.row'], list(catalogue.SIZES), design)
            self.assertEqual(commands[-1], {'command': 'config.activate', 'params': {'row': '30'}}, design)

    def test_holes_have_the_tap_drill_and_thread_of_their_size(self):
        made = {c['params']['name']: c['params'] for c in recipe('sfmrps-pull') if c['command'] in ('solid.cylinder', 'solid.thread')}
        for m, drill in catalogue.TAP_DRILL.items():
            tag = f'{m:g}'.replace('.', '_')
            for end in ('Near', 'Far'):
                self.assertEqual(made[f'{end}Bore{tag}']['diameter'], drill)
                self.assertEqual(made.get(f'{end}Tap{tag}', {}).get('designation'), None if m == 2.6 else f'M{m}')


class ReaderDepth(unittest.TestCase):
    def test_readers_stay_under_solidcrafts_expression_depth(self):
        for path in GEN.glob('parametric/*/generator.rhai'):
            self.assertEqual([x for x in rhai_static.nesting(path.read_text()) if x[1] >= x[2]], [], path.parent.name)


class ThreadPicks(unittest.TestCase):
    def test_every_thread_is_picked_on_its_own_wall(self):
        self.assertEqual(thread_picks.check_picks(self, recipe('sfmrps-pull'), 'sfmrps-pull'), 12)


if __name__ == '__main__':
    unittest.main()

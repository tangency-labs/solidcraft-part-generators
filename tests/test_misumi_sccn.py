"""MISUMI set screw shaft collars: the printed values, the offers and refusals, the check, the recipe rows and the two code readers."""
import json
import math
from pathlib import Path
import sys
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from tests import rhai_reader

ID = 'misumi.sccn.set-screw-collar'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/set-screw-collar'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['set-screw-collar']
RECIPE = json.loads((PKG / 'set-screw-collar.recipe.json').read_text())['commands']
T30 = math.tan(math.radians(30))


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READER.parse(code)[0]['properties']['part_number'], None


def every_code():
    """Every type with every D and B any table of any series prints."""
    pairs = {(row['D'], b) for table in cat.LINES.values() for row in table.values() for b in row['B'].split('|')}
    return [f'{t}{d}-{b}' for t in cat.TYPES for d, b in sorted(pairs)]


def built(code):
    """The parameters and the switches of the recipe row the reader gives for `code`."""
    reply = READER.parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in RECIPE if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items() if k.startswith('param:')})
    values.update(reply['parameters'])
    on = {k.removeprefix('suppress:') for k, v in row['values'].items() if k.startswith('suppress:') and not v}
    return {k: v if k in ('part_type', 'size_code') else float(v) for k, v in values.items()}, on


def ring(r, z):
    return {'start': [r, 0, z], 'mid': [-r, 0, z], 'end': [r, 0, z]}


def measured(code):
    """inspect.measure, model.faces, model.edges and model.threads of the body the recipe row describes."""
    p, on = built(code)
    r, bore, b, c = p['outer_d'] / 2, p['bore_d'] / 2, p['width'], p['edge_c']
    z0, z1 = c, c + p['blank_h']
    edges = [ring(r - c, 0), ring(r, z0), ring(r, z1), ring(bore + c, 0), ring(bore, c), ring(bore, b - c), ring(bore + c, b)]
    if 'EndChamferTop' in on:
        edges.append(ring(p['top_d'] / 2, z1 + p['top_h']))
    body = {'closed': True, 'bbox': {'min': [-r, -r, 0], 'max': [r, r, z1 + p['top_h'] if 'EndChamferTop' in on else z1]}}
    faces = [{'cylinder': {'radius': radius, 'origin': [0, 0, 0], 'axis': [0, 0, 1]}} for radius in (bore, r)]
    threads = []
    for name in sorted(n for n in on if n.startswith('Tap')):
        command = next(x['params'] for x in RECIPE if x['command'] == 'solid.thread' and x['params']['name'] == name)
        axis = [1, 0, 0] if name.endswith('X') else [0, 1, 0]
        threads.append({'designation': command['designation'], 'axis': axis, 'axis_point': [0, 0, b / 2]})
    return [body], faces, edges, threads


def failed(part_code, reply):
    rows = checker.evaluate(GEN.parse(part_code), *reply)
    return [r[1] for r in rows.rows if not r[0]]


def mirrored_in_z(reply, b):
    bodies, faces, edges, threads = reply
    edges = [{k: [v[0], v[1], b - v[2]] for k, v in e.items()} for e in edges]
    return bodies, faces, edges, threads


class Printed(unittest.TestCase):
    def test_counts_of_sizes(self):
        count = {s: sum(len(r['B'].split('|')) for r in rows.values()) for s, rows in cat.LINES.items()}
        self.assertEqual(count, {'standard': 50, 'wide': 29, 'compact': 19})

    def test_cells_typed_from_the_page(self):
        def cells(code):
            p = GEN.parse(code)
            return p.d1, p.face_d, p.c, p.m, p.screw_length
        for code, want in {'SCCN3-6': (7, 4.5, .2, 'M3', 3), 'SCCN12-6': (20, 15, .5, 'M4', 3), 'SCCN12-8': (20, 15, .5, 'M5', 4),
                           'SCCN16-8': (26, 22, .5, 'M5', 4), 'SCCN16-10': (26, 22, .5, 'M6', 5), 'SCCN50-22': (70, 55, 1, 'M10', 8),
                           'SCC5-8': (14, 14, .5, 'M4', 4), 'SCC6-10': (16, 16, .5, 'M4', 4), 'SCC8-8': (16, 13, .5, 'M4', 4),
                           'SCC13-8': (22, 20, .5, 'M4', 4), 'SCC12-10': (26, 20, .5, 'M5', 5), 'SCC30-20': (49, 42, 1, 'M8', 8),
                           'SCCJ15-5': (22, None, .5, 'M3', 3), 'SCCJ20-6': (27, None, .5, 'M4', 3), 'SCCJ20-8': (27, 22.5, .5, 'M4', 3),
                           'SCCJ30-12': (41, 32.5, 1, 'M6', 5), 'SCCJ40-18': (53, 42.5, 1, 'M6', 5)}.items():
            self.assertEqual(cells(code), want, code)

    def test_bore(self):
        self.assertEqual((GEN.parse('SCCN10-8').bore, GEN.parse('SCCJ10-5').bore, GEN.parse('SCC10-10').bore), (10.03, 10.03, 10))
        self.assertEqual(GEN.parse('SCC10-10').bore_limits, (10.0, 10.015))

    def test_wide_pscc_and_sscc_have_two_sizes_only(self):
        for typ in ('PSCC', 'SSCC'):
            self.assertEqual([c for c in every_code() if c.startswith(typ) and c[len(typ)].isdigit() and python(c)[0]],
                             [f'{typ}25-18', f'{typ}5-8'])


class Refusals(unittest.TestCase):
    def refused(self, code, words):
        number, message = python(code)
        self.assertIsNone(number, code)
        self.assertIn(words, message)
        self.assertEqual(solidcraft(code), (None, message), code)

    def test_starred_widths(self):
        for code in ('SCCA3-8', 'SCCAW12-6', 'SCCA16-8', 'PSCC5-6', 'PSCC25-12'):
            self.refused(code, 'is marked *')
        for code in ('PSCC8-8', 'SSCC20-10', 'SSCC30-16'):
            self.refused(code, 'disagrees with itself')

    def test_starred_widths_of_sscn_are_offered(self):
        # "SCCN, PSCCN and SCCN" names one type twice: the third column, SSCCN, is meant, and its dots are printed.
        starred = [f"{r['D']}-{b}" for r in cat.LINES['standard'].values() for b in r['star_B'].split('|') if b]
        self.assertEqual(len(starred), 20)
        for size in starred:
            self.assertEqual(python('SSCCN' + size), ('SSCCN' + size, None))
            self.assertEqual(solidcraft('SSCCN' + size), ('SSCCN' + size, None))
        self.assertIn('offered as SCCN3-8, PSCCN3-8, SSCCN3-8', python('SCCA3-8')[1])

    def test_compact_stainless_screws_of_pscc_and_sscc(self):
        # One accessory cell spans PSCCJ and SSCCJ: "2 Set Screws (304 Stainless Steel or Equivalent)".
        for code in ('PSCCJ10-5', 'SSCCJ10-5'):
            self.assertEqual(GEN.parse(code).accessory, 'two 304 stainless steel set screws')
            self.assertEqual(READER.parse(code)[0]['properties']['accessory'], 'two 304 stainless steel set screws')

    def test_notes(self):
        for code in ('SCCA18-10', 'SCCAW18-12', 'SCCAB18-15'):
            self.refused(code, 'D 18 is not available')
        for code in ('PSCCN50-20', 'SCCA50-20'):
            self.refused(code, 'SCCN and SSCCN only')
        self.assertEqual(python('SSCCN50-20')[0], 'SSCCN50-20')

    def test_dashes(self):
        for code in ('SCCAW13-8', 'SCCAB25-12', 'SCCAB40-20', 'PSCC6-10', 'SSCC50-25', 'PSCCJ3-5', 'SSCCJ3-5', 'PSCCJ4-5', 'PSCCJ13-5'):
            self.refused(code, 'prints a dash')

    def test_unlisted_and_suggestions(self):
        self.refused('SCCN12-9', 'B 9 mm is not listed')
        self.refused('SCCJ50-15', 'D 50 mm is not listed for the compact type')
        self.refused('SCCN12-10-LKC', 'alteration LKC is not printed')
        self.refused('SCCN1210', 'did you mean SCCN12-10?')
        self.refused('SCCJ15', 'B is missing; did you mean SCCJ15-5?')
        self.refused('SCCN012-10', 'is not a MISUMI set screw shaft collars ordering code')

    def test_knobs(self):
        self.refused('SCCN12-10-KB', 'is not modeled; the collar itself is SCCN12-10')
        self.refused('SCC25-18-WKB', 'is not modeled')
        for code in ('SCCN30-15-KB', 'SCCN10-6-WKB', 'SCCJ20-8-KB'):
            self.refused(code, 'not for the compact type')

    def test_both_readers_agree_on_every_type_and_size(self):
        for code in every_code():
            self.assertEqual(python(code), solidcraft(code), code)


class Check(unittest.TestCase):
    CODES = [c for c in every_code() if python(c)[0]]

    def test_every_offered_code_passes_on_its_own_row(self):
        for code in self.CODES:
            self.assertEqual(failed(code, measured(code)), [], code)

    def test_one_screw_size_and_one_end(self):
        for code in self.CODES:
            p, on = built(code)
            part = GEN.parse(code)
            self.assertEqual({n for n in on if n != 'EndChamferTop'}, {f'{k}{part.m}{a}' for k in ('Hole', 'Tap') for a in 'XY'}, code)
            self.assertEqual('EndChamferTop' in on, not part.plain, code)
            self.assertAlmostEqual(p['edge_c'] + p['blank_h'] + (0 if part.plain else p['top_h']), part.b, 5, code)

    def test_the_chamfers_leave_an_end_face_and_the_screw_stays_inside(self):
        for code in self.CODES:
            part = GEN.parse(code)
            face = part.face_d if part.angled else part.d1 if part.plain else part.d1 - 2 * part.c
            self.assertGreater(face, part.bore + 2 * part.c, code)
            self.assertLess(cat.DRILLS[part.m], part.b - 2 * part.c, code)

    def test_the_mirror_image_fails(self):
        for code in ('SCCN12-10', 'SCC5-8', 'SCCJ25-10'):
            self.assertTrue(failed(code, mirrored_in_z(measured(code), GEN.parse(code).b)), code)

    def test_swapped_and_wrong_values_fail(self):
        code = 'SCCN12-10'
        for wrong in ({'outer_d': 15.0, 'top_d': 20.0}, {'top_h': (20 - 15) / 2 / T30}, {'edge_c': .2}, {'bore_d': 12.0}):
            p, on = built(code)
            p.update(wrong)
            with mock.patch(__name__ + '.built', return_value=(p, on)):
                reply = measured(code)
            self.assertTrue(failed(code, reply), wrong)
        bodies, faces, edges, threads = measured(code)
        for bad in ([{**t, 'designation': 'M4'} for t in threads], threads[:1], [threads[0], threads[0]],
                    [{**t, 'axis_point': [0, 0, 3]} for t in threads], [{**t, 'axis': [0, 0, 1]} for t in threads]):
            self.assertTrue(failed(code, (bodies, faces, edges, bad)), bad)

    def test_the_screw_angle_and_drill_are_gaps(self):
        rows = checker.evaluate(GEN.parse('SCCN12-10'), *measured('SCCN12-10')).rows
        gaps = ' '.join(r[1] for r in rows if r[0] == 'GAP')
        self.assertIn('angle between the set screws', gaps)
        self.assertIn('tap drill', gaps)


class Recipe(unittest.TestCase):
    def test_each_thread_is_on_the_hole_made_just_before(self):
        holes = {}
        for command in RECIPE:
            p = command['params']
            if command['command'] == 'solid.cylinder' and p['name'].startswith('Hole'):
                holes[p['name']] = p['diameter']
            if command['command'] == 'solid.thread':
                along = 'XY'.index(p['name'][-1])
                point = p['faces'][0]['point']
                self.assertTrue(all(isinstance(v, (int, float)) for v in point + p['from']))
                self.assertAlmostEqual(math.hypot(point[1 - along], point[2] - 10), holes['Hole' + p['name'][3:]] / 2)
                self.assertGreater(p['from'][along], max(float(r['D1']) for t in cat.LINES.values() for r in t.values()))


if __name__ == '__main__':
    unittest.main()

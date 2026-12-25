"""SKF thin section deep groove ball bearings 618 and 619: the printed values, the check, the recipe rows, the code reader."""
import csv
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/skf/thin/ball-bearing'
DESIGN = 'thin-ball-bearing'
RECIPE = GEN / 'parametric' / DESIGN / (DESIGN + '.recipe.json')
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import rhai_reader

spec = importlib.util.spec_from_file_location('skf_thin_catalogue', GEN / 'src/catalogue.py')
cat = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cat
spec.loader.exec_module(cat)

PRINTED = {'618/4': (4, 9, 2.5, 5.2, None, 7.5, None, 0.1),
           '61804': (20, 32, 7, 23.8, None, 28.3, None, 0.3),
           '61804-2RS1': (20, 32, 7, 23.8, None, None, 29.4, 0.6),
           '61902-2Z': (15, 28, 7, 18.8, None, None, 25.3, 0.3),
           '61805-2RS1': (25, 37, 7, None, 27.4, None, 34.2, 0.6),
           '61915-2RZ': (75, 105, 16, 84.7, None, None, 98.3, 1),
           '618/500-MA': (500, 620, 56, 538, None, 582, None, 3),
           '618/1500-TN': (1500, 1820, 140, 1606, None, 1712, None, 7.5)}
COUNTS = {'618': 125, '619': 116}          # data rows of each series
DESIGNATIONS = 241
SAMPLES = ('61804', '61805-2RS1', '618/500-MA')
CHECKED = ('bore_d', 'outer_d', 'width_b', 'inner_face_d', 'outer_face_d', 'corner_r')
SWAPPED = (('bore_d', 'inner_face_d'), ('inner_face_d', 'outer_face_d'), ('outer_face_d', 'outer_d'), ('width_b', 'bore_d'), ('width_b', 'outer_d'))
ONE_SIDED = False
SUFFIXES = ('', '2RS1', '2RZ', '2Z', 'MA', 'MB', 'N1MA', 'TN', 'X9', 'ZZ')
NO_SIZES = ('61899', '618/11', '61999')
REFUSED = {
    '61808-2RS1':
        '61808-2RS1 (SKF catalog p.268) is not made: p.268 prints it among the bearings for d 15, while its number and the other 61808 bearings (p.276) say d 40; made in this size: 61808-2RZ, 61808',
    '61922MA':
        '61922 MA (SKF catalog p.292) is not made: p.293 prints its D2 as 81.5, which is smaller than its bore d 110; made in this size: 61922',
    '61804-ZZ':
        '61804-ZZ is no designation the SKF catalog prints; size 61804 (p.270) is printed as 61804-2RS1, 61804-2RZ, 61804',
    '61804-2RS1-C3':
        '61804-2RS1C3 is no designation the SKF catalog prints; size 61804 (p.270) is printed as 61804-2RS1, 61804-2RZ, 61804',
    '61899':
        '61899: not a size made here of SKF series 618 (catalog pp.260-307); made: 618/4, 618/5, 618/6, 618/7, 618/8, 618/9, 61800, 61801, 61802, 61803, 61804, 61805, 61806, 61807, 61808, 61809, 61810, 61811, 61812, 61813, 61814, 61815, 61816, 61817, 61818, 61819, 61820, 61821, 61822, 61824, 61826, 61828, 61830, 61832, 61834, 61836, 61838, 61840, 61844, 61848, 61852, 61856, 61860, 61864, 61868, 61872, 61876, 61880, 61884, 61888, 61892, 61896, 618/500, 618/530, 618/560, 618/600, 618/630, 618/670, 618/710, 618/750, 618/800, 618/850, 618/900, 618/950, 618/1000, 618/1060, 618/1120, 618/1180, 618/1320, 618/1500',
}
NO_CODES = ('61804--2Z', '61804-', 'W61804', '6804', '62804', '618//4', '61804 2Z C3 X', '6180\u0664')
SPELLED = {'61804-2rs1': '61804-2RS1', '61804 2RS1': '61804-2RS1', '618042RS1': '61804-2RS1', '618-04': '61804', '618/500 MA':
           '618/500 MA', '618/500MA': '618/500 MA', '618/4': '618/4', '61902-2Z': '61902-2Z'}}


def expected_row(r):
    return {'bore_d': float(r['d']), 'outer_d': float(r['D']), 'width_b': float(r['B']), 'inner_face_d': float(r['d1'] or r['d2']),
            'outer_face_d': float(r['D1'] or r['D2']), 'corner_r': float(r['r']), 'gap_ratio': 0.06 if r['suffix'] in ('2Z', '2RS1', '2RZ') else 0.25}


def load_check():
    from runtime import registry
    return [g for g in registry.generators() if g.id == 'skf.thin.ball-bearing'][0].module('check')


def reader(code):
    """Run the design's own generator.rhai (tests/rhai_reader.py): (part number, configuration row)."""
    got = rhai_reader.readers(GEN)[DESIGN].parse(code)
    if got is None:
        raise ValueError('no template matches')
    reply, refusal = got
    if refusal is not None:
        raise ValueError(refusal)
    return reply['properties']['part_number'], reply['configuration']


def python(code):
    part = cat.parse(code)
    return part.code, part.row


def answer(read, code):
    try:
        return read(code)
    except ValueError as error:
        return str(error)


def commands():
    return json.loads(RECIPE.read_text())['commands']


def recipe_rows():
    return {c['params']['name']: {k.removeprefix('param:'): v for k, v in c['params']['values'].items()}
            for c in commands() if c['command'] == 'config.row'}


def profiles(values):
    """{body: the corners of its profile}, from the recipe's own expressions at one row."""
    names = {k: float(v) for k, v in values.items()}
    at = lambda e: float(e) if isinstance(e, (int, float)) else eval(e, {'__builtins__': {}}, names)
    sketch, points, out = None, {}, {}
    for c in commands():
        p = c['params']
        if c['command'] == 'sketch.create':
            sketch = p['name']
        elif c['command'] == 'sketch.line':
            points[sketch] = [(at(x), at(y)) for x, y in p['points']]
        elif c['command'] == 'solid.revolve':
            out[p['body_name']] = points[p['sketch']]
    return out


def built(values, turned=None, without=()):
    """What inspect.measure and model.edges report for these profiles turned around X. `turned`: the width of a part put in back to front."""
    bodies, edges = [], {}
    for body, corners in profiles(values).items():
        if body in without:
            continue
        if turned is not None:
            corners = [(turned - x, y) for x, y in corners]
        xs, top = [x for x, _ in corners], max(y for _, y in corners)
        bodies.append({'name': body, 'closed': True, 'bbox': {'min': [min(xs), -top, -top], 'max': [max(xs), top, top]}})
        edges[body] = [{'start': [x, y, 0], 'mid': [x, -y, 0], 'end': [x, y, 0]} for x, y in corners]
    return {'bodies': bodies}, edges


def failed(rows):
    return [r for r in rows.rows if r[0] is False]


class PrintedValues(unittest.TestCase):
    def test_values_as_printed(self):
        """Typed from the catalog page: key -> (d, D, B, d1, d2, D1, D2, r)."""
        for key, values in PRINTED.items():
            got = cat.parse(key).values
            self.assertEqual(tuple(got[letter] for letter in cat.LETTERS), values, key)

    def test_counts(self):
        counts = {}
        for row in cat.ROWS:
            counts[row['series']] = counts.get(row['series'], 0) + 1
        self.assertEqual(counts, COUNTS)
        self.assertEqual(len(cat.BEARINGS), DESIGNATIONS)

    def test_every_profile_is_a_solid(self):
        """At every row the corners of each profile are distinct, above the axis and inside the printed outline."""
        for row in cat.ROWS:
            name = row['key'].replace('/', '-')
            width, outside = float(row['B']), float(row['D'])
            for body, corners in profiles(recipe_rows_once()[name]).items():
                for i, (x, y) in enumerate(corners):
                    self.assertTrue(-1e-9 <= x <= width + 1e-9 and 0 < y <= outside / 2 + 1e-9, (name, body))
                    self.assertGreater(max(abs(x - corners[i - 1][0]), abs(y - corners[i - 1][1])), .01, (name, body))
                area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(corners, corners[1:] + corners[:1])) / 2
                self.assertGreater(abs(area), .01, (name, body))


ONCE = {}


def recipe_rows_once():
    if not ONCE:
        ONCE.update(recipe_rows())
    return ONCE


class SpecCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.check = load_check()

    def test_the_recipe_passes_at_every_row(self):
        for key in cat.BEARINGS:
            part = cat.parse(key)
            rows = self.check.evaluate(part, *built(recipe_rows_once()[part.row]))
            self.assertEqual(failed(rows), [], key)
            self.assertTrue([r for r in rows.rows if r[0] == 'GAP'], key)

    def test_every_wrong_value_is_caught(self):
        for key in SAMPLES:
            part = cat.parse(key)
            for name in CHECKED:
                wrong = dict(recipe_rows_once()[part.row])
                wrong[name] = str(float(wrong[name]) + .1)
                self.assertTrue(failed(self.check.evaluate(part, *built(wrong))), (key, name))

    def test_swapped_letters_are_caught(self):
        for key in SAMPLES:
            part = cat.parse(key)
            for a, b in SWAPPED:
                wrong = dict(recipe_rows_once()[part.row])
                if float(wrong[a]) == float(wrong[b]):
                    continue
                wrong[a], wrong[b] = wrong[b], wrong[a]
                self.assertTrue(failed(self.check.evaluate(part, *built(wrong))), (key, a, b))

    def test_back_to_front(self):
        """Both sides of the bearing are printed alike, so a bearing put in back to front is the same part."""
        for key in SAMPLES:
            part = cat.parse(key)
            rows = self.check.evaluate(part, *built(recipe_rows_once()[part.row], turned=part.values['B']))
            self.assertEqual(bool(failed(rows)), ONE_SIDED, key)

    def test_a_missing_body_and_an_extra_circle_are_caught(self):
        part = cat.parse(SAMPLES[0])
        values = recipe_rows_once()[part.row]
        for body in self.check.BODIES:
            self.assertTrue(failed(self.check.evaluate(part, *built(values, without=(body,)))), body)
        for body in self.check.RINGS:
            measured, edges = built(values)
            x, y = 1.0, part.values['D'] / 2 - .5
            edges[body].append({'start': [x, y, 0], 'mid': [x, -y, 0], 'end': [x, y, 0]})
            self.assertTrue(failed(self.check.evaluate(part, measured, edges)), body)


class Recipe(unittest.TestCase):
    def test_rows_match_data(self):
        want = {}
        with (GEN / 'data/bearings.csv').open(newline='') as stream:
            for r in csv.DictReader(stream):
                want[r['key'].replace('/', '-')] = expected_row(r)
        got = {name: {k: round(float(v), 6) for k, v in values.items()} for name, values in recipe_rows().items()}
        self.assertEqual(got, want)

    def test_tables_follow_data(self):
        done = subprocess.run([str(ROOT / 'tools/tables'), '--check', str(GEN)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


class Reader(unittest.TestCase):
    def test_reader_matches_parser(self):
        """Every size, printed or not, with every suffix: the same part or the same refusal, and only printed designations pass."""
        accepted = set()
        for size in [*cat.SIZES, *NO_SIZES]:
            for suffix in SUFFIXES:
                code = size + ('-' + suffix if suffix else '')
                want, got = answer(python, code), answer(reader, code)
                self.assertEqual(got, want, code)
                if isinstance(want, tuple):
                    accepted.add(code)
        self.assertEqual(accepted, set(cat.BEARINGS))

    def test_refusals_say_why(self):
        for code, text in REFUSED.items():
            for read in (python, reader):
                with self.assertRaises(ValueError, msg=code) as refused:
                    read(code)
                self.assertEqual(str(refused.exception), text, code)

    def test_not_a_code(self):
        for code in NO_CODES:
            for read in (python, reader):
                with self.assertRaises(ValueError, msg=code):
                    read(code)

    def test_spelling(self):
        """The checker and the design read the same spellings."""
        for code, name in SPELLED.items():
            self.assertEqual(python(code)[0], name, code)
            self.assertEqual(reader(code), python(code), code)

    def test_saved_part_reads_back(self):
        """fields() gives back a code that reads as the same part, for every printed designation."""
        design = rhai_reader.readers(GEN)[DESIGN]
        for key in cat.BEARINGS:
            reply = design.parse(key)[0]
            code = design.templates.print(design.call('fields', reply['configuration'], reply['parameters']))
            self.assertEqual(design.parse(code)[0], reply, key)


if __name__ == '__main__':
    unittest.main()

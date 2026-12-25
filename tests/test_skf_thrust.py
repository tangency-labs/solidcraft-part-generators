"""SKF single direction thrust ball bearings 511 and 512: the printed values, the check, the recipe rows, the code reader."""
import csv
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/skf/thrust/ball-bearing'
DESIGN = 'thrust-ball-bearing'
RECIPE = GEN / 'parametric' / DESIGN / (DESIGN + '.recipe.json')
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import rhai_reader

spec = importlib.util.spec_from_file_location('skf_thrust_catalogue', GEN / 'src/catalogue.py')
cat = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cat
spec.loader.exec_module(cat)

PRINTED = {'51100': (10, 24, 9, 24, 11, 0.3),
           '51205': (25, 47, 15, 47, 27, 0.6),
           '51226': (130, 190, 45, 187, 133, 1.5),
           '51130-M': (150, 190, 31, 188, 152, 1),
           '511/500-F': (500, 600, 80, 596, 504, 2.1),
           '51276-F': (380, 520, 112, 515, 385, 4)}
COUNTS = {'511': 51, '512': 40}          # data rows of each series
DESIGNATIONS = 91
SAMPLES = ('51226', '51130-M', '511/500-F')
CHECKED = ('bore_d', 'outer_d', 'height_h', 'shaft_washer_d', 'housing_bore_d', 'corner_r')
SWAPPED = (('bore_d', 'housing_bore_d'), ('outer_d', 'shaft_washer_d'), ('bore_d', 'outer_d'), ('housing_bore_d', 'shaft_washer_d'), ('height_h', 'bore_d'))
ONE_SIDED = True
SUFFIXES = ('', 'F', 'M', 'X9', 'ZZ')
NO_SIZES = ('51299', '511/505', '51119')
REFUSED = {
    '51130':
        '51130 is no designation the SKF catalog prints; size 51130 (p.478) is printed as 51130 M',
    '511/500M':
        '511/500-M is no designation the SKF catalog prints; size 511/500 (p.480) is printed as 511/500 F',
    '51205F':
        '51205-F is no designation the SKF catalog prints; size 51205 (p.472) is printed as 51205',
    '51205-P6':
        '51205-P6 is no designation the SKF catalog prints; size 51205 (p.472) is printed as 51205',
    '51299':
        '51299: not a size made here of SKF series 512 (catalog pp.472-481); made: 51200, 51201, 51202, 51203, 51204, 51205, 51206, 51207, 51208, 51209, 51210, 51211, 51212, 51213, 51214, 51215, 51216, 51217, 51218, 51220, 51222, 51224, 51226, 51228, 51230, 51232, 51234, 51236, 51238, 51240, 51244, 51248, 51252, 51256, 51260, 51264, 51268, 51272, 51276',
}
NO_CODES = ('51205--M', '51205-', '51305', '5110', '51205 M P5 X', '5120\u0665')
SPELLED = {'51205': '51205', '512 05': '51205', '512-05': '51205', '511/500 F': '511/500 F', '511/500F': '511/500 F', '51130M':
           '51130 M', '51130 m': '51130 M'}}


def expected_row(r):
    from fractions import Fraction
    return {'bore_d': float(r['d']), 'outer_d': float(r['D']), 'height_h': float(r['H']), 'shaft_washer_d': float(r['d1']), 'housing_bore_d': float(r['D1']),
            'corner_r': float(r['r']), 'washer_t': (Fraction(r['H']) * Fraction(3094, 1000)) // 1 / 10, 'cage_inset': 0.2}


def load_check():
    from runtime import registry
    return [g for g in registry.generators() if g.id == 'skf.thrust.ball-bearing'][0].module('check')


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
        """Typed from the catalog page: key -> (d, D, H, d1, D1, r)."""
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
            width, outside = float(row['H']), float(row['D'])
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
        """The housing washer lies at x = 0 and the shaft washer at x = H; their bores differ at every size."""
        for key in SAMPLES:
            part = cat.parse(key)
            rows = self.check.evaluate(part, *built(recipe_rows_once()[part.row], turned=part.values['H']))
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

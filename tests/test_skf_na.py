"""SKF needle roller bearings with machined rings NA 49: the printed values, the check, the recipe rows, the code reader."""
import csv
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/skf/na/needle-bearing'
DESIGN = 'na-needle-bearing'
RECIPE = GEN / 'parametric' / DESIGN / (DESIGN + '.recipe.json')
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import rhai_reader

spec = importlib.util.spec_from_file_location('skf_na_catalogue', GEN / 'src/catalogue.py')
cat = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cat
spec.loader.exec_module(cat)

PRINTED = {'NA4900': (10, 22, 13, None, 14, 0.3, 0.5),
           'NA4905-2RS': (25, 42, 18, 17, 30, 0.3, 0.5),
           'NA49/22': (22, 39, 17, None, 28, 0.3, 0.8),
           'NA4913': (65, 90, 25, None, 72, 1, 1.5),
           'NA4928': (140, 190, 50, None, 160, 1.5, 1.5)}
COUNTS = {'49': 39}          # data rows of each series
DESIGNATIONS = 39
SAMPLES = ('NA4905', 'NA4905-2RS', 'NA4928')
CHECKED = ('bore_d', 'outer_d', 'width_b', 'width_c', 'raceway_d', 'corner_r')
SWAPPED = (('bore_d', 'raceway_d'), ('raceway_d', 'outer_d'), ('width_b', 'outer_d'), ('width_b', 'width_c'))
ONE_SIDED = False
SUFFIXES = ('', '2RS', 'X9', 'ZZ')
NO_SIZES = ('NA4999', 'NA49/23')
REFUSED = {
    'NA4914.2RS':
        'NA4914-2RS is no designation the SKF catalog prints; size NA4914 (p.642) is printed as NA 4914',
    'NA4905.RS':
        'NA4905-RS is no designation the SKF catalog prints; size NA4905 (p.638) is printed as NA 4905, NA 4905.2RS',
    'NA4905.2RS-C3':
        'NA4905-2RSC3 is no designation the SKF catalog prints; size NA4905 (p.638) is printed as NA 4905, NA 4905.2RS',
    'NA4999':
        'NA4999: not a size made here of SKF series NA 49 (catalog pp.636-645); made: NA4900, NA4901, NA4902, NA4903, NA4904, NA49/22, NA4905, NA49/28, NA4906, NA49/32, NA4907, NA4908, NA4909, NA4910, NA4911, NA4912, NA4913, NA4914, NA4915, NA4916, NA4917, NA4918, NA4919, NA4920, NA4922, NA4924, NA4926, NA4928',
}
NO_CODES = ('NA4905..2RS', 'NA4905.', 'NA6905', 'RNA4905', 'NKI20/16', 'NA49//22', 'NA 4905 2RS C3 X', 'NA490\u0665')
SPELLED = {'NA 4905': 'NA 4905', 'na4905': 'NA 4905', 'NA 4905.2RS': 'NA 4905.2RS', 'NA4905-2RS': 'NA 4905.2RS', 'NA49052RS': 'NA
           4905.2RS', 'NA 49/22': 'NA 49/22', 'NA4922': 'NA 4922'}}


def expected_row(r):
    return {'bore_d': float(r['d']), 'outer_d': float(r['D']), 'width_b': float(r['B']), 'width_c': float(r['B']) - (1 if r['suffix'] == '2RS' else 0),
            'raceway_d': float(r['F']), 'corner_r': float(r['r'])}


def load_check():
    from runtime import registry
    return [g for g in registry.generators() if g.id == 'skf.na.needle-bearing'][0].module('check')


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
        """Typed from the catalog page: key -> (d, D, B, C, F, r, s)."""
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

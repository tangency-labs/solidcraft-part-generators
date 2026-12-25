"""SKF single row deep groove ball bearings 60, 62 and 63: the printed values, the check, the recipe rows, the code reader."""
import csv
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/skf/dgbb/ball-bearing'
DESIGN = 'dgbb-ball-bearing'
RECIPE = GEN / 'parametric' / DESIGN / (DESIGN + '.recipe.json')
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import rhai_reader

spec = importlib.util.spec_from_file_location('skf_dgbb_catalogue', GEN / 'src/catalogue.py')
cat = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cat
spec.loader.exec_module(cat)

PRINTED = {'6205': (25, 52, 15, 34.3, None, None, 46.3, 1),
           '6205-2Z': (25, 52, 15, 34.3, None, None, 46.3, 1),
           '6006-2RS1': (30, 55, 13, 38.2, None, None, 49, 1),
           '608': (8, 22, 7, 12.1, None, None, 19.2, 0.3),
           '62/28': (28, 58, 16, 37, None, None, 51.5, 1),
           '6305-ETN9': (25, 62, 17, 36.3, None, 51.7, None, 1.1),
           '6319': (95, 200, 45, 127, None, None, 172, 3),
           '6228-MA': (140, 250, 42, 175, None, 214, None, 3),
           '60/600-MA': (600, 870, 118, 689, None, 781, None, 6)}
COUNTS = {'60': 128, '62': 119, '63': 98}          # data rows of each series
DESIGNATIONS = 345
SAMPLES = ('6205', '6305-ETN9', '6319-2Z')
CHECKED = ('bore_d', 'outer_d', 'width_b', 'inner_face_d', 'outer_face_d', 'corner_r')
SWAPPED = (('bore_d', 'inner_face_d'), ('inner_face_d', 'outer_face_d'), ('outer_face_d', 'outer_d'), ('width_b', 'bore_d'), ('width_b', 'outer_d'))
ONE_SIDED = False
SUFFIXES = ('', '2RS1', '2RSH', '2RSL', '2RZ', '2Z', 'ETN9', 'M', 'MA', 'MB', 'N1MAS', 'N1MBS', 'RS1', 'RSH', 'RSL', 'RZ', 'X9', 'Z', 'ZZ')
NO_SIZES = ('6099', '62/21', '6393')
REFUSED = {
    '6205-2RS1':
        '6205-2RS1 is no designation the SKF catalog prints; size 6205 (p.272) is printed as 6205, 6205-2Z, 6205 ETN9, 6205-2RSH, 6205-RSH, 6205-2RSL, 6205-RSL, 6205-Z; made here: 6205, 6205-2Z, 6205 ETN9',
    '6205-2RSH':
        '6205-2RSH (SKF catalog p.272) is not made: only the open bearings and the closures 2Z and 2RS1 are offered in these series; made in this size: 6205, 6205-2Z, 6205 ETN9',
    '6205-Z':
        '6205-Z (SKF catalog p.272) is not made: it is capped on one side, and only bearings open or capped on both sides are offered; made in this size: 6205, 6205-2Z, 6205 ETN9',
    '62205-2RS1':
        '62205-2RS1 (SKF catalog p.272) is not made: it belongs to another series, and only the series 60, 62 and 63 are offered',
    '6344':
        '6344 is no designation the SKF catalog prints; size 6344 (p.300) is printed as 6344 M',
    '60/500N1MAS':
        '60/500 N1MAS (SKF catalog p.304) is not made: its outer ring has a locating slot, which the catalog draws but this generator does not model',
    '630/8-2RS1':
        '630/8-2RS1 (SKF catalog p.262) is not made: it belongs to another series, and only the series 60, 62 and 63 are offered',
    '638/4-2Z':
        '638/4-2Z (SKF catalog p.260) is not made: it belongs to another series, and only the series 60, 62 and 63 are offered',
    '607/8-2Z':
        '607/8-2Z (SKF catalog p.262) is not made: it belongs to another series, and only the series 60, 62 and 63 are offered; made in this size: 607, 607-2Z',
    '6205-2Z-C3':
        '6205-2ZC3 is no designation the SKF catalog prints; size 6205 (p.272) is printed as 6205, 6205-2Z, 6205 ETN9, 6205-2RSH, 6205-RSH, 6205-2RSL, 6205-RSL, 6205-Z; made here: 6205, 6205-2Z, 6205 ETN9',
    '6099':
        '6099: not a size made here of SKF series 60 (catalog pp.260-307); made: 604, 607, 608, 609, 6000, 6001, 6002, 6003, 6004, 6005, 6006, 6007, 6008, 6009, 6010, 6011, 6012, 6013, 6014, 6015, 6016, 6017, 6018, 6019, 6020, 6021, 6022, 6024, 6026, 6028, 6030, 6032, 6034, 6036, 6038, 6040, 6044, 6048, 6052, 6056, 6060, 6064, 6068, 6072, 6076, 6080, 6084, 6088, 6092, 6096, 60/600, 60/710, 60/750',
}
NO_CODES = ('6205--2Z', '6205-', '-6205', 'W6205', '7205', '62//28', '6205 2Z C3 X', '620\u0665')
SPELLED = {'6205-2z': '6205-2Z', '6205 2Z': '6205-2Z', '62052Z': '6205-2Z', '62-05-2Z': '6205-2Z', '6203 ETN9': '6203 ETN9',
           '6203ETN9': '6203 ETN9', '62/28': '62/28', '6228': '6228', '60062RS1': '6006-2RS1', '623-2Z': '623-2Z', '608': '608'}


def expected_row(r):
    return {'bore_d': float(r['d']), 'outer_d': float(r['D']), 'width_b': float(r['B']), 'inner_face_d': float(r['d1'] or r['d2']),
            'outer_face_d': float(r['D1'] or r['D2']), 'corner_r': float(r['r']), 'gap_ratio': 0.06 if r['suffix'] in ('2Z', '2RS1', '2RZ') else 0.25}


def load_check():
    from runtime import registry
    return [g for g in registry.generators() if g.id == 'skf.dgbb.ball-bearing'][0].module('check')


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

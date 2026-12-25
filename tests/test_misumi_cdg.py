import csv
import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import rhai_reader  # noqa: E402
from runtime import rhai_static  # noqa: E402

GEN = ROOT / 'vendors/misumi/cdg/pivot-pin'
spec = importlib.util.spec_from_file_location('cdg_src', GEN / 'src/__init__.py', submodule_search_locations=[str(GEN / 'src')])
package = importlib.util.module_from_spec(spec)
sys.modules['cdg_src'] = package
spec.loader.exec_module(package)
from cdg_src import catalogue, check  # noqa: E402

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
    """What the recipe leaves for a code, as the checker takes it: (faces, measurement, threads). The cylinders are read with the reader's
    parameters and the row it names."""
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
    solid, faces, volume = [], [], 0
    for c in commands:
        if c['command'] != 'solid.cylinder':
            continue
        p = c['params']
        base, d, height = [value(v) for v in p['base']], value(p['diameter']), value(p['height'])
        if p['axis'] == 'X':
            assert base[1:] == [0, 0] and p['operation'] in ('new', 'join')
            solid.append((base[0], base[0] + height, d))
            volume += check.disk(d) * height
    for i, (start, end, d) in enumerate(solid):
        before = solid[i - 1][2] if i else 0
        assert i == 0 or abs(solid[i - 1][1] - start) < 1e-9          # the pieces touch
        if d != before:
            faces.append({'plane_normal': [-1 if d > before else 1, 0, 0], 'centroid': [start, 0, 0], 'area': abs(check.disk(d) - check.disk(before))})
    end, last, d = solid[-1][1], solid[-1][2], solid[0][2]
    faces.append({'plane_normal': [1, 0, 0], 'centroid': [end, 0, 0], 'area': check.disk(last)})
    box = {'min': [solid[0][0], -d / 2, -d / 2], 'max': [end, d / 2, d / 2]}
    return faces, {'bodies': [{'closed': True, 'volume_mm3': volume, 'bbox': box}]}, []


def failed(part, faces, measurement, threads):
    return [r[1] for r in check.evaluate(part, measurement, faces, threads).rows if r[0] is False]


class Data(unittest.TestCase):
    def test_rows_by_the_page(self):
        sizes = rows('sizes')
        self.assertEqual(list(sizes), ['2', '3', '4', '5', '6', '8', '10', '12', '13', '14', '15', '16', '17', '18', '20', '22', '25'])
        columns = ['D_lower', 'd', 'd_upper', 'd_lower', 'm', 'm_upper', 'N', 'pick', 'l_min', 'l_max', 'nc_min', 'nc_max']
        self.assertEqual([sizes['2'][c] for c in columns],
                         ['-0.008', '1.5', '0.06', '0', '0.5', '0.05', '2', '-',
                          '5', '30', '1.5', '3'])
        self.assertEqual([sizes['8'][c] for c in columns],
                         ['-0.014', '7', '0.09', '0', '0.9', '0.1', '3',
                          '15 16 18 20 22 24 25 30 35 40 45 50', '10', '100', '2.4', '5'])
        self.assertEqual([sizes['12'][c] for c in columns],
                         ['-0.017', '11.5', '0', '-0.11', '1.15', '0.14', '4',
                          '22 24 25 30 35 40 45 50', '15', '200', '2.7', '5'])
        self.assertEqual([sizes['16'][c] for c in columns],
                         ['-0.017', '15.2', '0', '-0.11', '1.15', '0.14', '4',
                          '-', '30', '200', '2.7', '5'])
        self.assertEqual([sizes['25'][c] for c in columns],
                         ['-0.020', '23.9', '0', '-0.21', '1.35', '0.14', '4',
                          '-', '30', '200', '2.9', '5'])

    def test_every_row_cites_its_page(self):
        for path in sorted((GEN / 'data').glob('*.csv')):
            for key, row in rows(path.stem).items():
                self.assertEqual((row['source'], row['page']), ('S1', '939'), (path.stem, key))

    def test_every_groove_lies_inside_its_end(self):
        for key, row in rows('sizes').items():
            self.assertLess(float(row['m']), min(float(row['N']), float(row['nc_min'])), key)


class Codes(unittest.TestCase):
    def test_every_offered_code_in_both_readers(self):
        for code in offered():
            part = catalogue.parse(code)
            design, reply = read(code)
            self.assertEqual((design, part.code), (part.design, code))
            self.assertEqual((reply['properties']['part_number'], reply['configuration']), (part.code, part.no), code)
            self.assertEqual((float(reply['parameters']['l_len']), float(reply['parameters']['edge_n'])), (part.L, part.N), code)

    def test_every_size_and_type_has_a_code(self):
        parts = [catalogue.parse(code) for code in offered()]
        self.assertEqual({(catalogue.TYPES[p.part_type]['length'], p.no) for p in parts},
                         {('configurable', no) for no in catalogue.SIZES} | {('selectable', no) for no, r in catalogue.SIZES.items() if r['pick'] != '-'})
        self.assertEqual({p.part_type for p in parts}, set(catalogue.TYPES))

    def test_the_catalogs_own_examples(self):
        for code in ('CDG8-30', 'CCG15-120.3', 'CCG15-120.3-NC3'):
            self.assertEqual(catalogue.parse(code).code, code)

    def test_refusals_are_the_same_words(self):
        for code in rejected():
            with self.assertRaises(ValueError, msg=code) as caught:
                catalogue.parse(code)
            self.assertEqual(read(code), (None, str(caught.exception)), code)

    def test_the_refusal_names_what_is_wrong(self):
        for code, words in (
                ('CDG13-30', 'the page lists 3, 4, 5, 6, 8, 10 and 12'),
                ('CCG19-50', 'the page lists 2, 3, 4, 5, 6, 8, 10, 12, 13, 14, 15, 16, 17, 18, 20, 22 and 25'),
                ('CDG8-17', 'or 50 for CDG8'),
                ('CCG15-200.1', 'L must be 25 to 200 for CCG15'),
                ('CCG15-120.35', 'L takes 0.1 mm steps'),
                ('CCG15-120.0', 'L is written without a trailing zero'),
                ('CCG15-0120', 'L is written without a leading zero'),
                ('CDG8-30-NC3', 'NC is for the types with configurable L'),
                ('CCG15-120.3-NC2', 'NC must be 2.7 to 5 for D 15'),
                ('CCG15-120.3-NC3-NC4', 'duplicate NC'),
                ('CCG15-120.3-LKC', 'the page lists NC'),
                ('CCG15', 'CCG is ordered as CCG<D>-<L>[-NC<N>]'),
                ('CDG830', 'did you mean CDG8-30?')):
            with self.assertRaises(ValueError, msg=code) as caught:
                catalogue.parse(code)
            self.assertIn(words, str(caught.exception), code)
            self.assertEqual(read(code), (None, str(caught.exception)), code)


class Checker(unittest.TestCase):
    """The pin is its own mirror image, so there is no mirrored part to refuse."""
    CODES = ('CDG8-30', 'CCG15-120.3', 'CCG15-120.3-NC3')

    def test_what_the_recipe_leaves_passes(self):
        for code in offered():
            self.assertEqual(failed(catalogue.parse(code), *built(code)), [], code)

    def test_swapped_letters_fail(self):
        for code in self.CODES:
            made = built(code)
            for a, b in (('L', 'N'), ('N', 'm'), ('D', 'd')):
                part = catalogue.parse(code)
                first, second = getattr(part, a), getattr(part, b)
                self.assertNotEqual(first, second, (code, a, b))
                setattr(part, a, second)
                setattr(part, b, first)
                self.assertTrue(failed(part, *made), (code, a, b))

    def test_a_groove_on_the_wrong_side_of_n_fails(self):
        for code in self.CODES:
            part = catalogue.parse(code)
            faces, measurement, threads = built(code)
            for face in faces:                                  # the near groove moved inwards by its width
                if 0 < face['centroid'][0] < part.N + part.L / 2:
                    face['centroid'][0] += part.m
            self.assertTrue(failed(part, faces, measurement, threads), code)


class Recipe(unittest.TestCase):
    def test_rows_hold_every_size(self):
        commands = recipe('cdg-pin')
        self.assertEqual([c['params']['name'] for c in commands if c['command'] == 'config.row'], list(catalogue.SIZES))
        self.assertEqual(commands[-1], {'command': 'config.activate', 'params': {'row': '15'}})


class ReaderDepth(unittest.TestCase):
    def test_readers_stay_under_solidcrafts_expression_depth(self):
        for path in GEN.glob('parametric/*/generator.rhai'):
            self.assertEqual([x for x in rhai_static.nesting(path.read_text()) if x[1] >= x[2]], [], path.parent.name)


if __name__ == '__main__':
    unittest.main()

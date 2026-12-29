"""Catalog selections, reader parity and independent measurement faults; no SolidCraft build."""
import copy
import csv
import json
from pathlib import Path
import unittest

from runtime import fieldtemplate, recipe_static, registry, rhai_static, schema
from tests import rhai_reader

GID = "misumi.pya.pet-plate"
GEN = next(g for g in registry.generators() if g.id == GID)
DESIGN = "pya-standard-rectangle"
PKG = GEN.dir / 'parametric' / DESIGN
CAT = GEN.module('catalogue')
CHECK = GEN.module('check')
READER = rhai_reader.readers(GEN.dir)[DESIGN]
PRINTED = {'PYA-1': ('PYA', '1', '0.15'), 'PYA-2': ('PYA', '2', '0.2'), 'PYA-3': ('PYA', '3', '0.2'), 'PYA-4': ('PYA', '4', '0.3'), 'PYA-5': ('PYA', '5', '0.3'), 'PYA-8': ('PYA', '8', '0.6'), 'PYBA-3': ('PYBA', '3', '0.2'), 'PYBA-4': ('PYBA', '4', '0.3'), 'PYBA-5': ('PYBA', '5', '0.3'), 'PYDA-3': ('PYDA', '3', '0.2'), 'PYDA-5': ('PYDA', '5', '0.3'), 'PYTA-3': ('PYTA', '3', '0.2'), 'PYTA-5': ('PYTA', '5', '0.3'), 'PYBTA-3': ('PYBTA', '3', '0.2'), 'PYBTA-5': ('PYBTA', '5', '0.3'), 'L-PYA-3': ('L-PYA', '3', '0.2'), 'L-PYA-5': ('L-PYA', '5', '0.3'), 'L-PYBA-3': ('L-PYBA', '3', '0.2'), 'L-PYBA-5': ('L-PYBA', '5', '0.3'), 'L-PYDA-3': ('L-PYDA', '3', '0.2'), 'L-PYDA-5': ('L-PYDA', '5', '0.3'), 'L-PYTA-3': ('L-PYTA', '3', '0.2'), 'L-PYTA-5': ('L-PYTA', '5', '0.3'), 'L-PYBTA-3': ('L-PYBTA', '3', '0.2'), 'L-PYBTA-5': ('L-PYBTA', '5', '0.3')}
RANGES = {'PYA': ('20', '1200', '20', '1000', 'yes'), 'PYBA': ('20', '1200', '20', '1000', 'yes'), 'PYDA': ('20', '1200', '20', '1000', 'yes'), 'PYTA': ('20', '1200', '20', '1000', 'yes'), 'PYBTA': ('20', '1200', '20', '1000', 'yes'), 'L-PYA': ('1201', '2000', '20', '1000', 'yes'), 'L-PYBA': ('1201', '2000', '20', '1000', 'yes'), 'L-PYDA': ('1201', '2000', '20', '1000', 'yes'), 'L-PYTA': ('1201', '2000', '20', '1000', 'yes'), 'L-PYBTA': ('1201', '2000', '20', '1000', 'yes')}
LAYOUT = "ABT"


def verdict(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def native(code):
    result = READER.parse(code)
    if result is None:
        return None, fieldtemplate.default_no_match(code, CAT.NAME)
    reply, message = result
    return (reply['properties']['part_number'], None) if reply is not None else (None, message)


def sample(typ, t, a, b):
    if LAYOUT == 'ABT':
        return f'{typ}-{a}-{b}-{t}'
    if LAYOUT == 'TAB':
        return f'{typ}-{t}-{a}-{b}'
    return f'{typ}{t}-{a}-{b}' + ('-S' if typ == 'MPBD' else '')


def measured(part):
    """Synthetic independent measurement fixture, not a generated part or model."""
    dims = (part.A, part.B, part.T)
    box = {'bodies': [{'closed': True, 'bbox': {'min': [0, 0, 0], 'max': list(dims)}}]}
    faces = []
    for axis, extent in enumerate(dims):
        for sign, station in ((-1, 0), (1, extent)):
            normal = [0, 0, 0]
            normal[axis] = sign
            center = [v / 2 for v in dims]
            center[axis] = station
            faces.append({'surface_type': 'plane', 'plane_normal': normal, 'centroid': center})
    return box, faces


def failures(part, box, faces):
    return [r[1] for r in CHECK.evaluate(part, box, faces).rows if r[0] is False]


class StandardRectangle(unittest.TestCase):
    def test_printed_rows_and_ranges(self):
        self.assertEqual({k: (r['type'], r['T'], r['t_tol']) for k, r in CAT.SIZES.items()}, PRINTED)
        self.assertEqual({k: tuple(r[c] for c in ('a_min', 'a_max', 'b_min', 'b_max', 'ordered')) for k, r in CAT.TYPES.items()}, RANGES)
        for name in ('types', 'sizes'):
            for row in getattr(CAT, name.upper()).values():
                self.assertEqual(row['source'], 'S1')
                self.assertTrue(row['page'])
                self.assertEqual(row['status'], 'published')

    def test_examples_and_refusals_have_reader_parity(self):
        built_rows = set()
        for entry in GEN.codes():
            with self.subTest(code=entry.code):
                python = verdict(entry.code)
                self.assertEqual(native(entry.code), python)
                self.assertEqual(python[0] is not None, entry.valid)
                if entry.valid:
                    part = GEN.parse(entry.code)
                    reply = READER.parse(entry.code)[0]
                    self.assertEqual((reply['parameters']['width'], reply['parameters']['height']), (part.A, part.B))
                    self.assertEqual(reply['configuration'], part.row)
                    built_rows.add(part.row)
                else:
                    self.assertTrue(entry.note)
        self.assertEqual(built_rows, set(CAT.SIZES))

    def test_every_type_and_thickness_at_its_boundaries(self):
        for _, (typ, thick, _) in PRINTED.items():
            amin, amax, bmin, bmax, ordered = RANGES[typ]
            amin, amax, bmin, bmax = map(int, (amin, amax, bmin, bmax))
            for a, b in ((amin, bmin), (amax, bmax), (amax, bmin), (max(amin, bmax), bmax)):
                text = sample(typ, thick, a, b)
                with self.subTest(code=text):
                    self.assertEqual(verdict(text)[1], None)
                    self.assertEqual(native(text), verdict(text))
                    self.assertEqual(native(text.lower()), verdict(text.lower()))
            for a, b in ((amin - 1, bmin), (amax + 1, bmin), (amax, bmin - 1), (amax, bmax + 1), ('SIZE', bmin), (amax, 'SIZE')):
                text = sample(typ, thick, a, b)
                with self.subTest(code=text):
                    self.assertIsNone(verdict(text)[0])
                    self.assertEqual(native(text), verdict(text))
            for wrong in ('9.9', 'SIZE', '01', '1.00', '.8'):
                text = sample(typ, wrong, amax, bmin)
                self.assertIsNone(verdict(text)[0], text)
                self.assertEqual(native(text), verdict(text), text)

    def test_independent_checker_rejects_each_wrong_letter(self):
        part = GEN.parse(GEN.manifest['preview_code'])
        box, faces = measured(part)
        self.assertEqual(failures(part, box, faces), [])
        for axis, letter in enumerate('ABT'):
            wrong = copy.deepcopy(box)
            wrong['bodies'][0]['bbox']['max'][axis] += 5
            self.assertIn(letter + ' outer face separation', failures(part, wrong, faces))
        swapped = copy.deepcopy(box)
        swapped['bodies'][0]['bbox']['max'][0:2] = [part.B, part.A]
        self.assertIn('A outer face separation', failures(part, swapped, faces))
        self.assertIn('B outer face separation', failures(part, swapped, faces))

    def test_reflection_across_each_datum_is_rejected(self):
        part = GEN.parse(GEN.manifest['preview_code'])
        for axis in range(3):
            box, faces = measured(part)
            hi = box['bodies'][0]['bbox']['max'][axis]
            box['bodies'][0]['bbox']['min'][axis] = -hi
            box['bodies'][0]['bbox']['max'][axis] = 0
            for face in faces:
                face['centroid'][axis] = -face['centroid'][axis]
                face['plane_normal'][axis] = -face['plane_normal'][axis]
            self.assertTrue(failures(part, box, faces))

    def test_surfaces_must_be_flats_and_no_extra_features(self):
        part = GEN.parse(GEN.manifest['preview_code'])
        box, faces = measured(part)
        faces[0]['surface_type'] = 'cylinder'
        self.assertIn('flat boundary faces', failures(part, box, faces))
        box, faces = measured(part)
        faces.append({'surface_type': 'cylinder'})
        self.assertIn('rectangular boundary faces', failures(part, box, faces))
        box, faces = measured(part)
        faces[0]['centroid'][1] = -100
        self.assertIn('A left face position', failures(part, box, faces))
        box['bodies'][0]['closed'] = False
        self.assertIn('one closed body', failures(part, box, faces))

    def test_printed_tolerances_and_selection_boundaries(self):
        for typ, row in CAT.TYPES.items():
            amin, amax, bmin, bmax, _ = RANGES[typ]
            first_t = row['thicknesses'].split('|')[0]
            small = GEN.parse(sample(typ, first_t, max(600, int(amin)), 400))
            expected = .5 if GID.split('.')[1] in ('pasus', 'past', 'pbd') else 1
            self.assertEqual(small.ab_tol, expected if int(amin) <= 1000 else 1)
            self.assertEqual(small.t_tol, float(PRINTED[small.row][2]))
            if GID.split('.')[1] in ('pasus', 'past') and int(amax) > 1000:
                large = GEN.parse(sample(typ, first_t, 1001, 400))
                self.assertEqual(large.ab_tol, 1)
                self.assertEqual(GEN.parse(sample(typ, first_t, 1000, 400)).ab_tol, .5)
            if GID.split('.')[1] == 'pya':
                for a in (1200, 1201):
                    text = sample(typ, first_t, a, 400)
                    self.assertEqual(native(text), verdict(text))
                    self.assertEqual(verdict(text)[0] is not None, (a == 1201) if typ.startswith('L-') else (a == 1200))

    def test_recipe_tables_and_static_rules(self):
        self.assertEqual(recipe_static.check(PKG), [])
        self.assertEqual(rhai_static.check((PKG / 'generator.rhai').read_text()), [])
        commands = json.loads((PKG / (DESIGN + '.recipe.json')).read_text())['commands']
        rows = {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}
        self.assertEqual(rows, {k: {'param:thick': t} for k, (_, t, _) in PRINTED.items()})
        self.assertEqual(commands[-1]['command'], 'config.activate')
        self.assertTrue(all(c['command'] != 'solid.thread' for c in commands))
        expected = GEN.module('tables').tables(DESIGN)
        for filename, rows in expected.items():
            with (PKG / 'tables' / filename).open(newline='') as stream:
                self.assertEqual(list(csv.reader(stream)), rows)
        schema_dir = Path(__file__).resolve().parents[1] / 'schema'
        for filename, schema_name in (('generator.toml', 'generator'), ('sources.toml', 'sources')):
            import tomllib
            value = tomllib.loads((GEN.dir / filename).read_text())
            spec = json.loads((schema_dir / (schema_name + '.schema.json')).read_text())
            self.assertEqual(schema.validate(value, spec), [])


if __name__ == '__main__':
    unittest.main()

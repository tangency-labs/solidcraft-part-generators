"""Offline QW catalog transcription and grammar checks (standard library only)."""
import copy
import csv
import tomllib
import dataclasses
import importlib.util
import json
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('qw_catalogue', ROOT / 'vendors/hiwin/qw/guideway/src/catalogue.py')
qw = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = qw
SPEC.loader.exec_module(qw)


class QWCatalogueTests(unittest.TestCase):
    def test_data_source_ids_have_catalog_citations(self):
        directory = ROOT / 'vendors/hiwin/qw/guideway'
        sources = tomllib.loads((directory / 'sources.toml').read_text())
        citations = {s['id']: s for s in sources['source']}
        self.assertEqual(len(citations), len(sources['source']))
        for table in (directory / 'data').glob('*.csv'):
            with table.open(newline='') as stream:
                for row in csv.DictReader(stream):
                    with self.subTest(table=table.name, row=row):
                        self.assertIn(row['source'], citations)
                        self.assertEqual(row['page'], citations[row['source']]['pages'])
        self.assertEqual(citations['S124']['pages'], '124')

    def test_all_sizes_and_types(self):
        for size in qw.RAILS:
            for typ, mounting in [('H', 'A'), ('W', 'C')]:
                p = qw.parse(f'QW{typ}{size}C{mounting}ZAC+DD')
                self.assertEqual(p.size, size)
                self.assertEqual(p.kind, 'block')
                self.assertIn('WB', p.spec)
                self.assertEqual(float(p.spec['W']), float(p.spec['WR']) + 2 * float(p.spec['N']))
                self.assertEqual(float(p.spec['W']), float(p.spec['B']) + 2 * float(p.spec['B1']))

    def test_matched_assembly_and_special_requests(self):
        p = qw.recognize('QWW27CCE2R1600EZAPII+KK+RC')
        self.assertEqual((p.count, p.length, p.axis_rails), (2, 1600, 'II'))
        self.assertTrue(p.special_block and p.special_rail)
        self.assertEqual(qw.parse('QWW27CC2R1600ZAPII+KK+RC').axis_rails, 'II')
        for code, rule in [('QWH17CAEZ0C', 'special block'), ('QWH17CA1T310ZAC', 'bottom-mounted'),
                           ('QWH27CA1R460EZAC', 'special rail'), ('QWH35CA9R600ZAC', 'do not fit'),
                           ('QWH17CA1R121ZAC', 'breaking out'), ('QWH27CAZAC+RC', 'RC is a rail')]:
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, rule):
                qw.parse(code)

    def test_every_codes_file_line(self):
        path = ROOT / 'vendors/hiwin/qw/guideway/codes.txt'
        lines = [l.split()[0] for l in path.read_text().splitlines() if l and not l.startswith('#')]
        models = set()
        for code in lines:
            with self.subTest(code=code):
                if code.startswith('!'):
                    self.assertRaises(ValueError, qw.parse, code[1:])
                else:
                    part = qw.parse(code)
                    models.add((part.kind, part.model or part.size))
        self.assertEqual(len([m for m in models if m[0] == 'block']), 8)
        self.assertEqual(len([m for m in models if m[0] == 'assembly']), 8)

    def test_catalog_grammar_field_capture_matrix(self):
        """Check field boundaries, not just whether a sample matches a template.

        This is the offline template reference; Rhai resolve execution remains
        a separate CI requirement. Invalid combinations may match a template
        because resolve supplies their catalog-specific refusal.
        """
        import itertools
        from runtime import fieldtemplate
        base = ROOT / 'vendors/hiwin/qw/guideway/parametric'
        templates = {kind: fieldtemplate.load(base / design) for kind, design in
                     [('block', 'qw-block'), ('assembly', 'qw-assembly')]}

        def check(code):
            part = qw.parse(code)
            matches = {kind: template.match(code) for kind, template in templates.items()}
            self.assertEqual([kind for kind, match in matches.items() if match is not None], [part.kind], code)
            _, fields = matches[part.kind]
            self.assertEqual(str(fields['size']), part.size, code)
            self.assertEqual(fields['accuracy'], part.accuracy, code)
            if part.kind != 'rail':
                self.assertEqual(fields['preload'], part.preload, code)
                self.assertEqual(fields['block_type'], part.model[2], code)
                self.assertEqual(fields['flange'], part.model[-1], code)
                protection = next((o for o in part.options if o != 'RC'), None)
                self.assertEqual(fields.get('protection'), protection, code)
            if part.kind != 'block':
                self.assertEqual(fields['rail_length'], part.length, code)
                self.assertEqual(fields['mounting'], part.mounting, code)
            if part.kind == 'assembly':
                self.assertEqual(fields['count'], part.count, code)
                self.assertEqual(fields.get('axis', ''), part.axis_rails, code)
            self.assertEqual(bool(fields.get('rc')), 'RC' in part.options, code)

        models = sorted({r['model'] for r in qw.DIMENSIONS})
        for model, preload, accuracy, option in itertools.product(
                models, ('Z0', 'ZA'), ('C', 'H', 'P'), ('', '+ZZ', '+DD', '+KK')):
            check(model + preload + accuracy + option)
        for model, preload, accuracy, axis in itertools.product(
                models, ('Z0', 'ZA', 'ZB'), ('C', 'H', 'P', 'SP', 'UP'),
                ('', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X')):
            check(model + '2R4000' + preload + accuracy + axis)
        for model, protection, cap in itertools.product(models, ('', '+ZZ', '+DD', '+KK'), ('', '+RC')):
            check(model + '2R4000ZAPII' + protection + cap)

    def test_standard_rail_equation(self):
        for size, r in qw.RAILS.items():
            for length in r['standard_lengths'].split('|') + [r['max_standard']]:
                p = qw.parse(f'QWH{size}CA1R{length}ZAP')
                holes = p.rail_holes()
                self.assertEqual(holes[0], int(r['end']))
                self.assertEqual(p.length - holes[-1], int(r['end']))
                self.assertTrue(all(b-a == int(r['pitch']) for a, b in zip(holes, holes[1:])))

    def test_nonstandard_end_distance(self):
        for size, r in qw.RAILS.items():
            pitch = int(r['pitch'])
            counterbore = float(qw.parse(f'QWH{size}CAZAC').spec['D'])
            for length in (100, 101, 777, 4000):
                end = int(r['end'])
                if (length - 2*end) % pitch:
                    end = (length - (length-1)//pitch * pitch) / 2
                if 2*end <= counterbore:
                    with self.assertRaisesRegex(ValueError, 'breaking out'):
                        qw.parse(f'QWH{size}CA1R{length}ZAC')
                    continue
                p = qw.recognize(f'QWH{size}CA1R{length}ZAC')
                holes = p.rail_holes()
                self.assertGreater(holes[0], 0)
                self.assertLessEqual(holes[0], int(r['pitch'])/2)
                self.assertEqual(holes[0], length-holes[-1])

    def test_end_hole_touching_rail_end_is_refused(self):
        # Size 35: P=80, D=11; length 171 gives E=5.5=D/2.
        with self.assertRaisesRegex(ValueError, 'breaking out'):
            qw.parse('QWH35CA1R171ZAC')
        self.assertGreater(qw.parse('QWH35CA1R172ZAC').rail_holes()[0], 5.5)

    def test_refusals_name_rules(self):
        for code in ['QWH15CAZAC', 'QWH17CCZAC', 'QWW21CAZAC', 'QWW27CCZBC',
                     'QWH35CAZASP', 'QWR17R99C', 'QWR17R121C', 'QWR35R4001P', 'QWR17R110C+KK',
                     'QWH17CAZAC+DD+KK', 'QWH17CAZAC+RC+ZZ', 'QWH17CA0R110ZAC']:
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'p'):
                qw.parse(code)

    def test_citations_and_missing_labels(self):
        self.assertEqual(len({r['model'] for r in qw.DIMENSIONS}), 8)
        for r in qw.DIMENSIONS:
            self.assertEqual(r['source'], 'S' + r['page'])
            if r['value'] == '-':
                self.assertEqual(r['label'], 'K1')
                self.assertIn('17', r['model'])
            else:
                self.assertEqual(r['status'], 'labelled')

class QWAuxiliaryTests(unittest.TestCase):
    def test_rail_labels_agree_between_square_and_flange_tables(self):
        # The checker uses p.129 for rails shared by the two block families.
        for size in qw.RAILS:
            square = qw.parse(f'QWH{size}CAZAC').spec
            flange = qw.parse(f'QWW{size}CCZAC').spec
            for label in ('WR', 'WB', 'HR', 'D', 'h', 'd', 'P', 'E', 'rail_kg_m'):
                with self.subTest(size=size, label=label):
                    self.assertEqual(square[label], flange[label])

    def test_protection_lengths_for_every_size_and_option(self):
        for size in qw.RAILS:
            for option in ('SS', 'ZZ', 'DD', 'KK'):
                suffix = '' if option == 'SS' else '+'+option
                part = qw.parse(f'QWH{size}CAZAC{suffix}')
                r = part.protection
                self.assertEqual(r['source'], 'S126')
                self.assertGreaterEqual(float(r['max_length']), float(r['length']))
                if option == 'SS':
                    self.assertEqual(float(r['length']), float(part.spec['L']))

    def test_mounting_clearance_matches_dimension_tables(self):
        for size, mounting in qw.MOUNTING.items():
            for model in ('QWH'+size+'CA', 'QWW'+size+'CC'):
                h1 = next(r['value'] for r in qw.DIMENSIONS if r['model'] == model and r['label'] == 'H1')
                self.assertEqual(float(mounting['H1']), float(h1))

def load_check():
    package = types.ModuleType('qw_check_test')
    package.__path__ = [str(ROOT / 'vendors/hiwin/qw/guideway/src')]
    sys.modules[package.__name__] = package
    from qw_check_test import check
    return check


def plane(x, y, z, normal):
    return {'plane_normal': normal, 'centroid': [x, y, z]}


def bore(diameter, x, y, z=0, axis=(0, 0, 1)):
    return {'cylinder': {'radius': diameter / 2, 'axis': list(axis), 'origin': [x, y, z]}}


def body(x0, x1, y0, y1, z0, z1, name='Body'):
    return {'name': name, 'closed': True, 'bbox': {'min': [x0, y0, z0], 'max': [x1, y1, z1]}}


CAPS = {'17': 49.4, '21': 53.4, '27': 61.4, '35': 99.4}       # end cap width of the flange block, pp.129-130


def fake_rail(part):
    """Faces of an ideal rail built from the checker's own reading of the tables."""
    spec = qw.parse(f'QWH{part.size}CAZAC').spec
    value = {k: float(spec[k]) for k in ('WR', 'WB', 'HR', 'D', 'h', 'd')}
    faces = []
    for x in (-value['WB'] / 2, value['WB'] / 2):
        for y in part.rail_holes():
            faces += [bore(value['d'], x, y), bore(value['D'], x, y),
                      plane(x, y, value['HR'] - value['h'], [0, 0, 1]), plane(x, y, value['HR'], [0, 0, 1])]
    return {'bodies': [body(-value['WR'] / 2, value['WR'] / 2, 0, part.length, 0, value['HR'])]}, faces


LEFT_ROW = 'T side left, seen from the nipple end (-X)'
RIGHT_ROW = 'right side flush with W/2, seen from the nipple end (+X)'
SIDE_ROWS = {'left': LEFT_ROW, 'right': RIGHT_ROW}


def right_reach(part):
    """Top face to the lower edge of the right side wall: T1 less the drawn chamfer on a flange block (p.130: 1 on QWW35CC, 0.5 otherwise), the drawn chamfer foot
    on a square one (p.129)."""
    if part.model.startswith('QWW'):
        return float(part.spec['T1']) - (1 if part.model == 'QWW35CC' else .5)
    with (ROOT / 'vendors/hiwin/qw/guideway/data/sections.csv').open(newline='') as stream:
        foot = next(r for r in csv.DictReader(stream) if r['key'] == part.model and r['name'] == 's_p2z')
    return float(part.spec['H']) - float(foot['value'])


def fake_block(part, start=0.0):
    """Faces of an ideal block; the middle of its length is start + length / 2."""
    spec = part.spec
    v = {k: float(spec[k]) for k in ('W', 'H', 'H1', 'L1', 'B', 'C', 'K2', 'H2', 'H3', 'G', 'T')}
    length = part.block_length
    middle = start + length / 2
    flange = part.model.startswith('QWW')
    diameter = float(spec['M'].split('x')[0][1:])
    per_row = int(qw.BLOCK_PATTERNS[part.model]['hole_count']) // 2
    faces = []
    for y in (middle - v['C'] / 2, middle + v['C'] / 2):
        for i in range(per_row):
            x = -v['B'] / 2 + i * v['B'] / (per_row - 1)
            faces += [bore(diameter, x, y), bore(0.8 * diameter, x, y)]
            if flange:
                faces.append(plane(x, y, v['H'] - v['T'], [0, 0, 1]))
                if i in (0, per_row - 1):
                    faces += [bore(1.5 * diameter, x, y), plane(x, y, v['H'] - float(spec['T1']), [0, 0, -1])]
                elif part.size == '35':
                    # measured on p.130: thread to 8 mm, pocket of diameter 11 from there to 12 mm
                    faces[-3:] = [bore(diameter, x, y), bore(11, x, y), plane(x, y, v['H'] - 8, [0, 0, -1]), plane(x, y, v['H'] - 12, [0, 0, 1])]
                else:
                    # QWW21CC and QWW27CC: the scaled thread depth, then the approximate drill 1 mm further
                    depth = {'21': 4.5, '27': 5.7}[part.size]
                    faces[-1:] = [plane(x, y, v['H'] - depth, [0, 0, 1]), plane(x, y, v['H'] - depth - 1, [0, 0, 1])]
            else:
                thread = float(spec['M'].split('x')[1])
                faces += [plane(x, y, v['H'] - thread, [0, 0, 1]), plane(x, y, v['H'] - v['T'], [0, 0, 1])]
    for sign in (-1, 1):
        inner = middle + sign * v['L1'] / 2
        faces += [plane(-v['W'] / 2 + 1, inner, v['H'] - .1, [0, sign, 0]),
                  plane(-v['W'] / 2 + 1, inner + sign * .3, v['H'] - .1, [0, -sign, 0])]
        if spec['K1'] != '-':
            faces.append(bore(2, 0, middle + sign * (v['C'] / 2 + float(spec['K1']))))
        side = CAPS[part.size] / 2 if flange else v['W'] / 2
        for x in (-side, side):
            y = middle + sign * (v['L1'] / 2 + v['K2'])
            inward = -1 if x > 0 else 1
            faces.append(dict(bore(3, x, y, v['H'] - v['H3'], (1, 0, 0)), centroid=[x + inward * .5, y, v['H'] - v['H3']]))
            faces.append(plane(x + inward, y, v['H'] - v['H3'], [-inward, 0, 0]))
            if flange:
                faces.append(plane(x, middle + sign * (v['L1'] + length) / 4, (v['H'] + v['H1']) / 2, [-inward, 0, 0]))
    for sign in (-1, 1):
        x = sign * v['W'] / 2
        # Seen from the nipple end (-Y): the left wall (-X) steps in below T, the right one (+X) runs on to its bottom chamfer.
        reach = v['T'] if sign < 0 else right_reach(part)
        f = plane(x, middle, v['H'] - v['T']/2, [sign, 0, 0])
        f['bbox'] = dict(min=[x, middle-v['L1']/2, v['H']-reach],
                         max=[x, middle+v['L1']/2, v['H']-.5])
        faces.append(f)
        if flange:
            faces.append(plane(sign*(v['W']/2-.5), middle,
                               v['H']-float(spec['T1']), [0, 0, -1]))
    block = body(-v['W'] / 2, v['W'] / 2, start, start + length, v['H1'], v['H'])
    nipple = body(-4, 4, start - v['G'], start, v['H'] - v['H2'] - 4, v['H'] - v['H2'] + 4)
    return {'bodies': [block]}, faces, nipple


def side_edges(faces):
    """The four straight edges of each full-width side face, as model.edges reports them."""
    edges = []
    for face in faces:
        if 'bbox' not in face:
            continue
        lo, hi = face['bbox']['min'], face['bbox']['max']
        corners = [(lo[1], lo[2]), (hi[1], lo[2]), (hi[1], hi[2]), (lo[1], hi[2])]
        for a, b in zip(corners, corners[1:] + corners[:1]):
            edges.append(dict(start=[lo[0], *a], end=[lo[0], *b],
                              mid=[lo[0], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2]))
    return edges


def all_block_codes():
    for size in qw.RAILS:
        for family, flange in [('H', 'A'), ('W', 'C')]:
            for suffix in ('', '+ZZ', '+DD', '+KK'):
                yield f'QW{family}{size}C{flange}ZAC{suffix}'


class QWMeasurementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.check = load_check()

    def failures(self, rows):
        return [r[1] for r in rows.rows if r[0] is False]

    def test_ci_faces_identify_thread_shoulders_not_flange_ceilings(self):
        # Real CI observations, not synthetic geometry or expected-value probes.
        observations = json.loads((ROOT / 'tests/fixtures/hiwin_qw_ci_flange.json').read_text())
        self.assertEqual(len({item['code'] for item in observations}), 11)
        for item in observations:
            part = qw.parse(item['code'])
            spec = part.spec
            top, bottom = float(spec['H']), float(spec['H1'])
            diameter = float(spec['M'][1:].split('x')[0])
            with self.subTest(code=item['code'], point=item['point']):
                depths = self.check.floor_depths(item['faces'], *item['point'][:2],
                                                 diameter, top, bottom)
                self.assertEqual(len(depths), 1)
                self.assertAlmostEqual(depths[0], float(spec['T']))
                self.assertNotAlmostEqual(depths[0], item['expected'])
                self.assertIsNone(self.check.flange_depth(
                    item['faces'], item['point'], diameter, top, bottom))
                # Even a measured coaxial access cylinder cannot turn the
                # sole observed shoulder into evidence for a second plane.
                faces = item['faces'] + [bore(1.5 * diameter, *item['point'][:2])]
                self.assertIsNone(self.check.flange_depth(
                    faces, item['point'], diameter, top, bottom))

    def test_flange_extent_fallback_requires_explicit_consistent_bounds(self):
        # Synthetic schema coverage: the captured CI replies lack face bounds.
        for size in qw.RAILS:
            part = qw.parse(f'QWW{size}CCZAC')
            top, bottom = float(part.spec['H']), float(part.spec['H1'])
            expected = float(part.spec['T1'])
            diameter = float(part.spec['M'][1:].split('x')[0])
            face = bore(1.5 * diameter, 0, 0)
            face['bbox'] = {'min': [-1, -1, bottom],
                            'max': [1, 1, top - expected]}
            with self.subTest(size=size):
                self.assertAlmostEqual(self.check.flange_depth(
                    [face], [0, 0, 0], diameter, top, bottom), expected)
                # No comparison with the expected thickness inside the probe.
                face['bbox']['max'][2] -= .2
                self.assertAlmostEqual(self.check.flange_depth(
                    [face], [0, 0, 0], diameter, top, bottom), expected + .2)
                other = dict(face, bbox={'min': [-1, -1, bottom],
                                         'max': [1, 1, top - expected]})
                self.assertIsNone(self.check.flange_depth(
                    [face, other], [0, 0, 0], diameter, top, bottom))
                # One bounded fragment cannot stand in for an unbounded
                # fragment of the same trimmed access pocket.
                unbounded = bore(1.5 * diameter, 0, 0)
                self.assertIsNone(self.check.flange_depth(
                    [face, unbounded], [0, 0, 0], diameter, top, bottom))
                detached = dict(face, bbox={'min': [-1, -1, bottom + 1],
                                            'max': [1, 1, top - expected]})
                self.assertIsNone(self.check.flange_depth(
                    [face, detached], [0, 0, 0], diameter, top, bottom))
                face.pop('bbox')
                self.assertIsNone(self.check.flange_depth(
                    [face], [0, 0, 0], diameter, top, bottom))

    def test_captured_ci_pocket_faces_do_not_establish_a_ceiling(self):
        # One full observed probe per size from the supplied CI feedback.
        observations = json.loads((ROOT / 'tests/fixtures/hiwin_qw_ci_pockets.json').read_text())
        self.assertEqual(len(observations), 4)
        for size, item in zip(qw.RAILS, observations):
            spec = qw.parse(f'QWW{size}CCZAC').spec
            diameter = float(spec['M'][1:].split('x')[0])
            with self.subTest(size=size):
                self.assertIsNone(self.check.flange_depth(
                    item['faces'], item['point'], diameter,
                    float(spec['H']), float(spec['H1'])))

    def test_ci_observed_planes_do_not_bound_printed_flange(self):
        observations = json.loads((ROOT / 'tests/fixtures/hiwin_qw_ci_flange.json').read_text())
        checked = set()
        for item in observations:
            part = qw.parse(item['code'])
            top = float(part.spec['H'])
            required_z = top - item['expected']
            for face in item['faces']:
                with self.subTest(code=item['code'], point=item['point']):
                    observed_z = face['centroid'][2]
                    self.assertGreater(abs(observed_z - required_z), self.check.TOL)
                    self.assertAlmostEqual(top - observed_z, float(part.spec['T']))
            checked.add(part.size)
        self.assertEqual(checked, set(qw.RAILS))

    def test_T_requires_each_side_step_independently_of_hole_depth(self):
        for code in all_block_codes():
            part = qw.parse(code)
            measurement, faces, nipple = fake_block(part)
            for sign, side in [(-1, 'left'), (1, 'right')]:
                changed = copy.deepcopy(faces)
                for face in changed:
                    if face.get('bbox') and face['plane_normal'][0] == sign:
                        face['bbox']['min'][2] -= 1
                failures = self.failures(self.check.evaluate_block(part, measurement, changed, nipple))
                self.assertIn(SIDE_ROWS[side], failures)
                self.assertFalse(any(n.startswith('l thread') for n in failures))
            changed = [f for f in faces if not f.get('bbox')]
            failures = self.failures(self.check.evaluate_block(part, measurement, changed, nipple))
            self.assertIn(LEFT_ROW, failures)
            self.assertIn(RIGHT_ROW, failures)
            if code.startswith('QWH'):
                changed = copy.deepcopy(faces)
                thread_z = float(part.spec['H'])-float(part.spec['M'].split('x')[1])
                for face in changed:
                    if abs((face.get('centroid') or [0,0,-999])[2]-thread_z)<.001:
                        face['centroid'][2] += .1
                failures = self.failures(self.check.evaluate_block(part, measurement, changed, nipple))
                self.assertTrue(any(n.startswith('l thread') for n in failures))
                self.assertNotIn(LEFT_ROW, failures)
                self.assertNotIn(RIGHT_ROW, failures)

    def test_the_released_mirrored_and_stepless_sections_fail(self):
        """Signed sides: seen from the grease nipple end (-Y) the left wall (-X) ends at T and the right one (+X) does not."""
        for code in all_block_codes():
            part = qw.parse(code)
            measurement, faces, nipple = fake_block(part)
            height, step, reach = float(part.spec['H']), float(part.spec['T']), right_reach(part)
            for name, left, right, wanted in (('released, both sides', step, step, {RIGHT_ROW}),
                                              ('mirrored', reach, step, {LEFT_ROW, RIGHT_ROW}),
                                              ('no step', reach, reach, {LEFT_ROW})):
                changed = copy.deepcopy(faces)
                for face in changed:
                    if 'bbox' in face:
                        face['bbox']['min'][2] = height - (left if face['plane_normal'][0] < 0 else right)
                with self.subTest(code=code, shape=name):
                    failed = set(self.failures(self.check.evaluate_block(part, measurement, changed, nipple)))
                    self.assertEqual(failed & {LEFT_ROW, RIGHT_ROW}, wanted)

    def test_the_half_millimetre_chamfer_fails_on_qww35(self):
        """p.130 draws 1 mm at size 35: a right wall that runs 0.5 further down is wrong."""
        part = qw.parse('QWW35CCZAC')
        measurement, faces, nipple = fake_block(part)
        for face in faces:
            if 'bbox' in face and face['plane_normal'][0] > 0:
                face['bbox']['min'][2] = float(part.spec['H']) - (float(part.spec['T1']) - .5)
        self.assertEqual(self.failures(self.check.evaluate_block(part, measurement, faces, nipple)), [RIGHT_ROW])

    def test_T1_requires_both_flange_undersides(self):
        for size in qw.RAILS:
            part = qw.parse(f'QWW{size}CCZAC')
            measurement, faces, nipple = fake_block(part)
            for side, sign in [('left', -1), ('right', 1)]:
                changed = copy.deepcopy(faces)
                for face in changed:
                    n, c = face.get('plane_normal'), face.get('centroid')
                    if n and c and n[2] == -1 and sign*c[0] > .4*float(part.spec['W']):
                        c[2] -= .2
                failures = self.failures(self.check.evaluate_block(part, measurement, changed, nipple))
                self.assertIn('T1 underside '+side, failures)
                self.assertNotIn(SIDE_ROWS[side], failures)

    def test_every_rail_length_passes_and_missing_holes_fail(self):
        for size, record in qw.RAILS.items():
            for length in record['standard_lengths'].split('|') + ['777', '4000']:
                part = dataclasses.replace(qw.parse(f'QWH{size}CA1R{length}ZAC'), kind='rail')
                measurement, faces = fake_rail(part)
                with self.subTest(size=size, length=length):
                    rows = self.check.evaluate_rail(part, measurement, faces)
                    self.assertEqual(self.failures(rows), [])
                    self.assertEqual([r[0] for r in rows.rows if 'mass' in r[1]], ['GAP'])
                    self.assertTrue(self.failures(self.check.evaluate_rail(part, measurement, faces[4:])))
                    self.assertTrue(self.failures(self.check.evaluate_rail(part, {}, [])))

    def test_every_block_has_a_row_for_every_printed_label(self):
        rail_labels = {'WR', 'WB', 'HR', 'D', 'h', 'd', 'P', 'E', 'rail_kg_m'}
        for code in all_block_codes():
            part = qw.parse(code)
            measurement, faces, nipple = fake_block(part)
            with self.subTest(code=code):
                rows = self.check.evaluate_block(part, measurement, faces, nipple)
                self.assertEqual(self.failures(rows), [])
                names = [r[1] for r in rows.rows]
                for label, value in part.spec.items():
                    if label in rail_labels or value == '-':
                        continue
                    wanted = {'M': 'M nominal', 'L': 'L', 'B': 'B row', 'C': 'C column'}.get(label, label)
                    if label == 'L' and '+' in code:
                        wanted = 'L'
                    self.assertTrue(any(n == wanted or n.startswith(wanted + ' ') for n in names),
                                    (label, names))
                conflicts = {r[1] for r in rows.rows if r[0] == 'CONFLICT'}
                expected = set()
                self.assertEqual(conflicts, expected)

    def test_block_defects_fail(self):
        for code in ('QWH27CAZAC', 'QWW35CCZAC'):
            part = qw.parse(code)
            measurement, faces, nipple = fake_block(part)
            evaluate = self.check.evaluate_block
            with self.subTest(code=code):
                for index, face in enumerate(faces):
                    if 'cylinder' in face and face['cylinder']['axis'][2] and \
                            face['cylinder']['radius'] * 2 == float(part.spec['M'].split('x')[0][1:]):
                        rows = evaluate(part, measurement, faces[:index] + faces[index + 1:], nipple)
                        self.assertIn('nominal mounting hole count', self.failures(rows))
                        break
                self.assertIn('G', self.failures(evaluate(part, measurement, faces, None)))
                # a square block shows L1 at its groove walls, a flange block at the side faces of the wide flange
                axis = 0 if part.model.startswith('QWW') else 1
                walls = [f for f in faces if abs(f.get('plane_normal', [0, 0, 0])[axis]) < .5]
                self.assertIn('L1', self.failures(evaluate(part, measurement, walls, nipple)))
                moved = copy.deepcopy(faces)
                for face in moved:
                    if 'cylinder' in face and face['cylinder']['axis'][0]:
                        face['cylinder']['origin'][2] -= 1
                self.assertIn('H3 end 1', self.failures(evaluate(part, measurement, moved, nipple)))
                self.assertTrue(self.failures(evaluate(part, {}, [], None)))

    def test_top_port_defects_do_not_change_side_screw_measurements(self):
        part = qw.parse('QWW35CCZAC')
        measurement, faces, nipple = fake_block(part)
        ports = [f for f in faces if tuple(f.get('cylinder', {}).get('axis', ())) == (0, 0, 1)
                 and f['cylinder']['origin'][0] == 0
                 and abs(f['cylinder']['origin'][1] - part.block_length / 2) > float(part.spec['L1']) / 2]
        self.assertEqual(len(ports), 2)
        for port in ports:
            port['cylinder']['origin'][1] += .1
        failures = self.failures(self.check.evaluate_block(part, measurement, faces, nipple))
        self.assertIn('K1 end 1', failures)
        self.assertIn('K1 end 2', failures)
        self.assertNotIn('K2 end 1', failures)
        self.assertNotIn('H3 end 1', failures)
        missing = [f for f in faces if f is not ports[0]]
        self.assertIn('top port count', self.failures(
            self.check.evaluate_block(part, measurement, missing, nipple)))

    def test_side_screw_axes_must_be_at_opposite_ends(self):
        for code in all_block_codes():
            part = qw.parse(code)
            measurement, faces, nipple = fake_block(part)
            middle = part.block_length / 2
            moved = copy.deepcopy(faces)
            for face in moved:
                cylinder = face.get('cylinder')
                if cylinder and cylinder['axis'][0] and cylinder['origin'][1] < middle:
                    cylinder['origin'][1] = 2 * middle - cylinder['origin'][1]
                    # Distinct radii keep two axis representatives at one end;
                    # their absolute distances would satisfy the old check.
                    cylinder['radius'] += .1
            with self.subTest(code=code):
                failures = self.failures(self.check.evaluate_block(part, measurement, moved, nipple))
                self.assertIn('K2 end 1', failures)
                self.assertNotIn('side screw axis count', failures)

    def test_grease_fitting_integrity_for_every_block_and_protection(self):
        for code in all_block_codes():
            part = qw.parse(code)
            measurement, faces, nipple = fake_block(part)
            for defect, row in [('open', 'closed grease fitting'),
                                ('sideways', 'grease fitting center X'),
                                ('detached', 'grease fitting end contact')]:
                with self.subTest(code=code, defect=defect):
                    changed = copy.deepcopy(nipple)
                    if defect == 'open':
                        changed['closed'] = False
                    elif defect == 'sideways':
                        for end in ('min', 'max'):
                            changed['bbox'][end][0] += 1
                    else:
                        # Preserve G (the forward extent) and H2 while pulling
                        # the rear face away from its block attachment.
                        changed['bbox']['max'][1] -= 1
                    rows = self.check.evaluate_block(part, measurement, faces, changed)
                    self.assertIn(row, self.failures(rows))
                    self.assertNotIn('G', self.failures(rows))
                    self.assertNotIn('H2', self.failures(rows))
            with self.subTest(code=code, defect='missing'):
                rows = self.check.evaluate_block(part, measurement, faces, None)
                self.assertIn('closed grease fitting', self.failures(rows))

    def test_accessories_and_masses_are_cited_gaps_without_pass_credit(self):
        part = qw.parse('QWW27CCZAC')
        rows = self.check.evaluate_block(part, *fake_block(part))
        gaps = {r[1] for r in rows.rows if r[0] == 'GAP'}
        self.assertTrue({'N', 'block_kg', 'oring_do', 'oring_width', 'Tmax', 't1', 't2',
                         'maximum protection projection length'} <= gaps)
        self.assertTrue(all(r[5] for r in rows.rows if r[0] == 'GAP'))

    def test_installation_limits_are_cited_gaps_for_every_size(self):
        for size, spec in qw.MOUNTING.items():
            for code, labels in [(f'QWH{size}CAZAC', ('r2_max', 'E2')),
                                 (f'QWW{size}CCZAC', ('r2_max', 'E2'))]:
                part = qw.parse(code)
                rows = (self.check.evaluate_rail(part, *fake_rail(part)) if part.kind == 'rail'
                        else self.check.evaluate_block(part, *fake_block(part))).rows
                selected = [r for r in rows if r[1].startswith('support ')]
                with self.subTest(code=code):
                    self.assertEqual(len(selected), 2)
                    self.assertEqual({r[1] for r in selected}, {'support ' + k for k in labels})
                    for row in selected:
                        self.assertEqual(row[0], 'GAP')
                        self.assertEqual(row[2], spec[row[1].removeprefix('support ')])
                        self.assertEqual(row[5], 'S127 p.127')
                        self.assertIn('mating support', row[6])

    def test_assembly_components_overhang_and_counts(self):
        for size in qw.RAILS:
            for family, flange in [('H', 'A'), ('W', 'C')]:
                part = qw.parse(f'QW{family}{size}C{flange}3R1000ZAC')
                rail = fake_rail(dataclasses.replace(part, kind='rail'))
                blocks = [fake_block(dataclasses.replace(part, kind='block', length=0, count=0), y)
                          for y in part.block_starts()]
                with self.subTest(model=part.model):
                    rows = self.check.evaluate_assembly(part, rail, blocks)
                    self.assertEqual(self.failures(rows), [])
                    self.assertEqual(len([r for r in rows.rows if ': N ' in r[1]]), 6)
                    self.assertIn('assembly block count',
                                  self.failures(self.check.evaluate_assembly(part, rail, blocks[:2])))
                    shifted = copy.deepcopy(blocks)
                    for end in ('min', 'max'):
                        shifted[1][0]['bodies'][0]['bbox'][end][0] += 1
                    self.assertIn('block 2: N left',
                                  self.failures(self.check.evaluate_assembly(part, rail, shifted)))

    def test_assembly_heights_use_measured_rail_base_for_every_size(self):
        for model in {r['model'] for r in qw.DIMENSIONS}:
            part = qw.parse(model + '1R1000ZAC')
            rail = fake_rail(dataclasses.replace(part, kind='rail'))
            block = fake_block(dataclasses.replace(part, kind='block'), part.block_starts()[0])
            for missing in (False, True):
                changed = copy.deepcopy(rail)
                if missing:
                    changed[0]['bodies'] = []
                else:
                    # Preserve the rail height while changing the assembly's
                    # measured base. Absolute block heights still match.
                    for end in ('min', 'max'):
                        changed[0]['bodies'][0]['bbox'][end][2] += 1
                with self.subTest(model=model, missing=missing):
                    failures = self.failures(self.check.evaluate_assembly(part, changed, [block]))
                    self.assertIn('block 1: H above rail base', failures)
                    self.assertIn('block 1: H1 above rail base', failures)
                    self.assertNotIn('block 1: H', failures)
                    self.assertNotIn('block 1: H1', failures)

    def test_assembly_rejects_overlapping_or_reversed_pattern_copies(self):
        for model in {r['model'] for r in qw.DIMENSIONS}:
            part = qw.parse(model + '3R1000ZAC')
            rail = fake_rail(dataclasses.replace(part, kind='rail'))
            block = dataclasses.replace(part, kind='block', length=0, count=0)
            positions = part.block_starts()
            for starts in [(positions[0], positions[0], positions[2]),
                           (positions[1], positions[0], positions[2])]:
                with self.subTest(model=model, starts=starts):
                    blocks = [fake_block(block, y) for y in starts]
                    failures = self.failures(self.check.evaluate_assembly(part, rail, blocks))
                    self.assertIn('block 2: separate from previous block', failures)

    def test_every_printed_dimension_has_a_spec_row_for_every_model(self):
        # Audit row coverage from the independently transcribed source, including
        # conflicts and mass gaps. Synthetic faces exercise row emission only;
        # they do not establish that the SolidCraft recipe passes these checks.
        for model in {r['model'] for r in qw.DIMENSIONS}:
            part = qw.parse(model + '1R1000ZAC')
            rail = fake_rail(dataclasses.replace(part, kind='rail'))
            block = fake_block(dataclasses.replace(part, kind='block'), part.block_starts()[0])
            rows = self.check.evaluate_assembly(part, rail, [block]).rows
            labels = {r[1].split(': ', 1)[-1].split()[0] for r in rows}
            if any(r[1] == 'rail: rail mass kg/m' for r in rows):
                labels.add('rail_kg_m')
            for spec in qw.DIMENSIONS:
                if spec['model'] != model or spec['value'] == '-':
                    continue
                with self.subTest(model=model, dimension=spec['label']):
                    self.assertIn(spec['label'], labels)
            self.assertTrue(all(r[0] == 'GAP' for r in rows if 'mass kg/m' in r[1] or 'block_kg' in r[1]))

    def test_check_reads_bodies_by_the_names_the_pattern_gives(self):
        part = qw.parse('QWH17CA2R310ZAC')
        self.assertEqual(self.check.body_names(part), [('Block', 'Nipple'), ('Block (2)', 'Nipple (2)')])
        rail_measure, rail_faces = fake_rail(dataclasses.replace(part, kind='rail'))
        bodies = [dict(rail_measure['bodies'][0], name='Rail')]
        replies, edges = [{'faces': rail_faces}], []
        for (block, nipple), y in zip(self.check.body_names(part), part.block_starts()):
            measurement, faces, fitting = fake_block(dataclasses.replace(part, kind='block', length=0, count=0), y)
            bodies += [dict(measurement['bodies'][0], name=block), dict(fitting, name=nipple)]
            # SolidCraft reports no bounding box for a face; the side step comes from the edges.
            replies.append({'faces': [{k: v for k, v in f.items() if k != 'bbox'} for f in faces]})
            edges.append({'edges': side_edges(faces)})
        original = self.check.run_measure
        self.check.run_measure = lambda *args: [{'bodies': bodies}] + replies + edges
        try:
            self.assertEqual(self.failures(self.check.check(part, 'design', 'out')), [])
            for edge in edges[0]['edges']:
                for key in ('start', 'mid', 'end'):
                    edge[key] = [edge[key][0], edge[key][1], edge[key][2] + (.2 if edge[key][2] < 13 else 0)]
            self.assertEqual(set(self.failures(self.check.check(part, 'design', 'out'))),
                             {'block 1: ' + LEFT_ROW, 'block 1: ' + RIGHT_ROW})
            edges[0]['edges'] = []
            self.assertEqual(set(self.failures(self.check.check(part, 'design', 'out'))),
                             {'block 1: ' + LEFT_ROW, 'block 1: ' + RIGHT_ROW})
        finally:
            self.check.run_measure = original

    def test_unsupported_requests_refuse_before_measurement(self):
        for code in ('QWH17CAEZAC', 'QWH17CA1T310ZAC', 'QWH17CA1R310EZAC'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'p.120'):
                self.check.check(qw.recognize(code), 'design', 'out')


class QWProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import types
        cls.package = '_qw_proof_tests'
        package = types.ModuleType(cls.package)
        package.__path__ = [str(ROOT / 'vendors/hiwin/qw/guideway/src')]
        sys.modules[cls.package] = package
        sys.modules[cls.package + '.catalogue'] = qw
        spec = importlib.util.spec_from_file_location(
            cls.package + '.proof', Path(package.__path__[0]) / 'proof.py')
        cls.proof = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.proof)

    @classmethod
    def tearDownClass(cls):
        for name in list(sys.modules):
            if name == cls.package or name.startswith(cls.package + '.'):
                del sys.modules[name]

    def test_every_size_uses_printed_scales_and_an_existing_end_face(self):
        self.assertEqual(set(self.proof.DRAWINGS), {r['model'] for r in qw.DIMENSIONS})
        for model in self.proof.DRAWINGS:
            code = model + '1R1000ZAC'
            d = self.proof.drawing(code)
            spec = qw.parse(code).spec
            self.assertEqual(d['size_mm'], (float(spec['W']), float(spec['H'])))
            self.assertEqual(d['page'], 131 if model.startswith('QWH') else 132)
            self.assertEqual((d['plane'], d['stroke_pt']), ('y', .41))
            self.assertEqual(d['origin_mm'], (0, float(spec['H'])/2))
            self.assertAlmostEqual(d['at'], qw.parse(code).block_starts()[0])

    def test_codes_include_a_provable_standard_assembly_for_every_model(self):
        covered = set()
        for line in (ROOT / 'vendors/hiwin/qw/guideway/codes.txt').read_text().splitlines():
            if not line or line.startswith(('#', '!')):
                continue
            part = qw.parse(line)
            if part.kind == 'assembly' and not part.options:
                self.proof.drawing(line)
                covered.add(part.model)
        self.assertEqual(covered, set(self.proof.DRAWINGS))

    def test_import_with_pypdf_unavailable(self):
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location(
            self.package + '.proof_without_pdf', ROOT / 'vendors/hiwin/qw/guideway/src/proof.py')
        with patch.dict(sys.modules, {'pypdf': None, 'pypdf.generic': None}):
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            self.assertEqual(module.drawing('QWH17CA1R1000ZAC')['plane'], 'y')

    def test_refuses_unlike_views_and_unsupported_variants(self):
        for code in ['QWR17R110C', 'QWH17CAZAC', 'QWH17CA1T1000ZAC', 'QWH17CAE1R1000ZAC',
                     'QWH17CA1R1000ZAC+DD']:
            with self.subTest(code=code), self.assertRaises(ValueError):
                self.proof.drawing(code)

    def test_end_view_axes_map_vectors_raster_and_envelope(self):
        # Unequal spans and a nonzero datum expose a swapped width/height.
        path = [['l', [(-30, 4), (30, 24)]]]
        result = self.proof.section_axes(dict(
            segments=path, all_paths_mm=[['S', .41, path]],
            clip_mm=[(-31, 3), (31, 25)], scale_x_vs_y=1.012))
        self.assertEqual(result['segments'], [['l', [(4, -30), (24, 30)]]])
        self.assertEqual(result['all_paths_mm'][0][2], result['segments'])
        self.assertEqual(result['raster_clip_mm'], [(-31, 3), (31, 25)])
        self.assertEqual(result['clip_mm'], [(3, -31), (25, 31)])
        a, b, c, d, e, f = result['raster_transform']
        x, z = 7, 19
        self.assertEqual((a*x+c*(-z)+e, b*x+d*(-z)+f), (z, -x))
        self.assertEqual(result['scale_x_vs_y'], 1.012)
        rows = self.proof.dimensions('QWH17CA1R1000ZAC',
                                     {'bbox': [4, 24, -30, 30]}, {})
        self.assertEqual(rows, [])  # First-body bounds are not assembly dimensions.

    def test_local_drawing_audit_covers_every_size_without_building(self):
        from unittest.mock import patch
        import subprocess
        reply = subprocess.CompletedProcess([], 0,
            '# 1.2345 pt/mm, x/y scale ratio 1.01234, line 0.332 mm; segments\n', '')
        with patch('subprocess.run', return_value=reply) as run:
            records = self.proof.audit_drawings(ROOT / '.codex-ref/pages')
        self.assertEqual([r['model'] for r in records], list(self.proof.DRAWINGS))
        for record, call in zip(records, run.call_args_list):
            command = call.args[0]
            self.assertEqual(command[1], 'strokes')
            self.assertEqual(command[3], '0')  # supplied PDFs contain one page
            self.assertIn(f"hiwin2024_p{record['page']}.pdf", command[2])
            self.assertIn('1.01234', record['scales'])
            self.assertTrue(call.kwargs['check'])
        with patch('subprocess.run', return_value=subprocess.CompletedProcess([], 0, '', '')):
            with self.assertRaises(ValueError):
                self.proof.audit_drawings(ROOT / '.codex-ref/pages')
        with patch('subprocess.run', side_effect=subprocess.CalledProcessError(1, ['strokes'])):
            with self.assertRaises(subprocess.CalledProcessError):
                self.proof.audit_drawings(ROOT / '.codex-ref/pages')

    def test_component_sections_select_every_body_at_measured_end(self):
        from unittest.mock import patch
        for model in self.proof.DRAWINGS:
            for code, names in [(model + 'Z0H', ['Block']),
                                (model + '3R1000ZAC', ['Rail', 'Block', 'Block (2)', 'Block (3)'])]:
                bodies = [dict(name=name, closed=True,
                               bbox=dict(min=[-10, 7+i*100, 0], max=[10, 40+i*100, 17]))
                          for i, name in enumerate(names)]
                replies = [dict(bodies=list(reversed(bodies)))] + [dict(edges=[name]) for name in names]
                with patch('runtime.check.run_measure', return_value=replies) as run, \
                     patch('runtime.proof.section.properties', return_value={'area': 1}) as section:
                    records = self.proof.component_sections(code, 'host.sc', 'out')
                self.assertEqual([r['body'] for r in records], names)
                self.assertEqual([r['at'] for r in records], [7+i*100 for i in range(len(names))])
                self.assertEqual([c.args for c in section.call_args_list],
                                 [(dict(edges=[name]), 'y', 7+i*100) for i, name in enumerate(names)])
                self.assertEqual([c['params']['body'] for c in run.call_args.args[1][1:]], names)
                self.assertTrue(all(r['status'] == 'diagnostic' for r in records))

    def test_component_sections_refuse_missing_or_invalid_measurements(self):
        from unittest.mock import patch
        for reply in [[], [{}, {}], [dict(bodies=[dict(name='Rail', closed=False)]), {}],
                      [dict(bodies=[dict(name='Rail', closed=True,
                                       bbox=dict(min=[0, 0, 0], max=[1, float('nan'), 1]))]), {}]]:
            with patch('runtime.check.run_measure', return_value=reply):
                with self.assertRaises(ValueError):
                    self.proof.component_sections('QWH17CA1R1000ZAC', 'host.sc', 'out')

    @patch.dict(sys.modules, {
        "pypdf": types.SimpleNamespace(PdfReader=None),
        "pypdf.generic": types.SimpleNamespace(ContentStream=None),
    })
    def test_local_end_view_projects_measured_components_without_merging(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from runtime.proof.section import Edge
        loop = [Edge((0, 0), (1, 0)), Edge((1, 0), (1, 1)),
                Edge((1, 1), (0, 1)), Edge((0, 1), (0, 0))]
        records = [dict(body=name, at=at, properties={'loops': [loop]})
                   for name, at in [('Block (2)', 400), ('Rail', 0), ('Block', 30)]]
        vector = dict(clip_mm=[(-1, -1), (2, 2)], stroke_mm=.2,
                      segments=[['l', [(0, 0), (1, 1)]]])
        with TemporaryDirectory() as out, \
             patch.object(self.proof, 'component_sections', return_value=records), \
             patch.object(self.proof, 'outline', return_value=vector):
            path = self.proof.write_end_view('QWH17CA2R1000ZAC', 'host.sc', out, 'source.pdf')
            svg = path.read_text()
            self.assertEqual(svg.count('stroke="#d23"'), 1)
            self.assertEqual(svg.count('stroke="#26b"'), 1)
            self.assertIn('not a common section', svg)
            self.assertIn('1.000000,-1.000000', svg)
            with patch.object(self.proof, 'component_sections', return_value=records[:1]):
                with self.assertRaises(ValueError):
                    self.proof.write_end_view('QWH17CA2R1000ZAC', 'host.sc', out, 'source.pdf')
            with self.assertRaises(ValueError):
                self.proof.write_end_view('QWH17CAZ0H', 'host.sc', out, 'source.pdf')

    def test_notes_disclose_scale_uncertainty_and_gaps(self):
        notes = ' '.join(self.proof.notes('QWH17CA1R1000ZAC', {},
                         {'scale_x_vs_y': 1.012345, 'stroke_mm': .2}))
        self.assertIn('1.012345', notes)
        self.assertIn('+/-0.100000 mm', notes)
        self.assertIn('not an independent confirmation', notes)
        with self.assertRaisesRegex(ValueError, 'closed Rail'):
            self.proof.independent('QWH17CA1R1000ZAC', {}, {})

    def test_independent_envelope_uses_named_bodies_and_refuses_bad_bounds(self):
        from copy import deepcopy
        code = 'QWH17CA2R1000ZAC'
        bodies = [dict(name=name, closed=True, bbox=dict(min=lo, max=hi))
                  for name, lo, hi in [
                      ('Block (2)', [-30, 500, 4], [30, 600, 24]),
                      ('Rail', [-8.5, 0, 0], [8.5, 1000, 15]),
                      ('Block', [-30, 100, 4], [30, 200, 24])]]
        build = dict(measure=dict(bodies=bodies))
        rows = self.proof.independent(code, {'bbox': [0, 1, 0, 1]}, build)
        self.assertEqual({r['item']: r['ours'] for r in rows}, {'W, mm': 60, 'H, mm': 24})
        for index in range(3):
            for bad in [None, [0, 0], [0, float('nan'), 0], [100, 100, 100]]:
                broken = deepcopy(build)
                broken['measure']['bodies'][index]['bbox']['min'] = bad
                with self.assertRaisesRegex(ValueError, 'finite solid bounds'):
                    self.proof.independent(code, {}, broken)
        for invalid in [bodies[:2], bodies + [bodies[1]]]:
            with self.assertRaisesRegex(ValueError, 'expected one closed'):
                self.proof.independent(code, {}, dict(measure=dict(bodies=invalid)))


class QWDesignTableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location(
            'qw_design_tables', ROOT / 'vendors/hiwin/qw/guideway/src/tables.py')
        cls.compiler = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.compiler)

    def test_committed_tables_are_exact_compiler_output(self):
        import csv
        for design in self.compiler.DESIGNS:
            base = ROOT / 'vendors/hiwin/qw/guideway/parametric' / design / 'tables'
            expected = self.compiler.tables(design)
            self.assertEqual({p.name for p in base.glob('*.csv')}, set(expected))
            for name, rows in expected.items():
                with self.subTest(design=design, table=name), (base / name).open(newline='') as stream:
                    self.assertEqual(list(csv.reader(stream)), rows)
                keys = [r[0] for r in rows[1:]]
                self.assertEqual(len(keys), len(set(keys)))
                self.assertTrue(all(len(str(cell)) <= 512 for row in rows for cell in row))

    def test_all_printed_values_and_citations_survive_pivot(self):
        result = self.compiler.tables('qw-assembly')
        blocks = {r[0]: dict(zip(result['blocks.csv'][0], r)) for r in result['blocks.csv'][1:]}
        rails = {r[0]: dict(zip(result['rails.csv'][0], r)) for r in result['rails.csv'][1:]}
        self.assertEqual(len(blocks), 8)
        self.assertEqual(len(rails), 4)
        for row in qw.DIMENSIONS:
            if row['label'] in self.compiler.BLOCK_LABELS:
                actual = blocks[row['model']]
                column = self.compiler.BLOCK_LABELS[row['label']]
                self.assertEqual((actual[column], actual['source'], actual['page']),
                                 (row['value'], row['source'], row['page']))
            else:
                actual = rails[row['model'][3:5]]
                self.assertEqual(actual[self.compiler.RAIL_LABELS[row['label']]], row['value'])
                self.assertIn((row['source'], row['page']),
                              [(actual['source'], actual['page']),
                               (actual['alternate_source'], actual['alternate_page'])])
        self.assertEqual(blocks['QWH17CA']['end_offset_k1'], '-')
        self.assertEqual(blocks['QWH17CA']['flange_step_t1'], 'NONE')
        self.assertEqual(blocks['QWH17CA']['mount_depth'], '5')
        self.assertEqual(blocks['QWW17CC']['mount_depth'], 'NONE')
        self.assertTrue(all(r['status'] == 'needs_review' for r in blocks.values()))

    def test_invalid_inputs_fail_instead_of_silently_picking_a_value(self):
        from copy import deepcopy
        original = self.compiler.read('dimensions.csv')
        cases = [original + [original[0]], original[1:]]
        for field, value in [('source', ''), ('page', ''), ('label', 'invented')]:
            rows = deepcopy(original)
            rows[0][field] = value
            cases.append(rows)
        rows = deepcopy(original)
        next(r for r in rows if r['model'] == 'QWW17CC' and r['label'] == 'WR')['value'] = '999'
        cases.append(rows)
        for rows in cases:
            with self.assertRaises(ValueError):
                self.compiler.compile_tables(rows, self.compiler.read('rails.csv'),
                                             self.compiler.read('block-patterns.csv'))
        with self.assertRaises(ValueError):
            self.compiler.tables('unknown')


class MatchedRailNumerals(unittest.TestCase):
    def test_no_maximum_is_printed(self):
        """p.120 note 1: a Roman numeral counts the rails on one axis; the template lists the same numerals."""
        design = tomllib.loads((ROOT/'vendors/hiwin/qw/guideway/parametric/qw-assembly/generator.toml').read_text())
        listed = design['parameters']['axis']['values']
        self.assertEqual(len(listed), 38)
        for numeral in listed:
            qw.parse('QWH17CA1R960ZAC'+numeral)
        for numeral in ('I', 'IIII', 'VX', 'XXXX', 'L'):
            self.assertNotIn(numeral, listed)
            with self.subTest(numeral=numeral), self.assertRaises(ValueError):
                qw.parse('QWH17CA1R960ZAC'+numeral)


if __name__ == '__main__':
    unittest.main()

"""MISUMI rotary shafts with one stepped end: the printed values, the check on the recipe's own shape, and the two code readers."""
import csv
import json
import math
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.sfrhp.stepped-rotary-shaft'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/sfrhp-shaft'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['sfrhp-shaft']
RECIPE = json.loads((PKG / 'sfrhp-shaft.recipe.json').read_text())['commands']

# 2019 US p.870 and p.871, typed from the page. D: (smallest L, largest L, smallest P, largest Y).
COLD = {6: (15, 498, 3, 500), 8: (15, 498, 3, 500), 10: (15, 798, 3, 800), 12: (15, 898, 3, 900), 15: (15, 998, 4, 1000),
        20: (24, 998, 5, 1000), 25: (24, 998, 8, 1000), 30: (24, 998, 8, 1000), 35: (40, 998, 16, 1000)}
H7 = {**COLD, 12: (15, 898, 3, 1000), 17: (24, 998, 5, 1000), 40: (40, 998, 16, 1000), 50: (40, 998, 16, 1000)}
G6 = {**H7, 12: (15, 898, 3, 900), 13: (15, 898, 4, 900), 16: (15, 998, 4, 1000), 18: (24, 998, 5, 1000), 22: (24, 998, 6, 1000)}
WRENCH = {6: (5, 8), 8: (7, 8), 10: (8, 8), 12: (10, 10), 13: (10, 10), 15: (13, 10), 16: (13, 10), 17: (14, 10), 18: (14, 10), 20: (17, 10),
          22: (17, 10), 25: (22, 10), 30: (27, 15), 35: (30, 15), 40: (36, 20), 50: (41, 20)}
SLIT = {6: (5, 4), 8: (7, 4), 10: (8, 5), 12: (10, 5)}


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


def values(code):
    """Every number of the recipe with the row and the parameters the code reader gives."""
    reply = READER.parse(code)[0]
    found = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    row = next(c['params'] for c in RECIPE if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    found.update({k.removeprefix('param:'): v for k, v in row['values'].items()})
    found.update({k: v for k, v in reply['parameters'].items() if k in found})
    return {k: float(v) for k, v in found.items()}


def sketches(numbers):
    """The points of every sketch of the recipe, in millimeters."""
    out, name = {}, None
    at = lambda v: float(v) if not isinstance(v, str) else eval(v, {'__builtins__': {}}, numbers)
    for c in RECIPE:
        p = c['params']
        if c['command'] == 'sketch.create':
            name = p['name']
        elif c['command'] == 'sketch.line':
            out[name] = [(at(x), at(y)) for x, y in p['points']]
        elif c['command'] == 'sketch.arc.three_point':
            out['arc'] = [(at(x), at(y)) for x, y in (p['start'], p['through'], p['end'])]
    return out


def circle(x, r):
    return {'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]}


def plane(axis, centroid):
    return {'surface_type': 'plane', 'plane_normal': [1.0 if i == axis else 0.0 for i in range(3)], 'centroid': centroid}


def cut_groove(profile, section):
    (a, root), (b, _) = section[0], section[1]

    def radius(x):
        for (x0, r0), (x1, r1) in zip(profile, profile[1:]):
            if x0 < x <= x1:
                return r0 + (r1 - r0) * (x - x0) / (x1 - x0)
    keep = [q for q in profile if not a < q[0] <= b or q[1] <= root]
    points = [(a, radius(a)), (a, root), (b, root)]
    if b < profile[-1][0]:
        points.append((b, radius(b)))
    return sorted((q for q in keep if q[0] <= a), key=lambda q: q[0]) + points + [q for q in keep if q[0] > b]


def measured(numbers, mirror=False):
    """What inspect.measure, model.faces and model.edges give for the recipe's shape: its circles, flat faces and corner round."""
    drawn = sketches(numbers)
    line, arc = drawn['ShaftProfile'], drawn['arc']
    outline = line[6:] + arc[2:] + line[1:5]              # along the shaft: step end, corner, shoulder, plain end; without the axis points
    outline = [q for q in outline if q[1] > 0]
    end, big = line[4][0], numbers['shank_d'] / 2
    if numbers['groove_on']:
        outline = cut_groove(outline, drawn['GrooveSection'])
    edges = [circle(x, r) for x, r in outline]
    walls = {x0 for (x0, r0), (x1, r1) in zip(outline, outline[1:]) if abs(x0 - x1) < 1e-9 and abs(r0 - r1) > 1e-9} | {0.0, end}
    (x0, r0), (xm, rm), (x1, r1) = arc
    faces = [{'surface_type': 'torus', 'torus': {'major': r1, 'minor': x1 - x0, 'center': [x0, 0, 0]}}]
    if numbers['flats_on']:
        for name in ('UpperFlatSection', 'LowerFlatSection'):
            (a, y), (b, _) = drawn[name][:2]
            z = math.sqrt(big ** 2 - y ** 2)
            faces.append(plane(1, [(a + b) / 2, y, 0]))
            walls |= {a, b}
            edges += [{'start': [a, y, s * z], 'mid': [(a + b) / 2, y, s * z], 'end': [b, y, s * z]} for s in (1, -1)]
    faces += [plane(0, [x, 0, 0]) for x in walls]
    result = [{'bodies': [{'closed': True, 'bbox': {'min': [0, -big, -big], 'max': [end, big, big]}}]}, faces, edges]
    if mirror:
        turn = lambda q: [end - q[0], q[1], q[2]]
        for face in faces:
            if 'torus' in face:
                face['torus']['center'] = turn(face['torus']['center'])
            else:
                face['centroid'] = turn(face['centroid'])
        for edge in edges:
            edge.update({k: turn(q) for k, q in edge.items()})
    return result


def results(code, mirror=False, **changes):
    rows = checker.evaluate(GEN.parse(code), *measured({**values(code), **changes}, mirror))
    return {r[1]: r[0] for r in rows.rows}


def failed(code, mirror=False, **changes):
    return {name for name, ok in results(code, mirror, **changes).items() if not ok}


class Printed(unittest.TestCase):
    def test_ordering_tables(self):
        want = {f'{t}-{d}': v for t, rows in (('h9', COLD), ('h7', H7), ('g6', G6)) for d, v in rows.items()}
        self.assertEqual({k: (r['l_min'], r['l_max'], r['p_min'], r['y_max']) for k, r in cat.SIZES.items()}, want)
        self.assertEqual(len(want), 37)

    def test_types(self):
        starred = {15, 20, 25, 30, 35, 40, 50}
        for typ, kind in cat.TYPES.items():
            stem = 'HFRP' if typ == 'HFRP' else typ[typ.index('SFR', 1 if typ.startswith('SS') else 0):]
            d_class, p_class, sizes = {'SFRMHP': ('h9', 'h7', COLD), 'SFRMGP': ('h9', 'g6', COLD), 'SFRHP': ('h7', 'h7', H7),
                                       'SFRP': ('g6', 'g6', G6), 'HFRP': ('g6', 'g6', starred)}[stem]
            out = {6} if typ.startswith('SSFRM') else {13, 16, 18, 22} if typ == 'SSFRP' else set()
            self.assertEqual((kind['d_class'], kind['p_class']), (d_class, p_class), typ)
            self.assertEqual([int(d) for d in cat.listed(typ)], sorted(set(sizes) - out), typ)
        self.assertEqual(len(cat.TYPES), 17)

    def test_alteration_tables(self):
        self.assertEqual({r['D']: (r['W'], r['l2']) for r in cat.FLATS.values()}, WRENCH)
        self.assertEqual({r['D']: (r['d'], r['l1']) for r in cat.GROOVES.values()}, SLIT)

    def test_limits_and_length_tolerances(self):
        self.assertEqual([cat.fit(v, 'g6')[1:] for v in (3, 4, 6, 7, 10, 18, 30, 50)],
                         [(-.002, -.008), (-.004, -.012), (-.004, -.012), (-.005, -.014), (-.005, -.014), (-.006, -.017), (-.007, -.02), (-.009, -.025)])
        self.assertEqual([cat.fit(v, 'h9')[2] for v in (3, 6, 10, 18, 30, 50)], [-.025, -.03, -.036, -.043, -.052, -.062])
        self.assertEqual([cat.fit(v, 'h7')[2] for v in (3, 6, 10, 18, 30, 50)], [-.01, -.012, -.015, -.018, -.021, -.025])
        self.assertEqual([cat.length_tolerance(v) for v in (2, 2.1, 6, 30, 30.1, 120, 400, 800, 800.1)], [None, .1, .1, .2, .3, .3, .5, .8, None])


class Shape(unittest.TestCase):
    def test_recipe_rows(self):
        rows = {c['params']['name']: c['params']['values'] for c in RECIPE if c['command'] == 'config.row'}
        want = {}
        for d in sorted(G6):
            want[str(d)] = {'param:shank_d': str(d), 'param:flats_w': str(WRENCH[d][0]), 'param:flats_l': str(WRENCH[d][1])}
            if d in SLIT:
                want[str(d)].update({'param:groove_d': str(SLIT[d][0]), 'param:groove_l': str(SLIT[d][1])})
        self.assertEqual(rows, want)

    def test_cuts_are_off_without_their_alteration(self):
        rules = next(c['params']['rules'] for c in RECIPE if c['command'] == 'config.rule')
        switch = {r['effect']['feature']: r['condition']['parameter'] for r in rules if not r['effect']['value']}
        self.assertEqual(switch, {'SlitCamGroove': 'groove_on', 'UpperWrenchFlat': 'flats_on', 'LowerWrenchFlat': 'flats_on'})
        for code, on in (('SFRP12-60-F10-P8', (0, 0)), ('SFRP12-60-F10-P8-LKC', (0, 0)), ('SFRP12-60-F10-P8-UC9', (1, 0)), ('SFRP12-60-F10-P8-SC9', (0, 1))):
            given = READER.parse(code)[0]['parameters']
            self.assertEqual((given['groove_on'], given['flats_on']), on, code)

    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code), set())

    def test_the_profile_is_closed_and_the_corner_round_is_hollow(self):
        drawn = sketches(values('SFRHP25-200-F25-P15'))
        line, (start, middle, end) = drawn['ShaftProfile'], drawn['arc']
        self.assertEqual((line[-1], line[0]), (start, end))
        center = (start[0], end[1])
        for q in (start, middle, end):
            self.assertAlmostEqual(math.dist(q, center), .2)
        self.assertGreater(middle[0], start[0])
        self.assertLess(middle[1], end[1])

    def test_swapped_letters_fail(self):
        code = 'SFRHP25-200-F25-P15'
        self.assertTrue({'F step length, start end face to the shoulder', 'L thick part, shoulder to the far end face'}
                        <= failed(code, length=25, step_l=200))
        self.assertIn('P diameter, start side of the shoulder', failed(code, step_d=14))
        self.assertIn('D diameter, far side of the shoulder', failed(code, shank_d=26))
        self.assertIn('L thick part, shoulder to the far end face', failed(code, length=175))      # L read as the overall length
        self.assertIn('F step length, start end face to the shoulder', failed(code, step_l=24.9))

    def test_the_mirror_image_fails(self):
        for code in ('SFRHP25-200-F25-P15', 'SFRHP12-40-F20-P10-UC10', 'SFRP20-40-F20-P19-SC5'):
            self.assertIn('F step length, start end face to the shoulder', failed(code, mirror=True), code)

    def test_edges_and_corner(self):
        code = 'SFRHP25-200-F25-P15'
        self.assertEqual(failed(code, round_r=.3), {'R corner radius between P and the shoulder', 'R corner, axial leg on P', 'R corner, radial leg on the shoulder'})
        self.assertEqual(failed(code, chamfer_step=.2), {'C chamfer at the shoulder, radial leg', 'C chamfer at the shoulder, axial leg'})
        self.assertEqual(len(failed(code, chamfer=.4)), 4)                 # both legs at the step end and at the far end

    def test_the_small_shoulder_chamfer(self):
        for p, drawn, small in ((9, .2, True), (8, .2, True), (7, .5, False)):
            code = f'SFRP10-60-F12-P{p}'
            self.assertEqual(READER.parse(code)[0]['parameters']['chamfer_step'], drawn)
            self.assertEqual(GEN.parse(code).small_step, small)
        self.assertEqual(failed('SFRP10-60-F12-P8', chamfer_step=.1), set())       # printed "0.2 or less"
        self.assertEqual(len(failed('SFRP10-60-F12-P8', chamfer_step=.25)), 2)
        self.assertTrue(failed('SFRP10-60-F12-P8', chamfer_step=0))

    def test_groove_and_flats_are_measured_from_the_shoulder(self):
        slit, wrench = 'SFRHP12-60-F20-P10-UC10', 'SFRHP12-60-F20-P10-SC10'
        self.assertEqual(failed(slit, groove_at=11), {'UC distance, shoulder to the near groove wall'})
        self.assertEqual(failed(slit, groove_at=10), set())
        self.assertIn('UC distance, shoulder to the near groove wall', failed(slit, groove_at=60 - 10 - 5))        # counted from the plain end
        self.assertEqual(failed(slit, groove_l=4), {'l1 groove width'})
        self.assertEqual(failed(slit, groove_d=9), {'d groove root diameter'})
        self.assertEqual(failed(wrench, flats_at=40), {'SC distance, shoulder to the lower flat', 'SC distance, shoulder to the upper flat'})
        self.assertEqual(len(failed(wrench, flats_l=9)), 2)
        self.assertEqual(len(failed(wrench, flats_w=11)), 3)

    def test_the_seam_line_of_a_step_at_the_height_of_a_flat_is_no_flat(self):
        code = 'NSFRP8-25-F6-P7-SC3'            # P 7 = W 7: the outer line of the step lies in the plane of the upper flat
        measurement, faces, edges = measured(values(code))
        edges.append({'start': [.5, 3.5, 0.0], 'mid': [3.0, 3.5, 0.0], 'end': [5.8, 3.5, 0.0]})
        rows = checker.evaluate(GEN.parse(code), measurement, faces, edges).rows
        self.assertEqual([r[1] for r in rows if not r[0]], [])

    def test_a_cut_that_is_missing_or_not_ordered_fails(self):
        self.assertTrue(failed('SFRHP12-60-F20-P10-UC10', groove_on=0))
        self.assertTrue(failed('SFRHP12-60-F20-P10-SC10', flats_on=0))
        self.assertEqual(failed('SFRHP12-60-F20-P10', groove_on=1), {'no groove or other wall on D'})
        self.assertIn('no flats along the shaft', failed('SFRHP12-60-F20-P10', flats_on=1))

    def test_stated_values_are_never_a_pass(self):
        found = results('SFRP20-998-F2-P5')
        for name in ('D limits', 'P limits', 'L tolerance', 'surface roughness, circularity, straightness'):
            self.assertEqual(found[name], 'GAP')
        self.assertEqual(results('SFRHP10-40-F8.5-P7-UC35')['C chamfer on the far end'], 'GAP')


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def refused(self, code, message):
        self.assertEqual(self.same(code), (None, message))

    def test_printed_examples(self):
        for code in ('SFRMHP30-250-F30-P10', 'SFRHP25-200-F25-P15'):
            self.assertEqual(self.same(code), (code, None))
        self.assertIn('alteration SFC is printed but not modeled', self.same('SSFRMGP10-200-F10-P5-SFC10-SG10-AG90')[1])

    def test_one_spelling_per_part(self):
        for code in ('SFRHP25-200.0-F25.0-P15', 'sfrhp25-200-f25-p15', 'SFRHP-25-200-F25-P15', 'SFRHP 25-200-F25-P15'):
            self.assertEqual(self.same(code), ('SFRHP25-200-F25-P15', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 40)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.refused(code, message)

    def test_p_before_f_names_the_right_code(self):
        self.refused('SFRHP25-200-P15-F25-SC5', 'SFRHP25-200-P15-F25-SC5: did you mean SFRHP25-200-F25-P15-SC5?')
        self.refused('SFRHP25-200-P99-F25', '`SFRHP25-200-P99-F25` is not a MISUMI rotary shafts with one stepped end ordering code')

    def test_every_type_and_size_at_the_ends_of_its_ranges(self):
        for typ in cat.TYPES:
            table = {'h9': COLD, 'h7': H7, 'g6': G6}[cat.TYPES[typ]['size_table']]
            offered = {int(d) for d in cat.listed(typ)}
            for d in sorted(G6):
                if d not in offered:
                    self.assertIn('is not offered in', self.same(f'{typ}{d}-100-F10-P{d - 1}')[1])
                    continue
                low, high, p, most = table[d]
                for code, ok in ((f'{low}-F2-P{p}', 1), (f'{low - 1}.9-F2-P{p}', 0), (f'{high}-F2-P{p}', 1), (f'{high}.1-F2-P{p}', 0),
                                 (f'{low}-F{5 * p}-P{p}', 1), (f'{low}-F{5 * p}.1-P{p}', 0), (f'{low}-F2-P{p - 1}', 0), (f'{low}-F2-P{d - 1}', 1),
                                 (f'{low}-F2-P{d}', 0), (f'{high}-F{min(most - high, 5 * p)}-P{p}', 1), (f'{high}-F{most - high}.1-P{d - 1}', 0)):
                    got = self.same(f'{typ}{d}-{code}')
                    self.assertEqual(got[1] is None, bool(ok), f'{typ}{d}-{code}')

    def test_alterations_at_their_limits(self):
        for d, (_, wide) in WRENCH.items():
            low, _, p, _ = G6[d]
            for at, ok in ((0, 1), (1, 1), (low - wide, 1), (low - wide + 1, 0)):
                self.assertEqual(self.same(f'SFRP{d}-{low}-F5-P{p}-SC{at}')[1] is None, bool(ok), (d, at))
            for at, ok in ((0, 0), (1, 1), (low - SLIT.get(d, (0, 0))[1], 1), (low - SLIT.get(d, (0, 0))[1] + 1, 0)):
                self.assertEqual(self.same(f'SFRP{d}-{low}-F5-P{p}-UC{at}')[1] is None, bool(ok) and d in SLIT, (d, at))
            limit = 450 if d <= 22 else 600
            if G6[d][1] > limit:
                self.assertIsNone(self.same(f'SFRP{d}-{limit}-F5-P{p}-CKC')[1])
                self.assertIn('CKC is printed for L up to', self.same(f'SFRP{d}-{limit}.1-F5-P{p}-CKC')[1])
        self.assertIsNone(self.same('SFRP25-799.9-F5-P10-LKC')[1])
        for alt in ('LKC5', 'CKC1', 'UC', 'SC', 'SC05', 'SC1.5', 'UC10-SC20', 'SC-5', '10', 'SC5-'):
            self.assertIsNone(self.same(f'SFRP12-100-F5-P8-{alt}')[0], alt)

    def test_length_tolerance_property(self):
        for code, want in (('SFRP25-200-F5-P10', '+/-0.5 mm'), ('SFRP25-499.9-F5-P10-LKC', '+/-0.05 mm'), ('SFRP25-500-F5-P10-LKC', '+/-0.1 mm'),
                           ('SFRP25-800.1-F5-P10', 'none printed'), ('SFRP25-24-F5-P10-SC2', '+/-0.2 mm')):
            self.assertEqual(READER.parse(code)[0]['properties']['l_tolerance'], want, code)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(870)
        kinds = [*cat.TYPES, 'SFR', 'NHFRP', 'sfrhp']
        for _ in range(500):
            d = rng.choice(sorted(G6) + [7, 0, 100])
            code = (rng.choice(kinds) + rng.choice(['', '', '', '-', ' ', '--']) + str(d) + rng.choice(['-', '-', '-', ''])
                    + rng.choice(['40', '200', '200.5', '14.9', '998.1', '05', '5.', '1234567']) + rng.choice(['-', '-', '-', '']) + rng.choice(['F', 'F', 'P'])
                    + rng.choice(['2', '10', '10.5', '1.9', '80']) + rng.choice(['-', '-', '-', '']) + rng.choice(['P', 'P', 'F'])
                    + rng.choice(['3', '9', '16', str(max(d - 1, 0))]) + rng.choice(['', '', '-LKC', '-CKC', '-UC5', '-SC0', 'SC3', '-FC10-G3', '-XX', '-']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-PF0.7') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('SFRHP25-200-F25-P15', 'HFRP50-600-F20-P30-CKC', 'SSFRP6-20-F5-P3'):
            self.assertEqual(registry.find(code).id, ID)
        self.assertEqual(registry.find('SFR5-60').id, 'misumi.sfr.rotary-shaft')


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('sfrhp-shaft').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        names = [c['params']['name'] for c in RECIPE if c['command'] == 'parameters.add']
        self.assertNotIn('g', names)
        self.assertLessEqual(len(names), 64)

    def test_a_design_reads_back_as_its_code(self):
        for code in ('SFRHP25-200-F25-P15', 'SFRP12-100.5-F20.5-P8-UC10'):
            v = READER.parse(code)[0]['parameters']
            again = f"{v['part_type']}{v['d_code']}-{v['length_code']}-F{v['step_l_code']}-P{v['step_d_code']}"
            self.assertEqual(again + ('' if v['alt_code'] == 'NONE' else '-' + v['alt_code']), code)

    def test_proof_rows(self):
        proof = GEN.module('proof')
        self.assertTrue(proof.drawing('SFRHP25-200-F25-P15')['schematic'])
        build = {'properties': {'bodies': [{'bbox': {'min': [0, -12.5, -12.5], 'max': [225, 12.5, 12.5]}}]}}
        for row in proof.dimensions('SFRHP25-200-F25-P15', None, None, build):
            self.assertLessEqual(abs(row['ours'] - row['printed']), row['tol'], row['item'])


if __name__ == '__main__':
    unittest.main()

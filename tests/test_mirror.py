"""Every checker notices a mirrored part, and a part with a feature on both sides where the page shows one side.

A mirrored part has every dimension right. For each design that differs from its mirror image, one row of its checker must therefore tell
on which side a feature lies: it passes on the part as built and fails on the mirror image (tests/mirror.py, docs/review.md). The parts are
worked out from the recipes (tests/recipe_replies.py) or are recorded SolidCraft replies.
"""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from tests import ag_recipe_eval, recipe_mirror, recipe_replies
from tests.mirror import middle, mirrored, two_sided

FIXTURES = ROOT / 'tests/fixtures'
GENERATORS = {g.id: g for g in registry.generators()}

# design -> the planes through whose middle it differs from its mirror image, with the feature that differs, as python3 tests/recipe_mirror.py
# lists them. '' = it cannot be mirrored. A new design does not pass until it is listed here and, if it has a side, in SIDES below.
DESIGNS = {
    'hiwin/ag': dict.fromkeys(('ag-20h', 'ag-25c', 'ag-25h', 'ag-30c', 'ag-30h'), 'xyz'),       # nipples, end caps; section in z
    'hiwin/mg': {'mg-set': 'xz'},                                                               # nipple; section
    'ldo/mgn': {'ldo-mgn-set': 'z'},                                                            # section
    'misumi/bgb': {'block-double': 'z', 'block-single': 'xz', 'l-shape': 'xz'},                 # bearing seat; mounting face
    'misumi/brg': {'ball-bearing': '', 'flange-bearing': 'x'},                                  # flange
    'misumi/cb': {'bcb-screw': 'x', 'cb-screw': 'x', 'flat-screw': 'x'},                        # head and socket
    'misumi/gbn': {'gbn-2gt': ''},
    'misumi/gpa': {'gpa-pulley': ''},
    'misumi/hblcr': {'hblcr-bracket': 'xyz'},                                                   # access holes, screw holes
    'misumi/hblfs': {'hblfs-bracket': 'yz'},                                                    # base and upright, tabs
    'misumi/hfs': {'hfs-extrusion': '', 'hfs-other-shapes': 'yz'},                              # 30A20, R2020, 404020, 606030, E30300
    'misumi/hnt': {'hnst-stopper': '', 'hnt-nut': 'z', 'hnta-nut': 'z', 'hntasn8-nut': 'z', 'hntu-nut': 'xz', 'shnte-nut': 'z',
                   'shntu8-nut': 'xz'},                                                         # neck above the wings; hole off center
    'misumi/lb': {'compact': '', 'round_flange': 'x', 'short': '', 'square_flange': 'x', 'straight': ''},      # flange, counterbores
    'misumi/lbnr': {'flat-washer': '', 'hex-nut': '', 'shim-ring': ''},
    'misumi/lmu': {'linear-bushing': ''},
    'misumi/ofb': dict.fromkeys(('ofb-bronze-shoulder', 'ofb-bronze-straight', 'ofb-compact-2', 'ofb-compact-4', 'ofb-round-2', 'ofb-round-4',
                                 'ofb-square', 'ofb-straight'), 'x'),                           # flange, end treatment, inlet guide
    'misumi/sfa': {'both-ends-stepped': 'x', 'one-end-stepped': 'x', 'ring-groove': 'x', 'stepped-tapped-end': 'x'},    # ends, grooves
    'misumi/sfj': {'end-stepped-shaft': 'x', 'end-tapped-shaft': 'x', 'set-flat-shaft': 'xz', 'straight-shaft': '',
                   'two-set-flat-shaft': 'xz', 'wrench-shaft': 'x'},                            # ends, taps, flats
    'misumi/sfr': {'flat-shaft': 'xy', 'shaft': ''},                                            # set-screw flat
    'misumi/shf': dict.fromkeys(('shst-dowel', 'shst-standard', 'shst-wide', 'shst-wide-double', 'shwt-standard', 'shwt-wide',
                                 'shwt-wide-double'), 'yz'),                                    # clamp screw, slit; foot in z
    'misumi/sth': dict.fromkeys(('sth-round', 'sth-square', 'sth-thick-round', 'sth-thick-square'), 'xy'),     # flange, set screws
    'skf/ge': {'radial-bearing': ''},
}
# Families whose designs and rows are listed by their own tests.
ELSEWHERE = {'hiwin/crg', 'hiwin/eg', 'hiwin/hg', 'hiwin/qe', 'hiwin/qh', 'hiwin/qw', 'hiwin/rg', 'hiwin/we', 'misumi/scs'}

# design, plane, ordering code, the row that tells the side (its name, or how it starts).
SIDES = [
    ('mg-set', 'x', 'MGN15H1R200Z0C', 'Block 1 nipple join'),
    ('mg-set', 'z', 'MGN15H1R200Z0C', 'Block 1 H'),
    ('ldo-mgn-set', 'z', 'SLR9H-1R-450', 'Block 1 H'),
    ('block-double', 'z', 'BGBWT6206ZZ-100-80', 'D bearing seat: h above the mounting face'),
    ('block-single', 'x', 'BGBKB623ZZ-25', 'Bearing: place in its seat'),
    ('block-single', 'z', 'BGBKB623ZZ-25', 'D bearing seat: h above the mounting face'),
    ('l-shape', 'x', 'BGLK6203VV-30', 'T upright: front face at x = 0'),
    ('l-shape', 'z', 'BGLK6203VV-30', 'S foot thickness'),
    ('flange-bearing', 'x', 'FL682ZZ', 'C flange thickness'),
    ('cb-screw', 'x', 'CB5-10', 'seat face at x = 0'),
    ('bcb-screw', 'x', 'BCB5-15', 'seat face at x = 0'),
    ('flat-screw', 'x', 'FB5-20', 'hex socket in the head'),
    ('flat-screw', 'x', 'SFB4-10', 'hex socket in the head'),
    ('hblcr-bracket', 'x', 'HBLCR5-B', 'access holes'),
    ('hblcr-bracket', 'y', 'HBLCR5-B', 'screw holes'),
    ('hblcr-bracket', 'z', 'HBLCR5-B', 'access holes'),
    ('hblfs-bracket', 'y', 'HBLFS6', 'base hole from heel'),
    ('hblfs-bracket', 'z', 'HBLFS6', 'upright hole from heel'),
    ('hfs-other-shapes', 'y', 'HFSR5-2020-500', 'slot depth, slot 2 (outer face to floor)'),
    ('hfs-other-shapes', 'z', 'HFSR5-2020-500', 'slot depth (outer face to floor)'),
    ('hfs-other-shapes', 'y', 'HFS5-404020-100-LTP-RTP', 'bore O4.2 at (10, -10)'),
    ('hfs-other-shapes', 'z', 'HFS5-404020-100-LTP-RTP', 'bore O4.2 at (10, -10)'),
    ('hnt-nut', 'z', 'HNTT6-6', 'neck above the wings'),
    ('hnta-nut', 'z', 'HNTA8-8', 'neck above the wings'),
    ('hntasn8-nut', 'z', 'HNTASN8-8', 'neck above the wings'),
    ('hntu-nut', 'x', 'HNTU6-6', 'hole center 0'),
    ('hntu-nut', 'z', 'HNTU6-6', 'neck above the wings'),
    ('shntu8-nut', 'x', 'SHNTU8-8', 'hole center 0'),
    ('shntu8-nut', 'z', 'SHNTU8-8', 'neck above the wings'),
    ('shnte-nut', 'z', 'SHNTE6-5', 'back round, left'),
    ('round_flange', 'x', 'LHFR12', 'flange on the left end'),
    ('round_flange', 'x', 'LHFR12', 'counterbores open on the left end'),
    ('square_flange', 'x', 'LHFS12', 'flange on the left end'),
    ('square_flange', 'x', 'LHFS12', 'counterbores open on the left end'),
    ('ofb-straight', 'x', 'MPBZU5-8', 'inlet guide on the right end'),
    ('wrench-shaft', 'x', 'SFJ20-300-SC10', 'SC flat 1, seen as drawn: middle from the left end'),
    ('set-flat-shaft', 'x', 'SFJ20-300-FC20-A10', 'FC flat 1, seen as drawn: middle from the left end'),
    ('set-flat-shaft', 'z', 'SFJ20-300-FC20-A10', 'FC flats, seen as drawn: cut from'),
    ('two-set-flat-shaft', 'x', 'SFJ20-300-WFC20-A10-E20', 'WFC flat 1, seen as drawn: middle from the left end'),
    ('two-set-flat-shaft', 'z', 'SFJ20-300-WFC20-A10-E20', 'WFC flats, seen as drawn: cut from'),
    ('flat-shaft', 'x', 'PSFHR5-60-FC1-G20', 'FC distance from the end face to the flat'),
    ('flat-shaft', 'y', 'PSFHR5-60-FC1-G20', 'H flat depth'),
    ('shst-standard', 'y', 'SHSTB20-30', 'd1 counterbore, seen from the X = T end: right of center'),
    ('shst-standard', 'y', 'SHSTB3-10', 'tapped jaw, seen from the X = T end: left of center'),
    ('shst-standard', 'z', 'SHSTB20-30', 'H'),
    ('shst-dowel', 'y', 'SHSTBK20-30', 'd1 counterbore, seen from the X = T end: right of center'),
    ('shst-dowel', 'z', 'SHSTBK20-30', 'H'),
    ('shst-wide', 'y', 'SHSTBN20-30', 'd1 counterbore, seen from the X = T end: right of center'),
    ('shst-wide', 'z', 'SHSTBN20-30', 'H'),
    ('shst-wide-double', 'y', 'SHSTBN30-40', 'second station d1 counterbore, seen from the X = T end: right of center'),
    ('shst-wide-double', 'z', 'SHSTBN30-40', 'H'),
    ('shwt-standard', 'y', 'SHWTB20-30', 'd1 E 0'),
    ('shwt-standard', 'z', 'SHWTB20-30', 'd1 counterbore opens at the top'),
    ('shwt-wide', 'y', 'SHWTMN20-30', 'd1 E 0'),
    ('shwt-wide', 'z', 'SHWTMN20-30', 'd1 counterbore opens at the top'),
    ('shwt-wide-double', 'y', 'SHWTMN30-40', 'd1 E 1'),
    ('shwt-wide-double', 'z', 'SHWTMN30-40', 'd1 counterbore opens at the top'),
    ('sth-round', 'x', 'STHR12', 'set-screw 1.1 station'),
    ('sth-round', 'y', 'STHR12', 'set-screw 1.1 direction Y'),
    ('sth-square', 'x', 'STHS12', 'set-screw 1.1 station'),
    ('sth-square', 'y', 'STHS12', 'set-screw 1.1 direction Y'),
    ('sth-thick-round', 'x', 'STHRN20', 'set-screw 1.1 station'),
    ('sth-thick-round', 'y', 'STHRN20', 'set-screw 1.1 direction Y'),
    ('sth-thick-square', 'x', 'STHSN20', 'set-screw 1.1 station'),
    ('sth-thick-square', 'y', 'STHSN20', 'set-screw 1.1 direction Y'),
]


def rows(found):
    return {row[1]: row[0] for row in found}


def starting(found, name):
    """The verdict of the row called `name`, or of the first one that starts with it."""
    return found[name] if name in found else next((verdict for row, verdict in found.items() if row.startswith(name)), 'no such row')


def generator_of(design):
    folder = next(d for d in recipe_mirror.designs() if d.name == design).parents[1]
    return next(g for g in GENERATORS.values() if g.dir == folder)


def with_faces(change):
    """Apply `change` to every list of faces in the replies."""
    def turn(value):
        if isinstance(value, dict):
            return {k: change(v) if k == 'faces' else turn(v) for k, v in value.items()}
        return [turn(v) for v in value] if isinstance(value, list) else value
    return turn


def radius(size):
    return lambda face: bool(face.get('cylinder')) and abs(face['cylinder']['radius'] - size) < 1e-3


def level(face):
    return bool(face.get('plane_normal')) and abs(face['plane_normal'][2]) > .999


class Parts(unittest.TestCase):
    built = {}

    def part(self, design, code):
        if code not in self.built:
            self.built[code] = recipe_replies.built(generator_of(design), code)
        return self.built[code]

    def measured(self, design, code, change=lambda replies: replies):
        return rows(recipe_replies.rows(generator_of(design), code, change, self.part(design, code)))

    def box(self, design, code):
        return self.part(design, code).answer({'command': 'inspect.measure', 'params': {}})

    def notices(self, base, turned, row):
        self.assertIs(starting(base, row), True, 'the row must pass on the part as built')
        self.assertIs(starting(turned, row), False, 'the row must fail on the wrong part')


class MirroredParts(Parts):
    def test_every_design_with_a_side(self):
        for design, plane, code, row in SIDES:
            with self.subTest(design=design, plane=plane, code=code, row=row):
                at = middle(self.box(design, code), plane)
                self.notices(self.measured(design, code), self.measured(design, code, lambda r: mirrored(r, plane, at)), row)

    def test_ag_nipples_and_section(self):
        generator = GENERATORS['hiwin.ag.guideway']
        for code in ('AG20H2R1000/R1000Z0PII', 'AG25C2R1000/R1000ZAPII', 'AG30C2R1000/R1000Z0PII'):
            part = generator.parse(code)
            measured = ag_recipe_eval.run(part)
            evaluate = generator.module('check').evaluate
            base = rows(evaluate(part, *copy.deepcopy(measured)).rows)
            for plane, row in (('x', 'Block 1 X carriage nipple seat'), ('y', 'Block 1 Y carriage nipple seat')):
                with self.subTest(code=code, plane=plane):
                    at = middle([{'bodies': list(measured[0].values())}], plane)
                    self.notices(base, rows(evaluate(part, *mirrored(measured, plane, at)).rows), row)

    def test_stepped_shafts(self):
        from tests.test_misumi_sfa import build, reply
        generator = GENERATORS['misumi.sfa.stepped-shaft']
        for code, row in (('SFAG20-400-F25-P16-M10', 'F left step length'), ('SFAJ20-400-F25-P16-T20', 'F left step length'),
                          ('SFNA20-400-F25-P15-N10', 'P left step diameter'), ('SFAR20-300-NWC', 'M left groove width')):
            with self.subTest(code=code):
                design, got = reply(code)
                part, measured = generator.parse(code), build(design, got['parameters'])
                evaluate = generator.module('check').evaluate
                self.notices(rows(evaluate(part, *measured).rows),
                             rows(evaluate(part, *mirrored(measured, 'x', middle(measured, 'x'))).rows), row)

    def test_recorded_replies(self):
        ofb, sfj, sth = (json.loads((FIXTURES / f'{name}_real_replies.json').read_text()) for name in ('ofb', 'sfj', 'sth'))
        cases = [(code, replies, 'x', None) for code, replies in ofb.items() if code != 'MPBZ5-8']
        cases += [(code, sfj[code]['replies'], 'x', row) for code, row in (
            ('SFJT30-200-M10', 'left M10 thread present'), ('PSFPG20-100-F12-P12-M6-SC0', 'left M6 thread present'))]
        cases += [(code, sth[code]['replies'], plane, row) for code in ('STHRB12', 'STHSB12')
                  for plane, row in (('x', 'set-screw 1.1 station'), ('y', 'set-screw 1.1 direction Y'))]
        for code, replies, plane, row in cases:
            with self.subTest(code=code, plane=plane):
                generator, kept = registry.find(code), copy.deepcopy(replies)
                base = rows(recipe_replies.rows(generator, code, source=replies))
                self.assertNotIn(False, base.values())
                at = middle(replies, plane)
                turned = rows(recipe_replies.rows(generator, code, lambda r: mirrored(r, plane, at), replies))
                self.assertIn(False, turned.values()) if row is None else self.notices(base, turned, row)
                self.assertEqual(replies, kept, 'the recording must not change')

    def test_a_tap_in_the_wrong_end_of_an_extrusion(self):
        """SolidCraft counts a thread from its axis point, so a mirrored tap keeps its start and end numbers."""
        design, code = 'hfs-other-shapes', 'HFSR5-2020-500-LTP'
        bore = [{'designation': 'M4', 'axis': [1.0, 0.0, 0.0], 'axis_point': [0.0, 0.0, 0.0], 'start': 0.0, 'end': 12.0, 'radius': 1.65}]

        def tapped(replies):
            return [dict(r, threads=copy.deepcopy(bore)) if isinstance(r, dict) and 'threads' in r else r for r in replies]
        base = self.measured(design, code, tapped)
        self.notices(base, self.measured(design, code, lambda r: mirrored(tapped(r), 'x', 250)), 'tap L: M4 threads present')

    def test_families_checked_by_their_own_tests(self):
        """Their rows are named in their own tests; here only that a mirrored reply does not pass."""
        for name, plane, code in (('hiwin.we.guideway', 'y', 'WEH17CAZAP'), ('hiwin.we.guideway', 'z', 'WEH17CAZAP'),
                                  ('hiwin.qw.guideway', 'y', 'QWH17CAZAC'), ('hiwin.qh.guideway', 'x', 'QHH15CAZAC'),
                                  ('hiwin.eg.guideway', 'x', 'EGH15SA1R280ZAC'), ('hiwin.qe.guideway', 'y', 'QEH15CAZAC'),
                                  ('misumi.scs.collar', 'x', 'SCSBN3-5'), ('misumi.scs.collar', 'y', 'SCSBN3-5')):
            with self.subTest(code=code, plane=plane):
                part = recipe_replies.built(GENERATORS[name], code)
                at = middle(part.answer({'command': 'inspect.measure', 'params': {}}), plane)
                base = rows(recipe_replies.rows(GENERATORS[name], code, source=part))
                turned = rows(recipe_replies.rows(GENERATORS[name], code, lambda r: mirrored(r, plane, at), part))
                self.assertTrue([r for r, verdict in turned.items() if verdict is False and base.get(r) is True])


class TwoSidedParts(Parts):
    def test_a_feature_on_both_sides_where_the_page_draws_one(self):
        for design, plane, code, picks, row in (
                ('shst-standard', 'y', 'SHSTB20-30', radius(5.5), 'd1 counterbore, seen from the X = T end: right of center'),
                ('shst-standard', 'y', 'SHSTB20-30', radius(3), 'tapped jaw, seen from the X = T end: left of center'),
                ('shst-wide-double', 'y', 'SHSTBN30-40', radius(7), 'd1 counterbore, seen from the X = T end: right of center'),
                ('hblcr-bracket', 'x', 'HBLCR5-B', radius(5), 'access holes'),
                ('hblcr-bracket', 'y', 'HBLCR5-B', radius(2.55), 'screw holes'),
                ('round_flange', 'x', 'LHFR12', radius(3.75), 'counterbores open on the left end'),
                ('square_flange', 'x', 'LHFS12', radius(3.75), 'counterbores open on the left end'),
                ('ofb-straight', 'x', 'MPBZU5-8', radius(3.48), 'inlet guide on the right end'),
                ('set-flat-shaft', 'z', 'SFJ20-300-FC20-A10', level, 'FC flats, seen as drawn: cut from'),
                ('set-flat-shaft', 'x', 'SFJ20-300-FC20-A10', level, 'FC flat 1, seen as drawn: middle from the left end'),
                ('wrench-shaft', 'x', 'SFJ20-300-SC10', level, 'SC flat 1, seen as drawn: middle from the left end')):
            with self.subTest(design=design, plane=plane, code=code, row=row):
                at, picked = middle(self.box(design, code), plane), []

                def both(faces):
                    picked.extend(f for f in faces if picks(f))
                    return two_sided(faces, plane, picks, at)
                self.notices(self.measured(design, code), self.measured(design, code, with_faces(both)), row)
                self.assertTrue(picked, 'the feature must be in the reply')


class DesignList(unittest.TestCase):
    def test_every_design_is_classified(self):
        found = {}
        for design in recipe_mirror.designs():
            found.setdefault('/'.join(design.relative_to(ROOT / 'vendors').parts[:2]), set()).add(design.name)
        self.assertEqual({k: v for k, v in found.items() if k not in ELSEWHERE}, {k: set(v) for k, v in DESIGNS.items()},
                         'list a new design here: python3 tests/recipe_mirror.py <design>')

    def test_every_side_has_a_row(self):
        named = {(design, plane) for design, plane, *_ in SIDES}
        other = ('hiwin/ag', 'misumi/sfa', 'misumi/ofb')        # test_ag_..., test_stepped_shafts, test_recorded_replies
        named |= {(design, 'x') for design in ('end-stepped-shaft', 'end-tapped-shaft')}
        for family, planes in DESIGNS.items():
            for design, sides in planes.items():
                self.assertEqual([p for p in sides if (design, p) not in named and family not in other], [], design)

    def test_the_recipes_agree(self):
        """One or two codes of each design, by sampling the recipe: no plane may differ that is not listed above."""
        for family, planes in DESIGNS.items():
            if family == 'hiwin/ag':
                continue                                        # big assemblies; their sides are tested above
            for design, sides in planes.items():
                folder = next(d for d in recipe_mirror.designs() if d.name == design)
                with self.subTest(design=design):
                    seen = ''.join(p for p, features in recipe_mirror.report(folder, limit=1, samples=60).items() if features)
                    self.assertLessEqual(set(seen), set(sides))


class Helper(unittest.TestCase):
    REPLIES = [{'bodies': [{'name': 'A', 'bbox': {'min': [0, -2, 0], 'max': [10, 6, 4]}}]},
               {'faces': [{'plane_normal': [0, 1, 0], 'centroid': [5, 6, 2]},
                          {'cylinder': {'radius': 1, 'origin': [3, 1, 0], 'axis': [0, 1, 0]}, 'centroid': [3, 2, 0]}]},
               {'distance_mm': 8, 'delta': [0, 8, 0]}]

    def test_mirror_image(self):
        kept = copy.deepcopy(self.REPLIES)
        turned = mirrored(self.REPLIES, 'y')
        self.assertEqual(self.REPLIES, kept)
        self.assertEqual(turned[0]['bodies'][0]['bbox'], {'min': [0, -6, 0], 'max': [10, 2, 4]})
        self.assertEqual(turned[1]['faces'], [{'plane_normal': [0, -1, 0], 'centroid': [5, -6, 2]},
                                              {'cylinder': {'radius': 1, 'origin': [3, -1, 0], 'axis': [0, -1, 0]}, 'centroid': [3, -2, 0]}])
        self.assertEqual(turned[2], {'distance_mm': 8, 'delta': [0, -8, 0]})
        self.assertEqual(mirrored(turned, 'y'), self.REPLIES)

    def test_through_the_middle_the_box_stays(self):
        self.assertEqual(middle(self.REPLIES, 'y'), 2)
        self.assertEqual(mirrored(self.REPLIES, 'y', 2)[0], self.REPLIES[0])

    def test_two_sided(self):
        faces = self.REPLIES[1]['faces']
        both = two_sided(faces, 'y', lambda f: 'cylinder' in f)
        self.assertEqual(both[:2], faces)
        self.assertEqual([f['centroid'] for f in both[2:]], [[3, -2, 0]])


if __name__ == '__main__':
    unittest.main()

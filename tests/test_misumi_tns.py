"""MISUMI chain tensioners: the printed values, the two code readers, the recipes and the check (fails for swapped letters and mirroring)."""
import dataclasses
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.tns.chain-tensioner')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READERS[design].parse(code)[0]['properties']['part_number'], None


class Printed(unittest.TestCase):
    def test_overall_length_column_agrees_with_the_pin_collar_and_g(self):
        for d, row in cat.LINK.items():                 # p.1530: L+20, L+23, L+25.5, L+27.5, L+31, L+34.5, L+40
            self.assertEqual(row['ell_add'], row['H'] / 2 + row['end_add'] + row['G'], d)
            self.assertEqual(row['P'], row['M'], d)
        self.assertEqual([r['end_add'] for r in cat.LINK.values()], [3] * 6 + [5])

    def test_slide_slot_is_centered_on_the_hole(self):
        for d, row in cat.SLIDE.items():
            self.assertEqual(row['hole_x'], row['J'] + row['E'] / 2, d)
        self.assertEqual({d: r['hole_x'] - r['A'] / 2 for d, r in cat.SLIDE.items()}, {'8': 0, '10': .5, '12': 0})

    def test_scaled_values(self):
        for d, row in cat.LINK.items():
            scale = min(3 / 3.39, 5 / 3.39, 2 * row['M'] / 24.0)
            for name, drawn in (('groove_w', .91), ('land_w', 1.80)):
                self.assertEqual(cat.LINK_SCALED[d][name], math.floor(drawn * scale * 10 + 1e-6) / 10, (d, name))

    def test_scaled_radius_of_the_slide_plate(self):
        lines = dict(A=37.84, B=38.54, H=10.51, T=4.20, D=8.41, E=23.82, J=7.01, G=4.62, C=14.01, F=28.03)     # drawn, PDF points
        for d, row in cat.SLIDE.items():
            scale = min(row[letter] / drawn for letter, drawn in lines.items())
            self.assertEqual(cat.SLIDE_SCALED[d]['R'], math.floor(2.81 * scale * 10 + 1e-6) / 10, d)


class Codes(unittest.TestCase):
    def test_every_code_of_codes_txt(self):
        for line in (GEN.dir / 'codes.txt').read_text().splitlines():
            code = line.split('#')[0].strip()
            if not code:
                continue
            refused, code = code.startswith('!'), code.lstrip('!')
            self.assertEqual(python(code), solidcraft(code), code)
            self.assertEqual(python(code)[0] is None, refused, code)

    def test_refusals(self):
        for code, words in {
                'TNSRL9-Y12-F10-L50': 'D 9 mm is not listed', 'TNSRL15-Y6-F10-L50': 'Y 6 mm is outside the printed range 7 to 50',
                'TNSRL12-Y12-F9-L50': 'F 9 mm is outside the printed range 10 to 75 mm for D 12',
                'TNSRL10-Y12-F5-L50': 'F 5 mm is outside the printed range 6 to 75 mm for D 10',
                'TNSNL15-Y12-F10-L201': 'L 201 mm is outside', 'TNSRL15-Y012-F10-L50': 'Y 012 is not a whole number',
                'TNSRL15-Y12-F10L50': 'did you mean TNSRL15-Y12-F10-L50?', 'SDPT9': 'listed: 8, 10, 12',
                'SDPT8-Y12': 'write it like SDPT8', 'THBS40': 'is not modeled: the page does not size the diameters or thread'}.items():
            for read in (python, solidcraft):
                got, message = read(code)
                self.assertIsNone(got, code)
                self.assertIn(words, message, code)

    def test_one_design_takes_each_code(self):
        for code, design in (('TNSRL6-Y7-F6-L30', 'link-bar'), ('SDPT10', 'slide-plate')):
            self.assertEqual(rhai_reader.read(GEN.dir, code)[0], design)


def recipe(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


class Recipes(unittest.TestCase):
    def test_every_thread_is_on_a_cylinder_that_exists(self):
        values, seen = {}, []
        for c in recipe('link-bar'):
            p = c['params']
            if c['command'] == 'parameters.change':
                values.update(p['changes'])
            if c['command'] == 'solid.thread':
                m = int(p['designation'][1:])
                seen.append(m)
                self.assertEqual((int(values['spigot_d']), int(values['thread_m'])), (m, m))
                self.assertEqual(p['faces'][0]['point'], [0, m / 2, -m])
                self.assertEqual((p['length'], p['from']), (2 * m - 3, [0, m / 2, -1000]))
        self.assertEqual(sorted(seen), sorted({r['M'] for r in cat.LINK.values()}))

    def test_each_row_keeps_only_its_own_thread(self):
        rows = {c['params']['name']: c['params']['values'] for c in recipe('link-bar') if c['command'] == 'config.row'}
        for d, values in rows.items():
            on = [k for k, v in values.items() if k.startswith('suppress:') and v is False]
            self.assertEqual(on, [f"suppress:PinThreadM{cat.LINK[d]['M']}"], d)


# A part as SolidCraft would report it, written from numbers typed here (not from the recipe), so that one of them can be swapped.
def face(centroid, normal=None, radius=None, axis=None, origin=None):
    f = {'centroid': list(centroid), 'plane_normal': list(normal) if normal else None}
    if radius:
        f['cylinder'] = {'radius': radius, 'axis': list(axis), 'origin': list(origin)}
    return f


def plane(axis, at, other=(0, 0, 0)):
    point = list(other)
    point[axis] = at
    return face(point, [1 if i == axis else 0 for i in range(3)])


def bar(p, mirror=False, **swap):
    v = dict(end=p.end, L=p.L, G=p.G, E=p.E, B=p.B, T=p.T, P=p.P, N=p.N, tap=p.tap_d, Y=p.Y, F=p.F, H=p.H, W=p.W, V=p.V, D=p.D)
    v.update(swap)
    side = -1 if mirror else 1
    half = v['B'] / 2
    bar_faces = [face((x, 0, -v['T'] / 2), radius=v['P'] / 2, axis=(0, 0, 1), origin=(x, 0, 0)) for x in (0, v['L'])]
    bar_faces += [plane(1, s * .75, (v['L'] + v['G'] - 1, 0, -1)) for s in (-1, 1)]
    for diameter, s in ((v['N'], -side), (v['tap'], side)):
        x = v['L'] + v['E']
        bar_faces.append(face((x, s * half / 2, -v['T'] / 2), radius=diameter / 2, axis=(0, 1, 0), origin=(x, 0, -v['T'] / 2)))
    Y, F, w, e, tail = v['Y'], v['F'], p.groove_w, p.land_w, 2 * p.M
    rings = [(v['P'], -tail), (v['P'], 0), (v['H'], 0), (v['H'], 5), (v['V'], 5), (v['V'], Y), (v['D'], Y), (v['D'], Y + F),
             (p.d, Y + F), (p.d, Y + F + w), (v['D'], Y + F + w), (v['D'], Y + F + w + e)]
    edges = [{'start': [d / 2, 0, z], 'mid': [0, d / 2, z], 'end': [-d / 2, 0, z]} for d, z in rings]
    pin_faces = [plane(1, s * v['W'] / 2, (0, 0, 2.5)) for s in (-1, 1)]
    pin_faces += [face((0, 0, 1), radius=d / 2, axis=(0, 0, 1), origin=(0, 0, 0)) for d in (v['P'], v['H'], v['V'], v['D'], p.d)]
    bodies = [{'name': 'Link bar', 'closed': True,
               'bbox': {'min': [-v['end'], -half, -v['T']], 'max': [v['L'] + v['G'], half, 0]}},
              {'name': 'Tension pin', 'closed': True,
               'bbox': {'min': [-v['H'] / 2, -v['W'] / 2, -tail], 'max': [v['H'] / 2, v['W'] / 2, Y + F + w + e]}}]
    return {'bodies': bodies}, {'Link bar': bar_faces, 'Tension pin': pin_faces}, {'Link bar': [], 'Tension pin': edges}, [
        {'designation': f'M{p.M}', 'axis': [0, 0, 1], 'axis_point': [0, 0, 0], 'start': -tail, 'end': -3}]


def plate(p, mirror=False, **swap):
    v = dict(A=p.A, B=p.B, H=p.H, F=p.F, E=p.E, G=p.G, T=p.T, C=p.C, J=p.J, hole=p.hole_x, D=p.D)
    v.update(swap)
    A, B, H, F, E, G, T, C, J = (v[k] for k in 'A B H F E G T C J'.split())
    x = (lambda a: A - a) if mirror else (lambda a: a)             # the tab moved to the other end
    faces = [plane(0, x(T), (0, 0, H - 1)), plane(2, T, (A / 2, 0, T))]
    faces += [plane(1, s * C / 2, (x(T / 2), 0, H - 1)) for s in (-1, 1)]
    faces.append(face((x(v['hole']), 0, T / 2), radius=v['D'] / 2, axis=(0, 0, 1), origin=(x(v['hole']), 0, 0)))
    for y in (-F / 2, F / 2):
        faces += [face((x(c), y, T / 2), radius=G / 2, axis=(0, 0, 1), origin=(x(c), y, 0)) for c in (J, J + E)]
        faces += [plane(1, y + s * G / 2, (A / 2, 0, T / 2)) for s in (-1, 1)]
    for radius, cx, cz in ((p.R, p.T + p.R, p.T + p.R), (.5, A - .5, p.T - .5)):
        faces.append(face((x(cx), 0, cz), radius=radius, axis=(0, 1, 0), origin=(x(cx), 0, cz)))
    bodies = [{'name': p.code, 'closed': True, 'bbox': {'min': [0, -B / 2, 0], 'max': [A, B / 2, H]}}]
    return {'bodies': bodies}, {p.code: faces}, {p.code: []}, []


def failures(part, built):
    rows = checker.evaluate(part, *built)
    return [r for r in rows.rows if not r[0]]


class Check(unittest.TestCase):
    CODES = ['TNSRL6-Y7-F6-L30', 'TNSNL8-Y50-F75-L200', 'TNSRL10-Y20-F20-L80', 'TNSRL15-Y12-F10-L50', 'TNSRL17-Y25-F40-L120',
             'TNSRL20-Y50-F75-L200']

    def test_the_printed_part_passes(self):
        for code in self.CODES:
            part = GEN.parse(code)
            self.assertEqual(failures(part, bar(part)), [], code)
        for code in ('SDPT8', 'SDPT10', 'SDPT12'):
            part = GEN.parse(code)
            self.assertEqual(failures(part, plate(part)), [], code)

    def test_swapped_letters_and_the_mirror_image_fail_for_the_bar(self):
        part = GEN.parse('TNSRL15-Y12-F10-L50')
        for name, swap in {'E and G': dict(E=part.G, G=part.E), 'Y and F': dict(Y=part.F, F=part.Y), 'B and T': dict(B=part.T, T=part.B),
                           'H and V': dict(H=part.V, V=part.H), 'V and D': dict(V=part.D, D=part.V), 'N and the screw': dict(N=part.tap_d, tap=part.N),
                           'the footnote of D 20 applied to D 15': dict(end=part.H / 2 + 5)}.items():
            self.assertTrue(failures(part, bar(part, **swap)), name)
        self.assertTrue(failures(part, bar(part, mirror=True)), 'mirrored: clearance half on +Y')
        big = GEN.parse('TNSRL20-Y12-F10-L50')
        self.assertTrue(failures(big, bar(big, end=big.H / 2 + 3)), 'D 20 without its footnote')

    def test_a_pin_thread_that_is_too_short_fails(self):
        """M x 2 and the 3 mm spigot are printed: PASS rows."""
        low, high = 'pin thread: from the tip, M x 2 behind the collar face', 'pin thread: to the P spigot, 3 behind the collar face'
        for code in self.CODES:
            part = GEN.parse(code)
            *rest, (thread,) = bar(part)
            verdict = {r[1]: r[0] for r in checker.evaluate(part, *rest, [thread]).rows}
            self.assertEqual((verdict[low], verdict[high]), (True, True), code)
            tip = thread['start']
            for start, end, bad in ((tip, tip + .1, [high]), (tip + 1, -3, [low]), (tip, -4, [high]), (-3.1, -3, [low]), (tip, 0, [high])):
                self.assertEqual([r[1] for r in failures(part, (*rest, [dict(thread, start=start, end=end)]))], bad, (code, start, end))
            self.assertIn('threads', [r[1] for r in failures(part, (*rest, []))])

    def test_swapped_letters_and_the_mirror_image_fail_for_the_plate(self):
        for code in ('SDPT8', 'SDPT10', 'SDPT12'):
            part = GEN.parse(code)
            for name, swap in {'J and E': dict(J=part.E, E=part.J), 'C and F': dict(C=part.F, F=part.C), 'A and B': dict(A=part.B, B=part.A),
                               'T and G': dict(T=part.G, G=part.T), 'H and C': dict(H=part.C, C=part.H)}.items():
                if any(getattr(part, k) != v for k, v in swap.items()):          # A = B on D 10
                    self.assertTrue(failures(part, plate(part, **swap)), (code, name))
            self.assertTrue(failures(part, plate(part, mirror=True)), (code, 'mirrored'))
        part = GEN.parse('SDPT10')
        self.assertTrue(failures(part, plate(part, hole=part.A / 2)), 'D 10 at A/2 instead of 25.5')

    def test_values_the_page_does_not_print_are_not_dimension_checked(self):
        part = GEN.parse('TNSRL15-Y12-F10-L50')
        other = bar(dataclasses.replace(part, groove_w=part.groove_w + .3, land_w=part.land_w + .4))
        for f in other[1]['Link bar']:
            if f.get('cylinder') and f['cylinder']['axis'][1]:
                f['cylinder']['origin'][2] -= .5                             # the screw axis away from the middle of T
        self.assertEqual(failures(part, other), [])
        slide = GEN.parse('SDPT8')
        self.assertEqual(failures(slide, plate(dataclasses.replace(slide, R=slide.R + 1))), [])
        for name, built in ((part, bar(part)), (slide, plate(slide))):
            rows = checker.evaluate(name, *built).rows
            self.assertFalse([r[1] for r in rows if r[0] is not checker.GAP and ('scaled' in r[1] or 'radius at the tab' in r[1])])


if __name__ == '__main__':
    unittest.main()

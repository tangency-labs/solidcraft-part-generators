"""Straight sleeve: spec-check conventions and recipe volume, from real CI values (run 50346307128, SolidCraft 0.55.0 and 0.67.1)."""
import json
import math
import unittest
from unittest.mock import patch
from runtime import registry


def gen():
    return next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')


# Exact "got" numbers from the CI per-code results: (code, bbox length, outer_d, bore, volume).
# LMU20G and LMU50G are the 0.55.0 outer_d1/outer_d2/length0 failures.
CI = [('LMU20G', 42.0, 32.0, 20.0, 20320.7941),
      ('LMU50G', 100.0, 80.0, 50.0, None),
      ('LMU12L', 30.0, 21.0, 12.0, 6897.0775),
      ('LMU3L', 10.0, 7.0, 3.0, 314.1593),
      ('LMUW5G', 28.0, 10.0, 5.0, 1633.8780)]


def old_dimension(rows, part, name, key, actual, tolerances, types):
    """The check before this fix: the middle of the printed unilateral band."""
    nominal = float(part.spec[key])
    band = key + "_minus"
    if key == "outer_d" and types[part.part_type]["finish"] != "NONE":
        band = "outer_d_treated_minus"
    minus = float(tolerances[part.size].get(band) or 0)
    if minus:
        rows.num(name, nominal - minus/2, actual, minus/2 + 1e-9, "S1 p.375")
    else:
        rows.num(name, nominal, actual, .005, "S1 p.375")


def fake(code, length=None, outer=None, bore=None, volume=None, land=None):
    g = gen()
    part = g.module('bushing').parse(code)
    spec = part.spec
    checker = g.module('check')
    length = float(spec['length']) if length is None else length
    outer = float(spec['outer_d']) if outer is None else outer
    bore = float(spec['shaft_d']) if bore is None else bore
    volume = checker.sleeve_volume(spec) if volume is None else volume
    faces = [dict(cylinder=dict(radius=outer/2, axis=[1, 0, 0], origin=[0, 0, 0])),
             dict(cylinder=dict(radius=bore/2, axis=[1, 0, 0], origin=[0, 0, 0]))]
    if float(spec['groove_w']):
        faces.append(dict(cylinder=dict(radius=float(spec['groove_d'])/2, axis=[1, 0, 0], origin=[0, 0, 0])))
    result = [dict(bodies=[dict(closed=True, volume_mm3=volume,
                                bbox=dict(min=[0, -outer/2, -outer/2], max=[length, outer/2, outer/2]))]),
              dict(faces=faces), dict(edges=[])]
    if float(spec['groove_w']):
        w, span = float(spec['groove_w']), float(spec['groove_span'])
        axial = (float(spec['length'])-span)/2-w
        gap = max(0.0, float(spec['groove_d'])/2-(float(spec['outer_d'])/2-float(spec['end_r'])))
        measured = math.hypot(axial, gap) if land is None else land
        result += [dict(distance_mm=d) for d in (w, w, span, measured)]
    with patch.object(checker, 'run_measure', return_value=result):
        return part, {r[1]: r for r in checker.check(part, None, None).rows}


class NominalDimensionChecks(unittest.TestCase):
    def test_ci_nominal_outer_d_and_length_pass_where_the_band_middle_failed(self):
        from runtime.check import Rows
        checker = gen().module('check')
        types = gen().module('bushing').TYPES
        for code, length, outer, bore, _ in CI[:2]:
            part, rows = fake(code, length, outer, bore)
            for name in ('outer_d1', 'outer_d2', 'length0', 'shaft bore'):
                with self.subTest(code=code, row=name):
                    self.assertIs(rows[name][0], True)
            # CI 0.55.0 failed outer_d1/outer_d2 (LMU20G) and length0 (LMU50G) with these printed numbers:
            # the nominal sits exactly on the edge of the band-middle check, so float noise decides it.
            old = Rows()
            old_dimension(old, part, 'outer_d1', 'outer_d', outer + 2e-9, checker.TOLERANCES, types)
            old_dimension(old, part, 'length0', 'length', length + 2e-9, checker.TOLERANCES, types)
            self.assertEqual([r[0] for r in old.rows], [False, False])
            new = Rows()
            checker.dimension(new, part, 'outer_d1', 'outer_d', outer + 2e-9)
            checker.dimension(new, part, 'length0', 'length', length + 2e-9)
            self.assertEqual([r[0] for r in new.rows], [True, True])

    def test_wrong_printed_value_still_fails(self):
        for code, length, outer, bore, _ in CI[:2]:
            for kwargs, name in (({'outer': outer + .1}, 'outer_d1'), ({'outer': outer - .1}, 'outer_d2'),
                                 ({'length': length + .1}, 'length0'), ({'length': length - .1}, 'length0'),
                                 ({'bore': bore + .1}, 'shaft bore')):
                with self.subTest(code=code, **kwargs):
                    _, rows = fake(code, **kwargs)
                    self.assertIs(rows[name][0], False)

    def test_note_names_the_printed_band_without_testing_it(self):
        _, rows = fake('LMU20G')
        self.assertIn('-0.016/+0', rows['outer_d1'][6])
        self.assertTrue(rows['outer_d1'][4].endswith('0.005'))


class FirstEndLand(unittest.TestCase):
    # Real CI values (run 50356848827, 0.67.1): the end face stops at D/2-R, so the face-to-face
    # distance is the diagonal across the gap to the groove wall: sqrt(land^2 + gap^2).
    CI = [('LMU12L', 3.5, 3.5128), ('LMU16L', 5.25, 5.2586), ('LMU25L', 9.0, 9.0139), ('LMU5L', 2.4, 2.4083),
          ('LMU10L', 3.5, 3.5), ('LMU35L', 10.25, 10.25)]

    def test_ci_measurements_pass_and_the_old_expectation_failed_them(self):
        for code, axial, got in self.CI:
            with self.subTest(code=code):
                part, rows = fake(code, land=got)
                self.assertIs(rows['groove_first_end_land'][0], True)
                self.assertAlmostEqual(float(rows['groove_first_end_land'][2]), got, delta=.0005)
                # The old expectation was the axial land alone.
                old = abs(got-axial) <= .005
                self.assertEqual(old, got == axial)

    def test_wrong_land_still_fails(self):
        for code, axial, got in self.CI:
            for land in (got-.01, got+.01):
                with self.subTest(code=code, land=land):
                    _, rows = fake(code, land=land)
                    self.assertIs(rows['groove_first_end_land'][0], False)

    def test_a_model_with_the_axial_land_wrong_by_the_same_gap_is_distinguished(self):
        # Pure 3.5 for LMU12 (round deeper than the groove) is NOT what a correct model measures.
        _, rows = fake('LMU12L', land=3.5)
        self.assertIs(rows['groove_first_end_land'][0], False)


class DesignIds(unittest.TestCase):
    def test_every_design_package_id_is_valid(self):
        import re
        import tomllib
        packages = sorted((gen().dir/'parametric').glob('*/generator.toml'))
        self.assertGreaterEqual(len(packages), 5)
        for path in packages:
            with self.subTest(design=path.parent.name):
                ident = tomllib.loads(path.read_text())['id']
                self.assertRegex(ident, r'^[a-z0-9-]{3,64}$')


class SubCheckersGetTheBodyRenamer(unittest.TestCase):
    """runtime.model.spec_check renames `body` for the entry module's run_measure; every design's sub-checker must use it."""
    class Stop(Exception):
        pass

    def test_every_design_asks_for_the_body_the_runner_gives_it(self):
        from runtime import model
        g = gen()
        checker = g.module('check')
        for code in ('LMU12L', 'LMUT12', 'SLMUT20H', 'LMK6', 'LMKW16H', 'LHFR12', 'SLHFS20', 'LMUWR10'):
            seen = []
            def recorder(design, commands, out, name):
                seen.append(model.json.dumps(commands) if hasattr(model, 'json') else json.dumps(commands))
                raise self.Stop
            part = g.entry('parse')(code)
            with self.subTest(code=code, design=part.design_name):
                with patch.object(checker, 'run_measure', recorder):
                    with self.assertRaises(self.Stop):
                        model.spec_check(g, part, 'host.sc', '.', 'Bushing', code)
                bodies = {c['params']['body'] for c in json.loads(seen[0]) if 'body' in c['params']}
                bodies |= {i['body'] for c in json.loads(seen[0]) for i in c['params'].get('items', []) if 'body' in i}
                self.assertEqual(bodies, {'Bushing'})


def recipe_volume(row, root_from_end_r=True):
    """Volume of the straight recipe's union of solids, from the recipe JSON alone (numerical, no kernel).

    Cylinders and the two end-land revolves are read from the commands; the
    outer corner of each end land is a quarter-circle round of radius end_r.
    """
    commands = json.loads((gen().dir/'parametric/straight/straight.recipe.json').read_text())['commands']
    names = {k[len('param:'):]: float(v) for k, v in row.items()}
    ev = lambda e: float(eval(str(e), {}, names))
    solids = []                                   # (x0, x1, radius, round at 0 / at length)
    length, r = names['length'], names['end_r']
    for c in commands:
        p = c['params']
        if c['command'] == 'solid.cylinder' and p.get('operation', 'add') != 'cut':
            x0 = ev(p['base'][0])
            if not root_from_end_r and p.get('name') == 'GrooveRootCylinder':
                x0, h = 0.0, length
            else:
                h = ev(p['height'])
            solids.append((x0, x0 + h, ev(p['diameter'])/2, None))
    sketches = [c['params'] for c in commands if c['command'] == 'sketch.line']
    for p in sketches:
        xs = [ev(pt[0]) for pt in p['points']]
        top = max(ev(pt[1]) for pt in p['points'])
        solids.append((min(xs), max(xs), top, 'first' if min(xs) == 0 else 'last'))
    cuts = sorted({x for s in solids for x in s[:2]} | {r, length-r})
    bore = names['shaft_d']/2

    def radius(x):
        best = 0.0
        for x0, x1, rad, rnd in solids:
            if x0 - 1e-12 <= x <= x1 + 1e-12:
                if rnd:
                    d = x if rnd == 'first' else length-x
                    if d < r:
                        rad = rad - r + math.sqrt(max(r*r-(r-d)**2, 0))
                best = max(best, rad)
        return best
    total = 0.0
    for a, b in zip(cuts, cuts[1:]):
        if b <= a:
            continue
        n = 20000 if (a < r or b > length-r) else 1
        h = (b-a)/n
        for i in range(n):
            x = a + (i+.5)*h
            total += (radius(x)**2 - bore**2) * h
    return math.pi*total


class RecipeMatchesCheckVolume(unittest.TestCase):
    def rows(self):
        commands = json.loads((gen().dir/'parametric/straight/straight.recipe.json').read_text())['commands']
        return {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}

    def test_old_recipe_reproduces_the_ci_volumes(self):
        # The full-length root cylinder fills the end rounds wherever the round is deeper than the groove,
        # and in sizes 3 and 4 (no groove) it is a plain full cylinder: CI got 314.1593 = pi*100 for LMU3.
        rows = self.rows()
        for code, size, got in (('LMU12L', 'single12', 6897.0775), ('LMU3L', 'single3', 314.1593),
                                ('LMUW5G', 'double5', 1633.8780), ('LMU20G', 'single20', 20320.7941)):
            with self.subTest(code=code):
                self.assertAlmostEqual(recipe_volume(rows[size], root_from_end_r=False), got, delta=.05)

    def test_new_recipe_matches_the_check_for_every_size(self):
        checker = gen().module('check')
        sizes = gen().module('bushing').SIZES
        rows = self.rows()
        self.assertEqual(set(rows), set(sizes))
        for key, row in rows.items():
            with self.subTest(size=key):
                self.assertAlmostEqual(recipe_volume(row), checker.sleeve_volume(sizes[key]), delta=.05)

    def test_a_model_with_the_old_volume_still_fails_the_check(self):
        for code, length, outer, bore, volume in CI[2:]:
            _, rows = fake(code, volume=volume)
            self.assertIs(rows['simplified sleeve volume'][0], False, code)
            _, rows = fake(code)
            self.assertIs(rows['simplified sleeve volume'][0], True, code)


if __name__ == '__main__':
    unittest.main()

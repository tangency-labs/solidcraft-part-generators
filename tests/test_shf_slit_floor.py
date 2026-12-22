"""US p.307: the SHST slit opens the bore at the top only; D3 and D4 alone have a slit that continues 4 mm below it."""
import importlib.util
import json
import math
import unittest
from recipe_solids import Recipe
from test_shf import GEN, holder

spec = importlib.util.spec_from_file_location('shf_slit_floor_check', GEN/'src/check.py')
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)
DESIGNS = {'shst-standard': ('SHSTB', holder.SIZES), 'shst-wide': ('SHSTBN', holder.WIDE_SIZES),
           'shst-wide-double': ('SHSTBN', holder.WIDE_SIZES), 'shst-dowel': ('SHSTBK', holder.DOWEL_SIZES)}
ROW = 'slit floors below the bore'


def faces(part, *floors):
    """The bore and the upward planes of a support: its top, its two foot tops, and any floor cut below the bore."""
    s = {k: float(part.spec[k]) for k in ('D', 'L', 'W', 'S', 'T', 'top_extra')}
    up = [[s['T']/2, 0, part.height+s['top_extra']]]
    up += [[s['T']/2, side*(s['L']+s['W'])/4, s['S']] for side in (-1, 1)]
    up += [[s['T']/2, 0, z] for z in floors]
    return ([{'cylinder': {'radius': s['D']/2, 'axis': [1, 0, 0], 'origin': [0, 0, part.height]}}]
            + [{'plane_normal': [0, 0, 1], 'centroid': c} for c in up])


def row(part, found, planar=True):
    s = part.spec
    box = {'min': [0, -float(s['L'])/2, 0], 'max': [float(s['T']), float(s['L'])/2, part.height+float(s['top_extra'])]}
    rows = checker.evaluate(part, {'bodies': [{'closed': True, 'bbox': box}]}, found, {} if planar else None).rows
    return next(r for r in rows if r[1] == ROW)


class SlitFloor(unittest.TestCase):
    def test_a_notch_in_the_bottom_of_the_bore_fails(self):
        for typ, sizes in {v[0]: v[1] for v in DESIGNS.values()}.items():
            for size, s in sizes.items():
                for height in s['heights'].split('|'):
                    part = holder.parse(f'{typ}{size}-{height}')
                    bottom = part.height-float(s['D'])/2
                    with self.subTest(code=part.code):
                        deeper = size in ('3', '4')
                        self.assertIs(row(part, faces(part))[0], not deeper)
                        self.assertIs(row(part, faces(part, bottom))[0], deeper)     # version 0.1.1: slit to the bore bottom
                        self.assertIs(row(part, [])[0], False)                       # nothing measured is never a pass
                        self.assertEqual(row(part, [], planar=False)[0], 'GAP')

    def test_every_recipe_slit_ends_inside_the_bore(self):
        """The recipe's own slit box against its bore, for every size at every printed height."""
        for design, (typ, sizes) in DESIGNS.items():
            recipe = Recipe(GEN/'parametric'/design/(design+'.recipe.json'))
            for size in recipe.rows:
                for height in sizes[size]['heights'].split('|'):
                    v = recipe.values(size, shaft_height=height)
                    low, high = recipe.span('ClampingSlit', v)
                    radius, center = v['shaft_d']/2, v['shaft_height']
                    with self.subTest(design=design, size=size, height=height):
                        self.assertAlmostEqual(high[1]-low[1], float(sizes[size]['slit']))
                        self.assertAlmostEqual(high[1]+low[1], 0)
                        if size in ('3', '4'):
                            self.assertAlmostEqual(center-radius-low[2], 4)
                            self.assertGreater(low[2], 1)
                        else:
                            # Both lower edges of the slit lie well inside the bore: no notch, no touching wall.
                            self.assertLess(math.hypot(high[1], low[2]-center), radius-.5)
                        self.assertGreater(high[2], center+v['top_extra']+.5)        # past the top, no shared face

    def test_reader_and_recipe_rows_give_the_same_slit(self):
        for design in DESIGNS:
            source = (GEN/'parametric'/design/'generator.rhai').read_text()
            self.assertIn('params.slit_below_center = "0";', source)
            deeper = ('let deeper = num(table("sizes", size, "D"))/2.0+4.0;' in source and
                      'if size == "3" || size == "4" { params.slit_below_center = deeper.to_string(); }' in source)
            commands = json.loads((GEN/'parametric'/design/(design+'.recipe.json')).read_text())['commands']
            rows = {c['params']['name']: float(c['params']['values']['param:slit_below_center'])
                    for c in commands if c['command'] == 'config.row'}
            self.assertEqual({k: v for k, v in rows.items() if v}, {'3': 5.5, '4': 6} if design == 'shst-standard' else {})
            self.assertEqual(deeper, design == 'shst-standard')


if __name__ == '__main__':
    unittest.main()

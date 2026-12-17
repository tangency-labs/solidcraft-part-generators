"""Three-hole availability and independent probe regressions."""
import csv
import json
import unittest
from tests import test_scs_registration as registration
ROOT = registration.ROOT
from vendors.misumi.scs.collar.src.catalog import counterbored_samples
from vendors.misumi.scs.collar.src.collar import parse
from vendors.misumi.scs.collar.src.check import cylinder_observations, evaluate_mounting
from vendors.misumi.scs.collar.src.tables import tables


class ThreeHole(unittest.TestCase):
    def test_complete_availability_and_exclusive_routing(self):
        packages = list(ROOT.glob('parametric/*'))
        for code in counterbored_samples():
            if not parse(code).spec['type'].endswith('GT'):
                continue
            part = parse(code)
            key = part.spec['D'] + '-' + part.spec['B']
            owners = []
            for package in packages:
                with (package / 'tables/sizes.csv').open() as stream:
                    for row in csv.DictReader(stream):
                        if row['key'] == key and part.spec['type'] in row['types'].split('|'):
                            owners.append(package.name)
            self.assertEqual(owners, ['scs-three'])
        with self.assertRaises(ValueError):
            parse('SCSGT6-8')

    def test_distinct_slit_and_named_third_cuts(self):
        commands = json.loads((ROOT / 'parametric/scs-three/scs-three.recipe.json').read_text())['commands']
        features = {c['params'].get('name'): c['params'] for c in commands}
        self.assertEqual(features['ClampingSlit']['corner'], ['-slit_w/2', '-outer_d/2-1', -1])
        for name in ('MountTopThrough', 'MountTopSeat'):
            self.assertEqual(features[name]['base'], [0, 'mount_pitch/2', -1])
        with (ROOT / 'parametric/scs-three/tables/sizes.csv').open() as stream:
            self.assertEqual(list(csv.reader(stream)), tables('scs-three')['sizes.csv'])

    def test_third_hole_wrong_radius_and_position_fail(self):
        faces = [registration.CylinderProbes.cylinder(r, [0, 99, 0], [0, 0, 1]) for r in (20, 30)]
        observed = cylinder_observations(faces, 'counterbored')
        rows = evaluate_mounting('SCSGT6-10', 'counterbored', observed).rows
        for name in ('d1 top', 'd2 top', 'third hole offset'):
            self.assertIs(next(r[0] for r in rows if r[1] == name), False)
        faces[1]['cylinder']['origin'][1] = 98
        self.assertNotIn('third hole offset', cylinder_observations(faces, 'counterbored'))

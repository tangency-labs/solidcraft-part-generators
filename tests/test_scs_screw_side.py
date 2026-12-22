"""The clamp screw is below the bore axis, on the slit side of the drawn view: a mirrored screw has every distance right and must fail on X."""
import copy
import unittest

from tests.test_scs_real_replies import FIXTURES, replay
from vendors.misumi.scs.collar.src.check import (
    cylinder_observations, evaluate, evaluate_remaining, remaining_requirements, requirements,
)


def mirrored(fixture):
    """The recorded reply with only the transverse (screw) cylinders moved to the other side of the bore axis."""
    reply = copy.deepcopy(fixture)
    for face in (f for r in reply['replies'] for f in r.get('faces', [])):
        cylinder = face.get('cylinder')
        if cylinder and abs(cylinder['axis'][0]) > .99:
            cylinder['origin'][1] *= -1
    return reply


def screw(y):
    return [{'cylinder': {'axis': [1, 0, 0], 'origin': [x, y, 5], 'radius': r}} for x, r in ((0, 2), (4, 3))]


class ScrewSide(unittest.TestCase):
    def test_mirrored_reply_fails_on_x(self):
        # slit and both counterbored designs, on what SolidCraft really replied
        for code in ('SCS10-10', 'SCSG10-10', 'PSCSGT8-8'):
            with self.subTest(code=code):
                as_built = {r[1]: r[0] for r in replay(code, FIXTURES[code])}
                other_side = {r[1]: r[0] for r in replay(code, mirrored(FIXTURES[code]))}
                self.assertIs(as_built['X'], True)
                self.assertIs(other_side['X'], False)
                for label in ('d', 'R', 'screw axial position'):
                    self.assertIs(other_side[label], True, label)

    def test_every_family_that_has_one_screw_line(self):
        # through and shoulder have no recording; the screw alone is observed
        for family, code in (('slit', 'SCS10-10'), ('through-holes', 'PSCSM13-15'), ('shoulder', 'SCSBN15-18')):
            if family == 'slit':
                x = float(requirements(code)[0]['X'])
                judge = lambda observed, code=code: evaluate(code, observed)
            else:
                x = float(remaining_requirements(code, family)[0]['X'])
                judge = lambda observed, code=code, family=family: evaluate_remaining(code, family, observed)
            for y, verdict in ((-x, True), (x, False)):
                with self.subTest(code=code, y=y):
                    rows = {r[1]: r[0] for r in judge(cylinder_observations(screw(y), family)).rows}
                    self.assertIs(rows['X'], verdict)


if __name__ == '__main__':
    unittest.main()

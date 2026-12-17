"""Independent measured-wall faults for every printed radial tap."""
import copy
import importlib
import math
import unittest

s = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.support')
c = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.check')


def tap_faces(part):
    at = float(part.spec['long_screw_at' if part.type_spec['long_sleeve'] == 'true' else 'screw_at'])
    count = 2 if part.type_spec['long_sleeve'] == 'true' and int(part.size.rstrip('M')) >= 16 else 1
    faces = []
    for n in range(1, count+1):
        for sign in (1, -1):
            direction = [0, -math.sqrt(.5), sign*math.sqrt(.5)]
            faces.append(dict(cylinder=dict(radius=float(part.spec['thread_d'])/2,
                origin=[n*at, 0, 0], axis=direction),
                centroid=[n*at, direction[1]*5, direction[2]*5]))
    return faces


class SetScrews(unittest.TestCase):
    def test_each_hole_dimension_fails_independently(self):
        for typ, sizes in (s.AVAILABILITY | s.THICK_AVAILABILITY | s.SQUARE_AVAILABILITY | s.THICK_SQUARE_AVAILABILITY).items():
            for size in sizes:
                if typ in (s.THICK_TYPES | s.THICK_SQUARE_TYPES) and size in ('10', '12', '13'):
                    continue
                part = s.parse(typ+size)
                faces = tap_faces(part)
                self.assertTrue(all(r[0] is True for r in c.set_screw_rows(part, faces).rows), part.code)
                for index in range(len(faces)):
                    prefix = f'set-screw {index//2+1}.{index%2+1}'
                    for fault, suffix in [('diameter',' diameter M'), ('station',' station'),
                                          ('offset',' radial axis offset'), ('direction',' direction Y')]:
                        bad = copy.deepcopy(faces)
                        f = bad[index]
                        if fault == 'diameter': f['cylinder']['radius'] += .1
                        if fault == 'station': f['cylinder']['origin'][0] += .1
                        if fault == 'offset': f['cylinder']['origin'][1] += .1
                        if fault == 'direction': f['centroid'][1:] = [-v for v in f['centroid'][1:]]
                        rows = {r[1]:r for r in c.set_screw_rows(part, bad).rows}
                        with self.subTest(code=part.code, hole=index, fault=fault):
                            self.assertIs(rows[prefix+suffix][0], False)
                # Opposite B-rep axis conventions and split faces preserve measurements.
                split = copy.deepcopy(faces)
                for f in split:
                    f['cylinder']['axis'] = [-v for v in f['cylinder']['axis']]
                self.assertTrue(all(r[0] is True for r in c.set_screw_rows(part, faces+split).rows))

    def test_count_angle_spacing_and_second_station_faults(self):
        part = s.parse('STHRBL20')
        faces = tap_faces(part)
        for label, change in (
            ('set-screw tap count', lambda f: f.pop()),
            ('set-screw angular separation', lambda f: f[0]['cylinder'].update(axis=[0, -.8, .6])),
            ('set-screw axial station spacing l1', lambda f: [h['cylinder']['origin'].__setitem__(0, 33) for h in f[2:]]),
            ('second set-screw axial station', lambda f: [h['cylinder']['origin'].__setitem__(0, 33) for h in f[2:]]),
        ):
            bad = copy.deepcopy(faces)
            change(bad)
            rows = {r[1]:r for r in c.set_screw_rows(part, bad).rows}
            self.assertIs(rows[label][0], False, label)

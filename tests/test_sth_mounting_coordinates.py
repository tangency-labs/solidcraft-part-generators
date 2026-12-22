"""Printed pitch must locate each hole relative to the shaft datum."""
import importlib
import unittest
from unittest.mock import patch

support = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.support')
check = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.check')


class MountingCoordinates(unittest.TestCase):
    def parts(self):
        for availability in (support.AVAILABILITY, support.SQUARE_AVAILABILITY,
                             support.THICK_AVAILABILITY, support.THICK_SQUARE_AVAILABILITY):
            for typ, sizes in availability.items():
                for size in sizes:
                    if typ in (support.THICK_TYPES | support.THICK_SQUARE_TYPES) and size in ('10', '12', '13'):
                        continue
                    yield support.parse(typ+size)

    def test_each_station_reports_signed_pitch_and_centerline(self):
        for part in self.parts():
            pitch = float(part.spec['pitch'])/2
            holes = [dict(radius=part.mounting_d/2, axis=[1, 0, 0], origin=[0, y, z])
                     for y, z in ((pitch, 0), (-pitch, 0), (0, pitch), (0, -pitch))]
            for defect in ('none', 'radial', 'centerline', 'missing', 'duplicate', 'nonfinite'):
                measured = [dict(h, origin=list(h['origin'])) for h in holes]
                if defect == 'radial':
                    measured[0]['origin'][1] += .1
                elif defect == 'centerline':
                    measured[0]['origin'][2] += .1
                elif defect == 'missing':
                    measured.pop(0)
                elif defect == 'duplicate':
                    measured.append(measured[0])
                elif defect == 'nonfinite':
                    measured[0]['origin'][1] = float('nan')
                with self.subTest(code=part.code, defect=defect), patch.object(
                        check, 'hole_cylinders', return_value=measured):
                    rows = [r for r in check.evaluate(part, {}, []).rows
                            if r[1].endswith(' coordinate')]
                    self.assertEqual(len(rows), 8)
                    self.assertEqual(all(r[0] is True for r in rows), defect == 'none')
                    self.assertTrue(all(r[5] == part.spec['source']+' p.'+part.spec['page']
                                        for r in rows))
                    if defect == 'none':
                        self.assertEqual([float(r[3]) for r in rows],
                                         [pitch, 0, -pitch, 0, pitch, 0, -pitch, 0])

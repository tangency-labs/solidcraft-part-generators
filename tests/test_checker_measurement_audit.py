"""Regressions using inspection replies with deliberately wrong part dimensions."""
import importlib
import unittest
from unittest.mock import patch

hfs = importlib.import_module('vendors.misumi.hfs.extrusion.src.check')
ext = importlib.import_module('vendors.misumi.hfs.extrusion.src.ext')
hnt = importlib.import_module('vendors.misumi.hnt.nut.src.check')
nut = importlib.import_module('vendors.misumi.hnt.nut.src.nut')


class MeasurementAudit(unittest.TestCase):
    def hfs_rows(self, part, axis=None, radius=None, polar_scale=1):
        width, height = part.spec.extent
        hi = [part.length, width/2, height/2]
        lo = [0, -width/2, -height/2]
        if axis is not None:
            hi[axis] += 1
        area = hfs.pr.expected_area(part.spec)
        volume = area * part.length
        polar = sum(hfs.pr.expected_moments(part.spec)) * polar_scale
        faces = [] if radius is None else [
            dict(cylinder=dict(radius=radius, axis=[0, 1, 0], origin=[20, 0, 0]))]
        def measure(_sc, commands, _out, _slug):
            return [
                dict(body_count=1, bodies=[dict(closed=True, bbox=dict(min=lo, max=hi),
                     volume_mm3=volume, mass_g=1)], total=dict(mass_g=1)),
                dict(faces=faces), dict(threads=[]), dict(items=[dict(area_mm2=area)]),
                dict(part_number=part.code), {},
                *[dict(distance_mm=spec) for _, spec, _, _ in hfs.probes(part, hfs.clear_x(part))],
                dict(inertia_g_mm2=[[polar / area, 0, 0], [0, 0, 0], [0, 0, 0]])]
        with patch.object(hfs, 'run_measure', measure):
            return {r[1]: r for r in hfs.check(part, None, None).rows}

    def test_milled_a_and_t_fail_on_wrong_bounds(self):
        for size in ext.MILLED_TOKENS:
            for length in (100, 1500):
                part = ext.parse(f'HFSP5-{size}-{length}')
                t_axis = 2 if part.spec.mill_axis == 'Z' else 1
                for name, axis in [('overall T (across the milled faces)', t_axis),
                                   ('overall A (the other way)', 3-t_axis)]:
                    with self.subTest(size=size, length=length, name=name):
                        self.assertTrue(self.hfs_rows(part)[name][0])
                        self.assertFalse(self.hfs_rows(part, axis=axis)[name][0])

    def test_polar_still_fails_for_wrong_part_inertia(self):
        part = ext.parse('HFS5-2020-100')
        label = 'polar moment Ix + Iy vs published (SolidCraft inertia tensor)'
        self.assertTrue(self.hfs_rows(part)[label][0])
        self.assertFalse(self.hfs_rows(part, polar_scale=2)[label][0])

    def test_wrench_diameter_reports_wrong_measured_cylinder(self):
        part = ext.parse('HFS5-2020-100-LCH')
        name = 'wrench L: diameter'
        self.assertTrue(self.hfs_rows(part, radius=part.wrench_d/2)[name][0])
        self.assertFalse(self.hfs_rows(part, radius=part.wrench_d/2+1)[name][0])
        self.assertFalse(self.hfs_rows(part)[name][0])

    def test_hnt_distances_require_parallel_planes(self):
        part = nut.parse('HNTT6-6')
        s = hnt.SPEC[part.size]
        for key, axis in [('neck', 1), ('shoulder', 2)]:
            for defect in ('valid', 'wrong dimension', 'nonplanar', 'nonparallel'):
                replies = []
                for k, a in [('neck', 1), ('shoulder', 2)]:
                    delta = [0, 0, 0]
                    delta[a] = s[k] + (1 if k == key and defect == 'wrong dimension' else 0)
                    replies.append(dict(distance_mm=s[k], delta=delta, angle_deg=180,
                                        items=[dict(planar=True), dict(planar=True)]))
                target = replies[axis-1]
                if defect == 'nonplanar':
                    target['items'][0]['planar'] = False
                if defect == 'nonparallel':
                    target['angle_deg'] = 90
                with self.subTest(key=key, defect=defect), patch.object(
                        hnt, 'run_measure', return_value=[{}, dict(faces=[]), *replies]):
                    rows = {r[1]: r for r in hnt.check(part, None, None).rows}
                    self.assertEqual(rows[key][0], defect == 'valid')

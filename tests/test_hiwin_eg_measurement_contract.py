"""Kernel-shaped rail replies, including every plane and split bore wall.

The recipe makes a box with patterned counterbores. These are measurement
fixtures, not models; no geometry is built or exported.
"""
import copy
import math
import random
import unittest
from unittest.mock import patch
from vendors.hiwin.eg.guideway.src import catalogue, check


def rail_reply(part):
    r = part.rail
    length, width, height = part.rail_length, r['WR'], r['HR']
    faces, edges = [], []

    def plane(center, normal, area):
        faces.append(dict(area=area, centroid=center, exact=True,
                          index=len(faces), name=f'face-{len(faces)}',
                          plane_normal=normal, point=center, surface_type='plane'))

    def edge(start, mid, end, length):
        edges.append(dict(start=start, mid=mid, end=end, length=length,
                          index=len(edges), name=f'edge-{len(edges)}'))

    for axis, span in enumerate((length, width, height)):
        for side in (0, 1):
            center = [length/2, 0, height/2]
            center[axis] = ((0, length), (-width/2, width/2), (0, height))[axis][side]
            normal = [0, 0, 0]
            normal[axis] = 2*side-1
            area = length*width*height/span
            if axis == 2:
                radius = r['d' if side == 0 else 'D']/2
                area -= part.holes*math.pi*radius**2
                # The centroid can lie in a hole; point must be on the face.
            plane(center, normal, area)
            if axis == 2:
                faces[-1]['point'] = [0, width/2, center[2]]
    for axis in range(3):
        others = [a for a in range(3) if a != axis]
        limits = ((0, length), (-width/2, width/2), (0, height))
        for i in (0, 1):
            for j in (0, 1):
                start = [0, 0, 0]
                start[others[0]] = limits[others[0]][i]
                start[others[1]] = limits[others[1]][j]
                start[axis] = limits[axis][0]
                end = start.copy()
                end[axis] = limits[axis][1]
                edge(start, [(a+b)/2 for a, b in zip(start, end)], end,
                     limits[axis][1]-limits[axis][0])
    for j in range(part.holes):
        x = part.end_distance+j*r['P']
        floor = height-r['h']
        plane([x, 0, floor], [0, 0, 1], math.pi*(r['D']**2-r['d']**2)/4)
        faces[-1]['point'] = [x+(r['D']+r['d'])/4, 0, floor]
        for key, low, high in (('d', 0, floor), ('D', floor, height)):
            radius = r[key]/2
            for sign in (-1, 1):
                faces.append(dict(area=math.pi*radius*(high-low),
                    centroid=[x, sign*2*radius/math.pi, (low+high)/2],
                    cylinder=dict(axis=[0, 0, sign], origin=[x, 0, low if sign == 1 else high], radius=radius),
                    exact=True, index=len(faces), name=f'face-{len(faces)}',
                    point=[x, sign*radius, (low+high)/2], surface_type='cylinder'))
            for z in (low, high):
                for sign in (-1, 1):
                    edge([x+radius, 0, z], [x, sign*radius, z],
                         [x-radius, 0, z], math.pi*radius)
            for sign in (-1, 1):
                edge([x+sign*radius, 0, low],
                     [x+sign*radius, 0, (low+high)/2],
                     [x+sign*radius, 0, high], high-low)
    random.Random(140).shuffle(faces)
    random.Random(331).shuffle(edges)
    return dict(body='Rail', faces=faces, edges=edges)


class RailMeasurementContract(unittest.TestCase):
    def test_fixture_topology_tracks_rail_recipe(self):
        import json
        from pathlib import Path
        recipe = Path('vendors/hiwin/eg/guideway/parametric/eg-guideway/eg-guideway.recipe.json')
        commands = json.loads(recipe.read_text())['commands']
        hole = next(c['params'] for c in commands if c['params'].get('name') == 'RailFirstHole')
        self.assertEqual(hole['type'], 'counterbore')
        self.assertEqual(hole['targets'], ['Rail'])
        self.assertEqual((hole['diameter'], hole['cb_diameter'], hole['cb_depth']),
                         ('rail_d', 'rail_cb', 'rail_depth'))
        for size in catalogue.SIZES:
            part = catalogue.parse(f'EGR{size}R160')
            reply = rail_reply(part)
            self.assertEqual(len(reply['faces']), 6+5*part.holes)
            self.assertEqual(len(reply['edges']), 12+12*part.holes)
            for face in reply['faces']:
                self.assertNotIn('bbox', face)
                self.assertTrue({'area', 'centroid', 'point', 'surface_type',
                                 'exact', 'name', 'index'} <= face.keys())
            for edge in reply['edges']:
                self.assertEqual(set(edge), {'start', 'mid', 'end', 'length', 'index', 'name'})

    def test_complete_reply_with_split_walls_and_individual_diameter_defects(self):
        for size in catalogue.SIZES:
            part = catalogue.parse(f'EGR{size}R160')
            good = rail_reply(part)
            for key in ('d', 'D'):
                for bad in range(part.holes):
                    for mutation in ('none', 'radius', 'missing'):
                        reply = copy.deepcopy(good)
                        x = part.end_distance+bad*part.rail['P']
                        selected = [f for f in reply['faces'] if 'cylinder' in f
                                    and f['cylinder']['origin'][0] == x
                                    and f['cylinder']['radius'] == part.rail[key]/2]
                        if mutation == 'radius':
                            for face in selected:
                                face['cylinder']['radius'] += .1
                        if mutation == 'missing':
                            reply['faces'] = [f for f in reply['faces'] if f not in selected]
                        results = [{'bodies': [dict(name='Rail', volume_mm3=1, bbox=dict(
                            min=[0, -part.rail['WR']/2, 0],
                            max=[160, part.rail['WR']/2, part.rail['HR']]))]},
                            dict(body='Rail', faces=reply['faces'])]
                        results += [dict(distance_mm=part.rail['h'], min=part.rail['h']) for _ in range(part.holes)]
                        with self.subTest(size=size, key=key, bad=bad, mutation=mutation), patch.object(
                                check, 'run_measure', return_value=results):
                            rows = check.check(part, None, None).rows
                        target = next(r for r in rows if r[1] == f'Rail {key} {bad+1} diameter')
                        self.assertIs(target[0], mutation == 'none')
                        if mutation == 'none':
                            self.assertFalse(any(r[0] is False for r in rows))
                        if mutation == 'radius':
                            # A diameter defect must not erase the position and
                            # pitch measurements by filtering on expected size.
                            positions = [r for r in rows if r[1].endswith('position E+iP')]
                            self.assertTrue(all(r[0] is True for r in positions))

    def test_nearby_third_coaxial_step_is_ambiguous_not_expected_radius_match(self):
        part = catalogue.parse('EGR20R160')
        faces = rail_reply(part)['faces']
        wall = copy.deepcopy(next(f for f in faces if 'cylinder' in f))
        wall['cylinder']['radius'] += .2
        faces.append(wall)
        steps = check.rail_steps(check.hole_cylinders(faces))
        self.assertEqual(len(steps['D']), part.holes-1)
        self.assertEqual(len(steps['d']), part.holes-1)

    def test_distance_is_read_from_the_flat_reply(self):
        # As SolidCraft replies for two faces: every field at the top level.
        reply = [{'distance_mm': 7, 'min': 7, 'max': 66.3, 'measure': 'min', 'items': []}]
        self.assertEqual(check.minimum_distance(reply, 0), 7)
        self.assertIsNone(check.minimum_distance([{}], 0))
        self.assertIsNone(check.minimum_distance([], 0))

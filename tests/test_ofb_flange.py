"""Independent US flange ordering boundaries and topology-specific dimensions."""
import importlib.util
from pathlib import Path
import sys
import unittest

PATH = Path(__file__).resolve().parents[1] / 'vendors/misumi/ofb/oil-free-bushing/src'
spec = importlib.util.spec_from_file_location('ofb_flange_src', PATH / '__init__.py',
                                              submodule_search_locations=[str(PATH)])
package = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = package
spec.loader.exec_module(package)
from ofb_flange_src.flange import SIZES, catalogue, samples


class FlangeOrdering(unittest.TestCase):
    def test_ordering_matrix(self):
        self.assertEqual(len(SIZES), 49)
        self.assertEqual(len(samples()), 179)
        for code in samples():
            with self.subTest(code=code):
                row = catalogue(code)
                self.assertEqual((row['source'], row['page']), (('S446', '446') if row['type'] == 'MPKZ' else ('S447', '447')))
                self.assertLess(float(row['bore_lower_mm']), float(row['bore_upper_mm']))
                self.assertLess(float(row['outer_lower_mm']), float(row['outer_upper_mm']))
                self.assertGreater(float(row['flange_t_mm']), float(row['counterbore_depth_mm']))
                self.assertGreater(float(row['counterbore_d_mm']), float(row['hole_d_mm']))

    def test_topology_and_shared_hole_sizes(self):
        round_row = catalogue('MPTZ12-30')
        square = catalogue('MPTSZ12-30')
        compact = catalogue('MPTNZ30-50')
        self.assertEqual(round_row['hole_count'], '2')
        self.assertEqual(square['hole_count'], '4')
        self.assertEqual(square['square_width_mm'], '28')
        self.assertEqual(round_row['square_width_mm'], '')
        self.assertEqual(square['flat_spacing_mm'], '')
        self.assertEqual((compact['flat_spacing_mm'], compact['compact_height_mm']), ('30', '40'))
        self.assertEqual(catalogue('MPTNZ13-35')['hole_count'], '2')
        self.assertEqual(catalogue('MPTNZ16-40')['hole_count'], '4')
        self.assertEqual(catalogue('MPTZ50-100')['outer_lower_mm'], '-0.030')

    def test_no_invented_length_increments_or_alterations(self):
        for code in ('MPTZ6-16', 'MPTZ8-15', 'MPTNZ30-30', 'MPTSZ13-40',
                     'MPTZ14-30', 'MPTZ06-15', 'MPTZ12-30-T', 'MPTP6-20'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                catalogue(code)

    def test_economy_refusal_first(self):
        with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
            catalogue('C-MUTZ12-30')


class FlangeChecks(unittest.TestCase):
    def test_every_ordering_combination_has_independent_rows(self):
        from ofb_flange_src.flange_check import DIMENSIONS, evaluate
        for code in samples():
            with self.subTest(code=code):
                spec = catalogue(code)
                rows = evaluate(code, {}, []).rows
                gaps = [r for r in rows if r[0] == 'GAP']
                self.assertEqual({r[1] for r in gaps},
                                 {label for key, label in DIMENSIONS.items() if spec[key]})
                self.assertTrue(all(r[5] == spec['source'] + ' 2019 US p.' + spec['page'] for r in rows))
                self.assertTrue(all(r[0] is False for r in rows if r[0] != 'GAP'))

    def test_fits_use_cylinders_and_length_uses_bounds(self):
        from ofb_flange_src.flange_check import evaluate
        measurement = {'bodies': [{'closed': True, 'bbox': {
            'min': [0, -12.5, -12.5], 'max': [14.8, 12.5, 12.5]}}]}
        faces = [{'cylinder': {'axis': [1, 0, 0], 'origin': [0, 0, 0], 'radius': r}}
                 for r in (3.008, 4.99625, 12.5)]
        self.assertFalse(any(r[0] is False for r in evaluate('MPTZ6-15', measurement, faces).rows))
        # A mounting-hole cylinder cannot substitute for a missing bore.
        faces[0]['cylinder']['origin'] = [0, 8.5, 0]
        failed = {r[1] for r in evaluate('MPTZ6-15', measurement, faces).rows if r[0] is False}
        self.assertIn('d F7 bore diameter', failed)
        self.assertIn('D barrel diameter', failed)

    def test_nominal_bore_and_length_fail_printed_fits(self):
        from ofb_flange_src.flange_check import evaluate
        measurement = {'bodies': [{'closed': True, 'bbox': {
            'min': [0, -12.5, -12.5], 'max': [15, 12.5, 12.5]}}]}
        faces = [{'cylinder': {'axis': [1, 0, 0], 'origin': [0, 0, 0], 'radius': r}}
                 for r in (3, 5, 12.5)]
        failed = {r[1] for r in evaluate('MPTZ6-15', measurement, faces).rows if r[0] is False}
        self.assertTrue({'d F7 bore diameter', 'L overall length'} <= failed)


def real_edges(stations, lines=()):
    """Edges as SolidCraft reports them: a full circle starts and ends at one point."""
    edges = [{'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]} for x, r in stations]
    return edges + [{'start': [*a, 0], 'mid': [(a[0]+b[0])/2, (a[1]+b[1])/2, 0], 'end': [*b, 0]} for a, b in lines]


def guide_edges(length, outer, extent=2, spec=None):
    import math
    lines=[]
    stations=[(length-extent,outer),(length,outer-extent*math.tan(math.radians(15)))]
    if spec is not None:
        bore=(float(spec['size'])+(float(spec['bore_lower_mm'])+float(spec['bore_upper_mm']))/2)/2
        for side,e in [('front',3),('back',2)]:
            plain=spec['type'].startswith('SHT') or (spec['type']=='MPKZ' and side=='back')
            r=1
            a=math.radians(10)
            rc=bore+r if plain else bore+(e-r)*math.tan(a)+r/math.cos(a)
            points=[(0,rc),(r,bore)] if plain else [(0,rc),(r*(1-math.sin(a)),rc-r*math.cos(a)),(e,bore)]
            points=[(x if side=='front' else length-x,y) for x,y in points]
            stations.extend(points)
            if not plain: lines.append(points[1:])
        if spec['type']=='MPKZ':
            h=float(spec['flange_d_mm'])/2
            t=float(spec['flange_t_mm'])+(float(spec['flange_t_lower_mm'])+float(spec['flange_t_upper_mm']))/2
            stations += [(0,h-1.25),(1.25,h),(t,outer+.4),(t+.4,outer)]
    return real_edges(stations, lines)


class RoundMeasurements(unittest.TestCase):
    def test_every_round_code_and_missing_measurements(self):
        from ofb_flange_src.round_check import evaluate
        for code in samples():
            r = catalogue(code)
            if r['type'] not in ('MPTZ', 'MPKZ'):
                continue
            with self.subTest(code=code):
                bore = float(r['size'])+(float(r['bore_lower_mm'])+float(r['bore_upper_mm']))/2
                outer = float(r['outer_mm'])+(float(r['outer_lower_mm'])+float(r['outer_upper_mm']))/2
                flange = float(r['flange_d_mm'])
                measurement = {'bodies': [{'closed': True, 'bbox': {
                    'min': [0, -flange/2, -flange/2],
                    'max': [float(r['length_mm'])-.2, flange/2, flange/2]}}]}
                def cylinder(radius, y=0, z=0):
                    return {'cylinder': {'axis': [1, 0, 0], 'origin': [0, y, z], 'radius': radius}}
                faces = [cylinder(d/2) for d in (bore, outer, flange)]
                pitch = float(r['pcd_mm'])
                positions = [(0, pitch/2), (0, -pitch/2)]
                if r['hole_count'] == '4':
                    positions += [(pitch/2, 0), (-pitch/2, 0)]
                for y, z in positions:
                    faces += [cylinder(float(r[field])/2, y, z)
                              for field in ('hole_d_mm', 'counterbore_d_mm')]
                depths = [float(r['counterbore_depth_mm'])]*len(positions)
                thickness = float(r['flange_t_mm']) + (float(r['flange_t_lower_mm'])+float(r['flange_t_upper_mm']))/2
                self.assertFalse(any(row[0] is False for row in
                                     evaluate(code, measurement, faces, thickness, depths,
                                              edges=guide_edges(measurement['bodies'][0]['bbox']['max'][0], outer/2, spec=r)).rows))
                self.assertTrue(any(row[0] is False and row[1] == 'T flange thickness'
                                    for row in evaluate(code, measurement, faces).rows))
                faces.pop()
                self.assertTrue(any(row[0] is False and row[1].startswith('d2 ')
                                    for row in evaluate(code, measurement, faces, thickness, depths,
                                              edges=guide_edges(measurement['bodies'][0]['bbox']['max'][0], outer/2, spec=r)).rows))

    def test_runtime_hook_requests_face_distances(self):
        from unittest.mock import patch
        from ofb_flange_src.round_check import check
        for code, count in [('MPTZ6-15', 2), ('MPTZ50-100', 4)]:
            payload = [{}, {'faces': []}, {'distance_mm': 1}] + [{} for _ in range(count)] + [{'edges': []}]
            with patch('runtime.check.run_measure', return_value=payload) as measure:
                rows = check(code, object(), object()).rows
            commands = measure.call_args.args[1]
            self.assertEqual(len(commands), count+4)
            for command in commands[2:-1]:
                items = command['params']['items']
                self.assertEqual(len(items), 2)
                self.assertTrue(all(item['type'] == 'face' and item['body'] == code for item in items))
                self.assertEqual(items[0]['point'][0], 0)
                self.assertGreater(items[1]['point'][0], 0)
            self.assertTrue(any(row[0] is False and row[1].startswith('t counterbore') for row in rows))

    def test_the_flange_thickness_is_taken_on_bare_metal(self):
        """The point lay inside a counterbore of the compact flanges with four holes; which face SolidCraft then takes is its choice."""
        import math
        from ofb_flange_src.round_check import flange_point, positions
        for code in samples():
            r = catalogue(code)
            square, compact = r['type'] == 'MPTSZ', r['type'] in ('SHTNZ', 'MPTNZ', 'MPTNP')
            point, barrel = flange_point(r), float(r['outer_mm'])/2
            room = [math.dist(point, hole) - float(r['counterbore_d_mm'])/2 for hole in positions(r)]
            room += [math.hypot(*point) - barrel, float(r['square_width_mm' if square else 'flange_d_mm'])/2 - (max(point) if square else math.hypot(*point))]
            if compact:
                room.append(barrel + 3 - point[0])                          # the flats are D + 6 apart
            self.assertGreater(min(room), 1, code)


class EndDetailInventory(unittest.TestCase):
    def test_cited_end_labels_cover_every_flange_size(self):
        from ofb_flange_src.end_details import details
        from ofb_flange_src.round_check import evaluate
        for code in samples():
            row = catalogue(code)
            labels = details(row['type'])
            self.assertEqual(len(labels), 8 if row['type'] == 'MPKZ' else 6, code)
            for detail in labels:
                self.assertEqual((detail['source'], detail['page'], detail['status']),
                                 (row['source'], row['page'], 'published'))
                self.assertLessEqual(float(detail['lower']), float(detail['upper']))
            checks = evaluate(code, {}, []).rows
            self.assertFalse(any(r[0]=='GAP' and r[1].startswith('detail A') for r in checks))
            self.assertTrue(any(r[0] is False and r[1].startswith('detail A') for r in checks))

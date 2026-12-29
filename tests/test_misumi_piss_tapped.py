"""Offline regressions for the p.2497 tapped pipes; no SolidCraft builds."""
import copy
import json
import hashlib
import math
import unittest

from runtime import recipe_static, registry, rhai_static
from tests.test_misumi_piss import GEN, READERS, RECIPES, ROWS, cat, checker, built, failed, python, solidcraft, state

# A transcription of the alteration cells; D25/V6 is absent from the size tables.
PRINTED = {
    6: {3: 4}, 8: {3: 4, 4: 5}, 10: {3: 4, 4: 5},
    12: {3: 4, 4: 5, 5: 8, 6: 8}, 13: {5: 8, 6: 8, 8: 10},
    14: {4: 6, 5: 8, 6: 8, 8: 10}, 15: {4: 6, 5: 8, 6: 8, 8: 10},
    16: {4: 8, 5: 8, 6: 8, 8: 10, 10: 12},
    20: {5: 10, 6: 10, 8: 10, 10: 12},
    25: {6: 10, 8: 10, 10: 12, 12: 16, 15: 18, 16: 20}, 30: {10: 12},
}
DRILLS = {4: 3.3, 5: 4.2, 6: 5, 8: 6.8, 10: 8.5, 12: 10.2, 16: 14, 18: 15.5, 20: 17.5}
RECIPE = RECIPES['piss-pipe']


def mirror(shape):
    measurement, edges, faces, threads = copy.deepcopy(shape)
    length = measurement['bodies'][0]['bbox']['max'][0]
    for edge in edges:
        for p in edge.values():
            p[0] = length - p[0]
    for f in faces:
        f['centroid'][0] = length - f['centroid'][0]
    for t in threads:
        t['start'], t['end'] = length - t['end'], length - t['start']
    return measurement, edges, faces, threads


class TappedPipes(unittest.TestCase):
    def same(self, code):
        expected = python(code)
        self.assertEqual(solidcraft(code), expected, code)
        return expected

    def test_transcription_and_wall_for_every_size(self):
        self.assertEqual({(int(r['D']), int(r['V'])): int(r['M']) for r in cat.TAPPED.values()},
                         {(d, v): m for d, values in PRINTED.items() for v, m in values.items()})
        for d, values in PRINTED.items():
            for v, m in values.items():
                row = cat.TAPPED[f'{d}-{v}']
                self.assertEqual(row['offered'], 'no' if (d, v) == (25, 6) else 'yes')
                self.assertEqual(row['depth_factor'], '2')
                self.assertEqual((row['source'], row['page'], row['status']), ('S1', '2497', 'published'))
                # The entire printed V and D tolerance intervals leave material for M.
                self.assertLess(v + .3, m)
                self.assertGreater(d - .2, m)

    def test_every_cell_of_every_type_and_all_length_boundaries(self):
        for typ in ('PISS', 'PISK', 'PISN'):
            for size, row in cat.SIZES.items():
                if row['second'] != 'bore':
                    continue
                d = int(row['D'])
                for v in map(int, row['offered'].split('|')):
                    m = PRINTED.get(d, {}).get(v)
                    for end in ('MC', 'WMC'):
                        reach = (4 if end == 'WMC' else 2) * (m or 4)
                        for length in sorted({10, max(10, reach - 1), reach, reach + 1, 1000, 1001}):
                            code = f'{typ}{d}-{v}-{length}-{end}'
                            accepted = self.same(code)[1] is None
                            self.assertEqual(accepted, bool(m) and 10 <= length <= 1000 and length > reach, code)
                            if accepted:
                                part = GEN.parse(code)
                                self.assertEqual(part.thread, f'M{m}')
                                self.assertEqual(part.bores, [('left thread', 0, 2 * m)] +
                                                 ([('right thread', length - 2 * m, length)] if end == 'WMC' else []))

    def test_wrong_threads_combinations_conflicts_and_unoffered_cells(self):
        for code, words in (
            ('PISS20-8-400-MC8', 'write PISS20-8-400-MC'),
            ('PISS20-8-400-WMC12', 'write PISS20-8-400-WMC'),
            ('PISS20-8-400-MC-LKC', 'combined alterations'),
            ('PISS20-8-400-LKC-MC', 'combined alterations'),
            ('PISS20-8-400-WMC-MC', 'combined alterations'),
            ('PISS20-8-400-XC', 'alteration XC is not printed'),
            ('PISS25-6-200-MC', 'absent from all three size tables'),
            ('PISK25-6-200', 'use the offered V 8: PISK25-8-200'),
            ('PISN25-6-200-LKC', 'use the offered V 8: PISN25-8-200-LKC'),
            ('PISS10-5-200-MC', 'MC is not offered'),
            ('PIPS20-3-200-WMC', 'not a MISUMI pipe ordering code'),
            ('PISS30-10-24-MC', 'L greater than 24'),
            ('PISS30-10-48-WMC', 'L greater than 48'),
        ):
            result = self.same(code)
            self.assertIsNone(result[0], code)
            self.assertIn(words, result[1], code)

    def test_every_sample_and_refusal_and_registry_match(self):
        rows = set()
        for case in GEN.codes():
            if case.valid:
                self.assertEqual(self.same(case.code), (case.code, None))
                self.assertEqual(registry.find(case.code).id, GEN.id)
                rows.add(READERS['piss-pipe'].parse(case.code)[0]['configuration'])
                self.assertEqual(failed(case.code), set(), case.code)
            else:
                self.assertEqual(self.same(case.code), (None, case.note))
        self.assertEqual(rows, set(ROWS['piss-pipe']))

    def test_recipe_drills_depths_and_side_switches(self):
        for m, drill in DRILLS.items():
            for end in ('MC', 'WMC'):
                name = end + str(m)
                row = ROWS['piss-pipe'][name]
                self.assertEqual(float(row['param:tap_d']), drill)
                self.assertEqual(float(row['param:tap_l']), 2 * m)
                active = {k[9:] for k, off in row.items() if k.startswith('suppress:') and not off}
                want = {f'ThreadLeftM{m}'}
                if m not in (5, 12):
                    want.add('TapLeft')
                if end == 'WMC':
                    want.add(f'ThreadRightM{m}')
                    if m not in (5, 12):
                        want.add('TapRight')
                self.assertEqual(active, want)
                d, v = int(row['param:pipe_d']), int(row['param:hole_d'])
                self.assertEqual(PRINTED[d][v], m)
                self.assertLess(drill, d - .2)
                self.assertLessEqual(v + .2, drill + 1e-9)

    def test_pick_points_are_on_live_bores_for_each_thread_step(self):
        values, off = {}, set()
        for command in RECIPE:
            p = command['params']
            if command['command'] == 'parameters.add':
                values[p['name']] = p['expression']
            elif command['command'] == 'parameters.change':
                values.update(p['changes'])
            elif command['command'] == 'timeline.suppress':
                off.add(p['feature']) if p['suppressed'] else off.discard(p['feature'])
            elif command['command'] == 'solid.thread':
                side = 'Left' if p['from'][0] < 0 else 'Right'
                self.assertEqual(abs(p['from'][0]), 10000)
                self.assertGreater(abs(p['from'][0]), 1000)
                point = p['faces'][0]['point']
                bore = float(values['hole_d']) + float(values['v_dev'])
                diameter = bore if 'Tap' + side in off else float(values['tap_d'])
                self.assertAlmostEqual(point[1] * 2, diameter)
                self.assertEqual(point[2], 0)
                self.assertLess(point[0], float(values['length']))
                self.assertGreater(point[0], 0)
                for coord in point + p['from']:
                    self.assertIsInstance(coord, (float, int))

    def test_mirrored_and_swapped_ends_fail(self):
        for d, v in ((6, 3), (8, 4), (14, 4), (12, 5), (13, 8), (16, 10), (25, 12), (25, 15), (25, 16)):
            code = f'PISS{d}-{v}-200-MC'
            self.assertTrue(failed(code, mirror(built(code))), code)
            self.assertTrue(failed(code, built(code.replace('-MC', '-WMC'))), code)
            self.assertTrue(failed(code.replace('-MC', '-WMC'), built(code)), code)

    def test_wrong_thread_depth_diameter_and_placement_fail(self):
        for code in ('PISS20-8-200-MC', 'PISS16-10-200-WMC', 'PISS25-16-200-WMC'):
            for key, value in (('tap_l', 1), ('hole_d', .1), ('pipe_d', .1), ('length', .1)):
                self.assertTrue(failed(code, built(code, **{key: state(code)[1][key] + value})), (code, key))
            shape = copy.deepcopy(built(code))
            shape[3][0]['designation'] = 'M3'
            self.assertIn('left thread: size', failed(code, shape))
            shape = copy.deepcopy(built(code))
            shape[3][0]['axis_point'][1] = .1
            self.assertIn('threads', failed(code, shape))

    def test_drills_are_gap_and_measured_radii_are_not_claimed(self):
        code = 'PISS20-8-200-WMC'
        # A different unprinted drill is still a coherent fixture: no catalog PASS on its size.
        shape = built(code, tap_d=8.6)
        self.assertEqual(failed(code, shape), set())
        rows = checker.evaluate(GEN.parse(code), *shape).rows
        self.assertTrue(any(r[0] == 'GAP' and 'tap drill' in r[1] for r in rows))
        self.assertFalse(any(r[0] is True and 'tap drill' in r[1] for r in rows))

    def test_unprinted_bore_termination_is_gap(self):
        for size in ('6-3', '8-4', '20-8', '16-10'):
            for end in ('MC', 'WMC'):
                code = f'PISS{size}-200-{end}'
                part = GEN.parse(code)
                shape = copy.deepcopy(built(code))
                # Change or omit the flat shoulders, and use a different bore termination.
                # Thread metadata and the printed L, D and V remain unchanged.
                shape[2].clear()
                outer = part.outer / 2
                inner = part.bore / 2
                shape[1][:] = [e for e in shape[1] if e['start'][1] in (outer, inner)]
                for edge in shape[1]:
                    if edge['start'][1] == inner and 0 < edge['start'][0] < part.length:
                        for point in edge.values():
                            point[0] += 1
                shape[0]['bodies'][0]['volume_mm3'] -= 20
                self.assertEqual(failed(code, shape), set(), code)
                rows = {r[1]: r for r in checker.evaluate(part, *shape).rows}
                for name in ('bore outline edge count and positions', 'end faces and annular bore shoulders',
                             'flats normal to the pipe axis', 'axial flat positions',
                             'tap drill diameter and pilot end shape', 'volume from the printed letters'):
                    self.assertEqual(rows[name][0], 'GAP', (code, name))
                for name, _, _ in part.bores:
                    self.assertEqual(rows[f'{name}: bore mouth and shoulder'][0], 'GAP', code)
                    for suffix in ('size', 'from x', 'to x'):
                        self.assertIs(rows[f'{name}: {suffix}'][0], True, code)
                for name in ('L end face to end face',
                             'D outside, middle of the printed limits -0.1/-0.2',
                             'V bore, middle of the printed limits +0.1/+0.3'):
                    self.assertIs(rows[name][0], True, code)

    def test_tapped_volume_stays_between_its_printed_limits(self):
        name = 'volume, no more than the untapped pipe and no less than with M bored out'
        for size, m in (('6-3', 4), ('8-4', 5), ('20-8', 10), ('16-10', 12)):
            for end, ends in (('MC', 1), ('WMC', 2)):
                code = f'PISS{size}-200-{end}'
                part = GEN.parse(code)
                whole = math.pi / 4 * (part.outer ** 2 - part.bore ** 2) * 200
                least = whole - ends * math.pi / 4 * (m ** 2 - part.bore ** 2) * 2 * m
                for volume, bad in ((whole, set()), (least, set()), (whole * 1.001, {name}), (least - whole * .001, {name}), (None, {name})):
                    shape = copy.deepcopy(built(code))
                    shape[0]['bodies'][0]['volume_mm3'] = volume
                    self.assertEqual(failed(code, shape), bad, (code, volume))

    def test_bore_shoulders_may_be_nonplanar_or_have_extra_rings(self):
        code = 'PISS20-8-200-WMC'
        shape = copy.deepcopy(built(code))
        for face in shape[2]:
            face['surface_type'] = 'cone'
        shape[1].append({'start': [21, 4.3, 0], 'mid': [21, -4.3, 0], 'end': [21, 4.3, 0]})
        self.assertEqual(failed(code, shape), set())

    def test_tapped_outside_edges_tolerate_measurement_roundoff(self):
        code = 'PISS20-8-200-WMC'
        shape = copy.deepcopy(built(code))
        outside = GEN.parse(code).outer / 2
        edge = next(e for e in shape[1] if e['start'][1] == outside)
        for point in edge.values():
            point[1] *= 1 + 1e-8
        self.assertEqual(failed(code, shape), set())

    def test_original_accepted_codes_and_geometry_remain_unchanged(self):
        original = (GEN.dir / 'codes.txt').read_text().split('# Tapped ends:')[0]
        old_codes = [line for line in original.splitlines() if line and not line.startswith(('#', '!'))]
        self.assertEqual(len(old_codes), 103)
        for code in old_codes:
            self.assertEqual(self.same(code), (code, None))
            self.assertEqual(failed(code), set(), code)
            self.assertFalse(GEN.parse(code).bores)
        # Canonical digest of the original twelve sketch/solid commands.
        geometry = [c for c in RECIPE if c['command'].startswith(('sketch.', 'solid.'))][:12]
        digest = hashlib.sha256(json.dumps(geometry, sort_keys=True).encode()).hexdigest()
        self.assertEqual(digest, 'e6d6aa43e217b27ba48067bec2a4f2b5418a35e3e66b464d8aecc965fc859e3d')
        for name, expected in (
            ('PLAIN', {'param:d_dev': '-0.15', 'param:v_dev': '0.2', 'suppress:ChamferLeft': True, 'suppress:ChamferRight': True}),
            ('C05', {'param:d_dev': '0', 'param:v_dev': '0', 'param:cham': '0.5', 'suppress:ChamferLeft': False, 'suppress:ChamferRight': False}),
            ('C10', {'param:d_dev': '0', 'param:v_dev': '0', 'param:cham': '1', 'suppress:ChamferLeft': False, 'suppress:ChamferRight': False}),
        ):
            now = ROWS['piss-pipe'][name]
            self.assertTrue(all(now[k] == v for k, v in expected.items()))
            self.assertTrue(all(v for k, v in now.items() if k.startswith(('suppress:Tap', 'suppress:Thread'))))

    def test_reader_and_recipe_static(self):
        path = GEN.dir / 'parametric/piss-pipe'
        self.assertEqual(recipe_static.check(path), [])
        self.assertEqual(rhai_static.check((path / 'generator.rhai').read_text()), [])
        self.assertEqual(RECIPE[-1]['command'], 'config.activate')
        self.assertIn('row', RECIPE[-1]['params'])
        self.assertLessEqual(sum(c['command'] == 'parameters.add' for c in RECIPE), 64)


if __name__ == '__main__':
    unittest.main()

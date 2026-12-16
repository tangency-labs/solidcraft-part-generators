"""Exercise assembly rail probes through host replies, without a model builder."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from vendors.hiwin.qe.guideway.src import check
from vendors.hiwin.qe.guideway.src.guideway import parse

ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/qe/guideway'
# Printed rail columns, pp.116–118: WR, HR, d, D, h, P, E.
RAILS = {
    '15': (15, 12.5, 3.5, 6, 4.5, 60, 20),
    '20': (20, 15.5, 6, 9.5, 8.5, 60, 20),
    '25': (23, 18, 7, 11, 9, 60, 20),
    '30': (28, 23, 7, 11, 9, 80, 20),
    '35': (34, 27.5, 9, 14, 12, 80, 20),
}


class RailHostProbes(unittest.TestCase):
    def exercise(self, code, error=0, missing=False):
        part = parse(code)
        width, height, bore, counterbore, depth, pitch, end = RAILS[part.size]
        end = (1000-((1000-1)//pitch)*pitch)//2
        def body(name, lo, hi):
            return dict(name=name, closed=True, bbox=dict(min=lo, max=hi))
        # The display name differs from the body's recipe selector after insertion.
        rail = body(code, [-width/2, -500, 0], [width/2, 500, height])
        bodies = [rail]
        spec = part.spec
        length = float(part.protection_spec['L_max'])
        for i in range(part.count):
            center = -500 + (i+.5)*1000/part.count
            bodies.append(body(f'Block{i+1}',
                               [-float(spec['W'])/2, center-length/2, float(spec['H1'])],
                               [float(spec['W'])/2, center+length/2, float(spec['H'])]))
        measurement = dict(bodies=bodies)
        faces = [dict(cylinder=dict(radius=diameter/2, axis=[0, 0, 1], origin=[0, y, 0]))
                 for y in range(-500+end, 501-end, pitch)
                 for diameter in (bore+error, counterbore)]
        selectors = []
        artifact_names = []
        def host(design, commands, out, label):
            artifact_names.append(label)
            if label != 'qe-assembly':
                selector = (commands[1]['params']['body']
                            if commands[0]['command'] == 'inspect.measure'
                            and 'items' not in commands[0]['params']
                            else commands[0]['params']['items'][0]['body'])
                self.assertTrue(label.endswith('-' + selector), label)
                label = label.removesuffix('-' + selector)
            if label == 'qe-assembly':
                return [measurement]
            if label in ('qe-rail', 'qe-block'):
                selector = commands[1]['params']['body']
                if label == 'qe-rail':
                    selectors.append(selector)
                    return [measurement, [] if missing else
                            {'faces': faces if selector == 'Rail' else []}]
                return [measurement, {'faces': []}]
            if label == 'qe-rail-depth':
                for command in commands:
                    self.assertEqual({item['body'] for item in command['params']['items']}, {'Rail'})
                return [dict(distance_mm=depth) for _ in commands]
            if label == 'qe-block-clearance':
                return [dict(distance_mm=float(spec['N'])) for _ in commands]
            self.fail(f'Unexpected host request {label}')
        with patch.object(check, 'run_measure', side_effect=host):
            rows = check.check(part, 'design', 'out').rows
        self.assertEqual(len(artifact_names), len(set(artifact_names)), artifact_names)
        self.assertEqual(selectors, ['Rail'])
        return {row[1]: row for row in rows}

    def test_reported_failures_use_real_rail_probes(self):
        codes = [f'QEW{size}CA2R1000ZAP' for size in RAILS]
        codes += [f'QEH{size}CA1R1000ZAP' for size in RAILS]
        codes += ['QEW15CA2R1000ZBUPMIV+KK+RC']
        codes += [f'QEH{size}CA{count}R1000ZAP'
                  for size in RAILS for count in (3, 4)]
        for code in codes:
            with self.subTest(code=code):
                rows = self.exercise(code)
                for label in ('d', 'D', 'h', 'E', 'P'):
                    self.assertIs(rows[label][0], True, rows[label])

    def test_incorrect_bore_remains_a_failure(self):
        rows = self.exercise('QEW15CA2R1000ZAP', error=.02)
        self.assertIs(rows['d'][0], False)

    def test_absent_host_faces_fail_without_crashing(self):
        rows = self.exercise('QEW15CA2R1000ZAP', missing=True)
        for label in ('d', 'D', 'h', 'E', 'P'):
            self.assertIs(rows[label][0], False)
            self.assertIn('unavailable face inspection', rows[label][-1])

    def test_all_assembly_recipe_selectors(self):
        for folder in ROOT.glob('parametric/*assembly'):
            commands = json.loads((folder / (folder.name+'.recipe.json')).read_text())['commands']
            names = [c['params']['body_name'] for c in commands
                     if c['command'] == 'solid.box' and 'body_name' in c['params']]
            print(f'{folder.name} recipe body names: {names}')
            self.assertEqual(names[-1], 'Rail')

    def test_ambiguous_or_malformed_payload_is_unavailable(self):
        for reply in ([], [{}, {}], {}, None, 1, {'faces': None}, [None]):
            self.assertIsNone(check.inspected_faces(reply))
        for reply in ({'faces': []}, [{'faces': []}]):
            self.assertEqual(check.inspected_faces(reply), [])


class IndependentRailRulings(unittest.TestCase):
    def test_reader_pitch_cannot_change_end_distance_ruling(self):
        from vendors.hiwin.qe.guideway.src.guideway import BLOCKS
        for kind, code in (("rail", "QER15R1000P"),
                           ("assembly", "QEW15CA2R1000ZAP")):
            part = rail_component(code) if kind == "rail" else parse(code)
            key = part.block or "QEH15CA"
            with self.subTest(kind=kind), patch.dict(BLOCKS[key], P="71", E="999"):
                rows = {r[1]: r for r in check.evaluate(part, {"E": 20}).rows}
                self.assertIs(rows["E"][0], True)

    def test_reader_end_distance_cannot_hide_missing_pitch(self):
        from vendors.hiwin.qe.guideway.src.guideway import BLOCKS
        part = rail_component("QER15R160P")
        with patch.dict(BLOCKS["QEH15CA"], P="999", E="999"):
            rows = {r[1]: r for r in check.evaluate(
                part, {"mounting_station_count": 1}).rows}
        # 160 mm permits three stations at printed E=20 and P=60.
        # A broken inspection with one station must fail, not declare a GAP.
        self.assertIs(rows["P"][0], False)

    def test_short_rail_pitch_gap_uses_independent_end_distance(self):
        from vendors.hiwin.qe.guideway.src.guideway import BLOCKS
        part = rail_component("QER30R100P")
        with patch.dict(BLOCKS["QEH30CA"], P="1", E="0"):
            rows = {r[1]: r for r in check.evaluate(
                part, {"mounting_station_count": 1}).rows}
        self.assertIs(rows["P"][0], False)


class RailRejectionEvidence(unittest.TestCase):
    def test_each_rejected_inspection_records_its_reason(self):
        part = rail_component('QER15R1000P')
        observed = {'bodies': [dict(closed=True, bbox=dict(
            min=[-7.5, -500, 0], max=[7.5, 500, 12.5]))]}
        def wall(x=0, axis=None):
            return dict(cylinder=dict(radius=1.75, origin=[x, -480, 0],
                                      axis=axis or [0, 0, 1]))
        cases = [({}, [], 'bounds'), (observed, None, 'unavailable'),
                 (observed, [], 'No cylindrical'),
                 (observed, [wall(axis=[1, 0, 0])], 'not vertical'),
                 (observed, [wall(x=1)], 'off-center'),
                 (observed, [wall()], 'two distinct')]
        for measurement, faces, reason in cases:
            with self.subTest(reason=reason):
                evidence = {'rejection': 'stale'}
                actual = check.rail_measurements(part, measurement, faces, evidence)
                self.assertIn(reason, evidence['rejection'])
                self.assertNotIn('d', actual)
                self.assertNotIn('P', actual)

    def test_complete_pattern_clears_rejection_and_retains_measurements(self):
        part = rail_component('QER15R1000P')
        observed = {'bodies': [dict(closed=True, bbox=dict(
            min=[-7.5, -500, 0], max=[7.5, 500, 12.5]))]}
        faces = [dict(cylinder=dict(radius=diameter/2, origin=[0, y, 0],
                                    axis=[0, 0, 1]))
                 for y in range(-480, 481, 60) for diameter in (3.5, 6)]
        evidence = {'rejection': 'stale'}
        actual = check.rail_measurements(part, observed, faces, evidence)
        self.assertIsNone(evidence['rejection'])
        self.assertEqual((actual['d'], actual['D'], actual['E'], actual['P']),
                         (3.5, 6, 20, 60))


class RailFailureMessages(unittest.TestCase):
    def test_rejection_reaches_numeric_failures_without_changing_gaps(self):
        part = parse('QEW15CA2R1000ZAP')
        reason = 'A mounting station does not have two distinct bore diameters.'
        rows = {row[1]: row for row in check.evaluate(
            part, {'h': None, 'rail_inspection_error': reason}).rows}
        for label in ('d', 'D', 'h', 'P', 'E'):
            self.assertIs(rows[label][0], False)
            self.assertEqual(rows[label][-1], reason)
        self.assertEqual(rows['rail_kg_m'][0], 'GAP')
        self.assertEqual(rows['T'][0], 'GAP')
        self.assertEqual(rows['W'][-1], 'Independent model measurement unavailable.')

    def test_incompatible_cut_end_remains_gap_despite_rejected_inspection(self):
        rows = {row[1]: row for row in check.evaluate(
            rail_component('QER30R999P'), {'rail_inspection_error': 'No cylindrical walls.'}).rows}
        self.assertIs(rows['E'][0], False)
        self.assertIs(rows['d'][0], False)
        self.assertEqual(rows['d'][-1], 'No cylindrical walls.')

def rail_component(code):
    """Synthetic rail component for probe tests; never an accepted ordering code."""
    from dataclasses import replace
    import re
    from vendors.hiwin.qe.guideway.src.guideway import parse
    size, mount, length, suffix = re.fullmatch(r'(?:EG|QE)R(\d{2})([RU])(\d+)(.*)', code).groups()
    assembly = parse(f'QEH{size}CA1{mount}{length}ZA{suffix}')
    return replace(assembly, kind='rail', block=None, count=0, preload='NONE')

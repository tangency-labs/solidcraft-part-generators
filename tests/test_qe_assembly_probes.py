"""Assembly inspection must visit actual bodies and retain either block's error."""
import unittest
from unittest.mock import patch
from runtime.check import Rows
from vendors.hiwin.qe.guideway.src import check
from vendors.hiwin.qe.guideway.src.guideway import parse


class AssemblyProbes(unittest.TestCase):
    def fixture(self):
        part = parse('QEH15CA2R1000ZAP')
        def body(name, lo, hi):
            return dict(name=name, closed=True, bbox=dict(min=lo, max=hi))
        measurement = {'bodies': [
            body('second', [-17, 220.2, 4], [17, 279.8, 24]),
            body('rail', [-7.5, -500, 0], [7.5, 500, 12.5]),
            body('first', [-17, -279.8, 4], [17, -220.2, 24]),
        ]}
        return part, measurement

    def test_saved_reply_diagnostic_uses_checker_selection(self):
        from vendors.hiwin.qe.guideway.src.diagnose_assembly import report
        part, measurement = self.fixture()
        result = report(part.code, measurement)
        self.assertTrue(result['selection_valid'])
        self.assertEqual([item['selector'] for item in result['selected']],
                         ['Rail', 'Block1', 'Block2'])
        self.assertEqual(result['selected'][0]['bbox']['min'][2], 0)
        measurement['bodies'].pop()
        self.assertFalse(report(part.code, measurement)['selection_valid'])
        self.assertEqual(report(part.code, measurement)['selected'], [])

    def test_diagnostic_reports_actual_rail_faces_and_probe_requests(self):
        from vendors.hiwin.qe.guideway.src.diagnose_assembly import report
        part, measurement = self.fixture()
        faces = [dict(cylinder=dict(radius=diameter/2, axis=[0, 0, 1],
                                    origin=[0, y, 0]))
                 for y in range(-480, 481, 60) for diameter in (3.5, 6)]
        result = report(part.code, measurement, {'Rail': {'faces': faces}})
        rail = result['inspections'][0]
        self.assertTrue(rail['faces_available'])
        self.assertEqual(rail['measurements']['d'], 3.5)
        self.assertEqual(rail['measurements']['D'], 6)
        self.assertEqual(rail['measurements']['E'], 20)
        self.assertEqual(rail['measurements']['P'], 60)
        self.assertNotIn('h', rail['measurements'])
        self.assertTrue(rail['depth_requests'])
        self.assertFalse(result['inspections'][1]['faces_available'])
        # A display-name key cannot supply the recipe selector's face reply.
        wrong = report(part.code, measurement, {'rail': {'faces': faces}})
        self.assertNotIn('d', wrong['inspections'][0]['measurements'])
        self.assertEqual(wrong['inspections'][0]['depth_requests'], [])

    def test_check_saves_rail_selection_faces_and_finite_depth_evidence(self):
        import json
        import os
        import tempfile
        from pathlib import Path
        part, measurement = self.fixture()
        faces = [dict(cylinder=dict(radius=d/2, axis=[0, 0, 1], origin=[0, y, 0]))
                 for y in range(-480, 481, 60) for d in (3.5, 6)]
        with tempfile.TemporaryDirectory(dir='.lane') as directory:
            folder = Path(directory)
            pid = os.getpid()
            (folder / f'qe-rail-Rail.{pid}.measure.res.json').write_text(
                json.dumps([measurement, {'faces': faces}]))
            depths = [{'distance_mm': 4.5}] * 17
            (folder / f'qe-rail-depth-Rail.{pid}.measure.res.json').write_text(
                json.dumps(depths))
            # A stale reply from another process must never be selected.
            (folder / 'qe-block-Block1.stale.measure.res.json').write_text(
                json.dumps([measurement, {'faces': faces}]))
            rows = check.evaluate(part, {'d': 3.5, 'D': 6, 'h': 4.5, 'E': 20, 'P': 60})
            check.save_assembly_diagnostic(part, measurement, folder, rows)
            result = json.loads((folder / f'qe-assembly-diagnostic-{part.code}.{pid}.json').read_text())
            self.assertEqual(result['selected'][0]['selector'], 'Rail')
            self.assertEqual(result['inspections'][0]['measurements']['d'], 3.5)
            self.assertTrue(result['inspections'][0]['depth_requests'])
            self.assertFalse(result['inspections'][1]['faces_available'])
            self.assertEqual(result['rail_depth_replies'], depths)
            self.assertTrue(next(row[0] for row in result['rail_rows'] if row[1] == 'h'))
            # Invalid engagement still produces a report, without a false selection.
            measurement['bodies'].pop()
            check.save_assembly_diagnostic(part, measurement, folder, rows)
            result = json.loads((folder / f'qe-assembly-diagnostic-{part.code}.{pid}.json').read_text())
            self.assertFalse(result['selection_valid'])
            self.assertEqual(result['selected'], [])

    def test_all_components_and_worst_error(self):
        part, measurement = self.fixture()
        called = []
        def probe(component, design, out, measurement=None, measured=None):
            called.append((component.kind, component.code))
            self.assertEqual(len(measurement['bodies']), 1)
            rows = Rows()
            for spec in check.spec_rows(component):
                value = float(spec['value'])
                if spec['dimension'] == 'B' and component.code == 'Block2':
                    value += .00504
                measured[spec['dimension']] = value
                rows.num(spec['dimension'], float(spec['value']), value, .005, 'test')
            return rows
        with patch.object(check, 'run_measure', return_value=[measurement]), patch.object(check, 'check', side_effect=probe):
            rows = check.assembly_check(part, 'design', 'out').rows
        self.assertCountEqual(called, [('rail', 'Rail'), ('block', 'Block1'), ('block', 'Block2')])
        self.assertFalse(next(r[0] for r in rows if r[1] == 'B'))
        self.assertTrue(next(r[0] for r in rows if r[1] == 'd'))

    def test_missing_probe_on_second_block_fails(self):
        part, measurement = self.fixture()
        def probe(component, *args, **kwargs):
            rows = Rows()
            if component.code != 'Block2':
                kwargs['measured']['B'] = 26
                rows.num('B', 26, 26, .005, 'test')
            return rows
        with patch.object(check, 'run_measure', return_value=[measurement]), patch.object(check, 'check', side_effect=probe):
            rows = check.assembly_check(part, 'design', 'out').rows
        self.assertFalse(next(r[0] for r in rows if r[1] == 'B'))

    def test_display_names_do_not_control_component_selectors(self):
        for display_name in (None, '', 'same ordering code'):
            with self.subTest(display_name=display_name):
                part, measurement = self.fixture()
                for body in measurement['bodies']:
                    body['name'] = display_name
                selected = []
                def probe(component, *args, **kwargs):
                    selected.append((component.code,
                                     kwargs['measurement']['bodies'][0]['bbox']['min'][1]))
                    return Rows()
                with patch.object(check, 'run_measure', return_value=[measurement]), patch.object(check, 'check', side_effect=probe):
                    check.assembly_check(part, 'design', 'out')
                self.assertEqual(selected, [('Rail', -500), ('Block1', -279.8), ('Block2', 220.2)])

    def test_clearance_faces_follow_observed_block_center(self):
        part, measurement = self.fixture()
        body = measurement['bodies'][0]
        commands = check.block_clearance_commands(part, {'bodies': [body]})
        for command in commands:
            for item in command['params']['items']:
                self.assertEqual(item['point'][1], 250)

    def test_rail_selector_uses_recipe_name_even_with_ordering_code_display(self):
        codes = [f'QEW{size}CA2R1000ZAP' for size in ('15', '20', '25', '30', '35')]
        codes.extend(f'QEH{size}CA1R1000ZAP' for size in ('15', '20', '25', '30', '35'))
        codes.append('QEW15CA2R1000ZBUPMIV+KK+RC')
        for code in codes:
            with self.subTest(code=code):
                _, measurement = self.fixture()
                part = parse(code)
                if part.count == 1:
                    measurement['bodies'].pop(2)
                measurement['bodies'][1]['name'] = part.code
                selectors = []
                def probe(component, *args, **kwargs):
                    if component.kind == 'rail':
                        selectors.append(component.code)
                        for row in check.spec_rows(component):
                            kwargs['measured'][row['dimension']] = float(row['value'])
                    return Rows()
                with patch.object(check, 'run_measure', return_value=[measurement]), patch.object(check, 'check', side_effect=probe):
                    rows = check.assembly_check(part, 'design', 'out').rows
                self.assertEqual(selectors, ['Rail'])
                for label in ('d', 'D', 'h', 'E', 'P'):
                    self.assertTrue(next(row[0] for row in rows if row[1] == label))

    def test_rail_selector_matches_both_recipe_body_names(self):
        import json
        from pathlib import Path
        root = Path(__file__).resolve().parents[1] / 'vendors/hiwin/qe/guideway/parametric'
        for name in ('qe-assembly', 'qe-single-assembly'):
            recipe = json.loads((root / name / (name + '.recipe.json')).read_text())
            names = [c['params']['body_name'] for c in recipe['commands']
                     if c['command'] == 'solid.box' and 'body_name' in c['params']]
            self.assertEqual(names[-1], 'Rail')
            self.assertEqual(len(set(names)), len(names))

    def test_blocks_must_engage_rail(self):
        from copy import deepcopy
        part, original = self.fixture()
        # Keep each block's dimensions and closure intact: these failures
        # concern its relationship to the rail, not its standalone envelope.
        for axis, shift in ((0, .1), (1, 300), (1, -800), (2, 10)):
            with self.subTest(axis=axis, shift=shift):
                measurement = deepcopy(original)
                block = measurement['bodies'][0]
                for end in ('min', 'max'):
                    block['bbox'][end][axis] += shift
                self.assertEqual(check.assembly_measurements(part, measurement), {})

    def test_engagement_accepts_all_size_envelopes(self):
        for size in ('15', '20', '25', '30', '35'):
            for count in (1, 2):
                part = parse(f'QEH{size}CA{count}R1000ZAP')
                spec = part.spec
                width, height, bottom = (float(spec[k]) for k in ('W', 'H', 'H1'))
                rail_width, rail_height = (float(spec[k]) for k in ('WR', 'HR'))
                length = float(part.protection_spec['L_max'])
                def body(name, lo, hi):
                    return dict(name=name, closed=True, bbox=dict(min=lo, max=hi))
                bodies = [body('Rail', [-rail_width/2, -500, 0],
                               [rail_width/2, 500, rail_height])]
                for index in range(count):
                    center = 0 if count == 1 else (-250, 250)[index]
                    bodies.append(body(f'Block{index+1}',
                                       [-width/2, center-length/2, bottom],
                                       [width/2, center+length/2, height]))
                with self.subTest(size=size, count=count):
                    self.assertIn('rail_length', check.assembly_measurements(part, dict(bodies=bodies)))

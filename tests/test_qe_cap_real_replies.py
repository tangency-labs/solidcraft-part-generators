"""Observed cap axes and bounding datums from real standalone replies."""
import copy
import json
from pathlib import Path
import unittest
from vendors.hiwin.qe.guideway.src import check
from vendors.hiwin.qe.guideway.src.guideway import parse


class RealCaps(unittest.TestCase):
    def test_axes_and_corrected_roof_selectors(self):
        records = json.loads((Path(__file__).parent/'fixtures/qe_cap_real_replies.json').read_text())
        for code, record in records.items():
            part = parse(code)
            actual = check.block_port_measurements(part, record['measurement'], record['faces'])
            for label, expected in dict(H2=8, H3=8, K1=16.15, K2=5).items():
                self.assertAlmostEqual(actual[label], expected)
            commands = check.block_port_commands(part, record['measurement'], record['whole'], 'Block')
            for i, tag in ((3, 'A'), (7, 'B')):
                roof = next(b['bbox']['max'][2] for b in record['whole']['bodies'] if b['name']=='Block cap'+tag)
                points = [item['point'] for item in commands[i]['params']['items']]
                self.assertAlmostEqual(points[0][2], roof)
                self.assertAlmostEqual(points[1][2], roof-.8)
            for label, axis, coordinate in [('H2', 1, 2), ('H3', 0, 2), ('K2', 0, 1), ('K1', 2, 1)]:
                damaged = copy.deepcopy(record['faces'])
                face = next(f for f in damaged if abs(f['cylinder']['axis'][axis])>.99)
                face['cylinder']['origin'][coordinate] += .1
                wrong = check.block_port_measurements(part, record['measurement'], damaged)
                row = next(r for r in check.evaluate(part, wrong).rows if r[1]==label)
                self.assertIs(row[0], False)
                missing = [f for f in record['faces'] if abs(f['cylinder']['axis'][axis])<.99]
                row = next(r for r in check.evaluate(part, check.block_port_measurements(part, record['measurement'], missing)).rows if r[1]==label)
                self.assertIs(row[0], False)

    def test_real_top_pocket_witnesses(self):
        from unittest.mock import patch
        records = json.loads((Path(__file__).parent/'fixtures/qe_cap_real_replies.json').read_text())
        for code, record in records.items():
            def run(part_record):
                def reply(design, commands, out, name='measure'):
                    if name == 'qe-block':
                        return [part_record['whole'], {'faces': []}]
                    if name.startswith('qe-cap-'):
                        return [part_record['caps'][name[-1]]]
                    if name == 'qe-block-ports':
                        return part_record['ports']
                    return []
                with patch.object(check, 'run_measure', side_effect=reply):
                    rows = check.check(parse(code), 'design.sc', '.lane').rows
                return next(r for r in rows if r[1] == 'K1')
            with self.subTest(code=code):
                row = run(record)
                self.assertIs(row[0], True)
                for index in (3, 7):
                    for value in (0, -1, None, float('nan'), float('inf')):
                        missing = copy.deepcopy(record)
                        missing['ports'][index]['distance_mm'] = value
                        self.assertIs(run(missing)[0], False)
                for tag in 'AB':
                    missing = copy.deepcopy(record)
                    missing['caps'][tag]['faces'] = [f for f in missing['caps'][tag]['faces']
                                                     if abs(f['cylinder']['axis'][2]) < .99]
                    self.assertIs(run(missing)[0], False)
                    moved = copy.deepcopy(record)
                    top = next(f for f in moved['caps'][tag]['faces'] if abs(f['cylinder']['axis'][2]) > .99)
                    top['cylinder']['origin'][1] += .1
                    self.assertIs(run(moved)[0], False)
                    # A second, nominal axis must not hide the damaged port.
                    decoy = copy.deepcopy(next(f for f in record['caps'][tag]['faces']
                                              if abs(f['cylinder']['axis'][2]) > .99))
                    moved['caps'][tag]['faces'].append(decoy)
                    self.assertIs(run(moved)[0], False)
                    malformed = copy.deepcopy(record)
                    top = next(f for f in malformed['caps'][tag]['faces']
                               if abs(f['cylinder']['axis'][2]) > .99)
                    top['cylinder']['origin'][1] = float('nan')
                    self.assertIs(run(malformed)[0], False)

    def test_size30_real_caps_have_no_top_port(self):
        record = json.loads((Path(__file__).parent/'fixtures/qe30_cap_real_replies.json').read_text())
        part = parse('QEH30CA1R1000ZAP')
        self.assertEqual(len(record['faces']), 6)
        self.assertFalse(any(abs(f['cylinder']['axis'][2]) > .99 for f in record['faces']))
        actual = check.block_port_measurements(part, record['measurement'], record['faces'])
        self.assertNotIn('K1', actual)
        row = next(r for r in check.evaluate(part, actual).rows if r[1] == 'K1')
        self.assertIs(row[0], False)

    def test_top_port_cuts_start_below_the_cap_roof(self):
        root = Path('vendors/hiwin/qe/guideway/parametric')
        for path in root.glob('*/*.recipe.json'):
            if path.parent.name == 'qe-guideway':  # Rail-only recipe has no caps.
                continue
            commands = json.loads(path.read_text())['commands']
            ports = [c['params'] for c in commands if c['command'] == 'solid.cylinder'
                     and '_TopPort' in c['params'].get('name', '')]
            self.assertTrue(ports)
            for port in ports:
                self.assertEqual(port['base'][2], '41/42*assembly_height-0.8')
                self.assertEqual(port['height'], '0.8')
            self.assertLess(path.stat().st_size, 190000)

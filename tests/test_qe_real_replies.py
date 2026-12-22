"""Replay real SolidCraft inspections and damage observed features, without CAD."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from vendors.hiwin.qe.guideway.src import check
from vendors.hiwin.qe.guideway.src.guideway import parse

FIXTURE = Path(__file__).parent / 'fixtures' / 'qe_real_replies.json'


def replay(code, records, strict=True):
    def measure(design, commands, out, name='measure'):
        if name not in records:
            raise AssertionError(f'{name}: re-record the fixture')
        expected = records[name]['requests']
        def rounded(value):
            if isinstance(value, float):
                return round(value, 9)
            if isinstance(value, list):
                return [rounded(v) for v in value]
            if isinstance(value, dict):
                return {k: rounded(v) for k, v in value.items()}
            return value
        if strict:
            if rounded(commands) != rounded(expected):
                raise AssertionError(f'{name}: requests changed; re-record the fixture')
        else:
            # Moving an observed feature can move a dependent face-selection
            # point. Only points may differ; command/body/order remain fixed.
            def shape(value):
                if isinstance(value, dict):
                    return {k: shape(v) for k, v in value.items() if k != 'point'}
                if isinstance(value, list):
                    return [shape(v) for v in value]
                return value
            if shape(commands) != shape(expected):
                raise AssertionError(f'{name}: requests changed; re-record the fixture')
        return copy.deepcopy(records[name]['replies'])
    with patch.object(check, 'run_measure', measure), patch.object(check, 'save_assembly_diagnostic'):
        return check.check(parse(code), 'unused.sc', '.lane').rows


def damage(records, name, path, value):
    changed = copy.deepcopy(records)
    target = changed[name]['replies']
    for key in path[:-1]:
        target = target[key]
    previous = target[path[-1]]
    target[path[-1]] = value
    if len(path) >= 3 and path[-3] == 'bbox' and path[-1] == 0:
        # Change the width symmetrically, preserving rail engagement.
        bounds = changed[name]['replies']
        for key in path[:-2]:
            bounds = bounds[key]
        opposite = 'max' if path[-2] == 'min' else 'min'
        bounds[opposite][0] -= value - previous
    return changed


class RealQEReplies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = json.loads(FIXTURE.read_text())

    def test_built_profiles_report_known_defects(self):
        self.assertEqual(set(self.records), {'QEH25CAZAC', 'QEW25CAZAC', 'QEH25CA2R400ZAC'})
        for code, records in self.records.items():
            with self.subTest(code=code):
                rows = replay(code, records)
                self.assertTrue(rows)
                # These are the first profiled build, before the exterior fix.
                # Preserve its actual failures until CI supplies a new build.
                expected = {'QEH25CAZAC': {'H1'},
                            'QEW25CAZAC': set(),
                            'QEH25CA2R400ZAC': {'H1'}}
                # Recorded from the shape with a step on both sides, which p.116-118
                # do not draw: it must fail the right-hand row (shape revision 2).
                right = 'steps on the right side seen from the nipple end (+X)'
                # That build also steps 0.2 mm, where the views draw 0.3 (QEH) and 0.5 (QEW).
                depth = 'side step depth, left side seen from the grease nipple end (-X)'
                failed = {r[1] for r in rows if r[0] is False}
                self.assertEqual({row for row in failed if not row.endswith((right, depth))}, expected[code])
                for changed in (right, depth):
                    self.assertTrue(any(row.endswith(changed) for row in failed), changed)

    def test_changed_request_requires_recording(self):
        records = copy.deepcopy(self.records['QEH25CAZAC'])
        records['qe-block']['requests'][1]['params']['body'] = 'different'
        with self.assertRaisesRegex(AssertionError, 're-record the fixture'):
            replay('QEH25CAZAC', records)

    def test_each_numeric_row_rejects_a_damaged_feature(self):
        mutations = json.loads(FIXTURE.with_name('qe_real_mutations.json').read_text())
        for code, records in self.records.items():
            numeric = {r[1] for r in replay(code, records) if r[0] is True}
            self.assertEqual(numeric, set(mutations[code]))
            for label, (name, path, value) in mutations[code].items():
                with self.subTest(code=code, row=label, feature=path):
                    rows = replay(code, damage(records, name, path, value), strict=False)
                    self.assertTrue(any(r[1] == label and r[0] is False for r in rows))

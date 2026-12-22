"""Replay measured CRG parts and corrupt physical features without SolidCraft."""
import copy
import importlib
import json
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
package = types.ModuleType('crg_real_replay')
package.__path__ = [str(ROOT / 'vendors/hiwin/crg/guideway/src')]
sys.modules[package.__name__] = package
checker = importlib.import_module(package.__name__ + '.check')
reader = importlib.import_module(package.__name__ + '.guideway')
# The replies were measured on a CRGW35CC of an older design: both side walls 0.35 mm in, and the center holes drilled to T (12 mm) without the
# pocket. They stay as a real record of what the checker must refuse; every other row must pass. The same walls and
# chamfers on both sides are wrong on either side, so the recording reads the same after 0.2.0 put the sides right.
OLD_SHAPE = {f'block {i} {row}' for i in (1, 2) for row in (
    'block cylindrical surface count', 'right side wall from the center plane, seen from the nipple end (-Y)', 'left side wall inset below T, seen from the nipple end (+Y)',
    'left step slope, distance from the drawn line (+Y)',
    'left (+Y) bottom chamfer, distance from the drawn line', 'right (-Y) bottom chamfer, distance from the drawn line', 'center holes with a pocket',
    'center holes with a floor above the channel', 'center thread depth', 'center pocket diameter')}
FIXTURES = json.loads((ROOT / 'tests/fixtures/crg_real_replies.json').read_text())


def replay(code, calls):
    """Match the complete ordered request sequence before returning any reply."""
    pending = iter(calls)

    def measure(design, commands, out, name):
        call = next(pending, None)
        if call is None or commands != call['requests']:
            raise AssertionError('measurement requests changed; re-record the fixture')
        return copy.deepcopy(call['replies'])

    with patch.object(checker, 'run_measure', measure):
        rows = checker.check(reader.parse(code), 'unused.sc', 'unused').rows
    if next(pending, None) is not None:
        raise AssertionError('measurement requests removed; re-record the fixture')
    return rows


def corrupt(calls, edits):
    # Each edit is a reply path and replacement feature value, never a row.
    calls = copy.deepcopy(calls)
    for path, value in edits:
        target = calls
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
    return calls


class RealReplies(unittest.TestCase):
    def test_real_parts(self):
        for code, calls in FIXTURES.items():
            with self.subTest(code=code):
                self.assertEqual(OLD_SHAPE, {r[1] for r in replay(code, calls) if r[0] is False})

    def test_request_drift(self):
        for code, calls in FIXTURES.items():
            changed = copy.deepcopy(calls)
            changed[0]['requests'][0]['params']['unexpected'] = True
            with self.assertRaisesRegex(AssertionError, 're-record the fixture'):
                replay(code, changed)

    def test_wrong_features(self):
        cases = json.loads((ROOT / 'tests/fixtures/crg_real_mutations.json').read_text())
        for code, calls in FIXTURES.items():
            checked = {r[1] for r in replay(code, calls) if r[0] is True}
            self.assertEqual(checked, set(cases[code]) - OLD_SHAPE)
            for row, edits in cases[code].items():
                with self.subTest(code=code, row=row):
                    result = dict((r[1], r[0]) for r in replay(code, corrupt(calls, edits)))
                    self.assertIs(result[row], False)


if __name__ == '__main__':
    unittest.main()

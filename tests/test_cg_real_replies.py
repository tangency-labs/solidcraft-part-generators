"""Replay actual SolidCraft measurements and corrupt individual geometric features."""
import copy
from functools import lru_cache
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from runtime import registry

FIXTURE = Path(__file__).with_name('fixtures') / 'cg_real_replies.json'


@lru_cache(maxsize=None)
def generator_for(code):
    return registry.Generator(Path(__file__).resolve().parents[1] /
                              'vendors/hiwin/cg/guideway')


def replay(code, sessions):
    generator = generator_for(code)
    pending = list(sessions)

    def measure(design, commands, out, name='measure'):
        for index, session in enumerate(pending):
            if commands == session['requests']:
                return pending.pop(index)['replies']
        raise AssertionError('Measurement requests changed; re-record the fixture: ' + repr(commands))

    # Generator modules import run_measure directly.
    with patch.dict(generator.entry('check').__globals__, run_measure=measure):
        rows = generator.check(generator.parse(code), 'unused.sc', 'unused').rows
    if pending:
        raise AssertionError('Unused requests; re-record the fixture')
    return rows


def mutate(sessions, mutation):
    """Alter geometry only; no expected values or checker rows are edited."""
    data = copy.deepcopy(sessions)
    s, r, collection, index, field, axis = mutation
    item = data[s]['replies'][r][collection][index]
    if field == 'remove':
        del data[s]['replies'][r][collection][index]
    elif field.startswith('bbox.'):
        item['bbox'][field.split('.')[1]][axis] += .1
    elif field == 'radius':
        item['cylinder']['radius'] += .05
    elif field == 'origin':
        item['cylinder']['origin'][axis] += .1
    else:
        item[field][axis] += .1
    return data


class CGRealReplies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixtures = json.loads(FIXTURE.read_text())

    def test_real_parts(self):
        for code, sessions in self.fixtures.items():
            with self.subTest(code=code):
                rows = replay(code, sessions)
                self.assertTrue(rows)
                self.assertEqual([r for r in rows if r[0] is False], [])

    def test_every_measured_row_rejects_a_wrong_feature(self):
        mutations = json.loads(FIXTURE.with_name('cg_real_mutations.json').read_text())
        self.assertEqual(set(mutations), set(self.fixtures))
        for code, cases in mutations.items():
            baseline = {r[1] for r in replay(code, self.fixtures[code]) if r[0] is True}
            self.assertEqual(set(cases), baseline)
            for label, mutation in cases.items():
                with self.subTest(code=code, row=label, mutation=mutation):
                    rows = replay(code, mutate(self.fixtures[code], mutation))
                    self.assertIs(next(r[0] for r in rows if r[1] == label), False)

    def test_changed_request_requires_recording(self):
        code = next(iter(self.fixtures))
        sessions = copy.deepcopy(self.fixtures[code])
        sessions[0]['requests'][0]['params']['new_request'] = True
        with self.assertRaisesRegex(AssertionError, 're-record the fixture'):
            replay(code, sessions)

    def test_profile_intersections_preserve_exact_depth_rows(self):
        # These saved rims are partial (CGW underside) or nonhorizontal
        # (rail top). They must prove the printed depths without relaxation.
        for code, label, expected in (
                ('CGW25CAZ0C', 'block hole 1 depth', '9.3'),
                ('CGR25R280P', 'rail depth 1', '9')):
            with self.subTest(code=code):
                row = next(r for r in replay(code, self.fixtures[code]) if r[1] == label)
                self.assertIs(row[0], True)
                self.assertEqual(row[2], expected)
                self.assertEqual(row[4], '+-1e-06')

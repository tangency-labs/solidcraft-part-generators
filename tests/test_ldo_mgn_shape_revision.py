"""LDO MGN shape revision 2: the carriage end faces have no lube bore (LDO's sheets show none). A saved part keeps its two bores.
No SolidCraft needed (tools/rebuild-check proves the same on saved designs)."""
import importlib.util
import sys
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import shape_revision as rev
import test_ldo_mgn as base

PACKAGE = 'vendors/ldo/mgn/rail-set/parametric/ldo-mgn-set'
COMMANDS = rev.commands(PACKAGE)
LAST = '12H'                                                        # the last released configuration row
# SHA-256 of the released recipe up to its last row (0.2.2), and of its rules at revision 1
RELEASED = '7d46ae85f461ac9b340c0dda368b60812486bbcbbdd47a5a227443033ad97fb2'
LUBE = [c['params']['name'] for c in COMMANDS if c['command'] == 'solid.cylinder' and c['params']['name'].startswith('Lube')]


def rule_on(condition, values):
    if condition['type'] == 'all':
        return all(rule_on(c, values) for c in condition['conditions'])
    if condition['type'] == 'not':
        return not rule_on(condition['condition'], values)
    a, b = values[condition['parameter']], rev.number(condition['expression'], values)
    return {'eq': abs(a - b) < 1e-9, 'ge': a >= b, 'gt': a > b, 'le': a <= b}[condition['operator']]


def suppressed(feature, values):
    rules = [r for c in COMMANDS if c['command'] == 'config.rule' for r in c['params']['rules'] if r['effect']['feature'] == feature]
    hits = [r['effect']['value'] for r in rules if rule_on(r['condition'], values)]
    assert len(hits) == 1, (feature, values, hits)
    return hits[0]


class LdoShapeRevision(unittest.TestCase):
    def test_new_parts_have_no_lube_bore(self):
        self.assertEqual(len(LUBE), 8)
        for name in LUBE:
            self.assertTrue(suppressed(name, {'block_count': 1, 'shape_revision': 2}), name)

    def test_a_saved_part_keeps_its_bores(self):
        for count in range(5):
            for name in LUBE:
                self.assertEqual(suppressed(name, {'block_count': count, 'shape_revision': 1}), count < int(name[4]), name)

    def test_revision_1_is_the_released_recipe(self):
        self.assertEqual(rev.digest(rev.released(COMMANDS, LAST)), RELEASED)
        added = [c['params'] for c in COMMANDS if c['command'] == 'parameters.add' and c['params']['name'] == 'shape_revision']
        self.assertEqual([p['expression'] for p in added], ['1'])
        self.assertFalse([c for c in COMMANDS if c['command'] == 'config.row' and 'param:shape_revision' in c['params']['values']])

    def test_new_input_gets_revision_2(self):
        design = base.rhai_reader.readers(base.GEN)['ldo-mgn-set']
        found = design.templates.match('SLR9H-1R-450')
        design.operations, design.matched = 0, found[0]
        reply = design.call('resolve', {**found[1], 'options': {'caps': False}})
        self.assertEqual(reply['parameters']['shape_revision'], '2')
        self.assertNotIn('lube', reply['properties']['description'])
        self.assertEqual(base.ldo.parse('SLR9H-1R-450').shape_revision, 2)

    def test_the_checker_expects_bores_only_at_revision_1(self):
        spec = importlib.util.spec_from_file_location('ldo_mgn_check_rev', base.GEN / 'src/check.py')
        check = importlib.util.module_from_spec(spec)
        with unittest.mock.patch.dict(sys.modules, {'catalogue': base.ldo}):
            spec.loader.exec_module(check)
        bore = {'cylinder': {'origin': [0, 0, 8], 'axis': [1, 0, 0], 'radius': .7}}

        def rows(revision, faces):
            part = base.ldo.parse('SLR9H-1R-450')
            part.shape_revision = revision
            reply = [{'bodies': []}, {'faces': []}, {'faces': []}, {'faces': faces}, {'faces': faces}]
            check.run_measure = lambda *args: reply
            return [r[0] for r in check.check(part, base.DESIGN, None).rows if ' lubrication ' in r[1]]

        for revision, bored in ((1, True), (2, False)):
            for faces in ([bore], []):
                results = rows(revision, faces)
                self.assertEqual(len(results), 3)
                self.assertEqual(all(results), bool(faces) == bored, (revision, faces))


if __name__ == '__main__':
    unittest.main()

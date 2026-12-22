"""tools/rebuild-check --refused-now, --moved-now, --new-shape and --corrected-now, with a stand-in for SolidCraft: it must fail for each way a saved design
could break."""
import contextlib
import importlib.machinery
import importlib.util
import io
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
LOADER = importlib.machinery.SourceFileLoader('rebuild_check', str(ROOT / 'tools/rebuild-check'))
SPEC = importlib.util.spec_from_loader('rebuild_check', LOADER)
rebuild = importlib.util.module_from_spec(SPEC)
sys.dont_write_bytecode, before = True, sys.dont_write_bytecode
LOADER.exec_module(rebuild)
sys.dont_write_bytecode = before
DESIGN = 'vendors/misumi/hnt/nut/parametric/hnt-nut'


def body(volume, x=0, side=0):
    return {'volume_mm3': volume, 'center_of_mass': [x + .5, .5 + side, .5], 'bbox': {'min': [x, 0, 0], 'max': [x + 1, 1, 1]}, 'faces': 6, 'edges': 12, 'vertices': 8}


class Host:
    """Follows the block's length and the held part through the commands, like SolidCraft's saved designs."""
    def __init__(self, accepts=False, part_after_change=100.0, part_after_update=100.0, block_follows=True, new=(90.0,)):
        self.accepts, self.block_follows = accepts, block_follows
        self.change, self.update = part_after_change, part_after_update
        self.length, self.part, self.new = 20, 100.0, new

    def run(self, commands, design=None, save=None):
        out = []
        for command in commands:
            name, params = command['command'], command['params']
            if name == 'generator.parse':
                out.append({'ok': True} if self.accepts else {'ok': False, 'message': 'did you mean HNTT6-6?'})
                continue
            if name == 'component.update_links':
                self.part = self.update
            if name == 'parameters.change':
                if self.block_follows:
                    self.length = int(params['expression'].split()[0])
                if self.part == 100.0:
                    self.part = self.change
            out.append({})
        return out

    def measure(self, design):
        if design.stem == 'fresh':
            return {f'Nut {i}': body(v) for i, v in enumerate(self.new)}
        return {'Nut': body(self.part), rebuild.OWN: body(self.length * 100.0)}


def mirrored_new_input(host):
    """New input with the volume and box of the corrected part and another center of mass."""
    measure = host.measure
    host.measure = lambda design: {'Nut': body(90.0, side=.1)} if design.stem == 'fresh' else measure(design)
    return host


class RefusedNow(unittest.TestCase):
    OPTION = '--refused-now'

    def check(self, host, *more):
        argv = ['rebuild-check', str(ROOT / DESIGN), '--old-ref', 'HEAD', '--code', 'HNTT66', self.OPTION, *more]
        text = io.StringIO()
        with mock.patch.object(sys, 'argv', argv), mock.patch.object(rebuild, 'run', host.run), \
             mock.patch.object(rebuild, 'measure', host.measure), mock.patch.object(rebuild, 'old_design'), \
             mock.patch.object(rebuild.model, 'build_design'), contextlib.redirect_stdout(text), contextlib.redirect_stderr(text):
            rebuild.main()
        return text.getvalue()

    def test_an_unchanged_part_and_a_refusal_pass(self):
        self.assertIn('new input is refused: did you mean HNTT6-6?', self.check(Host()))

    def test_a_code_that_is_still_accepted_fails(self):
        with self.assertRaisesRegex(SystemExit, 'still accepted'):
            self.check(Host(accepts=True))

    def test_a_part_that_changes_with_another_feature_fails(self):
        with self.assertRaisesRegex(SystemExit, 'changed: Nut: volume'):
            self.check(Host(part_after_change=90.0))

    def test_a_part_that_changes_on_update_fails(self):
        with self.assertRaisesRegex(SystemExit, 'updated: Nut: volume'):
            self.check(Host(part_after_update=90.0))

    def test_an_own_feature_that_does_not_follow_fails(self):
        with self.assertRaisesRegex(SystemExit, 'expected 3500.0 for 35 mm'):
            self.check(Host(block_follows=False))


class MirroredFeature(unittest.TestCase):
    """A port that changes sides keeps the volume, the box and every count (HIWIN QH 0.2.0)."""
    def test_a_saved_part_that_is_mirrored_fails(self):
        self.assertEqual(rebuild.differences({'Cap': body(100)}, {'Cap': body(100)}), [])
        found = rebuild.differences({'Cap': body(100, side=.1)}, {'Cap': body(100, side=-.1)})
        self.assertEqual(len(found), 1)
        self.assertIn('Cap: center of mass', found[0])

    def test_a_mirrored_new_input_is_a_new_shape(self):
        self.assertEqual(rebuild.new_shape({'Cap': body(100, side=.1)}, {'Cap': body(100, side=-.1)}), [])
        self.assertIn('the correction is not drawn', rebuild.new_shape({'Cap': body(100)}, {'Cap': body(100, side=1e-9)})[0])


class NewShape(RefusedNow):
    """A corrected shape: the saved part stays, the same code as new input gives as many bodies with another volume. The saved design is held to
    the same rules as with --refused-now (the inherited tests)."""
    OPTION = '--new-shape'

    def test_an_unchanged_part_and_a_refusal_pass(self):
        self.assertIn('new input has the new shape: 90.000 mm3, held 100.000 mm3', self.check(Host()))

    def test_a_code_that_is_still_accepted_fails(self):
        self.check(Host(accepts=True))                 # here it must be accepted

    def test_new_input_with_the_released_shape_fails(self):
        with self.assertRaisesRegex(SystemExit, 'the correction is not drawn'):
            self.check(Host(new=(100.0,)))

    def test_new_input_with_another_number_of_bodies_fails(self):
        with self.assertRaisesRegex(SystemExit, 'new input gives 2 body'):
            self.check(Host(new=(50.0, 40.0)))

    def test_it_is_not_combined_with_the_other_checks(self):
        for more in (('--refused-now',), ('--control', 'a=b')):
            with self.assertRaises(SystemExit):
                self.check(Host(), *more)


class CorrectedNow(NewShape):
    """A correction that saved parts get too: unchanged until the links are updated, then the same as new input."""
    OPTION = '--corrected-now'

    def test_an_unchanged_part_and_a_refusal_pass(self):
        text = self.check(self.host())
        self.assertIn('then the same as new input:\n  Nut: volume 100.0 -> 90.0 mm3', text)

    @staticmethod
    def host(new=90.0, x=0, **options):
        host = Host(new=(new,), **{'part_after_update': 90.0, **options})
        measure = host.measure
        host.measure = lambda design: {'Nut': body(new, x)} if design.stem == 'fresh' else measure(design)
        return host

    def test_a_code_that_is_still_accepted_fails(self):
        self.check(self.host(accepts=True))            # here it must be accepted

    def test_a_part_that_changes_with_another_feature_fails(self):
        with self.assertRaisesRegex(SystemExit, 'changed: Nut: volume 100.0 -> 90.0'):
            self.check(self.host(part_after_change=90.0))

    def test_a_part_that_changes_on_update_fails(self):
        """Here: a part that does not get the correction, or gets another one."""
        for volume in (100.0, 95.0):
            with self.assertRaisesRegex(SystemExit, f'updated: Nut: volume 90.0 -> {volume}'):
                self.check(self.host(part_after_update=volume))

    def test_an_own_feature_that_does_not_follow_fails(self):
        with self.assertRaisesRegex(SystemExit, 'expected 3500.0 for 35 mm'):
            self.check(self.host(block_follows=False))

    def test_new_input_with_the_released_shape_fails(self):
        with self.assertRaisesRegex(SystemExit, 'proves nothing about a corrected part'):
            self.check(self.host(new=100.0))

    def test_new_input_with_another_number_of_bodies_fails(self):
        with self.assertRaisesRegex(SystemExit, 'new input: bodies'):
            self.check(Host(new=(50.0, 40.0)))

    def test_a_correction_that_changes_the_outside_fails(self):
        with self.assertRaisesRegex(SystemExit, r'new input: Nut: bbox min\[0\] 0 -> 1 mm'):
            self.check(self.host(x=1))

    def test_a_held_part_that_is_not_mirrored_like_new_input_fails(self):
        with self.assertRaisesRegex(SystemExit, 'updated: Nut: center of mass'):
            self.check(mirrored_new_input(self.host()))

    def test_it_is_not_combined_with_the_other_checks(self):
        for more in (('--refused-now',), ('--new-shape',), ('--control', 'a=b')):
            with self.assertRaises(SystemExit):
                self.check(self.host(), *more)


class SavedChange(unittest.TestCase):
    """The held part gets one correction (100 to 90 mm3) but keeps its shape revision, so new input (80 mm3) differs from it."""
    check, OPTION = RefusedNow.check, '--corrected-now'

    def host(self, **options):
        return CorrectedNow.host(new=80.0, **options)

    def test_the_expected_change_passes(self):
        self.assertIn('then -10.0 mm3 in volume', self.check(self.host(), '--saved-change', '-10'))

    def test_another_change_or_none_fails(self):
        for volume in (100.0, 95.0):
            with self.assertRaisesRegex(SystemExit, 'updated: the volume changed by .* expected -10'):
                self.check(self.host(part_after_update=volume), '--saved-change', '-10')

    def test_a_change_before_the_update_fails(self):
        with self.assertRaisesRegex(SystemExit, 'changed: Nut: volume 100.0 -> 90.0'):
            self.check(self.host(part_after_change=90.0), '--saved-change', '-10')

    def test_new_input_must_differ(self):
        with self.assertRaisesRegex(SystemExit, 'use --corrected-now alone'):
            self.check(CorrectedNow.host(), '--saved-change', '-10')

    def test_new_input_that_differs_only_in_the_side_of_a_feature_passes(self):
        """CRGW35: the corrected held part has the volume of new input, which has its walls mirrored."""
        self.assertIn('then -10.0 mm3 in volume', self.check(mirrored_new_input(CorrectedNow.host()), '--saved-change', '-10'))

    def test_it_needs_corrected_now(self):
        with mock.patch.object(self, 'OPTION', '--new-shape'), self.assertRaises(SystemExit):
            self.check(self.host(), '--saved-change', '-10')


class SetHost:
    """A rail with two blocks. The saved design has the second block at 100 mm, new input at `fresh`."""
    def __init__(self, fresh=107, after_change=100, after_update=100, names=('Rail', 'Block 1', 'Block 2')):
        self.fresh, self.change, self.update, self.names = fresh, after_change, after_update, names
        self.at, self.length, self.inserted = 100, 20, 0

    def run(self, commands, design=None, save=None):
        for command in commands:
            if command['command'] == 'generator.insert':
                self.inserted += 1
            if command['command'] == 'component.update_links':
                self.at = self.update
            if command['command'] == 'parameters.change':
                self.length = int(command['params']['expression'].split()[0])
                if self.at == 100:
                    self.at = self.change
        return [{} for _ in commands]

    def measure(self, design):
        if design.stem == 'fresh':
            return dict(zip(self.names, (body(900.0), body(100.0), body(100.0, self.fresh))))
        return {'Rail': body(900.0), 'Block 1': body(100.0), 'Block 2': body(100.0, self.at), rebuild.OWN: body(self.length * 100.0)}


class MovedNow(unittest.TestCase):
    """Volume, faces and edges of a moved block are the same: only its position shows the defect."""
    def check(self, host):
        argv = ['rebuild-check', str(ROOT / DESIGN), '--old-ref', 'HEAD', '--code', 'HNTT66', '--moved-now']
        text = io.StringIO()
        with mock.patch.object(sys, 'argv', argv), mock.patch.object(rebuild, 'run', host.run), \
             mock.patch.object(rebuild, 'measure', host.measure), mock.patch.object(rebuild, 'old_design'), \
             mock.patch.object(rebuild.model, 'build_design'), contextlib.redirect_stdout(text), contextlib.redirect_stderr(text):
            rebuild.main()
        return text.getvalue()

    def test_blocks_that_stay_pass(self):
        host = SetHost()
        self.assertIn('new input has 1 body(ies) at another place; none moved in the saved design', self.check(host))
        self.assertEqual(host.inserted, 2)

    def test_a_block_that_moves_with_another_feature_fails(self):
        with self.assertRaisesRegex(SystemExit, r'changed: Block 2: bbox min\[0\] 100 -> 107 mm'):
            self.check(SetHost(after_change=107))

    def test_a_block_that_moves_on_update_fails(self):
        with self.assertRaisesRegex(SystemExit, r'updated: Block 2: bbox min\[0\] 100 -> 107 mm'):
            self.check(SetHost(after_update=107))

    def test_new_input_at_the_old_place_fails(self):
        with self.assertRaisesRegex(SystemExit, 'every body at the old place'):
            self.check(SetHost(fresh=100))

    def test_new_input_with_other_bodies_fails(self):
        with self.assertRaisesRegex(SystemExit, 'has other bodies'):
            self.check(SetHost(names=('Rail', 'Block 1', 'Block 3')))


if __name__ == '__main__':
    unittest.main()

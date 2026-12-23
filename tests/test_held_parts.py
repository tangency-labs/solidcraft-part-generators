"""tools/held-parts without SolidCraft: which saved parts it takes and what it calls a change."""
import tempfile
import unittest
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
from unittest import mock

loader = SourceFileLoader('held_parts', str(Path(__file__).resolve().parent.parent / 'tools' / 'held-parts'))
held = module_from_spec(spec_from_loader('held_parts', loader))
loader.exec_module(held)


def body(volume, y=.5, top=1):
    return {'volume_mm3': volume, 'center_of_mass': [.5, y, .5], 'bbox': {'min': [0, 0, 0], 'max': [1, 1, top]}, 'faces': 6, 'edges': 12, 'vertices': 8}


class Choice(unittest.TestCase):
    ROWS = [(f'{row}{i}', row) for row in 'AB' for i in range(5)] + [('C0', 'C')]

    def test_first_and_last_of_every_row(self):
        self.assertEqual(held.pick(self.ROWS, 2), ['A0', 'A4', 'B0', 'B4', 'C0'])
        self.assertEqual(held.pick(self.ROWS, 1), ['A0', 'B0', 'C0'])
        self.assertEqual(held.pick(self.ROWS, 2, {'A2'}), ['A0', 'A2', 'A4', 'B0', 'B4', 'C0'])

    def test_the_shards_together_are_the_whole_and_keep_a_code_in_one_place(self):
        work = [('one', ['a', 'b', 'c']), ('two', ['c', 'd', 'e'])]
        parts = [held.shares(work, i, 3) for i in (1, 2, 3)]
        self.assertEqual(sorted((d, c) for part in parts for d, codes in part for c in codes), sorted((d, c) for d, codes in work for c in codes))
        self.assertEqual(sum(any('c' in codes for _, codes in part) for part in parts), 1)

    def test_a_reader_the_evaluator_cannot_run_still_gives_a_group(self):
        with mock.patch.object(held.rhai_reader, 'read', side_effect=KeyError('ceil')):
            self.assertEqual(held.place(Path('x'), 'HGH15CA+ZZ'), (None, 'HGH15'))

    def test_the_file_of_corrections(self):
        with tempfile.NamedTemporaryFile('w', suffix='.txt') as f:
            f.write('# center holes\nQWW35CC -12.5   # two holes\n\n')
            f.flush()
            self.assertEqual(held.read_corrected(f.name), {'QWW35CC': -12.5})
        self.assertEqual(held.read_corrected(None), {})


class Verdict(unittest.TestCase):
    def test_a_part_that_stays_passes(self):
        self.assertEqual(held.verdict({'B': body(10)}, {'B': body(10)}, None), [])

    def test_volume_and_mirror_image_fail(self):
        self.assertTrue(held.verdict({'B': body(10)}, {'B': body(9)}, None))
        self.assertIn('center of mass', held.verdict({'B': body(10, .4)}, {'B': body(10, .6)}, None)[0])

    def test_a_named_correction_must_have_its_size_and_stay_inside(self):
        self.assertEqual(held.verdict({'B': body(10)}, {'B': body(8)}, -2), [])
        self.assertIn('expected -2', held.verdict({'B': body(10)}, {'B': body(10)}, -2)[0])
        self.assertIn('bbox', held.verdict({'B': body(10)}, {'B': body(8, top=2)}, -2)[0])

    def test_no_body_fails(self):
        self.assertTrue(held.verdict({}, {}, None))



class Refusals(unittest.TestCase):
    def check(self, error):
        quiet = mock.patch('builtins.print')
        with quiet, mock.patch.object(held.model, '_run', return_value=(None, error)), mock.patch.object(held.model, 'build_design'), \
                mock.patch.object(held.rebuild, 'replace_contents'):
            return held.check(Path('/old'), Path('vendors/a/b/c/parametric/crg-block'), ['QWW35CC'], {})

    def test_a_code_of_another_design_is_skipped(self):
        text = 'invalid parameters for `generator.insert`: `QWW35CC` is not a HIWIN CRG block ordering code'
        self.assertEqual(self.check({'command': 'generator.insert', 'error': text, 'step': 1}), {})   # as SolidCraft sends it
        self.assertEqual(self.check(text), {})
        self.assertEqual(self.check({'error': 'invalid parameters for `generator.insert`: This design accepts assemblies only'}), {})

    def test_a_code_nobody_took_is_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            old, g = Path(tmp), Path('vendors/a/b/c')
            for name in ('one', 'two'):
                (old / g / 'parametric' / name).mkdir(parents=True)
                (old / g / 'parametric' / name / 'generator.toml').touch()
            one = g / 'parametric' / 'one'
            work, results = [(one, ['A', 'B', 'C'])], {one: {'A': []}}
            self.assertEqual(held.untaken(old, work, {g: {'one'}}, results, {'C': 1}), (['B'], ['C']))
            self.assertEqual(held.untaken(old, work, {g: {'one', 'two'}}, results, {}), ([], ['B', 'C']))

    def test_a_design_for_a_newer_solidcraft_is_left_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            toml = Path(tmp) / 'generator.toml'
            toml.write_text('min_solidcraft = "0.57.0"\n')
            self.assertEqual(held.newer_than('0.55.0', Path(tmp)), '0.57.0')
            self.assertIsNone(held.newer_than('0.57.0', Path(tmp)))
            self.assertIsNone(held.newer_than('0.100.0', Path(tmp)))
            toml.write_text('id = "x"\n')
            self.assertIsNone(held.newer_than('0.55.0', Path(tmp)))

    def test_a_part_that_does_not_rebuild_fails_and_the_next_one_is_still_checked(self):
        same = {'a': body(1)}
        with mock.patch('builtins.print'), mock.patch.object(held.model, '_run', return_value=(None, None)), \
                mock.patch.object(held.model, 'build_design'), mock.patch.object(held.rebuild, 'replace_contents'), \
                mock.patch.object(held.rebuild, 'measure', return_value=same), \
                mock.patch.object(held.rebuild, 'run', side_effect=[SystemExit('body `Extrusion5050`: the operation failed'), None]):
            out = held.check(Path('/old'), Path('vendors/a/b/c/parametric/x'), ['A', 'B'], {})
        self.assertIn('does not rebuild', out['A'][0])
        self.assertEqual(out['B'], [])

    def test_any_other_error_stops(self):
        with self.assertRaises(SystemExit):
            self.check({'command': 'generator.insert', 'error': 'the sketch does not close', 'step': 1})


if __name__ == '__main__':
    unittest.main()

"""The checker against the recipes' own coordinates (offline), and against damaged ones."""
import copy
import unittest
from unittest.mock import patch

from runtime.check import CONFLICT, GAP, label
from tests import ag_recipe_eval as ev
from vendors.hiwin.ag.guideway.src.catalogue import parse
from vendors.hiwin.ag.guideway.src.check import circle, evaluate

CODES = ['AG20H2R1000/R1000Z0PII', 'AG25C2R1000/R1000ZAPII', 'AG25H2R1000/R1000ZBPII',
         'AG30C2R1000/R1000Z0PII', 'AG30H2R1000/R1000Z0PII', 'AG20H1R220/R280Z0PI',
         'AG25C1R340/R340ZAPI', 'AG25H1R640/R460ZBPI', 'AG30C1R440/R600Z0PI', 'AG30H1R760/R760Z0PI']


def failures(rows):
    return [(r[1], r[2], r[3]) for r in rows.rows if label(r[0]) == 'FAIL']


class CheckTests(unittest.TestCase):
    def test_every_size_and_grid_meets_every_printed_dimension(self):
        for code in CODES:
            with self.subTest(code=code):
                part = parse(code)
                rows = evaluate(part, *ev.run(part))
                self.assertEqual(failures(rows)[:12], [])
                conflicts = [r[1] for r in rows.rows if r[0] == CONFLICT]
                self.assertEqual(len(conflicts), 0 if part.model == "AG20H" else 4 * part.blocks ** 2)
                self.assertTrue(all(' H3 ' in name for name in conflicts))

    def test_side_screws_stay_inside_both_end_caps_and_use_other_base(self):
        for code in CODES[:5]:
            part = parse(code)
            from vendors.hiwin.ag.guideway.src.catalogue import SIZES
            spec = SIZES[part.model]
            h = float(spec['H'])
            expected = 34 if part.model == 'AG20H' else h - float(spec['H3'])
            screws = [c['params'] for c in ev.recipe(part.model)
                      if c['command'] == 'solid.cylinder' and 'K2 screw' in c['params'].get('name', '')]
            self.assertEqual(len(screws), 32)
            for screw in screws:
                z = screw['base'][2]
                own_height = z if ' X ' in screw['name'] else h - z
                other_height = h - own_height
                self.assertAlmostEqual(other_height, expected)
                self.assertGreater(own_height - screw['diameter'] / 2, float(spec['H1']))
                # The cap edge lies C4 - C3 from the base H3 starts at; the cap is beyond it.
                self.assertGreater(other_height - screw['diameter'] / 2,
                                   float(spec['C4']) - float(spec['C3']))

    def test_ag20_side_screw_damage_fails_h3_without_changing_h2(self):
        part = parse(CODES[0])
        commands = copy.deepcopy(ev.recipe(part.model))
        for command in commands:
            params = command['params']
            if 'K2 screw' in params.get('name', '') and command['command'] == 'solid.cylinder':
                params['base'][2] += 0.4
        rows = evaluate(part, *ev.run(part, commands))
        names = [name for name, _, _ in failures(rows)]
        self.assertTrue(any(' H3 ' in name for name in names))
        self.assertFalse(any(' H2 ' in name for name in names))

    def test_two_by_two_grid_names_four_blocks(self):
        for code in CODES[:5]:
            with self.subTest(code=code):
                part = parse(code)
                commands = ev.recipe(part.model)
                steel = [c['params']['body_name'] for c in commands
                         if c['command'] == 'solid.box' and c['params']['operation'] == 'new']
                self.assertEqual(steel, ['Block 1', 'Block 2', 'Block 3', 'Block 4'])
                bodies, _ = ev.run(part)
                self.assertEqual({n for n in bodies if n.startswith('Block') and 'nipple' not in n},
                                 set(steel))
                self.assertEqual(len([n for n in bodies if 'rail' in n]), 4)

    def test_native_inspection_duplicate_fourth_block_is_a_failure(self):
        from vendors.hiwin.ag.guideway.src import check as checker
        for code in CODES[:5]:
            with self.subTest(code=code):
                part = parse(code)
                bodies, probes = ev.run(part)
                records = list(copy.deepcopy(bodies).values())
                next(b for b in records if b['name'] == 'Block 4')['name'] = 'Block 3'

                def measure(design, commands, out, stem):
                    if stem == 'ag-bodies':
                        return [dict(bodies=records)]
                    return [{key: probes.get(c['params']['body'], {}).get(key, [])}
                            for c in commands
                            for key in [c['command'].split('.')[1]]]

                with patch.object(checker, 'run_measure', side_effect=measure):
                    names = [n for n, _, _ in failures(checker.check(part, None, None))]
                self.assertIn('unique body names', names)
                self.assertIn('one body Block 4', names)
                self.assertIn('Block 4 L along X', names)

    def test_unpublished_masses_are_gaps_never_passes(self):
        part = parse(CODES[0])
        rows = evaluate(part, *ev.run(part))
        masses = [r for r in rows.rows if 'mass' in r[1]]
        self.assertEqual(len(masses), 2)
        self.assertTrue(all(r[0] == GAP and label(r[0]) == 'GAP' for r in masses))

    def test_every_printed_label_has_a_measured_row(self):
        part = parse('AG25H2R1000/R1000Z0PII')
        names = ' | '.join(r[1] for r in evaluate(part, *ev.run(part)).rows)
        for key in ('H1', 'N', 'L along', 'L1', 'L2', 'K1', 'K2', 'B', 'B1', 'C ', 'C1', 'C3', 'C4', 'M',
                    'l near', 'H2', 'H3', 'G', 'WR', 'HR', 'D', ' h', ' d', ' P ', 'assembly H'):
            self.assertIn(' ' + key.strip(), ' ' + names, key)

    def test_a_missing_block_fails_without_borrowing_another(self):
        part = parse(CODES[1])
        bodies, probes = ev.run(part)
        del bodies['Block 4']
        names = [n for n, _, _ in failures(evaluate(part, bodies, probes))]
        self.assertIn('one body Block 4', names)
        self.assertIn('Block 4 L along X', names)
        self.assertFalse(any(n.startswith('Block 3') for n in names))

    def test_damaged_geometry_fails_the_matching_rows(self):
        part = parse('AG30H1R760/R760Z0PI')
        good = ev.recipe(part.model)
        for feature, key, expect in (
                ('Block 1 X start mounting hole 1', 'diameter', ' M'),
                ('Block 1 X start mounting hole 3', 'height', ' l '),
                ('Block 1 Y finish K1 screw (appearance, approximate)', 'base', 'K1'),
                ('Block 1 X finish left K2 screw (appearance, approximate)', 'base', 'K2'),
                ('Block 1 X end port (appearance, approximate)', 'base', 'H2'),
                ('Block 1 X nipple (appearance, approximate)', 'height', ' G'),
                ('Block 1 steel', 'height', 'H1')):
            commands = copy.deepcopy(good)
            params = next(c['params'] for c in commands if c['params'].get('name') == feature)
            if key == 'base':
                params['base'] = [f'({v})+0.4' for v in params['base']]
            else:
                params[key] += 0.4
            with self.subTest(feature=feature):
                names = [n for n, _, _ in failures(evaluate(part, *ev.run(part, commands)))]
                self.assertTrue(any(expect in n for n in names), names[:8])

    def test_partial_arcs_give_the_same_circle_as_a_full_rim(self):
        center, radius = circle(dict(start=[3, 0, 5], mid=[0, 3, 5], end=[-3, 0, 5]))
        self.assertEqual([round(v, 6) for v in center] + [round(radius, 6)], [0, 0, 5, 3])
        self.assertIsNone(circle(dict(start=[0, 0, 0], mid=[1, 0, 0], end=[2, 0, 0])))


if __name__ == '__main__':
    unittest.main()

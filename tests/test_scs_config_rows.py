"""Every number in every SCS configuration row is the one the catalog tables in data/ give for that size."""
import csv
import json
import unittest
from pathlib import Path

from tests.shape_revision import commands, digest

ROOT = Path(__file__).resolve().parent.parent / 'vendors' / 'misumi' / 'scs' / 'collar'

# digest of the scs-through commands as released in v0.5.7, with row 13-15 at mount_d 6.6
RELEASED_THROUGH = '743c6d6f5f200048dd138df6faa758893c621e896d946d44b5fa05de4db00b74'

# design -> the data table its rows come from
TABLES = {'scs-slit': 'slit-standard', 'scs-split': 'split-standard', 'scs-counterbored': 'counterbored',
          'scs-three': 'counterbored', 'scs-through': 'through-holes', 'scs-shoulder': 'shoulder'}
# recipe parameter -> printed column; a design has the subset it is configured with
COLUMNS = {'bore_d': 'D', 'width': 'B', 'outer_d': 'D1', 'slit_w': 'W', 'slit_end': 'Z', 'screw_x': 'X',
           'counterbore_y': 'Y', 'clearance_d': 'd', 'head_r': 'R', 'thread_d': 'M', 'mount_pitch': 'P',
           'mount_head_d': 'd2', 'mount_depth': 't', 'body_width': 'b', 'shoulder_d': 'Ds'}
# the mounting hole: S on the through mounting type (p.338), d1 on the counterbored ones (p.337)
MOUNT_D = {'scs-through': 'S', 'scs-counterbored': 'd1', 'scs-three': 'd1'}


def rows(name):
    with (ROOT / 'data' / (name + '.csv')).open(newline='', encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def chamfer(table, bore):
    for row in rows(table + '-common'):
        if row['key'].startswith('chamfer'):
            low, high = (float(end.lstrip('D')) for end in row['applies'].split(':'))
            if low <= bore <= high:
                return float(row['value'])
    raise AssertionError(f'{table}: no chamfer for D{bore}')


def table_rows(design):
    """-> {configuration row name: printed row} for every size the design models."""
    printed = rows(TABLES[design])
    if design == 'scs-shoulder':
        # B is the short type (BN), B1 the long one (LS)
        return {f"{r['D']}-{r['Ds']}-{length}": dict(r, B=r[column]) for r in printed
                for length, column, suffix in (('short', 'B', 'BN'), ('long', 'B1', 'LS'))
                if any(t.endswith(suffix) for t in r['types'].split('|'))}
    if design == 'scs-through':
        printed = [r for r in printed if r['ordering_conflict'] == 'false']
    if design == 'scs-slit':
        # parenthesized alternatives are stored with a slash and are not modeled
        printed = [r for r in printed if r['types'] and not any('/' in r[k] for k in ('D1', 'M', 'd', 'R', 'X', 'Y'))]
    if design in ('scs-counterbored', 'scs-three'):
        three = design == 'scs-three'
        printed = [r for r in printed if any(t.endswith('GT') == three for t in r['types'].split('|'))]
    return {f"{r['D']}-{r['B']}": r for r in printed}


class ConfigRows(unittest.TestCase):
    def test_every_value_is_the_printed_one(self):
        for design, table in TABLES.items():
            with self.subTest(design=design):
                recipe = json.loads((ROOT / 'parametric' / design / (design + '.recipe.json')).read_text(encoding='utf-8'))
                commands = recipe['commands']
                configured = next(c for c in commands if c['command'] == 'config.configure')['params']['params']
                built = {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}
                printed = table_rows(design)
                self.assertEqual(sorted(built), sorted(printed))
                wrong = []
                for name, row in printed.items():
                    want = {}
                    for parameter in configured:
                        if parameter == 'edge_c':
                            want[parameter] = chamfer(table, float(row['D']))
                            continue
                        column = MOUNT_D[design] if parameter == 'mount_d' else COLUMNS[parameter]
                        # a printed range is modeled at its lower bound
                        want[parameter] = float(row[column].lstrip('M').split(':')[0])
                    got = {key.removeprefix('param:'): float(value) for key, value in built[name].items()}
                    self.assertEqual(sorted(got), sorted(want), name)
                    wrong += [(name, key, got[key], want[key]) for key in want if got[key] != want[key]]
                self.assertEqual(wrong, [], '(row, parameter, recipe, table)')

    def test_saved_through_collars_get_only_the_13_15_mounting_holes(self):
        # 0.2.1 has no shape revision: saved parts get it too (docs/designs.md), so nothing else may differ from the release
        cmds = commands(ROOT / 'parametric' / 'scs-through')
        row = next(c for c in cmds if c['command'] == 'config.row' and c['params']['name'] == '13-15')
        self.assertEqual(float(row['params']['values']['param:mount_d']), 5.5)
        row['params']['values']['param:mount_d'] = '6.6'
        self.assertEqual(digest(cmds), RELEASED_THROUGH)


if __name__ == '__main__':
    unittest.main()

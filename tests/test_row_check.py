"""tools/row-check: a design value that is not the table's, a row no data row stands behind and a parameter in no map are all reported, on a
small made-up generator; every map of the repository loads; and the wrong mounting hole that was released (misumi.scs.collar 13-15) is found."""
import csv, json, tempfile, unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace

from runtime import registry, row_check as rc, row_reader
from tests import hiwin_rhai

DATA = [['key', 'D', 'hole', 'note', 'source', 'page'], ['8', '8', '4.5', '', 'S1', 'p.1'], ['10', '10', '5.5', '', 'S1', 'p.1']]
MAP = '''
[[rows]]
designs = ["demo"]
data = "sizes.csv"
codes = ["{types*}{key}"]
[rows.values]
bore_d = "D"
hole_d = "hole"
half = "D/2"
'''


def sheet(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', newline='') as stream:
        csv.writer(stream, lineterminator='\n').writerows(rows)


def add(name, value):
    return {'command': 'parameters.add', 'params': {'name': name, 'expression': value}}


def row(name, start=None, **values):
    made = {'name': name, 'values': {('suppress:' + k[4:] if k.startswith('off_') else 'param:' + k): v for k, v in values.items()}}
    return {'command': 'config.row', 'params': {**made, **({'from': start} if start else {})}}


class Demo(unittest.TestCase):
    """One design, two sizes."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.design = self.root / 'gen' / 'parametric' / 'demo'
        self.design.mkdir(parents=True)
        self.lines = ['A8', 'A10']
        sheet(self.root / 'gen' / 'data' / 'sizes.csv', [DATA[0] + ['types'], DATA[1] + ['A|B'], DATA[2] + ['A|B']])
        self.recipe(row('8', bore_d='8', hole_d='4.5', half='4'), row('10', bore_d='10', hole_d='5.5', half='5'))

    def recipe(self, *rows, start=()):
        commands = [*(start or (add('bore_d', '8'), add('hole_d', '4.5'), add('half', '4'))), *rows]
        (self.design / 'demo.recipe.json').write_text(json.dumps({'commands': commands}))

    def check(self, text=MAP, reader=None):
        maps = self.root / 'maps'
        maps.mkdir(exist_ok=True)
        (maps / 'x.demo.gen.toml').write_text(text)

        def module(name):
            raise ModuleNotFoundError(name)

        generator = SimpleNamespace(id='x.demo.gen', dir=self.root / 'gen', module=module,
                                    codes=lambda: [SimpleNamespace(code=c, valid=True) for c in self.lines])
        return rc.check(generator, maps, reader or (lambda folder, code: [('demo', code[1:], {})] if code[1:] in ('8', '10') else []))

    def test_right_values_pass(self):
        result = self.check()
        self.assertEqual((result.findings, result.unmapped, result.unbuilt, result.unread, result.compared), ([], [], [], [], 6))

    def test_a_wrong_value_is_a_difference_even_when_no_code_builds_the_row(self):
        self.lines = ['A8']
        self.recipe(row('8', bore_d='8', hole_d='4.5', half='4'), row('10', bore_d='10', hole_d='6.6', half='5'))
        result = self.check()
        (found,) = result.findings
        self.assertEqual((found.where, found.name, found.design_value, found.table_value), ('row 10', 'hole_d', '6.6', '5.5'))
        self.assertIn('p.1', found.source)
        self.assertEqual(result.unbuilt, [('demo', '10', 'A10', '')])

    def test_a_row_without_a_data_row_is_a_difference(self):
        self.recipe(row('8', bore_d='8', hole_d='4.5', half='4'), row('12', bore_d='12', hole_d='5.5', half='6'))
        found = {(f.where, f.name): f.table_value for f in self.check().findings}
        self.assertEqual(found['row 12', '(row)'], 'no row in sizes.csv')
        self.assertEqual(found['code A10', '(row)'], 'no such configuration row')

    def test_an_unmapped_parameter_is_listed(self):
        result = self.check(MAP.replace('half = "D/2"\n', ''))
        self.assertEqual(result.unmapped, [('demo', 'rows', 'half', 2)])
        self.assertEqual(self.check(MAP + '[rows.unchecked]\n', ).unmapped, [])

    def test_a_parameter_the_reader_always_sends_is_a_start_value(self):
        result = self.check(MAP.replace('half = "D/2"\n', ''), lambda folder, code: [('demo', code[1:], {'half': '1'})])
        self.assertEqual((result.unmapped, result.start), ([], [('demo', 'half')]))

    def test_a_wrong_value_the_reader_sends_is_a_difference(self):
        text = MAP.replace('half = "D/2"\n', '') + '''[rows.sent]
code = 'A(?P<ordered>\\d+)'
find = '{ordered}'
[rows.sent.values]
half = "D/2"
'''
        self.recipe(row('8', bore_d='8', hole_d='4.5', half='99'), row('10', bore_d='10', hole_d='5.5', half='99'))
        sends = lambda ratio: lambda folder, code: [('demo', code[1:], {'half': str(int(code[1:]) * ratio)})]
        self.assertEqual(self.check(text, sends(0.5)).findings, [])
        found = {(f.where, f.design_value, f.table_value) for f in self.check(text, sends(0.6)).findings}
        self.assertEqual(found, {('code A8', '4.8', '4'), ('code A10', '6.0', '5')})
        with self.assertRaisesRegex(rc.MapError, 'does not always send'):
            self.check(text)

    def test_a_reason_is_kept_and_an_empty_one_refused(self):
        text = MAP.replace('half = "D/2"\n', '')
        result = self.check(text + '[rows.unchecked]\nhalf = "drawn only"\n')
        self.assertEqual(result.unchecked, [('demo', 'rows', 'half', 'drawn only')])
        with self.assertRaisesRegex(rc.MapError, 'no reason'):
            self.check(text + '[rows.unchecked]\nhalf = ""\n')

    def test_a_switch_is_counted_not_compared(self):
        self.recipe(row('8', bore_d='8', hole_d='4.5', half='4', off_Hole=True), row('10', bore_d='10', hole_d='5.5', half='5', off_Hole=False))
        result = self.check()
        self.assertEqual((result.unmapped, result.switches), ([], [('demo', 1)]))

    def test_a_map_entry_that_stands_for_nothing_is_an_error(self):
        with self.assertRaisesRegex(rc.MapError, "'gone'.*stands for nothing"):
            self.check(MAP + 'gone = "D"\n')
        with self.assertRaisesRegex(rc.MapError, "no column 'Q'"):
            self.check(MAP.replace('"hole"', '"Q"'))

    def test_an_empty_data_cell_needs_a_reason(self):
        text = MAP.replace('half = "D/2"', 'half = "note"')
        self.assertEqual({f.table_value for f in self.check(text).findings}, {'blank'})
        self.assertEqual(self.check(text + '[rows.blank]\nhalf = "not this size"\n').findings, [])

    def test_a_row_made_from_another_copies_it_and_any_other_row_keeps_the_start_values(self):
        self.recipe(row('8', hole_d='4.5', half='4'), row('10', '8', bore_d='10', half='5'))
        self.assertEqual([(f.where, f.name, f.design_value) for f in self.check().findings], [('row 10', 'hole_d', '4.5')])
        _, rows = rc.rows_of([add('a', '1'), row('x', a='2'), row('y', b='3'), row('z', 'x', b='4')])
        self.assertEqual(rows['y']['param:a'], '1')
        self.assertEqual(rows['z'], {'param:a': '2', 'param:b': '4'})

    def test_the_newest_shape_revision_is_compared(self):
        self.recipe(row('8', bore_d='8', hole_d='if(ge(shape_revision, 2), 4.5 mm, 9 mm)', half='4'), row('10', bore_d='10', hole_d='5.5', half='5'))
        self.assertEqual(self.check().findings, [])

    def test_a_code_no_reader_accepts_is_reported(self):
        self.lines.append('A99')
        self.assertEqual(self.check().unread, ['A99'])

    def test_a_row_no_code_can_reach_names_the_row_the_reader_takes(self):
        self.lines = ['A8']
        result = self.check(reader=lambda folder, code: [('demo', '8', {})])
        self.assertEqual(result.unbuilt, [('demo', '10', None, 'no code: the reader builds B10 with row 8')])
        closed = MAP.replace('codes = ["{types*}{key}"]', 'match = "10"\nno_code = "refused"') + MAP.replace('data =', 'match = "8"\ndata =')
        self.assertEqual(self.check(closed, lambda folder, code: [('demo', '8', {})]).unbuilt, [('demo', '10', None, 'refused')])
        self.lines = ['A8', 'A10']
        with self.assertRaisesRegex(rc.MapError, 'no code builds row 10'):
            self.check(closed)

    def test_tables_are_compared_cell_by_cell(self):
        table = self.design / 'tables' / 'sizes.csv'
        sheet(table, [['key', 'hole'], ['8', '4.5'], ['10', '5.5']])
        self.assertEqual(self.check().derived, [('demo', 'sizes.csv', 'sizes.csv')])
        sheet(table, [['key', 'hole'], ['8', '4.5'], ['10', '6.6']])
        self.assertEqual([(f.where, f.name, f.table_value) for f in self.check().findings], [('table sizes.csv 10', 'hole', '5.5')])
        sheet(table, [['key', 'mount'], ['8', '4.5'], ['10', '6.6']])
        self.assertEqual(self.check().unmapped, [('demo', 'sizes.csv', '(table)', 2)])
        mapped = MAP + '\n[[tables]]\ndesigns = ["demo"]\ntable = "sizes.csv"\ndata = "sizes.csv"\n[tables.values]\nkey = "key"\nmount = "hole"\n'
        self.assertEqual([(f.where, f.name, f.design_value) for f in self.check(mapped).findings], [('table sizes.csv 10', 'mount', '6.6')])


class Formulas(unittest.TestCase):
    def test_values(self):
        names = {'D': '20', 'M': 'M6x12', 'lo': '0.010', 'hi': '0.022', 'types': 'A|BGT', 'text': '', 'rail': {'WR': '15'}}
        for formula, want in (('D/2 + rail.WR', 25), ('thread(M)', 6), ('item(M, 1, "x")', 12), ('D + mid(lo, hi)', 20.016), ('0 if text == "" else 1', 0),
                              ('without(types, "*GT")', 'A'), ('only(types, "*GT")', 'BGT'), ('min(D, 30) - 1', 19), ('digits(124.9164, 6)', '124.916')):
            with self.subTest(formula):
                self.assertTrue(rc.agree(str(want), rc.evaluate(formula, names)), rc.evaluate(formula, names))

    def test_only_formulas(self):
        for formula in ('__import__("os")', 'D.real', '[1]', 'open("x")', 'D +'):
            with self.subTest(formula), self.assertRaises(rc.MapError):
                rc.evaluate(formula, {'D': '1'})

    def test_a_printed_difference_is_never_rounded_away(self):
        self.assertFalse(rc.agree('6.6', '6.5999'))
        self.assertTrue(rc.agree('5.0160', '5.016'))
        self.assertTrue(rc.agree('5.27414929498', 5.274149294978))
        self.assertFalse(rc.agree('5.2742', 5.274149294978))


class Allowance(unittest.TestCase):
    finding = rc.Finding('g', 'd', 'row 1', 'hole_d', '6.6', '5.5')
    entry = dict(generator='g', design='d', where='row 1', name='hole_d', design_value='6.6', table_value='5.5', since=date(2026, 12, 22), reason='open')

    def test_an_entry_covers_one_exact_pair_of_values(self):
        allow = {self.finding.key: self.entry}
        self.assertEqual(rc.judge([self.finding], allow, {'g'}), ([], [self.finding], []))
        other = rc.Finding('g', 'd', 'row 1', 'hole_d', '7', '5.5')
        self.assertEqual(rc.judge([other], allow, {'g'}), ([other], [], [self.entry]))

    def test_an_entry_no_longer_needed_is_reported(self):
        allow = {self.finding.key: self.entry}
        self.assertEqual(rc.judge([], allow, {'g'})[2], [self.entry])
        self.assertEqual(rc.judge([], allow, {'other'})[2], [])       # its generator was not checked in this run

    def test_an_entry_needs_a_date_and_a_reason(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'allow.toml'
            whole = '[[allow]]\n' + ''.join(f'{k} = {v if isinstance(v, date) else json.dumps(v)}\n' for k, v in self.entry.items())
            path.write_text(whole)
            self.assertEqual(rc.load_allow(path), {self.finding.key: self.entry})
            for bad in (whole.replace('2026-12-22', '"today"'), whole.replace('reason = "open"\n', '')):
                path.write_text(bad)
                with self.assertRaisesRegex(rc.MapError, 'needs'):
                    rc.load_allow(path)
        rc.load_allow()                                               # the committed file


class Repository(unittest.TestCase):
    def test_every_map_loads_and_names_a_generator(self):
        generators = {g.id: g for g in registry.generators()}
        for path in sorted(rc.MAPS.glob('*.toml')):
            with self.subTest(path.name):
                rc.load_map(generators[path.stem])

    def test_the_released_mounting_hole_is_compared_with_the_page(self):
        """2019 US p.338, SCSM13-15: S is 5.5. The row held 6.6 and no code of codes.txt built it."""
        generator = next(g for g in registry.generators() if g.id == 'misumi.scs.collar')
        result = rc.check(generator, reader=row_reader.read)
        held = rc.recipe_rows(generator.dir / 'parametric' / 'scs-through')[1]['13-15']['param:mount_d']
        found = {f.key[1:]: (f.design_value, f.table_value) for f in result.findings}
        self.assertEqual(found.get(('scs-through', 'row 13-15', 'mount_d')), None if rc.agree(held, '5.5') else (held, '5.5'))
        self.assertEqual(result.unmapped, [])

    def test_the_evaluator_reads_quoted_map_keys(self):
        """CRG asks `tail in #{ "+CS": ... }`: the quotes are not part of the key."""
        folder = next(g.dir for g in registry.generators() if g.id == 'hiwin.crg.guideway')
        self.assertEqual([(d, r) for d, r, _ in row_reader.read(folder, 'CRGW20HC1R4000ZAP+CS')], [('crg-set', 'W1SS')])
        self.assertEqual(hiwin_rhai.readers(folder)['crg-block'].parse('CRGH15CAZAP')[0], None)


if __name__ == '__main__':
    unittest.main()

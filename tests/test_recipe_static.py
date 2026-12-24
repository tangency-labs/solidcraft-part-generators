"""Small file-only fixtures for each recipe reference rule."""
from collections import Counter
import json
import math
from pathlib import Path
import re
import tempfile
import unittest
from runtime.recipe_static import check, check_entries, reader_keys


def turned_arcs(commands):
    """(row, feature) where a three point arc of a used sketch winds the other way than it was drawn.
    Arcs whose points are references or need functions this does not know are not judged."""
    functions = {'sqrt': math.sqrt, 'sin': math.sin, 'cos': math.cos, 'tan': math.tan}
    declared = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}

    def values(row):
        given = dict(declared)
        given.update({k.removeprefix('param:'): v for k, v in row.items() if k.startswith('param:')})
        known = dict(functions)
        for _ in range(4):
            for name, expression in given.items():
                try:
                    known[name] = float(eval(str(expression).replace('^', '**'), {'__builtins__': {}}, known))
                except Exception:
                    pass
        return known

    def turn(arc, known):
        try:
            a, t, b = [[float(eval(str(v).replace('^', '**'), {'__builtins__': {}}, known)) for v in point]
                       for point in (arc['start'], arc['through'], arc['end'])]
        except Exception:
            return 0
        cross = (t[0] - a[0]) * (b[1] - a[1]) - (t[1] - a[1]) * (b[0] - a[0])
        return 0 if abs(cross) < 1e-9 else math.copysign(1, cross)

    arcs, pending, feature_arcs = {}, [], {}
    for command in commands:
        name, p = command['command'], command['params']
        if name == 'sketch.create':
            pending = []
        elif name == 'sketch.arc.three_point' and all(isinstance(p.get(k), list) for k in ('start', 'through', 'end')):
            pending.append(p)
        elif name.startswith('solid.') and pending and p.get('name'):
            feature_arcs[p['name']], pending = pending, []
    drawn = values({})
    wrong = []
    for command in commands:
        if command['command'] != 'config.row':
            continue
        row = command['params']['values']
        known = values(row)
        for feature, arcs in feature_arcs.items():
            if row.get('suppress:' + feature):
                continue
            if any(turn(arc, drawn) * turn(arc, known) < 0 for arc in arcs):
                wrong.append((command['params']['name'], feature))
    return wrong


class RecipeStatic(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.design = Path(self.tmp.name)
        (self.design / 'generator.toml').write_text('model = "part.sc"\n[entry]\nmodule = "generator.rhai"\n')
        (self.design / 'generator.rhai').write_text('fn resolve(f) { #{parameters: #{size: 3}} }')
        self.commands = [self.cmd('parameters.add', name='size', expression='1', unit='mm'),
                         self.cmd('solid.box', name='Body', length='size'),
                         self.cmd('config.row', name='small', values={'param:size': '2', 'suppress:Body': False}),
                         self.cmd('config.activate', row='small')]

    @staticmethod
    def cmd(command, **params):
        return dict(command=command, params=params)

    def errors(self):
        (self.design / 'part.recipe.json').write_text(json.dumps({'commands': self.commands}))
        return check(self.design)

    def test_valid_recipe(self):
        self.assertEqual(self.errors(), [])

    def test_a_shape_revision_expression_is_valid(self):
        self.commands.insert(1, self.cmd('parameters.add', name='shape_revision', expression='1', unit=''))
        self.commands[2]['params']['length'] = 'if(ge(shape_revision, 2), size/2, size)'
        self.assertEqual(self.errors(), [])

    def test_a_parameter_type_solidcraft_does_not_read_is_refused(self):
        manifest = (self.design / 'generator.toml').read_text()
        (self.design / 'generator.toml').write_text(manifest + '[parameters]\nnohyphen = { type = "bool" }\n')
        self.assertEqual(self.errors(), ["parameter 'nohyphen': the type bool is not choice, map, int, decimal or text"])

    def test_every_design_declares_types_solidcraft_reads(self):
        root = Path(__file__).resolve().parent.parent
        for design in sorted(root.glob('vendors/*/*/*/parametric/*')):
            with self.subTest(design=str(design.relative_to(root))):
                self.assertEqual([e for e in check(design) if e.startswith('parameter ')], [])

    def test_thread_points_are_plain_numbers(self):
        self.commands.insert(2, self.cmd('solid.thread', name='Tap', faces=[{'body': 'Body', 'point': [1.5, 0, 2]}], **{'from': [0, 0, -500]}))
        self.assertEqual(self.errors(), [])
        self.commands[2]['params']['faces'][0]['point'][0] = 'size/2'
        self.commands[2]['params']['from'][1] = 'size'
        self.assertEqual(self.errors(), ["thread 'Tap': `faces` needs plain numbers, not ['size/2', 0, 2]", "thread 'Tap': `from` needs plain numbers, not [0, 'size', -500]"])

    def test_no_generator_script_defines_a_function_twice(self):
        """SolidCraft refuses the whole script: one name may have one function for each number of parameters."""
        root = Path(__file__).resolve().parent.parent
        for script in sorted(root.glob('vendors/*/*/*/**/generator.rhai')):
            with self.subTest(script=str(script.relative_to(root))):
                found = re.findall(r'^\s*(?:private\s+)?fn\s+(\w+)\s*\(([^)]*)\)', script.read_text(), re.M)
                counts = Counter((name, len([a for a in args.split(',') if a.strip()])) for name, args in found)
                self.assertEqual([key for key, n in counts.items() if n > 1], [])

    def test_a_row_keeps_the_winding_of_every_arc_it_uses(self):
        """An arc drawn through three points keeps the direction it was drawn in: a row that puts the through
        point on the other side of the chord gets the rest of the circle instead."""
        root = Path(__file__).resolve().parent.parent
        for recipe in sorted(root.glob('vendors/*/*/*/parametric/*/*.recipe.json')):
            with self.subTest(recipe=str(recipe.relative_to(root))):
                self.assertEqual(turned_arcs(json.loads(recipe.read_text())['commands']), [])

    def test_activated_row_exists(self):
        self.commands[-1]['params']['row'] = 'missing'
        self.assertIn('activated row', ' '.join(self.errors()))

    def test_configuration_columns_target_parameters_or_features(self):
        for col in ('param:missing', 'suppress:missing'):
            with self.subTest(column=col):
                self.commands[2]['params']['values'] = {col: '1'}
                self.assertIn('configuration column', ' '.join(self.errors()))

    def test_configure_targets_exist(self):
        self.commands.append(self.cmd('config.configure', params=['missing'], features=['Absent']))
        self.assertEqual(len(self.errors()), 2)

    def test_expression_parameters_are_declared(self):
        self.commands[1]['params']['length'] = 'sqrt(size)+missing+1e-3 mm'
        self.assertEqual(len(self.errors()), 1)
        self.assertIn("undeclared parameter 'missing'", self.errors()[0])

    def test_conditions_are_functions_not_parameters(self):
        self.commands[1]['params']['length'] = 'if(ge(size, 2)*gt(size, 1), 18 mm, if(eq(size, 1), size, missing))'
        self.assertEqual(len(self.errors()), 1)
        self.assertIn("undeclared parameter 'missing'", self.errors()[0])

    def test_resolve_keys_are_declared(self):
        (self.design / 'generator.rhai').write_text('fn resolve(f) { let p = #{size: 1}; p["missing"] = 2; #{parameters: p} }')
        self.assertIn("undeclared parameter 'missing'", ' '.join(self.errors()))

    def test_entry_module_exists(self):
        (self.design / 'generator.toml').write_text('model="part.sc"\n[entry]\nmodule="missing.rhai"\n')
        self.assertIn('entry module', ' '.join(self.errors()))

    def test_reader_helpers_comments_and_properties(self):
        self.assertEqual(reader_keys('''
            fn helper() { #{size: 1} }
            fn resolve(f) {
                // parameters: #{fake: 2}
                let p = helper();
                p.size = 2;
                #{parameters: p, properties: #{description: "parameters: #{fake: 1}"}}
            }
            fn fields(c, p) { #{unrelated: 1} }
        '''), {'size'})

    def test_reader_follows_only_the_field_taken_from_a_helper(self):
        source = '''
            fn rail(params) { params.length = 2; #{params: params, variant: "r"} }
            fn resolve(f) {
                let params = #{size: 1};
                let made = rail(params);
                params = made.params;
                let other = #{};
                other.inner = #{width: 3};
                if f.wide { params = other.inner; }
                #{parameters: params, configuration: made.variant}
            }
        '''
        self.assertEqual(reader_keys(source), {'size', 'length', 'width'})

    def test_generator_entry_modules_exist(self):
        (self.design / 'generator.toml').write_text('[entry]\nparse="missing:parse"\n')
        self.assertIn('missing', ' '.join(check_entries(self.design)))
        (self.design / 'src').mkdir()
        (self.design / 'src' / 'missing.py').write_text('raise RuntimeError("must never import")')
        self.assertEqual(check_entries(self.design), [])

    def test_manifest_rows_exist_in_recipe_configuration_table(self):
        with (self.design / 'generator.toml').open('a') as stream:
            stream.write('\n[rows.missing]\nsource="S1"\n')
        self.assertIn('manifest configuration row', ' '.join(self.errors()))

"""Exercise every available size and accessory, and their ordering refusals."""
import importlib
from pathlib import Path
import unittest

support = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.support')


class GrammarCoverage(unittest.TestCase):
    def families(self):
        return ((support.AVAILABILITY, '295'),
                (support.SQUARE_AVAILABILITY, '295'),
                (support.THICK_AVAILABILITY, '297'),
                (support.THICK_SQUARE_AVAILABILITY, '297'))

    def test_representative_samples_cover_catalog_and_recipe_rows(self):
        import json
        root = Path(support.__file__).parents[1]
        lines = (root / 'codes.txt').read_text().splitlines()
        samples = [support.parse(c) for c in lines if c and not c.startswith(('#', '!'))]
        self.assertLessEqual(len(samples), 200)
        refused = [c for c in lines if c.startswith('!')]
        self.assertLessEqual(len(refused), 60)
        for line in refused:
            code, reason = line[1:].split('  # ', 1)
            with self.assertRaises(ValueError) as caught: support.parse(code)
            self.assertEqual(str(caught.exception), reason)
        families = (support.TYPES, support.SQUARE_TYPES, support.THICK_TYPES, support.THICK_SQUARE_TYPES)
        names = ('sth-round', 'sth-square', 'sth-thick-round', 'sth-thick-square')
        for types, name in zip(families, names):
            selected = [p for p in samples if p.part_type in types]
            self.assertEqual({p.part_type for p in selected}, set(types))
            commands = json.loads((root / 'parametric' / name / (name+'.recipe.json')).read_text())['commands']
            actual = {p.size+('L' if p.type_spec['long_sleeve']=='true' else 'T' if p.part_type.endswith('T') else '') for p in selected}
            self.assertEqual(actual, {c['params']['name'] for c in commands if c['command']=='config.row'})
            for typ in types:
                availability = next(a for a, _ in self.families() if typ in a)
                parts = [support.parse(typ+size) for size in availability[typ] if not (typ in (support.THICK_TYPES | support.THICK_SQUARE_TYPES) and size in ('10', '12', '13'))]
                def length(p): return float(p.spec['long_length' if p.type_spec['long_sleeve']=='true' else 'length'])
                lengths = [length(p) for p in selected if p.part_type == typ]
                self.assertEqual(min(lengths), min(map(length, parts)))
                self.assertEqual(max(lengths), max(map(length, parts)))
            self.assertEqual({p.accessory for p in selected}, {'NONE', 'MB'})

    def test_exhaustive_reader_mirror_against_checker(self):
        import csv
        import json
        import tomllib
        from runtime.fieldtemplate import Template, prefixes
        root = Path(support.__file__).parents[1]
        for design in (root / 'parametric').iterdir():
            package = tomllib.loads((design / 'generator.toml').read_text())
            template = Template.parse(package['template'][0]['pattern'], choices={k: v['values'] for k, v in package['parameters'].items() if 'values' in v}, parameters=package['parameters'])
            self.assertTrue(prefixes(template))
            tables = {}
            for path in (design / 'tables').glob('*.csv'):
                with path.open() as stream:
                    tables[path.stem] = {r['key']: r for r in csv.DictReader(stream)}
            stem = next(k[:-6] for k in tables if k.endswith('_types')) if 'types' not in tables else ''
            def name(n): return stem + '_' + n if stem else n
            types, sizes, available = (tables[name(n)] for n in ('types', 'sizes', 'availability'))
            self.assertEqual(set(package['parameters']['part_type']['values']), set(types))
            commands = json.loads(next(design.glob('*.recipe.json')).read_text())['commands']
            rows = {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}
            for typ, spec in types.items():
                for size in sizes:
                    for suffix in ('', '-MB'):
                        code = typ + size + suffix
                        fields = template.match(code)
                        self.assertIsNotNone(fields, code)
                        self.assertEqual(fields['part_type'] + fields['code'], code)
                        allowed = size in available[typ]['sizes'].split('|') and not (stem.startswith('thick') and size in ('10', '12', '13'))
                        if not allowed:
                            with self.assertRaises(ValueError): support.parse(code)
                            continue
                        part = support.parse(code)
                        long = spec['long_sleeve'] == 'true'
                        row = size + ('L' if long else 'T' if typ.endswith('T') else '')
                        self.assertIn(row, rows)
                        self.assertEqual(float(rows[row]['param:length']), float(part.spec['long_length' if long else 'length']))
                        self.assertEqual(spec['material'], part.type_spec['material'])
                        self.assertEqual(spec['surface'], part.type_spec['surface'])
                        self.assertEqual(part.accessory, 'MB' if suffix else 'NONE')

    def test_unavailable_alterations_name_the_correct_catalog_rule(self):
        for availability, page in self.families():
            for typ, sizes in availability.items():
                for size in sizes:
                    for option in ('-', '-XX', '-MB-MB', '-MB-XX'):
                        with self.subTest(code=typ+size+option):
                            with self.assertRaises(ValueError) as caught:
                                support.parse(typ+size+option)
                            self.assertEqual(str(caught.exception),
                                'ordering rule: only one MB accessory alteration is available (US p.'+page+')')

    def test_every_economy_refusal_retains_the_standard_equivalent(self):
        for code, standard in support.REFUSED.items():
            with self.subTest(code=code):
                with self.assertRaises(ValueError) as caught:
                    support.parse(code)
                expected = 'not sold on MISUMI US (2019 US catalog)'
                if standard:
                    expected += '; US standard code: '+standard
                self.assertEqual(str(caught.exception), expected)

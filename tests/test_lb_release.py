"""Exhaustive offline reader routes and regressions for spec-check failures."""
import csv
import json
import time
import unittest
from unittest.mock import patch
from runtime import registry, fieldtemplate, model
from runtime.check import Rows


class BushingRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')

    def test_all_printed_codes_against_reader_mirror(self):
        start = time.monotonic()
        gen = self.gen
        reader = gen.module('bushing')
        count = 0
        for path in sorted(gen.dir.glob('parametric/*/generator.toml')):
            package = fieldtemplate.load(path.parent)
            import tomllib
            manifest = tomllib.loads(path.read_text())
            rows = {c['params']['name'] for c in json.loads(
                (path.parent / (path.parent.name+'.recipe.json')).read_text())['commands']
                    if c['command'] == 'config.row'}
            tables = {}
            for table in path.parent.glob('tables/*.csv'):
                with table.open() as stream:
                    tables[table.stem] = {r['key']: r for r in csv.DictReader(stream)}
            for typ in manifest['parameters']['part_type']['values']:
                for size in range(3, 51):
                    key = None
                    if path.parent.name == 'straight':
                        record = tables['types'][typ]
                        candidate = record['shape']+str(size)
                        if size <= int(record['max_size']) and not (typ == 'LMUWR' and size < 5):
                            if candidate in tables['sizes']: key = candidate
                    else:
                        prefix = {'short':'short','compact': 'compact_single' if typ == 'LMK' else 'compact_double',
                                  'round_flange':'flange_single','square_flange':'flange_single'}[path.parent.name]
                        candidate = prefix+str(size)
                        if candidate in next(iter(tables.values())): key = candidate
                    if key is None: continue
                    for grease in ('', 'L', 'G', 'H'):
                        code = typ+str(size)+grease
                        part = reader.parse(code)
                        self.assertIsNotNone(package.match(code), code)
                        self.assertEqual((part.design_name,part.size,part.grease),
                                         (path.parent.name,key,grease or 'NONE'))
                        self.assertIn(key, rows)
                        self.assertIn(key, manifest['rows'])
                        count += 1
        self.assertEqual(count,1192)
        self.assertLess(time.monotonic()-start,10)

    def test_printed_limits_keep_exact_band(self):
        check = self.gen.module('check')
        for code, key in [('LMU20','outer_d'),('LMUWR10H','outer_d'),('LMU50','length')]:
            part = self.gen.parse(code)
            nominal = float(part.spec[key])
            rows = Rows()
            check.dimension(rows,part,key,key,nominal)
            self.assertIs(rows.rows[-1][0],True)
            check.dimension(rows,part,key,key,nominal+1e-6)
            self.assertIs(rows.rows[-1][0],False)

    def test_delegated_checks_use_inserted_body_name(self):
        gen = self.gen
        for code, name in [('LMUT6','short_check'),('LMK6','compact_check'),('LHFR12','flange_check')]:
            part = gen.parse(code)
            delegate = gen.module(name)
            captured = []
            def measure(*args):
                captured.extend(args[1]); return []
            def delegated(part, design, out, measure=None):
                measure(design,[{'command':'model.faces','params':{'body':part.code}}],out,part.design_name)
                return Rows()
            with patch.object(gen.module('check'),'run_measure',side_effect=measure), patch.object(delegate,'check',side_effect=delegated):
                model.spec_check(gen,part,None,None,'InsertedBody',code)
            self.assertEqual(captured[0]['params']['body'],'InsertedBody')

    def test_root_cylinder_cannot_fill_end_rounds(self):
        path = self.gen.dir/'parametric/straight/straight.recipe.json'
        commands = json.loads(path.read_text())['commands']
        root = next(c['params'] for c in commands if c['params'].get('name')=='GrooveRootCylinder')
        self.assertEqual(root['base'],['end_r',0,0])
        self.assertEqual(root['height'],'length-2*end_r')

    def test_geometry_samples_cover_rows_types_options_and_extreme_lengths(self):
        gen = self.gen
        reader = gen.module('bushing')
        samples = [gen.parse(r.code) for r in gen.codes() if r.valid]
        self.assertLessEqual(len(samples),200)
        all_parts = []
        types = list(reader.TYPES) + ['LMUT','SLMUT','LMK','LMKW','LHFR','SLHFR','LHFS','SLHFS']
        for typ in types:
            for size in range(3,51):
                try: all_parts.append(reader.parse(typ+str(size)))
                except ValueError: pass
        self.assertEqual({(p.design_name,p.size) for p in samples},
                         {(p.design_name,p.size) for p in all_parts})
        self.assertEqual({p.part_type for p in samples},set(types))
        self.assertEqual({p.grease for p in samples},{'NONE','L','G','H'})
        for typ in types:
            expected = [float(p.spec['length']) for p in all_parts if p.part_type==typ]
            got = [float(p.spec['length']) for p in samples if p.part_type==typ]
            self.assertEqual((min(got),max(got)),(min(expected),max(expected)))

"""Ownership and packaging of the six 2019 US catalog accessory families."""
import csv
import json
import re
import tomllib
import unittest
from runtime import fieldtemplate, registry, rhai_static, schema
from tests import rhai_reader

SERIES={'thus','bba','xplte','xplt','xjp','xppt'}
GENERATORS=registry.generators()
NEW=[g for g in GENERATORS if g.id.split('.')[1] in SERIES and g.id.startswith('misumi.')]


def normalized(code):
    return ''.join(c for c in code.upper() if c not in fieldtemplate.SEPARATORS)


class CatalogAccessories(unittest.TestCase):
    def test_new_codes_have_no_foreign_design(self):
        # Same template test as test_code_ownership, scoped to the changed codes.
        designs=[(g.id,p.parent,fieldtemplate.load(p.parent)) for g in GENERATORS for p in g.dir.glob('parametric/*/generator.toml')]
        for g in NEW:
            for entry in g.codes():
                if not entry.valid:continue
                matches=[owner for owner,path,templates in designs if templates.match(entry.code) is not None]
                self.assertTrue(matches,entry.code)
                self.assertEqual(set(matches),{g.id},entry.code)

    def test_new_templates_claim_no_existing_codes(self):
        designs=[(g.id,fieldtemplate.load(p.parent)) for g in NEW for p in g.dir.glob('parametric/*/generator.toml')]
        for g in GENERATORS:
            if g in NEW:continue
            for entry in g.codes():
                if not entry.valid:continue
                # Prefixes are literal for these six families; this prefilter cannot
                # remove any code a new template could read.
                norm=normalized(entry.code)
                if not any(norm.startswith(s.upper()) for s in SERIES):continue
                self.assertEqual([owner for owner,templates in designs if templates.match(entry.code) is not None],[],entry.code)

    def test_manifests_and_sources_match_the_schemas(self):
        self.assertEqual(len(NEW),6)
        for g in NEW:
            for name in ('generator','sources'):
                actual=tomllib.loads((g.dir/(name+'.toml')).read_text())
                spec=json.loads((registry.ROOT/'schema'/(name+'.schema.json')).read_text())
                self.assertEqual(schema.validate(actual,spec),[],g.id)
            for match in g.manifest['declares']['matches']:
                regex=re.compile(match['pattern'],re.I)
                for example in match['examples']:self.assertIsNotNone(regex.fullmatch(example))
                for example in match['negative_examples']:self.assertIsNone(regex.fullmatch(example))

    def test_generated_tables_and_reader_fields(self):
        for g in NEW:
            readers=rhai_reader.readers(g.dir)
            for design,reader in readers.items():
                pkg=g.dir/'parametric'/design
                manifest=tomllib.loads((pkg/'generator.toml').read_text())
                self.assertNotIn('inputs',manifest)  # SolidCraft refuses a package with an inputs table
                self.assertNotIn('meta',manifest)
                self.assertEqual(rhai_static.check((pkg/'generator.rhai').read_text()),[],design)
                for name,expected in g.module('tables').tables(design).items():
                    with (pkg/'tables'/name).open() as f:actual=list(csv.reader(f))
                    self.assertEqual(actual,expected,(design,name))
                for code in g.codes():
                    if not code.valid:continue
                    reply=reader.parse(code.code)
                    if not reply or not reply[0]:continue
                    reply=reply[0]
                    fields=reader.call('fields',reply['configuration'],reply['parameters'])
                    self.assertEqual(reader.templates.print(fields),g.parse(code.code).code)

    def test_boundary_separators_and_lowercase_are_consistent(self):
        for g in NEW:
            prefix = g.id.split('.')[1].upper()
            original = g.manifest['preview_code']
            tail = original[len(prefix):]
            for separator in ('', ' ', '-', '_', '/'):
                code = (prefix + separator + tail).lower()
                self.assertEqual(g.parse(code).code, original)
                accepted = [reply for reader in rhai_reader.readers(g.dir).values() if (reply := reader.parse(code)) and reply[0]]
                self.assertEqual(len(accepted), 1, code)

    def test_refusal_messages_include_native_no_match_cases(self):
        for g in NEW:
            readers = rhai_reader.readers(g.dir)
            for code in g.codes():
                if code.valid:
                    continue
                with self.assertRaises(ValueError) as caught:
                    g.parse(code.code)
                replies = [reply for reader in readers.values() if (reply := reader.parse(code.code))]
                if replies:
                    self.assertTrue(all(reply[1] == str(caught.exception) for reply in replies), code.code)
                else:
                    for design in readers:
                        manifest = tomllib.loads((g.dir / 'parametric' / design / 'generator.toml').read_text())
                        self.assertEqual(str(caught.exception), fieldtemplate.default_no_match(code.code, manifest['name']))

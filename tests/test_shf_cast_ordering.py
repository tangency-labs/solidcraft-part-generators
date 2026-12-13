"""Catalog material options and unresolved ordering conflicts remain explicit."""
import csv
import unittest
from test_shf import GEN, holder


def rows(name):
    with (GEN / 'data' / (name + '.csv')).open(newline='') as stream:
        return list(csv.DictReader(stream))


class CastOrderingTests(unittest.TestCase):
    def test_material_finish_and_source_by_type(self):
        types = {r['key']: r for r in rows('cast_types')}
        self.assertEqual(set(types), {'SHAT', 'SHAM', 'SHASS', 'SHA', 'SHAKD',
                                     'SHATN', 'SHAMN', 'SHASSN', 'SHAN'})
        for typ, row in types.items():
            base = typ[:-1] if row['family'] == 'wide' else typ
            with self.subTest(part_type=typ):
                self.assertEqual(row['status'], 'not_modelled')
                self.assertEqual(row['source'], 'S303')
                self.assertEqual(row['page'], '2019 US p.303')
                if base in ('SHA', 'SHAKD'):
                    self.assertEqual(row['material'], 'Aluminum casting alloy 514.0')
                    self.assertEqual(row['finish'], 'Clear anodize' if base == 'SHA' else 'Black anodize')
                elif base == 'SHASS':
                    self.assertEqual(row['material'], '304 stainless steel or equivalent')
                    self.assertEqual(row['finish'], 'NONE')
                else:
                    self.assertEqual(row['material'], '1045 carbon steel or equivalent')
                    self.assertEqual(row['finish'], 'Black oxide' if base == 'SHAT' else 'Electroless nickel plating')

    def test_every_inventory_option_is_an_explicit_refused_sample(self):
        types = {r['key']: r for r in rows('cast_types')}
        codes = set((GEN / 'codes.txt').read_text().splitlines())
        for family in ('standard', 'wide'):
            for row in rows('cast_' + family + '_sizes'):
                available = row['types'].split('|') if family == 'standard' else [
                    t for t, data in types.items() if data['family'] == family]
                for typ in available:
                    with self.subTest(part_type=typ, size=row['key']):
                        self.assertIn(typ, types)
                        self.assertEqual(types[typ]['family'], family)
                        code = typ + row['key']
                        self.assertIn('!' + code, codes)
                        with self.assertRaisesRegex(ValueError, 'valid type, not modeled'):
                            holder.parse(code)

    def test_contradictions_are_recorded_without_resolving_availability(self):
        conflicts = {r['key']: r for r in rows('cast_ordering_conflicts')}
        self.assertEqual(set(conflicts), {'steel_no6', 'black_anodize_name'})
        for row in conflicts.values():
            self.assertEqual(row['source'], 'S303')
            self.assertEqual(row['status'], 'not_modelled')
            self.assertNotEqual(row['table_statement'], row['note_statement'])
        self.assertEqual(conflicts['steel_no6']['ordering_number'], '6')
        # Neither contradictory spelling is silently accepted as a model.
        for typ in ('SHAT', 'SHAM', 'SHASS', 'SHAD', 'SHAKD'):
            with self.assertRaisesRegex(ValueError, 'valid type, not modeled'):
                holder.parse(typ + '6')

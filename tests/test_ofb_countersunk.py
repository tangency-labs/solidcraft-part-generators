"""Keep the p.446 countersunk inventory distinct from counterbore geometry."""
import unittest
from runtime import registry


class CountersunkInventory(unittest.TestCase):
    def test_all_printed_sizes_and_lengths(self):
        gen = registry.find('MPKZ6-10')
        inventory = gen.module('countersunk')
        self.assertEqual(set(map(int, inventory.SIZES)),
                         {6, 8, 10, 12, 15, 16, 18, 20, 25, 30, 35, 40, 50})
        self.assertEqual(len(inventory.samples()), 50)
        for code in inventory.samples():
            with self.subTest(code=code):
                row = inventory.catalogue(code)
                self.assertEqual((row['source'], row['page']), ('S446', '446'))
                self.assertGreater(float(row['d1_mm']), float(row['d2_mm']))
                self.assertEqual(int(row['hole_count']), 4 if row['size']=='50' else 2)
                # Table availability must not turn into accidental model acceptance.
                with self.assertRaisesRegex(ValueError, 'valid type, not modeled'):
                    gen.parse(code)

    def test_invalid_ordering(self):
        inventory = registry.find('MPKZ6-10').module('countersunk')
        for code in ('MPSZ13-12', 'MPSZ8-10', 'MPSZ40-50', 'MPSZ6-10-T'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'p.446'):
                inventory.catalogue(code)

    def test_countersink_labels_and_groups(self):
        rows = registry.find('MPKZ6-10').module('countersunk').SIZES
        for size, expected in {'6': ('25','15','3','8.5','3.5','2.5','M3'),
                               '20': ('50','35','5','13','6','3.5','M5'),
                               '50': ('100','75','8','16','7','4.5','M6')}.items():
            self.assertEqual(tuple(rows[size][key] for key in
                                   ('flange_d_mm','pcd_mm','flange_t_mm','d1_mm',
                                    'd2_mm','h_mm','screw')), expected)

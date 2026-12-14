"""Source audits must reject missing rows and malformed merged cells."""
import importlib
import unittest

audit = importlib.import_module('vendors.hiwin.hg.guideway.src.audit')


def page(family="HGH"):
    sizes = ("15", "20", "25", "30", "35", "45", "55", "65") if family != "HGL" else ("15", "25", "30", "35", "45", "55")
    flange = family.startswith('HGW')
    series, mount = (family[:3], family[3]) if flange else (family, 'A')
    cell_count = 31 + (1 if family == 'HGWA' else 2 if flange else 0)
    lines = []
    for size in sizes:
        lines.append(series+size+'C'+mount+' '+ ' '.join(str(i) for i in range(cell_count)))
        if size != '15':
            lines.append(series+size+'H'+mount+' '+ ' '.join(str(100+i) for i in range(9 if flange else 10)))
    return '\n'.join(lines)+'\nG99TE24-2410\n38'


class CatalogAuditTests(unittest.TestCase):
    def test_shared_cells_and_load_specific_cells_are_distinct(self):
        rows = audit.printed_rows(page())
        self.assertEqual(len(rows), 15)
        self.assertEqual(rows['HGH20HA']['H'], rows['HGH20CA']['H'])
        self.assertEqual(rows['HGH20HA']['C'], '100')
        self.assertEqual(rows['HGH20HA']['K1'], '103')
        self.assertEqual(rows['HGH20HA']['mass'], '109')
        self.assertTrue(audit.equal('0.30', '0.3'))
        self.assertFalse(audit.equal('30', '0.3'))

    def test_hgl_uses_its_own_size_set(self):
        rows = audit.printed_rows(page("HGL"), "HGL")
        self.assertEqual(len(rows), 11)
        self.assertNotIn("HGL20CA", rows)
        with self.assertRaises(ValueError):
            audit.printed_rows(page("HGL"))

    def test_flange_mounts_have_distinct_column_layouts(self):
        for family in ('HGWA', 'HGWB', 'HGWC'):
            with self.subTest(family=family):
                rows = audit.printed_rows(page(family), family)
                self.assertEqual(len(rows), 15)
                r = rows['HGW20H'+family[-1]]
                self.assertEqual(r['C'], '6')  # Shared between C/H rows.
                self.assertEqual(r['L1'], '100')
                self.assertEqual(r['mass'], '108')
                self.assertIn('T1', r)
                self.assertEqual('T2' in r, family != 'HGWA')

    def test_missing_duplicate_or_truncated_rows_are_rejected(self):
        text = page()
        for bad in (text.replace('HGH15CA', 'HGH16CA'),
                    text.replace('HGH20HA', 'HGH20CA'),
                    text.replace('HGH20HA 100', 'HGH20HA'),
                    text.replace('HGH20CA 0', 'HGH20CA')):
            with self.subTest(text=bad[:40]), self.assertRaises(ValueError):
                audit.printed_rows(bad)

    def test_bottom_rail_source_audit_and_corruption(self):
        # Synthetic source rows: fixture values are independent of the CSV loader.
        text = '''HGR15T 15 15 M5 x 0.8P 8 60 20 1.48
HGR20T 20 17.5 M6 x 1P 10 60 20 2.29
HGR25T 23 22 M6 x 1P 12 60 20 3.35
HGR30T 28 26 M8 x 1.25P 15 80 20 4.67
HGR35T 34 29 M8x1.25P 17 80 20 6.51
HGR45T 45 38 M12 x 1.75P 24 105 22.5 10.87
HGR55T 53 44 M14 x 2P 24 120 30 15.67
HGR65T 63 53 M20 x 2.5P 30 150 35 21.73'''
        self.assertEqual(audit.audit_bottom_rail(text), (56, []))
        count, errors = audit.audit_bottom_rail(text.replace('17.5', '17.6'))
        self.assertEqual(count, 56)
        self.assertEqual(len(errors), 1)
        self.assertIn('HGR20T HR', errors[0])
        for bad in (text.split('\n', 1)[1], text+'\n'+text.splitlines()[0],
                    text.replace('M5 x 0.8P', 'M5 unknown'),
                    text.replace('0.8P', '0P')):
            with self.subTest(text=bad[:40]), self.assertRaises(ValueError):
                audit.audit_bottom_rail(bad)

    def test_rail_length_table_and_corruption(self):
        # Numeric source fixture is independent of the retained CSV loader.
        text = 'Item HG15 HG20 HG25 HG30 HG35 HG45 HG55 HG65\nStandard Length L(n)\n160 (3) 220 (4) 220 (4) 280 (4) 280 (4) 570 (6) 780 (7) 1,270 (9)\n220 (4) 280 (5) 280 (5) 440 (6) 440 (6) 885 (9) 1,020 (9) 1,570 (11)\n280 (5) 340 (6) 340 (6) 600 (8) 600 (8) 1,200 (12) 1,260 (11) 2,020 (14)\n340 (6) 460 (8) 460 (8) 760 (10) 760 (10) 1,620 (16) 1,500 (13) 2,620 (18)\n460 (8) 640 (11) 640 (11) 1,000 (13) 1,000 (13) 2,040 (20) 1,980 (17)\n640 (11) 820 (14) 820 (14) 1,640 (21) 1,640 (21) 2,460 (24) 2,580 (22)\n820 (14) 1,000 (17) 1,000 (17) 2,040 (26) 2,040 (26) 2,985 (29) 2,940 (25)\n1,240 (21) 1,240 (21) 2,520 (32) 2,520 (32)\n1,600 (27) 3,000 (38) 3,000 (38)\nPitch (P) 60 60 60 80 80 105 120 150\nDistance to End (Es) 20 20 20 20 20 22.5 30 35\nMax. Standard Length 4,000(67) 4,000 (67) 4,000 (67) 3,960 (50) 3,960 (50) 3,930 (38) 3,900 (33) 3,970 (27)\nMax. Length 4,000 4,000 4,000 4,000 4,000 4,000 4,000 4,000\nHGR15/HGR20/HGR25 of stainless steel is supplied with the maximum length of 2000mm.\n'
        self.assertEqual(audit.audit_rail_lengths(text), (93, []))
        for old, new in (('160 (3)', '161 (3)'), ('4,000 4,000', '4,001 4,000'),
                         ('2000mm', '2001mm')):
            with self.subTest(old=old):
                count, errors = audit.audit_rail_lengths(text.replace(old, new, 1))
                self.assertEqual(count, 93)
                self.assertEqual(len(errors), 1)
        for bad in (text.replace('HG65', 'HG66'),
                    text.replace('160 (3)', '160'),
                    text.replace('1,600 (27) 3,000 (38) 3,000 (38)\n', ''),
                    text+'Pitch (P) 60 60 60 80 80 105 120 150\n'):
            with self.subTest(text=bad[:40]), self.assertRaises(ValueError):
                audit.audit_rail_lengths(bad)

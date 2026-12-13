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

"""Shared EG rail p.56 Eq.2.2 fixtures; no geometry construction."""
import math
from pathlib import Path
import unittest
from vendors.hiwin.qe.guideway.src import guideway as qe, check

ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/qe/guideway'


class SharedRailLayout(unittest.TestCase):
    def test_every_cut_length_and_set_count(self):
        for size, pitch, diameter in ((15, 60, 6), (20, 60, 9.5),
                                      (25, 60, 11), (30, 80, 11), (35, 80, 14)):
            for length in range(100, 4001):
                holes = math.ceil(length/pitch)
                end = (length-(holes-1)*pitch)/2
                for count in range(1, 5):
                    code = f'QEH{size}CA{count}R{length}ZAP'
                    if end <= diameter/2:
                        with self.assertRaisesRegex(ValueError, 'touches or breaks out'):
                            qe.parse(code)
                        continue
                    block, spec = qe.BLOCKS[f'QEH{size}CA'], qe.PROTECTION[f'QE{size}C:SS']
                    share = float(spec['L'])+float(block['G'])
                    if (count == 1 and float(spec['L_max']) >= length) or (count > 1 and share > length/count):
                        with self.assertRaisesRegex(ValueError, 'p.114: the ordered blocks .* do not fit'):
                            qe.parse(code)
                        continue
                    part = qe.parse(code)
                    self.assertEqual(qe.rail_layout(length, pitch, diameter), (holes, end))
                    self.assertGreater(end, 0)
                    self.assertLessEqual(end, pitch/2)
                    row = next(r for r in check.spec_rows(part) if r['dimension'] == 'E')
                    self.assertEqual(float(row['value']), end)
                    # Rhai integer arithmetic, tied to all four reader sources below.
                    intervals = (length-1)//pitch
                    self.assertEqual((intervals+1, (length-intervals*pitch)/2), (holes, end))

    def test_all_readers_use_same_rule_and_refuse_u(self):
        for reader in (ROOT/'parametric').glob('*/generator.rhai'):
            source = reader.read_text()
            self.assertIn('refuse("not_modelled", "pp.108-118: U mounting', source)
            if reader.parent.name != 'qe-guideway':
                self.assertIn('let intervals = (length_mm-1)/pitch;', source)
                self.assertIn('if end_distance <= diameter/2.0', source)
        for size in (15, 20, 25, 30, 35):
            for count in range(1, 5):
                with self.assertRaisesRegex(ValueError, 'pp.108-118: U mounting'):
                    qe.parse(f'QEH{size}CA{count}U1000ZAP')

    def test_printed_standard_counts_table_2_2_22(self):
        standards = {
            15: [(160,3),(220,4),(280,5),(340,6),(460,8),(640,11),(820,14),(4000,67)],
            20: [(220,4),(280,5),(340,6),(460,8),(640,11),(820,14),(1000,17),(1240,21),(1600,27),(4000,67)],
            25: [(220,4),(280,5),(340,6),(460,8),(640,11),(820,14),(1000,17),(1240,21),(1600,27),(4000,67)],
            30: [(280,4),(440,6),(600,8),(760,10),(1000,13),(1640,21),(2040,26),(2520,32),(3000,38),(3960,50)],
            35: [(280,4),(440,6),(600,8),(760,10),(1000,13),(1640,21),(2040,26),(2520,32),(3000,38),(3960,50)],
        }
        for size, rows in standards.items():
            for length, holes in rows:
                spec = qe.BLOCKS[f'QEH{size}CA']
                self.assertEqual(qe.rail_layout(length, float(spec['P']), float(spec['D'])), (holes, 20))
        self.assertEqual(qe.rail_layout(141, 60, 6), (3, 10.5))

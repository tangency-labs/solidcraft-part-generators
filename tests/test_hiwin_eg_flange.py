"""Flange interfaces and drawing-derived wall constraints for every EGW size."""
import csv
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from vendors.hiwin.eg.guideway.src import catalogue, check

ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/eg/guideway'

class EgFlange(unittest.TestCase):
    def test_slopes_fit_below_printed_flange_without_adjustment(self):
        with (ROOT / 'data/egw_walls.csv').open() as stream:
            walls = list(csv.DictReader(stream))
        self.assertEqual({r['key'] for r in walls},
                         {s+m for s in catalogue.SIZES for m in ('A', 'B')})
        for row in walls:
            part = catalogue.parse('EGW'+row['key'][:2]+'S'+row['key'][-1])
            raw = catalogue._EGW[part.size]
            self.assertLess(0, float(row['lower_height']))
            self.assertLess(float(row['lower_height']), float(row['upper_height']))
            self.assertLess(float(row['upper_height']), part.block['H']-part.block['H1']-float(raw['T1']))
            self.assertLess(float(row['lower_width']), float(row['upper_width']))
            self.assertLess(float(row['upper_width']), part.block['W'])
            # T, the side-face ledge, lies above the flange underside; the bores stay inside W.
            diameter = part.block.get('hole_d', float(raw['M'][1:]))
            self.assertLess(part.block['B']/2+diameter/2, part.block['W']/2)
            if row['key'].endswith('A'):
                self.assertLess(float(raw['T']), float(raw['T1']))

    def test_t1_checks_actual_distance_missing_and_displaced_faces(self):
        for size in catalogue.SIZES:
            for mount in ('A', 'B'):
                for load in ('S', 'C'):
                    for suffix, count in (('', 1), ('2R1000', 2)):
                        part = catalogue.parse('EGW'+size+load+mount+suffix)
                        expected = float(catalogue._EGW[size]['T1'])
                        for actual in (expected, expected+1, None):
                            def measure(design, commands, out, name):
                                replies = []
                                for cmd in commands:
                                    items = cmd['params'].get('items', [])
                                    is_flange = (len(items) == 2 and items[0]['point'][1] == part.block['W']/2-part.block['W']*1.2771/93.2313-.1)
                                    replies.append({'distance_mm': actual} if is_flange else {})
                                replies[0] = {'bodies': []}
                                return replies
                            with patch.object(check, 'run_measure', side_effect=measure):
                                rows = check.check(part, None, None).rows
                            found = [r for r in rows if r[1].endswith(' T1')]
                            self.assertEqual(len(found), count)
                            self.assertTrue(all(r[0] is (actual == expected) for r in found))

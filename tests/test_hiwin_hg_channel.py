"""Channel measurements must reject missing, displaced and distorted cuts."""
import importlib
import unittest
from runtime.check import Rows

HG = importlib.import_module('vendors.hiwin.hg.guideway.src.catalogue')
CHECK = importlib.import_module('vendors.hiwin.hg.guideway.src.check')


def fixture(part, dy=0, dz=0):
    b, r = part.block, part.rail
    box = dict(min=[-b['L1']/2, -b['W']/2, b['H1']],
               max=[b['L1']/2, b['W']/2, b['H']])
    edges = []
    from vendors.hiwin.hg.guideway.src.profile import channel_points
    points = channel_points(r['WR'], r['HR'])
    section = []
    for a, c in zip(points, points[1:]+points[:1]):
        if a[1] >= b['H1']:
            section.append(a)
        if (a[1] < b['H1']) != (c[1] < b['H1']):
            t = (b['H1']-a[1])/(c[1]-a[1])
            section.append((a[0]+t*(c[0]-a[0]), b['H1']))
    for y, z in section:
        y, z = y+dy, z+dz
        edges.append(dict(start=[box['min'][0], y, z],
                          end=[box['max'][0], y, z], mid=[0, y, z],
                          length=b['L1']))
    return box, edges


class ChannelTests(unittest.TestCase):
    def measure(self, part, box, edges):
        rows = Rows()
        CHECK.channel(rows, edges, part, box)
        return rows.rows

    def test_all_block_table_rows(self):
        from runtime.table import read_csv
        for row in read_csv(HG.DATA/'block-details.csv'):
            part = HG.parse(row['key'])
            with self.subTest(code=part.code):
                box, edges = fixture(part)
                self.assertTrue(all(r[0] is True for r in self.measure(part, box, edges)))

    def test_displaced_channel_fails_independent_datums(self):
        part = HG.parse('HGW20CA')
        for dy, dz, label in [(1, 0, 'vertex'), (0, 1, 'vertex')]:
            box, edges = fixture(part, dy, dz)
            rows = self.measure(part, box, edges)
            self.assertTrue(any(r[0] is False and label in r[1] for r in rows))

    def test_missing_duplicate_and_curved_boundaries_fail(self):
        part = HG.parse('HGH20CA')
        box, edges = fixture(part)
        for damaged in ([], edges[:-1], edges+[edges[0]]):
            self.assertTrue(any(r[0] is False for r in self.measure(part, box, damaged)))
        edges[0]['mid'][2] += 1
        self.assertTrue(any(r[0] is False for r in self.measure(part, box, edges)))
        self.assertTrue(any(r[0] is False for r in self.measure(part, None, [])))

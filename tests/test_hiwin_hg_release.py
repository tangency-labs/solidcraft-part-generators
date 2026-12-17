"""Offline reader-table mirror for every printed block and fixture ordering code."""
import importlib
import json
from pathlib import Path
import unittest

from runtime.table import read_csv

HG = importlib.import_module('vendors.hiwin.hg.guideway.src.catalogue')
ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/hiwin/hg/guideway'
DESIGN = GEN / 'parametric/hg-guideway'


class ReleaseTests(unittest.TestCase):
    def test_every_printed_stem_and_fixture_against_reader_tables(self):
        blocks = {r['key']: r for r in read_csv(DESIGN/'tables/blocks.csv')}
        cases = [r['key'] for r in read_csv(GEN/'data/block-details.csv')]
        cases += [r['code'] for r in json.loads(
            (ROOT/'tests/fixtures/hiwin-hg-grammar.json').read_text())['valid']]
        for code in cases:
            p = HG.parse(code)
            stem = p.series+p.size+p.load+p.mount
            row = blocks[stem]
            for field in ('H', 'H1', 'W', 'B', 'C', 'L1', 'L'):
                self.assertEqual(float(row[field]), p.block[field], (code, field))
            self.assertEqual(float(row['depth']), p.block['M_depth'], code)
            self.assertEqual(float(row['bore']), p.block.get('hole_d', float(p.block['M'][1:])), code)

    def test_body_patterns_copy_all_completed_seed_bodies(self):
        commands = json.loads((DESIGN/'hg-guideway.recipe.json').read_text())['commands']
        for group in ('setRS', 'setRF', 'setTS', 'setTF'):
            prefix = 'g'+group+'_'
            index = next(i for i,c in enumerate(commands) if c['params'].get('name') == prefix+'Blocks')
            pattern = commands[index]['params']
            seeds = [c['params']['name'] for c in commands[:index]
                     if c['params'].get('name','').startswith(prefix)
                     and c['params'].get('operation') == 'new'
                     and not c['params']['name'].endswith('_Rail')]
            self.assertEqual(pattern['bodies'], seeds)
            self.assertNotIn('features', pattern)
            self.assertEqual(pattern['count1'], 'block_count')
            self.assertEqual(len(seeds), 4)
        reader = (DESIGN/'generator.rhai').read_text()
        self.assertIn('params["block_count"] = count.to_string();', reader)

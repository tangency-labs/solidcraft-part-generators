"""Patterned steel bodies are measured regardless of instance name suffixes."""
import importlib
import unittest

checker = importlib.import_module('vendors.hiwin.hg.guideway.src.check')


class SteelInstanceTests(unittest.TestCase):
    def test_pattern_names_are_ordered_by_measured_position(self):
        for names in (('gsetTS_Block1', 'gsetTS_Block2'),
                      ('gsetTS_Block1', 'gsetTS_Block1_copy1'),
                      ('gsetTS_Block1 (2)', 'gsetTS_Block1 (1)')):
            bodies = {}
            for name, x in zip(names, (800, 200)):
                bodies[name] = dict(name=name, bbox=dict(min=[x, -22, 4.6],
                                                        max=[x+50.5, 22, 30]))
            for name in ('gsetTS_Blocks', 'gsetTS_Rail',
                         'gsetTS_block0_End1 (appearance, approximate)'):
                bodies[name] = dict(name=name, bbox=dict(min=[0, 0, 0], max=[1, 1, 1]))
            self.assertEqual([b['name'] for b in checker.steel_instances(bodies)],
                             list(reversed(names)))

    def test_missing_and_extra_bodies_remain_visible(self):
        self.assertEqual(checker.steel_instances({}), [])
        bodies = {name: dict(name=name, bbox=dict(min=[0, 0, 0], max=[1, 1, 1]))
                  for name in ('a_Block1', 'a_Block1_copy1', 'a_Block1_copy2')}
        self.assertEqual(len(checker.steel_instances(bodies)), 3)

"""Assembly ends are associated by measured faces, not invented body names."""
import importlib
import unittest

checker = importlib.import_module('vendors.hiwin.hg.guideway.src.check')


class EndInstanceTests(unittest.TestCase):
    def test_pattern_suffixes_and_neighboring_blocks(self):
        part = checker.parse('HGH20CA2R1000ZAH')
        b = part.block
        bodies = {}
        boxes = []
        for index, center in enumerate((200, 800)):
            box = dict(min=[center-b['L1']/2, -b['W']/2, b['H1']],
                       max=[center+b['L1']/2, b['W']/2, b['H']])
            boxes.append(box)
            for side in (-1, 1):
                x0, x1 = ((center-b['L']/2, box['min'][0]) if side < 0
                          else (box['max'][0], center+b['L']/2))
                name = f'set_block0_End{side} (appearance, approximate)_copy{index}'
                bodies[name] = dict(bbox=dict(min=[x0, -b['W']/2, b['H1']],
                                              max=[x1, b['W']/2, b['H']]))
        for index, box in enumerate(boxes):
            for side in (-1, 1):
                ends = checker.end_envelopes(box, bodies, side)
                self.assertEqual(len(ends), 1)
                self.assertTrue(ends[0][0].endswith(f'_copy{index}'))
        name, body = checker.end_envelopes(boxes[0], bodies, -1)[0]
        bodies[name+'_duplicate'] = body
        self.assertEqual(len(checker.end_envelopes(boxes[0], bodies, -1)), 2)
        self.assertEqual(checker.end_envelopes(None, bodies, -1), [])
        body['bbox']['max'][0] -= .1
        self.assertEqual(checker.end_envelopes(boxes[0], bodies, -1), [])

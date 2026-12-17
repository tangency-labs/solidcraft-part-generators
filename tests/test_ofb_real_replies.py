"""The checker on measurement replies that SolidCraft 0.57 returned for built parts."""
import copy
import json
import unittest
from pathlib import Path

from runtime import registry

ROOT = Path(__file__).resolve().parents[1]
REPLIES = json.loads((ROOT / 'tests/fixtures/ofb_real_replies.json').read_text())


def rows(code, replies):
    part = registry.find(code).module('part')
    original, part.run_measure = part.run_measure, lambda *a, **k: replies
    try:
        result = part.check(part.parse(code), 'design.sc', 'out')
    finally:
        part.run_measure = original
    return getattr(result, 'rows', result)


def edges(replies):
    for reply in replies:
        for item in reply if isinstance(reply, list) else [reply]:
            if isinstance(item, dict):
                yield from item.get('edges', [])


class RealReplies(unittest.TestCase):
    def test_built_parts_pass(self):
        for code, replies in REPLIES.items():
            with self.subTest(code=code):
                self.assertEqual([r for r in rows(code, copy.deepcopy(replies)) if r[0] is False], [])

    def test_end_details_fail_without_edges(self):
        for code, replies in REPLIES.items():
            changed = copy.deepcopy(replies)
            for edge in edges(changed):
                for key in ('start', 'mid', 'end'):
                    edge[key] = None
            with self.subTest(code=code):
                self.assertTrue([r for r in rows(code, changed) if r[0] is False])


if __name__ == '__main__':
    unittest.main()

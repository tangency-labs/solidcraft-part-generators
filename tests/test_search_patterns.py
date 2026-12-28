"""Every accepted code of every generator is found by its own generator's exact search patterns, if it has any, and by no other one."""
import collections
import re
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class SearchPatterns(unittest.TestCase):
    def test_exact_patterns_take_only_their_own_codes(self):
        patterns, codes = {}, []
        for path in sorted(ROOT.glob('vendors/*/*/*/generator.toml')):
            manifest = tomllib.loads(path.read_text())
            patterns[manifest['id']] = [re.compile(m['pattern'], re.I if 'i' in m.get('flags', '') else 0)
                                        for m in manifest['declares'].get('matches', []) if m['confidence'] == 'exact']
            for line in (path.parent / 'codes.txt').read_text().splitlines():
                if line.strip() and line[0] not in '#!':
                    codes.append((manifest['id'], line.split('#')[0].strip()))
        taken, missed = collections.defaultdict(list), collections.defaultdict(list)
        for owner, code in codes:
            for name, found in patterns.items():
                if any(p.search(code) for p in found):
                    if name != owner:
                        taken[name, owner].append(code)
                elif found and name == owner:
                    missed[owner].append(code)
        self.assertGreater(len(codes), 10000)
        self.assertEqual({k: v[:3] for k, v in taken.items()}, {})
        self.assertEqual({k: v[:3] for k, v in missed.items()}, {})


if __name__ == '__main__':
    unittest.main()

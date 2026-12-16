"""Rhai has no leading-dot float literals: `.3` does not parse, `0.3` does."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BARE = re.compile(r'(?<![\w.)\]"])\.\d')


class RhaiLiterals(unittest.TestCase):
    def test_no_leading_dot_floats(self):
        problems = []
        for path in sorted(ROOT.glob('vendors/*/*/*/parametric/*/generator.rhai')):
            for number, line in enumerate(path.read_text().splitlines(), 1):
                code = re.sub(r'"(?:[^"\\]|\\.)*"', '""', line.split('//', 1)[0])
                if BARE.search(code):
                    problems.append(f'{path.relative_to(ROOT)}:{number}: {line.strip()}')
        self.assertEqual(problems, [], '\n'.join(problems))


if __name__ == '__main__':
    unittest.main()

"""docs/voron-coverage.md: every ordering code it names is read by the generator it is named with, and its counts match its rows."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry  # noqa: E402

DOC = ROOT / 'docs/voron-coverage.md'
GENERATOR = re.compile(r'[a-z0-9]+(?:\.[a-z0-9-]+){2}')


def table(text, heading):
    """The cells of the first table after a heading, without its two header lines."""
    lines = text[text.index(f'\n{heading}\n'):].splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith('|'))
    rows = []
    for line in lines[start:]:
        if not line.startswith('|'):
            break
        rows.append([cell.strip() for cell in line.strip('|').split(' | ')])
    return rows[2:]


def status(cell):
    return next((s for s in ('closest', 'not yet') if cell.startswith(s + ':')), 'covered')


def named(cell):
    """[(generator id, code)]: each `code` belongs to the generator named before it."""
    out, generator = [], None
    for word in re.findall(r'`([^`]+)`', cell):
        if GENERATOR.fullmatch(word):
            generator = word
        else:
            out.append((generator, word))
    return out


class VoronCoverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = DOC.read_text(encoding='utf-8')
        cls.rows = table(cls.text, '## Rows')
        cls.generators = {g.id: g for g in registry.generators()}

    def cell(self, item):
        return next(row[2] for row in self.rows if row[0] == item)

    def part(self, item):
        generator, code = named(self.cell(item))[0]
        return self.generators[generator].parse(code)

    def test_every_code_is_read_by_its_generator(self):
        for item, _, cell in self.rows:
            for generator, code in named(cell):
                with self.subTest(item=item, code=code):
                    self.assertIn(generator, self.generators)
                    self.assertIsNotNone(self.generators[generator].parse(code))

    def test_every_generator_named_exists(self):
        for word in re.findall(r'`([^`]+)`', self.text):
            if GENERATOR.fullmatch(word):
                self.assertIn(word, self.generators)

    def test_a_covered_or_closest_row_names_a_code(self):
        for item, _, cell in self.rows:
            if status(cell) != 'not yet':
                with self.subTest(item=item):
                    self.assertTrue(named(cell))

    def test_the_counts_are_those_of_the_table(self):
        found = re.search(r'of (\d+) rows, (\d+) are covered, (\d+) have a close part and (\d+) are not yet', self.text)
        states = [status(cell) for _, _, cell in self.rows]
        self.assertEqual([int(n) for n in found.groups()],
                         [len(states), states.count('covered'), states.count('closest'), states.count('not yet')])

    def test_the_families_hold_every_missing_row(self):
        missing = [row for row in self.rows if status(row[2]) == 'not yet' or (status(row[2]) == 'closest' and re.match(r'M\dx\d', row[0]))]
        families = table(self.text, '## Next families')
        self.assertEqual(sum(int(row[2]) for row in families), len(missing))
        self.assertEqual(sum(int(row[3]) for row in families), sum(len(row[1].split(',')) for row in missing))

    def test_magnet_6x3(self):
        part = self.part('6x3 mm round neodymium magnet')
        self.assertEqual((part.D, part.L), (6, 3))
        self.assertIn('eodymium', part.material)

    def test_spacer_6x6x3(self):
        part = self.part('6x6x3mm Spacer (SS)')
        self.assertEqual((part.d, part.v, part.length, part.t), (6, 3, 6, 0))
        self.assertIn('stainless', part.material)

    def test_knurled_nut_has_the_din_466_sizes(self):
        """M4, head 16 x 3.5, collar 8, height 9.5: the DIN 466 drawing linked in the document."""
        part = self.part('M4 knurled nut (DIN 466-B)')
        self.assertEqual([float(part.size[k]) for k in ('M', 'D', 'A', 'd', 'H')], [4, 16, 3.5, 8, 9.5])
        self.assertTrue(part.stepped)

    def test_the_near_screws_differ_as_the_rows_say(self):
        for item, length in (('M5x16 BHCS', 15), ('M3x16 BHCS', 15), ('M8x16 BHCS', 15), ('M2x6 SHCS', 6)):
            with self.subTest(item=item):
                self.assertEqual(self.part(item).length, length)


if __name__ == '__main__':
    unittest.main()

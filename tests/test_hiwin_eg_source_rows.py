"""EG source rows describe the cited pages: sizes, set numerals and the features T and T1 end at."""
from pathlib import Path
import tomllib
import unittest

BASE = Path(__file__).resolve().parents[1] / 'vendors/hiwin/eg/guideway'


class SourceRowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {r['id']: r for r in tomllib.loads((BASE / 'sources.toml').read_text())['dimension']}

    def test_model_number_row_lists_the_printed_sizes_and_no_numeral_limit(self):
        self.assertIn('size 15-35', self.rows[1200]['item'])
        self.assertNotIn('I-IV', self.rows[1200]['item'])

    def test_flange_letters_are_read_from_the_front_view(self):
        self.assertIn('flange thickness T1', self.rows[1205]['item'])
        self.assertNotIn('its length T', self.rows[1205]['item'])
        self.assertIn('to T1', self.rows[1205]['note'])
        self.assertNotIn('Open defect', self.rows[1205]['note'])
        self.assertIn('ledge', self.rows[1203]['note'])
        self.assertIn('6.0, 6.8, 8.0, 9.9 and 11.4', self.rows[1203]['note'])

    def test_changed_rows_wait_for_a_new_independent_look(self):
        verdicts = {r['id']: r['verdict'] for r in tomllib.loads((BASE / 'review.toml').read_text())['row']}
        for row in (1203, 1205):                     # the step positions changed after the last look
            self.assertIn(row, self.rows)
            self.assertNotIn(verdicts.get(row), ('agree', 'corrected'), row)
        for row in (1223, 1226, 1227):
            self.assertIn(row, self.rows)


if __name__ == '__main__':
    unittest.main()

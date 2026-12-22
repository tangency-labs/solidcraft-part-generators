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
        self.assertIn('ledge', self.rows[1203]['note'])


if __name__ == '__main__':
    unittest.main()

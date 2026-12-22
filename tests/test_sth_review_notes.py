"""Source notes describe the current nominal set-screw representation."""
from pathlib import Path
import tomllib
import unittest


class SetScrewReviewNotes(unittest.TestCase):
    def test_cited_tap_requirements_do_not_claim_taps_are_omitted(self):
        path = Path(__file__).resolve().parents[1] / 'vendors/misumi/sth/flanged-shaft-support/sources.toml'
        rows = tomllib.loads(path.read_text())['dimension']
        for row in rows:
            if 2405 <= row['id'] <= 2420:
                with self.subTest(row=row['id']):
                    self.assertNotIn('omitted taps', row['note'])
                    self.assertNotIn('taps are omitted', row['note'])
                    self.assertIn('measured by the checker', row['note'])

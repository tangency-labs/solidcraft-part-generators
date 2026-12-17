"""Keep the independent review's corrected citations complete."""
from pathlib import Path
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/hg/guideway'


class ReviewCitationTests(unittest.TestCase):
    def test_hgl_dimensions_have_their_own_page(self):
        rows = {r['id']: r for r in tomllib.loads((ROOT/'sources.toml').read_text())['dimension']}
        for ident in (77, 78):
            self.assertIn('HGL', rows[ident]['item'])
            self.assertIn('39', rows[ident]['page'])
        self.assertNotIn('I-IV', rows[76]['item'])
        self.assertIn('not a printed minimum', rows[84]['note'])

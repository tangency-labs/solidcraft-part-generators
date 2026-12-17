"""The proof's outline rule: a stroked outline is directional, a filled band is the drawing's ink."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime.proof.compare import BAND_ALLOW_MM, outline_ok, outline_rule  # noqa: E402


class OutlineRule(unittest.TestCase):
    def test_a_stroked_outline_holds_ours_to_its_line_width(self):
        self.assertTrue(outline_ok({"max_kept": 21, "reverse_max": 0.62, "stroke_mm": 0.62}))
        self.assertFalse(outline_ok({"max_kept": 0.0, "reverse_max": 0.63, "stroke_mm": 0.62}))

    def test_a_filled_band_holds_ours_to_its_nearest_edge(self):
        band = {"fill": True, "max_kept": 0.56, "stroke_mm": 0.47}
        self.assertTrue(outline_ok(dict(band, reverse_max=0.47 / 2 + BAND_ALLOW_MM)))
        self.assertFalse(outline_ok(dict(band, reverse_max=0.47 / 2 + BAND_ALLOW_MM + 0.001)))
        self.assertIn("filled band", outline_rule(dict(band, reverse_max=0.1)))


if __name__ == "__main__":
    unittest.main()

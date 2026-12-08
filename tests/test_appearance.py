"""Appearance labels are an exact suffix convention, independent of SolidCraft."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from runtime.appearance import APPX, is_appearance


class Appearance(unittest.TestCase):
    def test_public_suffix(self):
        self.assertEqual(APPX, "(appearance, approximate)")

    def test_suffix_with_or_without_a_name(self):
        for name in ("(appearance, approximate)", "cap (appearance, approximate)",
                     "colour(appearance, approximate)", "pièce (appearance, approximate)"):
            with self.subTest(name=name):
                self.assertTrue(is_appearance(name))

    def test_non_suffix_or_inexact_label_is_not_appearance(self):
        for name in ("", "cap", "appearance, approximate", "cap (appearance)",
                     "cap (Appearance, approximate)", "cap (appearance,approximate)",
                     "cap (appearance, approximate) ", "cap (appearance, approximate)\n",
                     "(appearance, approximate) cap"):
            with self.subTest(name=name):
                self.assertFalse(is_appearance(name))


if __name__ == "__main__":
    unittest.main()

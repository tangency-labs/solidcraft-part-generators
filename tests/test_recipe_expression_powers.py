"""SolidCraft refuses a power that is not a small whole number on a value with
units ("a value with units needs a small whole-number exponent"), so a recipe
must not write abs(x) as (x^2)^0.5. Compute such values in the size tables."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POWER = re.compile(r"\^\s*\(?\s*(-?[0-9]*\.[0-9]+|-?[0-9]+\s*/\s*[0-9]+)")


def expressions(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from expressions(item)
    elif isinstance(value, list):
        for item in value:
            yield from expressions(item)


class RecipeExpressionPowers(unittest.TestCase):
    def test_no_fractional_powers(self):
        found = []
        for path in sorted(ROOT.glob("vendors/*/*/*/parametric/*/*.recipe.json")):
            for step, command in enumerate(json.loads(path.read_text())["commands"]):
                for text in expressions(command.get("params", {})):
                    if POWER.search(text):
                        found.append(f"{path.relative_to(ROOT)} step {step}: {text[:80]}")
        self.assertEqual(found, [])

    def test_the_pattern_catches_a_square_root(self):
        self.assertTrue(POWER.search("((a-b)^2)^0.5"))
        self.assertFalse(POWER.search("(a-b)^2"))


if __name__ == "__main__":
    unittest.main()

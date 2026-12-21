"""No recipe parameter may be named like a unit.

SolidCraft refuses `parameters.add` when the name is a unit name
("`g` is a unit name, so it cannot be a parameter name"), and that only
shows up in CI. This test catches it locally for every recipe in the repo.
The set below lists common length, angle, mass and force units. It is not
SolidCraft's full list, so a name it misses can still be refused in CI.
Time units are left out: `h` is an accepted parameter name (misumi.hfs.extrusion).
"""
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent

UNIT_NAMES = {
    # length
    "mm", "cm", "m", "km", "um", "nm", "in", "inch", "ft", "yd", "mi", "mil", "thou",
    # angle
    "deg", "rad", "grad", "turn", "rev",
    # mass
    "g", "kg", "mg", "lb", "lbm", "oz",
    # force, pressure, energy, power
    "N", "kN", "lbf", "Pa", "kPa", "MPa", "GPa", "psi", "bar", "J", "W",
}


def recipe_files():
    return sorted(ROOT.glob("vendors/*/*/*/parametric/*/*.recipe.json"))


def parameter_names(path):
    names = []
    for line in path.read_text().splitlines():
        line = line.strip().rstrip(",")
        if not line.startswith("{"):
            continue
        try:
            step = json.loads(line)
        except ValueError:
            continue
        if step.get("command") == "parameters.add":
            names.append(step.get("params", {}).get("name"))
    return names


def all_parameter_names(path):
    try:
        data = json.loads(path.read_text())
    except ValueError:
        return parameter_names(path)
    steps = data if isinstance(data, list) else data.get("commands", data.get("steps", []))
    return [s.get("params", {}).get("name") for s in steps
            if isinstance(s, dict) and s.get("command") == "parameters.add"]


class RecipeParameterNames(unittest.TestCase):
    def test_recipes_found(self):
        self.assertTrue(recipe_files())

    def test_no_parameter_is_named_like_a_unit(self):
        bad = []
        for path in recipe_files():
            for name in all_parameter_names(path):
                if name in UNIT_NAMES:
                    bad.append(f"{path.relative_to(ROOT)}: {name}")
        self.assertEqual(bad, [], "parameter names that are unit names")

    def test_the_check_catches_a_unit_name(self):
        self.assertIn("g", UNIT_NAMES)


if __name__ == "__main__":
    unittest.main()

"""Every point reference of a recipe's sketches (`l12.end`, `a3.start`, ...) must name an entity created by an EARLIER command of the SAME sketch, that
entity must have that point, and ids are unique within a sketch. A reference to the first segment of the polyline that is being created (a loop that
is one polyline closing on `l<n>.start`) is refused by SolidCraft ("unknown sketch point"), so entities are registered only when their command is done."""
import json, pathlib, re, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
POINTS = {"l": {"start", "end"}, "a": {"start", "end"}}
REF = re.compile(r"([a-z]+)(\d+)\.([a-z]+)")


def refs(x):
    if isinstance(x, str):
        if REF.fullmatch(x): yield x
    elif isinstance(x, list):
        for y in x: yield from refs(y)
    elif isinstance(x, dict):
        for y in x.values(): yield from refs(y)


def problems(cmds):
    out = []; ids = {}; nl = na = 0; sketch = None
    for step, c in enumerate(cmds, 1):
        k, p = c["command"], c["params"]
        if k == "sketch.create":
            ids = {}; nl = na = 0; sketch = p.get("name"); continue
        if not k.startswith("sketch."): continue
        for r in refs(p):
            kind, n, pt = REF.fullmatch(r).groups()
            if f"{kind}{n}" not in ids: out.append(f"step {step} ({sketch}): {r} names no entity created earlier in this sketch")
            elif pt not in POINTS.get(kind, set()) or pt not in ids[f"{kind}{n}"]: out.append(f"step {step} ({sketch}): {r}: a {kind} entity has no point {pt}")
        new = []
        if k == "sketch.line":
            for _ in range(len(p["points"]) - (0 if p.get("closed") else 1)): nl += 1; new.append(f"l{nl}")
        elif k == "sketch.arc.three_point":
            na += 1; new.append(f"a{na}")
        elif k == "sketch.fillet":
            na += len(p["points"])    # one arc per rounded corner
        for e in new:
            if e in ids: out.append(f"step {step} ({sketch}): id {e} is not unique")
            ids[e] = {"start", "end"}
    return out


class RecipeRefs(unittest.TestCase):
    def test_every_reference_names_an_earlier_entity_of_its_own_sketch(self):
        files = sorted(ROOT.glob("vendors/**/*.recipe.json"))
        self.assertTrue(files)
        for f in files:
            with self.subTest(recipe=f.name):
                self.assertEqual(problems(json.loads(f.read_text())["commands"]), [])

    def test_the_check_itself_refuses_the_bug_it_exists_for(self):
        bad = [{"command": "sketch.create", "params": {"name": "P"}},
               {"command": "sketch.line", "params": {"points": [[0, 0], [1, 0], [1, 1], "l1.start"]}}]
        self.assertEqual(len(problems(bad)), 1)
        crossing = [{"command": "sketch.create", "params": {"name": "A"}}, {"command": "sketch.line", "params": {"points": [[0, 0], [1, 0]]}},
                    {"command": "sketch.create", "params": {"name": "B"}}, {"command": "sketch.line", "params": {"points": ["l1.end", [2, 2]]}}]
        self.assertEqual(len(problems(crossing)), 1)


if __name__ == "__main__":
    unittest.main()

"""The hole count: review.toml's [[holes]] against SolidCraft's inspect.holes, on small fixtures."""
from pathlib import Path
import tempfile
import types
import unittest

from runtime import holes
from runtime.check import GAP, Rows, label

ENTRY = '[[holes]]\ncodes = "AB[12](-SET)?"\nholes = 4\nsource = "S1"\npage = "10"\nnote = "two in each leg"\n'


class Holes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        (self.dir / "sources.toml").write_text('[[source]]\nid = "S1"\n')
        self.codes = ["AB1", "AB2", "AB2-SET", "!AB3"]
        self.gen = types.SimpleNamespace(id="x.ab.bracket", dir=self.dir, codes=lambda: [
            types.SimpleNamespace(code=c.lstrip("!"), valid=c[0] != "!") for c in self.codes])

    def review(self, text):
        (self.dir / "review.toml").write_text(text)

    def measured(self, count, **extra):
        found = [{"center": [0.0, -0.0, 22.5 * (i + 1)], "diameter": 8.1} for i in range(count)]
        return lambda *_: [{"holes": found, **extra}]

    def row(self, code, measure, ver="0.70.0"):
        rows = holes.add_row(Rows(), self.gen, code, "x.sc", ".", measure, ver).rows
        return [(label(r[0]), r[2], r[3], r[6]) for r in rows]

    def test_the_count_of_the_page_is_compared_with_the_part(self):
        self.review(ENTRY)
        self.assertEqual(self.row("AB2-SET", self.measured(4)), [("PASS", "4", "4", "two in each leg")])
        for count in (3, 6):
            (status, spec, got, note), = self.row("AB1", self.measured(count))
            self.assertEqual((status, spec, got), ("FAIL", "4", str(count)))
            self.assertIn("(0, 0, 22.5) d 8.1", note)

    def test_a_body_that_cannot_be_inspected_is_no_pass(self):
        self.review(ENTRY)
        self.assertEqual(self.row("AB1", self.measured(4, unchecked=[{"body": "Mesh"}]))[0][0], "FAIL")

    def test_a_code_without_an_entry_fails(self):
        self.review(ENTRY)
        self.assertEqual(self.row("AC1", self.measured(4))[0][0], "FAIL")

    def test_an_older_release_without_the_command_is_a_gap(self):
        self.review(ENTRY)

        def old(*_):
            raise SystemExit("measure failed: unknown command `inspect.holes`")

        def broken(*_):
            raise SystemExit("measure failed: no such file")
        self.assertEqual(self.row("AB1", old)[0][:3], (GAP, "4", "-"))
        with self.assertRaises(SystemExit):
            self.row("AB1", broken)

    def test_a_release_with_an_unreliable_list_is_a_gap(self):
        self.review(ENTRY)
        self.assertEqual(self.row("AB1", self.measured(3), "0.55.0")[0][:3], (GAP, "4", "-"))
        self.assertEqual(self.row("AB1", self.measured(3), "0.57.0")[0][0], "FAIL")

    def test_an_entry_may_name_the_first_release_it_is_compared_on(self):
        self.review(ENTRY + 'since = "0.70"\n')
        self.assertEqual(holes.problems(self.gen, []), [])
        self.assertEqual(self.row("AB1", self.measured(3), "0.57.0")[0][:3], (GAP, "4", "-"))
        self.assertEqual(self.row("AB1", self.measured(3), "0.70.0")[0][0], "FAIL")
        self.assertEqual(self.row("AB1", self.measured(4), "0.71.2")[0][0], "PASS")
        for bad in ('since = 0.70', 'since = "later"', 'since = ""'):
            self.review(ENTRY + bad + "\n")
            self.assertIn("since", holes.problems(self.gen, [])[0])

    def test_a_page_that_cannot_be_counted_is_a_gap_with_its_reason(self):
        self.review(ENTRY.replace("holes = 4", 'uncounted = "no view of the inside"').replace('note = "two in each leg"\n', ""))
        self.assertEqual(holes.problems(self.gen, []), [])
        self.assertEqual(self.row("AB1", None), [(GAP, "-", "-", "no view of the inside")])
        self.review(ENTRY + 'uncounted = "both"\n')
        self.assertIn("holes", holes.problems(self.gen, [])[0])

    def test_a_generator_without_counts_is_left_alone_only_when_exempt(self):
        self.assertEqual(self.row("AB1", None), [])
        self.assertEqual(holes.problems(self.gen, [self.gen.id]), [])
        self.assertIn("has no [[holes]]", holes.problems(self.gen, [])[0])
        self.review(ENTRY)
        self.assertEqual(holes.problems(self.gen, []), [])
        self.assertIn("remove x.ab.bracket", holes.problems(self.gen, [self.gen.id])[0])

    def test_every_valid_code_has_exactly_one_entry(self):
        for text, wrong in ((ENTRY.replace("(-SET)?", ""), "AB2-SET matches 0 entries"), (ENTRY + ENTRY.replace("[12](-SET)?", "1"), "AB1 matches 2 entries"),
                            (ENTRY + ENTRY.replace("[12](-SET)?", "9"), "'AB9' matches no code"), (ENTRY.replace('"S1"', '"S2"'), "source 'S2'"),
                            (ENTRY.replace("= 4", '= "4"'), "wrong type"), (ENTRY.replace('note = "two in each leg"\n', ""), "note"),
                            (ENTRY.replace("AB[12]", "AB[12"), "AB[12")):
            self.review(text)
            self.assertTrue(any(wrong in p for p in holes.problems(self.gen, [])), (wrong, holes.problems(self.gen, [])))

    def test_the_exempt_list_names_only_generators_that_exist(self):
        import tomllib
        from runtime import registry
        listed = tomllib.loads(holes.EXEMPT.read_text())["exempt"]
        self.assertEqual(listed, sorted(set(listed)))
        self.assertLessEqual(len(listed), 24, "a new generator needs its holes counted; this list only gets shorter")
        self.assertEqual(set(listed) - {g.id for g in registry.generators()}, set())


if __name__ == "__main__":
    unittest.main()

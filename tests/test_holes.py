"""The hole count: review.toml's [[holes]] against SolidCraft's inspect.holes, on small fixtures."""
from pathlib import Path
import tempfile
import types
import unittest
from unittest import mock

from runtime import holes
from runtime.check import GAP, Rows, label

ENTRY = '[[holes]]\ncodes = "AB[12](-SET)?"\nholes = 4\nsource = "S1"\npage = "10"\nnote = "two in each leg"\n'

# today's number of entries that avoid the plain comparison; lower it when one goes
LIMITS = {"since": 15, "uncounted": 15, "list_splits": 17}
# holes left out on purpose, summed over each generator's entries: raising one is a change to this table
NOT_MODELED_AT_MOST = {
    "hiwin.fsi.ball-screw": 1,              # the oil hole of 14-2.54T3
    "hiwin.ofsw.ball-screw": 1,             # the oil hole of six models, which its scaled place would move out of the flange
    "hiwin.ag.guideway": 42,
    "hiwin.cg.guideway": 88,
    "hiwin.crg.guideway": 74,
    "hiwin.eg.guideway": 40,
    "hiwin.hg.guideway": 186,
    "hiwin.qh.guideway": 70,
    "hiwin.qr.guideway": 94,
    "hiwin.qw.guideway": 52,
    "hiwin.rg.guideway": 176,
    "hiwin.we.guideway": 50,
    "misumi.abg.angular-housing": 33,
    "misumi.bjs.motor-joint": 4,
    "misumi.bms.ball-plunger": 3,
    "misumi.brw.support-unit": 34,
    "misumi.bsq.support-unit": 70,
    "misumi.cbsw.support-unit": 34,
    "misumi.cfu.cam-follower": 1,
    "misumi.cmpa.centering-pin": 2,
    "misumi.hdh.bearing-unit": 4,
    "misumi.hfc.end-cap": 13,
    "misumi.hnfjn.compact-mounts": 1,
    "misumi.hnt.nut": 5,
    "misumi.hok.knurled-knob": 7,
    "misumi.ipma.gripper-pin": 2,
    "misumi.jpat.height-pin": 1,
    "misumi.jpflat.locating-pin": 3,
    "misumi.jpn.locating-pin": 3,
    "misumi.jpqs.locating-pin": 2,
    "misumi.lhbb.bushing-block": 3,
    "misumi.lpsta.locating-pin": 4,
    "misumi.mpra.pillow-block": 4,
    "misumi.mtwz.support-unit": 36,
    "misumi.pbt.pillow-block": 6,
    "misumi.pcwn.clamp-plate": 2,
    "misumi.slan.shouldered-pin": 2,
    "misumi.unka.universal-joint": 1,
    "misumi.wgh.work-guide": 2,
    "skf.ge.radial-bearing": 4,
    "skf.na.needle-bearing": 5,
    "skf.hk.needle-bearing": 1,             # the lubrication hole of the double-row sizes, printed without a diameter
    "skf.sphroller.roller-bearing": 3,      # the lubrication holes, printed without a diameter
}
# generators without a count, by name: none is left, and none may come back
EXEMPT_AT_MOST = set()


class Holes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        (self.dir / "sources.toml").write_text('[[source]]\nid = "S1"\n')
        (self.dir / "generator.toml").write_text('[guarantee]\nnot_guaranteed = ["The taps are not modeled."]\n')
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

    def test_holes_the_part_leaves_out_are_taken_from_the_page_count(self):
        self.review(ENTRY.replace('"two in each leg"', '"two in each leg; not modeled: one tap"') + "not_modeled = 1\n")
        self.assertEqual(holes.problems(self.gen, []), [])
        self.assertEqual(self.row("AB1", self.measured(3)),
                         [("PASS", "3", "3", "the page shows 4, 1 of them not modeled: two in each leg; not modeled: one tap")])
        self.assertEqual(self.row("AB1", self.measured(4))[0][0], "FAIL")
        for bad in ("not_modeled = 0", "not_modeled = 5", 'not_modeled = "1"', "not_modeled = true"):
            self.review(ENTRY.replace("two in each leg", "not modeled: one") + bad + "\n")
            self.assertIn("not_modeled", holes.problems(self.gen, [])[0], bad)
        self.review(ENTRY + "not_modeled = 1\n")
        self.assertIn("note says which", holes.problems(self.gen, [])[0])

    def test_a_split_bore_adds_pieces_to_the_list(self):
        self.review(ENTRY.replace("two in each leg", "one bore is split by its groove") + "list_splits = 1\n")
        self.assertEqual(holes.problems(self.gen, []), [])
        self.assertEqual(self.row("AB1", self.measured(5))[0][:3], ("PASS", "5", "5"))
        self.assertEqual(self.row("AB1", self.measured(4))[0][0], "FAIL")
        for text in (ENTRY.replace("two in each leg", "split") + "list_splits = 0\n", ENTRY + "list_splits = 1\n"):
            self.review(text)
            self.assertIn("list_splits", holes.problems(self.gen, [])[0])

    def test_since_names_no_release_newer_than_the_ones_checked(self):
        major, minor = holes.newest_release()
        self.review(ENTRY + f'since = "{major}.{minor}"\n')
        self.assertEqual(holes.problems(self.gen, []), [])
        self.review(ENTRY + f'since = "{major}.{minor + 1}"\n')
        self.assertIn("newer than", holes.problems(self.gen, [])[0])

    def test_the_ways_around_a_count_only_get_fewer(self):
        from runtime import registry
        rows = [r for g in registry.generators() for r in holes.table(g.dir)]
        for field, limit in LIMITS.items():
            self.assertLessEqual(sum(field in r for r in rows), limit, f"more [[holes]] entries with {field} than before")

    def test_the_holes_left_out_only_get_fewer(self):
        from runtime import registry
        for g in registry.generators():
            total = sum(r.get("not_modeled", 0) for r in holes.table(g.dir))
            self.assertLessEqual(total, NOT_MODELED_AT_MOST.get(g.id, 0), f"{g.id} leaves out more holes than before")

    def test_a_generator_that_leaves_holes_out_says_so_in_not_guaranteed(self):
        self.review(ENTRY.replace("two in each leg", "not modeled: one") + "not_modeled = 1\n")
        self.assertEqual(holes.problems(self.gen, []), [])
        (self.dir / "generator.toml").write_text('[guarantee]\nnot_guaranteed = ["Edge chamfers are sharp."]\n')
        self.assertIn("not_guaranteed", holes.problems(self.gen, [])[0])

    def test_the_hook_in_the_spec_check_adds_the_row(self):
        from runtime import model, sc
        self.review(ENTRY)
        checker = types.SimpleNamespace(run_measure=None)
        self.gen.manifest = {"entry": {"check": "check:evaluate"}}
        self.gen.module = lambda name: checker
        self.gen.check = lambda *_: Rows()
        measured = [{"holes": [{"center": [0, 0, 0], "diameter": 8.0}] * 4}]
        # holes.add_row takes the measuring as a default argument: stand in for it there, and keep the rest of the path real
        with mock.patch.object(holes.add_row, "__defaults__", (lambda *_: measured, None)), mock.patch.object(sc, "VER", "0.70.0"):
            result = model.spec_check(self.gen, None, self.dir / "x.sc", self.dir, "Body", "AB1")
        self.assertEqual([(label(r[0]), r[1]) for r in result.rows], [("PASS", holes.NAME)])

    def test_the_exempt_list_names_only_generators_that_exist(self):
        import tomllib
        from runtime import registry
        listed = tomllib.loads(holes.EXEMPT.read_text())["exempt"]
        self.assertEqual(listed, sorted(set(listed)))
        self.assertEqual(set(listed) - EXEMPT_AT_MOST, set(), "a new generator needs its holes counted; this list only gets shorter")
        self.assertEqual(set(listed) - {g.id for g in registry.generators()}, set())


if __name__ == "__main__":
    unittest.main()

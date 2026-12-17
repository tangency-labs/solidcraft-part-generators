"""The 2019 US catalog decides which HFS types are sold (data/not_sold.csv, params.csv fixed_only)."""
import csv
from pathlib import Path
import unittest

from runtime import registry

GEN = Path(__file__).resolve().parents[1] / "vendors/misumi/hfs/extrusion"
ext = registry.find("HFS5-2020-500").module("ext")


class UsTypes(unittest.TestCase):
    def test_nfs5_is_refused_and_names_the_same_section(self):
        for typ, use in (("NFS5", "HFS5"), ("NFSB5", "HFSB5")):
            for size in ("2020", "2040", "4040"):
                for code in (f"{typ}-{size}-500", f"K{typ}-{size}-4000", f"{typ}-{size}-500-TPW"):
                    with self.subTest(code=code), self.assertRaises(ext.CodeError) as caught:
                        ext.parse(code)
                    self.assertEqual(str(caught.exception),
                                     f"not sold on MISUMI US (2019 US catalog); use {use}-{size}, the same section")
                self.assertEqual(ext.parse(f"{use}-{size}-500").profile, size)
                self.assertNotIn(typ, ext.types_for(size))

    def test_the_design_that_draws_the_size_carries_the_message(self):
        def keys(design):
            with (GEN / "parametric" / design / "tables/not_sold.csv").open(newline="") as stream:
                return {r["key"] for r in csv.DictReader(stream)}
        first, other = keys("hfs-extrusion"), keys("hfs-other-shapes")
        self.assertEqual(first, {f"{t}:{s}" for t in ("NFS5", "NFSB5") for s in ("2020", "2040", "4040")})
        self.assertIn("EFS6:3030", other)
        self.assertFalse(first & other)

    def test_hfsy6_3060_comes_only_in_the_fixed_length(self):
        part = ext.parse("KHFSY6-3060-4000")
        self.assertEqual((part.profile, part.length, part.surface), ("3060", 4000.0, "Baked-on Finish (Yellow)"))
        with self.assertRaisesRegex(ext.CodeError, "comes only in the fixed length KHFSY6-3060-4000"):
            ext.parse("HFSY6-3060-500")
        with self.assertRaises(ext.CodeError):
            ext.parse("KHFSY6-3060-1000")
        ext.parse("HFSY6-3030-500")

    def test_end_cap_shift_applies_to_the_5_series(self):
        # p.755 lists FL / FR for the extrusions of p.529 to p.690.
        part = ext.parse("HFS5-2020-300-LCV-FL-RCV-FR")
        self.assertEqual([ext.wrench_positions(part, s) for s in "LR"], [[7.0], [293.0]])
        self.assertFalse([n for n in part.notes if "unverified" in n])


if __name__ == "__main__":
    unittest.main()

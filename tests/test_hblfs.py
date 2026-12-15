"""Catalogue selections, source coverage and shared extrusion geometry."""
import csv
import importlib
import sys
import types
import unittest
from unittest.mock import patch

# src.proof reads the catalogue drawing through runtime.proof.pdfvec, which imports pypdf; these tests never open a PDF, so it is
# stubbed (as in test_hfs_6series) and the quick CI job needs no PDF library.
PDF_STUB = {"pypdf": types.SimpleNamespace(PdfReader=None), "pypdf.generic": types.SimpleNamespace(ContentStream=None)}

b = importlib.import_module("vendors.misumi.hblfs.bracket.src.bracket")
t = importlib.import_module("vendors.misumi.hblfs.bracket.src.tables")
c = importlib.import_module("vendors.misumi.hblfs.bracket.src.check")


class HBLFS(unittest.TestCase):
    def test_all_sizes_and_finishes_use_adc12_and_correct_mass(self):
        for size, mass in [("6", 13), ("8", 54)]:
            for finish in ["", "B"]:
                part = b.catalogue("HBLFS" + finish + size)
                self.assertEqual(b.TYPES[part.part_type]["material"], "ADC12")
                self.assertEqual(float(part.spec["mass_g"]), mass)
                self.assertIn(size, c.SPEC)

    def test_set_accessories_and_compatibility(self):
        for size, length in [("6", "12"), ("8", "20")]:
            part = b.catalogue("HBLFS" + size + "-C-SET")
            self.assertTrue(part.cover)
            self.assertEqual(part.accessories["screw"], f"CBM{size}-{length}")
            self.assertEqual(part.accessories["nut"], f"HNTT{size}-{size}")
            self.assertEqual(part.accessories["screw_qty"], "2")
        for size, length in [("6", "15"), ("8", "24")]:
            self.assertEqual(b.catalogue("HBLFS" + size + "-SEC").accessories["screw"],
                             f"HCBST{size}-{length}")

    def test_sold_and_unsold_are_distinct_from_modelling_status(self):
        for code in ["HBLFS6", "HBLFSB6", "HBLFS8", "HBLFSB8", "HBLFS6-C-SEC"]:
            b.catalogue(code)
            self.assertEqual(b.parse(code), b.catalogue(code))
        for code in ["HBLFS6-UNKNOWN", "HBLFSB6-SST", "HBLFSB6-SSU",
                     "HBLFSB6-SSP", "HBLFS6-SET-C", "HBLFS8-C-C"]:
            with self.assertRaisesRegex(ValueError, "not sold on MISUMI US \\(2019 US catalogue\\)"):
                b.catalogue(code)
        b.catalogue("HBLFSB8-SST")

    def test_shared_slot_values_and_module(self):
        for size, mouth, module in [("6", 8, 30), ("8", 10, 40)]:
            shared = b.series_values(size)
            self.assertEqual(shared["mouth"], mouth)
            self.assertEqual(shared["core"] + 2 * shared["depth"], module)
            self.assertLess(float(b.SIZES[size]["tab_projection"]), shared["depth"])
            self.assertGreater(shared["cavity"], shared["mouth"])
        # No duplicated authoritative slot widths or module values in bracket data.
        self.assertFalse(any("mouth" in r or "module" in r for r in b.SIZES.values()))

    def test_design_tables_are_derived(self):
        tables = t.tables("hblfs-bracket")
        self.assertEqual(len(tables["series.csv"]), 3)
        self.assertEqual({r[0] for r in tables["sizes.csv"][1:]}, {"6", "8"})

    def test_missing_measurements_cannot_pass(self):
        rows = c.evaluate(b.catalogue("HBLFS6"), {}, [], [None, None]).rows
        self.assertTrue(any(not r[0] for r in rows))
        self.assertTrue(all(not r[0] for r in rows if "mass" in r[1] or "hole" in r[1]))

    def test_density_and_rounding_are_independent_of_volume(self):
        self.assertEqual(c.DENSITY, 2.70)
        part = b.catalogue("HBLFS6")
        def mass_row(volume):
            measurement = {"bodies": [{"closed": True, "bbox": {
                "min": [0, -28, -.7], "max": [20, .7, 28]}, "volume_mm3": volume}]}
            return next(r for r in c.evaluate(part, measurement, [], [4.5, 4.5]).rows if "mass at" in r[1])
        self.assertEqual(mass_row(13 / 2.70 * 1000)[0], "GAP")
        self.assertEqual(mass_row(7000)[0], "GAP")
        self.assertIn("expected heavier", mass_row(7000)[6])

    def test_all_us_variants_insert_through_catalogue_reader(self):
        # Mirror resolve() using the design tables; CI runs the actual Rhai reader.
        design = b.DATA.parent / "parametric/hblfs-bracket/tables"
        def rows(name):
            with (design / (name + ".csv")).open(newline="") as stream:
                return {row["key"]: row for row in csv.DictReader(stream)}
        types = rows("types")
        accessories = rows("accessories")
        self.assertEqual(set(types), set(b.TYPES))
        suffixes = {row["suffix"] for row in b.ACCESSORIES.values()}
        for typ, row in types.items():
            for cover in ("", "-C"):
                self.assertEqual(b.parse(typ + cover).part_type, typ)
                for suffix in sorted(suffixes):
                    code = typ + cover + "-" + suffix
                    with self.subTest(code=code):
                        accessory = accessories.get(row["size"] + "-" + suffix)
                        refused = (accessory is None or
                                   (typ == "HBLFSB6" and accessory["finishes"] == "plain"))
                        if refused:
                            with self.assertRaises(ValueError) as error:
                                b.parse(code)
                            self.assertEqual(str(error.exception),
                                             "not sold on MISUMI US (2019 US catalogue)")
                        else:
                            part = b.parse(code)
                            self.assertEqual(part.part_type, typ)
                            self.assertEqual(part.size, row["size"])
                            self.assertEqual(part.cover, bool(cover))
                            self.assertEqual(part.accessories, accessory)


class HBLFSOutline(unittest.TestCase):
    def test_outer_rib_excludes_tabs_optional_tap_and_hidden_paths(self):
        from pathlib import Path
        from unittest.mock import patch
        stub = patch.dict(sys.modules, PDF_STUB)      # held for the whole test: it patches the drawing reader by name below
        stub.start()
        self.addCleanup(stub.stop)
        from runtime.proof import drawing
        proof = importlib.import_module('vendors.misumi.hblfs.bracket.src.proof')
        perimeter = dict(op='stroke', width=.491, items=[
            ('l', (1028.6412, 140.3456), (1053.7062, 140.3456)),
            ('l', (1053.7062, 140.3456), (1053.7062, 115.2796)),
            ('l', (1053.7062, 115.2796), (1028.6412, 140.3456))])
        def path(width, a, b):
            return dict(op='stroke', width=width, items=[('l', a, b)])
        paths = [perimeter,
                 path(.491, (1041, 128), (1044, 131)),
                 path(.491, (1053.707, 117), (1054.429, 119)),
                 path(.245, (1029, 136), (1049, 136))]
        with patch.object(drawing, 'page_paths', return_value=paths), patch(
                'runtime.proof.pdfvec.page_paths', return_value=paths):
            actual = proof.outline('HBLFS6', Path('unused.pdf'), proof.DRAWINGS['6'])
        self.assertEqual(len(actual['segments']), 3)
        self.assertAlmostEqual(actual['stroke_mm']/2, .274241, places=5)
        self.assertAlmostEqual(actual['segments'][0][1][0][0], -28, places=3)
        self.assertAlmostEqual(actual['segments'][0][1][0][1], 0, places=3)

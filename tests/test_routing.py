"""Which design of misumi.hfs.extrusion owns a code: the two designs' readers (their templates and the `foreign` rule of their Rhai, mirrored here
from the generated tables) must agree with the Python checker, and exactly one design may accept each valid code."""
from pathlib import Path
import sys
import unittest

from runtime import fieldtemplate
from runtime.table import read_csv

ROOT = Path(__file__).resolve().parent.parent
GEN = ROOT / "vendors/misumi/hfs/extrusion"
DESIGNS = {"hfs-extrusion": "profile", "hfs-other-shapes": "size"}

def codes():
    out = []
    for line in (GEN / "codes.txt").read_text().splitlines():
        c = line.split("#")[0].strip()
        if c:
            out.append(c)
    return out

def tables(design):
    return {r["name"]: r["value"].split("|") for r in read_csv(GEN / "parametric" / design / "tables/params.csv")}

def accepts(design, code):
    """True when the design's reader would go on to judge the code (its template matches and the code is not the other design's)."""
    ts = fieldtemplate.load(GEN / "parametric" / design)
    m = ts.match(code)
    if m is None:
        return False
    f = m[1]; tok = str(f.get(DESIGNS[design]) or ""); typ = f["part_type"].upper(); t = tables(design)
    if typ in t["other_only_types"] or (typ in t["other_pair_types"] and tok in t.get(f"other_pairs_{typ}", [])):
        return False
    if design == "hfs-extrusion" and any(c.isalpha() for c in tok):
        return False
    if typ[-1] in "56" and not [x for x in t[f"profiles{typ[-1]}"] if x]:       # a design that draws no profile of the type's series leaves it to the other
        return False
    return True

class Routing(unittest.TestCase):
    def test_one_design_per_code(self):
        sys.path.insert(0, str(ROOT))
        from vendors.misumi.hfs.extrusion.src import ext
        n = 0
        for c in codes():
            valid = not c.startswith("!")
            c = c.lstrip("!")
            owners = [d for d in DESIGNS if accepts(d, c)]
            with self.subTest(code=c):
                if valid:
                    free = ext.parse(c).spec.free
                    self.assertEqual(owners, ["hfs-other-shapes" if free else "hfs-extrusion"])
                n += 1
        self.assertGreater(n, 300)

    def test_named_codes(self):
        for c, d in (("HFSR5-404020-300-TPW", "hfs-other-shapes"), ("HFS60A5-20-400-LTP", "hfs-other-shapes"),
                     ("HFS45A5-20-250-TPW", "hfs-other-shapes"), ("HFSR5-2020-500", "hfs-other-shapes"),
                     ("HFS5-404020-500-LTP", "hfs-other-shapes"), ("HFS5-2020-500-LTP", "hfs-extrusion"),
                     ("KHFS5-4080-4000", "hfs-extrusion"), ("HFSB5-4040-100", "hfs-extrusion"),
                     ("HFS6-3030-500", "hfs-other-shapes"), ("HFSB6-3030-300-TPW", "hfs-other-shapes"), ("KHFSY6-3030-4000", "hfs-other-shapes"),
                     ("NEFS6-3030-500", "hfs-other-shapes"), ("HFS6-3060-500", "hfs-other-shapes"), ("HFS6-2020-500", "hfs-other-shapes")):
            with self.subTest(code=c):
                self.assertEqual([x for x in DESIGNS if accepts(x, c)], [d])

if __name__ == "__main__":
    unittest.main()

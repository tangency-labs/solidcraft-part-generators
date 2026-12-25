"""Some types are another type with a letter more (FWTAA, FWTAAB). When nothing or two separators follow the longer one, SolidCraft reads the
shorter type instead and names the code that way; the checker must refuse with the same words."""
import tomllib
import unittest

from runtime import registry
from tests import rhai_reader

FAMILIES = ("misumi.fncl.metal-collar", "misumi.stn.stand-post", "misumi.tcl.flanged-collar", "misumi.wta.tapped-washer", "misumi.wz.counterbored-washer")


def type_names(gen):
    names = set()
    for path in gen.dir.glob("parametric/*/generator.toml"):
        for field in tomllib.loads(path.read_text())["parameters"].values():
            names |= set(field["values"]) if field["type"] == "choice" else set()
    return names


class LongerTypeNames(unittest.TestCase):
    def test_same_words_after_a_longer_type(self):
        gens = [g for g in registry.generators() if g.id in FAMILIES]
        self.assertEqual(len(gens), len(FAMILIES))
        for gen in gens:
            names, tried = type_names(gen), 0
            codes = [c.code for c in gen.codes() if c.valid]
            for name in sorted(n for n in names if n[:-1] in names or n[:-2] in names):
                tails = [c[len(name):].lstrip("-") for c in codes if c.startswith(name)][:1] + [""]
                for code in [name + mark + tail for tail in tails for mark in ("", "-", "--", ".-", "//", "-_")]:
                    design, theirs = rhai_reader.read(gen.dir, code)
                    try:
                        gen.parse(code)
                        ours = None
                    except ValueError as error:
                        ours = str(error)
                    with self.subTest(code=code):
                        self.assertEqual(design is not None, ours is None)
                        if theirs != "no template":          # SolidCraft's own words: no design reads the code
                            self.assertEqual(theirs, ours)
                    tried += 1
            self.assertGreater(tried, 5, gen.id)

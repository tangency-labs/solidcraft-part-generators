"""A recipe holds several profiles at the same place, so a thread's face must be picked inside its own profile's body: a bare point
resolves to whichever earlier body has a face there (HFS45A5-20-250-TPW, HFS60A5-20-400-LTP and HFSR5-404020-300-TPW failed to build
with "the reference F4:side:c1 no longer exists" once that body was suppressed). Offline: no SolidCraft needed."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parent.parent


class RecipeThreads(unittest.TestCase):
    def test_every_thread_names_its_body(self):
        # the first design's early profiles do not overlap, its later ones already pick inside their body
        files = sorted(ROOT.glob("vendors/**/parametric/hfs-other-shapes/*.recipe.json"))
        self.assertTrue(files)
        n = 0
        for f in files:
            cmds = json.loads(f.read_text())["commands"]
            bodies = {c["params"].get("body_name") for c in cmds if c["command"] == "solid.extrude"}
            for c in cmds:
                if c["command"] != "solid.thread":
                    continue
                p = c["params"]; n += 1
                with self.subTest(recipe=f.name, thread=p.get("name")):
                    self.assertNotIn("face", p, "a bare point picks the first body with a face there")
                    fs = p.get("faces") or []
                    self.assertEqual(len(fs), 1)
                    self.assertIn(fs[0]["body"], bodies)
                    self.assertTrue(p.get("single_face_selection"))
                    m = re.match(r"Tap[LR](\w+?)(?:R2)?_\d+$", p["name"])      # ..R2_n: the own body of shape revision 2, under the same body name
                    self.assertEqual(fs[0]["body"], f"Extrusion{m.group(1)}", "a thread is picked in the body of its own profile")
        self.assertGreaterEqual(n, 140)


if __name__ == "__main__":
    unittest.main()

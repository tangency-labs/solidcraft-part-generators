"""Every free section the generator draws has an entry in each per-profile table the SolidCraft check reads by key."""
import ast
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / "vendors/misumi/hfs/extrusion"


def literal(path, name):
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(name)


class CheckTables(unittest.TestCase):
    def test_every_free_section_has_its_printed_corner_count(self):
        sys.path[:0] = [str(ROOT), str(GEN)]
        try:
            from src import profiles as pr
        finally:
            del sys.path[:2]
        corners = literal(GEN / "src/check.py", "CORNER_PRINTED")
        missing = sorted(p.skey for p in pr.P.values() if p.free and p.skey not in corners)
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()

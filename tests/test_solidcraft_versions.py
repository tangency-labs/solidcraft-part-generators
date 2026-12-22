"""The SolidCraft releases CI tests on are named in several files; every place must agree with generator.yml's matrix.

The matrix holds the oldest supported release, the release the packages are built with, and the newest release."""
import re
import unittest
from pathlib import Path

from runtime.minimum import version_key

ROOT = Path(__file__).resolve().parents[1]
SPEC_CHECK_DOCS = ("README.md", "CONTRIBUTING.md")


def read(path):
    return (ROOT / path).read_text()


def one(pattern, text, what):
    """The only match of `pattern`, so a moved or duplicated declaration fails instead of passing unread."""
    found = re.findall(pattern, text, re.M)
    if len(found) != 1:
        raise AssertionError(f"{what}: expected one match, found {len(found)}")
    return found[0]


class SolidCraftVersions(unittest.TestCase):
    def setUp(self):
        self.workflow = read(".github/workflows/generator.yml")
        line, self.comment = one(r"^ +sc_ver: \[(.*?)\](.*)$", self.workflow, "generator.yml matrix")
        self.matrix = re.findall(r'"([^"]+)"', line)
        self.newest = self.matrix[-1]

    def test_matrix_runs_from_oldest_to_newest(self):
        self.assertEqual(self.matrix, sorted(set(self.matrix), key=version_key))
        self.assertIn(f"{self.newest}: the current release", self.comment)

    def test_held_part_rebuild_uses_the_newest(self):
        job = self.workflow.split("\n  rebuild:\n", 1)[1]
        self.assertEqual(one(r"^    name: held part rebuild \(SC (.+)\)$", job, "rebuild job name"), self.newest)
        self.assertEqual(one(r'^      SC_VER: "(.+)"$', job, "rebuild job SC_VER"), self.newest)

    def test_docs_list_the_matrix(self):
        want = ", ".join(self.matrix[:-1]) + " and " + self.newest
        for path in SPEC_CHECK_DOCS:
            with self.subTest(path=path):
                listed = one(r"SolidCraft\s+(\d+\.\d+\.\d+(?:, \d+\.\d+\.\d+)* and \d+\.\d+\.\d+)", read(path), path)
                self.assertEqual(listed, want)

    def test_oldest_supported_release(self):
        oldest = self.matrix[0]
        self.assertEqual(one(r'^ENGINE_MIN_SOLIDCRAFT = "(.+)"$', read("tools/workshop"), "tools/workshop"), oldest)
        self.assertEqual(one(r"^(\d+\.\d+\.\d+) and newer:", read("docs/designs.md"), "docs/designs.md"), oldest)

    def test_release_pin_is_shared_and_checked(self):
        pin = one(r'^  SC_VER: "(.+)"$', read(".github/workflows/release.yml"), "release.yml")
        self.assertIn(pin, self.matrix)
        self.assertEqual(one(r'^      SC_VER: "(.+)"$', read(".github/workflows/quick.yml"), "quick.yml"), pin)
        self.assertEqual(one(r'^        default: "(\d.+)"$', read(".github/workflows/proof-build.yml"), "proof-build.yml"), pin)


if __name__ == "__main__":
    unittest.main()

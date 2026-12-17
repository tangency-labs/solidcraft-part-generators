"""Release notes use tag contents, never working files or commit authors."""
import tempfile
import unittest
from pathlib import Path
from toolrepo import copy_tools, git, run_tool, write


class ReleaseNotes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        copy_tools(self.root, ["release"], runtime=True)
        git(self.root, "init", "-q")

    def generator(self, name, version="1.0.0", codes="A\n", packages=("part",)):
        folder = f"vendors/test/series/{name}"
        write(self.root, folder + "/generator.toml",
              f'id = "test.series.{name}"\nversion = "{version}"\n')
        write(self.root, folder + "/codes.txt", codes)
        for package in packages:
            write(self.root, folder + f"/parametric/{package}/generator.toml", f'id = "{package}"\n')

    def tag(self, name):
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "Catalog update")
        git(self.root, "tag", name)

    def notes(self, tag):
        result = run_tool(self.root, "release", "--tag", tag, "--notes", "notes.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        return (self.root / "notes.md").read_text()

    def test_first_release_and_missing_tag(self):
        self.generator("one", codes="A\nA\n!BAD\n# comment\nB option\n")
        self.tag("v1.0.0")
        notes = self.notes("v1.0.0")
        self.assertIn("First release", notes)
        self.assertIn("version none to 1.0.0; valid codes added: 2; removed: 0", notes)
        self.assertIn("New packages: part.", notes)
        result = run_tool(self.root, "release", "--tag", "v9.0.0", "--notes", "missing.md")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("release notes failed:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertFalse((self.root / "missing.md").exists())

    def test_tag_comparison_new_removed_unchanged_and_packages(self):
        self.generator("changed", codes='A\nB\nS#4 left right # note\n', packages=("old",))
        self.generator("removed", packages=("removed",))
        self.generator("same", packages=())
        self.tag("v1.0.0")
        # Generator tags and unrelated future tags are not previous release tags.
        git(self.root, "tag", "test.series.changed/v9.0.0")
        git(self.root, "checkout", "-qb", "unrelated")
        write(self.root, "other.txt", "Other branch\n")
        self.tag("v8.0.0")
        git(self.root, "checkout", "-q", "-")
        git(self.root, "rm", "-qr", "vendors/test/series/removed",
            "vendors/test/series/changed/parametric")
        self.generator("changed", "1.0.1", 'B\nC\nS#4 right left # revised\n!D\n', ("new",))
        self.generator("added", packages=("added",))
        self.tag("v1.1.0")
        self.generator("changed", "99.0.0", "DIRTY\n", ())
        notes = self.notes("v1.1.0")
        self.assertIn("Compared with v1.0.0.", notes)
        self.assertIn("version 1.0.0 to 1.0.1; valid codes added: 1; removed: 1", notes)
        self.assertIn("New packages: new.", notes)
        self.assertIn("Removed packages: old.", notes)
        self.assertIn("test.series.added (new generator)", notes)
        self.assertIn("test.series.removed (removed generator): version 1.0.0 to none", notes)
        self.assertIn("Unchanged generators: 1.", notes)
        self.assertNotIn("99.0.0", notes)
        self.assertNotIn("users.noreply", notes)


    def test_hand_written_summary_comes_from_the_tag(self):
        self.generator("one")
        self.tag("v1.0.0")
        self.generator("one", version="1.0.1")
        write(self.root, "release-notes/v1.0.1.md", "- The one series gains a size.\n")
        self.tag("v1.0.1")
        write(self.root, "release-notes/v1.0.1.md", "- Edited after the tag.\n")
        notes = self.notes("v1.0.1")
        self.assertIn("## What changed\n\n- The one series gains a size.\n\n## Generators\n\nCompared with v1.0.0.", notes)
        self.assertNotIn("Edited after the tag", notes)
        self.assertIn("version 1.0.0 to 1.0.1", notes)

    def test_no_summary_keeps_the_generated_notes(self):
        self.generator("one")
        self.tag("v1.0.0")
        write(self.root, "release-notes/v0.9.0.md", "- Another release.\n")
        self.generator("one", version="1.0.1")
        self.tag("v1.0.1")
        notes = self.notes("v1.0.1")
        self.assertNotIn("What changed", notes)
        self.assertTrue(notes.startswith("# Release v1.0.1\n\nCompared with v1.0.0."), notes)


    def test_a_new_minimum_solidcraft_is_listed(self):
        self.generator("one")
        self.tag("v1.0.0")
        self.generator("one", version="1.0.1")
        write(self.root, "vendors/test/series/one/parametric/part/generator.toml",
              'id = "part"\nmin_solidcraft = "0.57.0"\n')
        self.tag("v1.0.1")
        notes = self.notes("v1.0.1")
        self.assertIn("version 1.0.0 to 1.0.1; valid codes added: 0; removed: 0.\n  Needs SolidCraft 0.57.0 or newer.", notes)
        self.generator("one", version="1.0.2")
        self.tag("v1.0.2")
        self.assertIn("No longer needs a minimum SolidCraft release.", self.notes("v1.0.2"))


if __name__ == "__main__":
    unittest.main()

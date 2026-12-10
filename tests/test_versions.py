"""tools/versions check and tags on a temporary git repository."""
import tempfile, unittest
from pathlib import Path
import toolrepo
from toolrepo import git, run_tool, write

GEN = "vendors/v/s/g"


def toml(version, extra=""):
    return f'id = "v.s.g"\nname = "G"\nversion = "{version}"\n{extra}'


class Versions(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        git(self.root, "init", "-q", "-b", "main")
        toolrepo.copy_tools(self.root, ["versions"])
        write(self.root, f"{GEN}/generator.toml", toml("1.2.3"))
        for f in ("src/a.py", "data/a.csv", "checks/0.1.0/x.txt", "PROVENANCE.md", "review.toml", "README.md", "preview.png",
                  "shots/one.png", "codes.txt", "sources.toml", "icon.svg", "parametric/d/x.recipe.json"):
            write(self.root, f"{GEN}/{f}", "one\n")
        self.commit("base")
        git(self.root, "checkout", "-q", "-b", "work")

    def commit(self, msg):
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", msg)

    def check(self):
        return run_tool(self.root, "versions", "check", "main")

    def edit(self, rel, text="two\n"):
        write(self.root, f"{GEN}/{rel}", text)

    def test_no_change_passes(self):
        r = self.check()
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_exempt_files_need_no_bump(self):
        for rel in ("checks/0.2.0/y.txt", "PROVENANCE.md", "review.toml", "README.md", "preview.png", "shots/two.png"):
            self.edit(rel)
        self.commit("generated")
        r = self.check()
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_each_real_file_needs_a_bump(self):
        for rel in ("src/a.py", "data/a.csv", "sources.toml", "codes.txt", "parametric/d/x.recipe.json", "icon.svg"):
            with self.subTest(rel=rel):
                self.edit(rel)
                self.commit(rel)
                r = self.check()
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn(rel, r.stdout)
                self.assertIn("still 1.2.3", r.stdout)
                git(self.root, "reset", "-q", "--hard", "main")

    def test_generator_toml_edit_without_bump_fails(self):
        self.edit("generator.toml", toml("1.2.3", 'kind = "x"\n'))
        self.commit("toml")
        self.assertEqual(self.check().returncode, 1)

    def test_patch_minor_and_major_bumps_pass(self):
        for new in ("1.2.4", "1.3.0", "2.0.0", "1.10.0"):
            with self.subTest(new=new):
                self.edit("src/a.py")
                self.edit("generator.toml", toml(new))
                self.commit(new)
                r = self.check()
                self.assertEqual(r.returncode, 0, r.stdout)
                git(self.root, "reset", "-q", "--hard", "main")

    def test_version_must_increase(self):
        for new in ("1.2.2", "1.1.9", "0.9.9"):
            with self.subTest(new=new):
                self.edit("src/a.py")
                self.edit("generator.toml", toml(new))
                self.commit(new)
                self.assertEqual(self.check().returncode, 1)
                git(self.root, "reset", "-q", "--hard", "main")

    def test_version_compared_as_numbers_not_text(self):
        self.edit("src/a.py")
        self.edit("generator.toml", toml("1.2.10"))
        self.commit("ten")
        self.assertEqual(self.check().returncode, 0)

    def test_not_semver_fails_even_for_exempt_changes(self):
        for bad in ("1.2", "1.2.3.4", "01.2.3", "v1.2.3", "1.2.3-rc1"):
            with self.subTest(bad=bad):
                self.edit("README.md")
                self.edit("generator.toml", toml(bad))
                self.commit(bad)
                r = self.check()
                self.assertEqual(r.returncode, 1)
                self.assertIn("not x.Y.Z semver", r.stdout)
                git(self.root, "reset", "-q", "--hard", "main")

    def test_new_generator_needs_valid_version_only(self):
        write(self.root, "vendors/v/s/new/generator.toml", toml("0.1.0").replace("v.s.g", "v.s.new"))
        write(self.root, "vendors/v/s/new/src/a.py", "x\n")
        self.commit("new")
        self.assertEqual(self.check().returncode, 0)
        write(self.root, "vendors/v/s/new/generator.toml", toml("0.1"))
        self.commit("bad")
        self.assertEqual(self.check().returncode, 1)

    def test_removed_generator_is_ignored(self):
        git(self.root, "rm", "-rq", GEN)
        self.commit("remove")
        self.assertEqual(self.check().returncode, 0)

    def test_other_folders_do_not_count(self):
        write(self.root, "docs/x.md", "x\n")
        self.commit("docs")
        self.assertEqual(self.check().returncode, 0)

    def test_mixed_exempt_and_real_change_needs_bump(self):
        self.edit("README.md")
        self.edit("data/a.csv")
        self.commit("mixed")
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertIn("data/a.csv", r.stdout)
        self.assertNotIn("README.md", r.stdout)

    def test_check_uses_the_merge_base(self):
        git(self.root, "checkout", "-q", "main")
        write(self.root, "docs/other.md", "x\n")
        self.commit("main moves on")
        git(self.root, "checkout", "-q", "work")
        self.edit("src/a.py")
        self.commit("change")
        self.assertEqual(self.check().returncode, 1)

    def test_tags(self):
        r = run_tool(self.root, "versions", "tags")
        self.assertEqual(r.stdout.split(), ["v.s.g/v1.2.3"])
        git(self.root, "tag", "v.s.g/v1.2.3")
        self.assertEqual(run_tool(self.root, "versions", "tags").stdout.split(), [])

    def test_tags_only_for_changed_versions(self):
        before = git(self.root, "rev-parse", "HEAD").stdout.strip()
        self.assertEqual(run_tool(self.root, "versions", "tags", before).stdout.split(), [])
        self.edit("generator.toml", toml("1.3.0"))
        self.commit("bump")
        self.assertEqual(run_tool(self.root, "versions", "tags", before).stdout.split(), ["v.s.g/v1.3.0"])
        self.assertEqual(run_tool(self.root, "versions", "tags", "0" * 40).stdout.split(), ["v.s.g/v1.3.0"])
        self.assertEqual(run_tool(self.root, "versions", "tags", "f" * 40).stdout.split(), ["v.s.g/v1.3.0"])

    def test_bad_usage_exits_nonzero(self):
        self.assertNotEqual(run_tool(self.root, "versions").returncode, 0)


    def test_uncommitted_edits_are_not_part_of_head(self):
        self.edit("src/a.py")
        r = self.check()
        self.assertEqual((r.returncode, r.stdout, r.stderr),
                         (0, "versions: every changed generator has a bumped version\n", ""))

    def test_missing_version_reports_diagnostic(self):
        self.edit("generator.toml", 'id = "v.s.g"\nname = "G"\n')
        self.commit("missing version")
        r = self.check()
        self.assertEqual((r.returncode, r.stdout, r.stderr),
                         (1, f"{GEN}: version '' in generator.toml is not x.Y.Z semver\nversions: 1 problem(s)\n", ""))

    def test_invalid_tag_name_is_skipped(self):
        self.edit("generator.toml", toml("1.2.4").replace('"v.s.g"', '"bad id"'))
        self.commit("invalid id")
        r = run_tool(self.root, "versions", "tags")
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def test_usage_rejects_extra_arguments(self):
        for args in (("check",), ("check", "main", "extra"), ("tags", "main", "extra"), ("--check",)):
            with self.subTest(args=args):
                r = run_tool(self.root, "versions", *args)
                self.assertEqual(r.returncode, 1)
                self.assertIn("tools/versions: per-generator versions", r.stderr)


if __name__ == "__main__":
    unittest.main()

"""min_solidcraft: a generator whose designs need a newer SolidCraft is skipped by tools/check on older releases (SolidCraft
refuses the design there, naming the version it needs), and lint keeps the declaration consistent. No SolidCraft needed."""
import tempfile, unittest
from pathlib import Path
import toolrepo
from toolrepo import run_tool, write

D = "vendors/t/s/g"
DESIGN = ('format = "solidcraft-generator/2"\nid = "{id}"\nname = "D"\nlicense = "CC0-1.0"\nmodel = "{id}.sc"\n'
          '[parameters]\ncode = {{ type = "text", min = 1, max = 8 }}\n[[template]]\npattern = "A-{{code}}"\n')


class Fixture(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        toolrepo.copy_tools(self.root, ["check", "lint"], runtime=True)
        write(self.root, f"{D}/generator.toml", 'id = "t.s.g"\nname = "G"\nversion = "0.1.0"\n')
        write(self.root, f"{D}/codes.txt", "A-1\n")
        write(self.root, f"{D}/sources.toml", "")

    def design(self, name, minimum=None):
        text = (f'min_solidcraft = "{minimum}"\n' if minimum else "") + DESIGN.format(id=name)
        write(self.root, f"{D}/parametric/{name}/generator.toml", text)

    def gen(self):
        import importlib, sys
        sys.path.insert(0, str(self.root))
        self.addCleanup(sys.path.remove, str(self.root))
        for m in [m for m in sys.modules if m == "runtime" or m.startswith("runtime.")]:
            self.addCleanup(sys.modules.__setitem__, m, sys.modules.pop(m))
        registry, model = importlib.import_module("runtime.registry"), importlib.import_module("runtime.minimum")
        return registry.Generator(self.root / D), model


class MinimumVersion(Fixture):
    def test_versions_compare_as_numbers(self):
        self.design("one", "0.57.0")
        g, model = self.gen()
        self.assertEqual(model.min_solidcraft(g), "0.57.0")
        self.assertEqual(model.needs_newer(g, "0.55.0"), "0.57.0")
        self.assertIsNone(model.needs_newer(g, "0.57.0"))
        self.assertIsNone(model.needs_newer(g, "0.64.0"))
        self.assertIsNone(model.needs_newer(g, "1.0.0"))
        self.design("one", "0.9.0")
        self.assertIsNone(model.needs_newer(g, "0.10.0"))    # 10 > 9, not "10" < "9"

    def test_no_declaration_needs_nothing(self):
        self.design("one")
        g, model = self.gen()
        self.assertIsNone(model.min_solidcraft(g))
        self.assertIsNone(model.needs_newer(g, "0.1.0"))

    def test_designs_must_agree(self):
        self.design("one", "0.57.0")
        self.design("two")
        g, model = self.gen()
        with self.assertRaisesRegex(model.MinimumError, "different min_solidcraft"):
            model.min_solidcraft(g)

    def test_malformed_version_is_refused(self):
        self.design("one", "0.57")
        g, model = self.gen()
        with self.assertRaisesRegex(model.MinimumError, "min_solidcraft"):
            model.min_solidcraft(g)


class GeneratorPage(Fixture):
    def test_page_states_the_minimum(self):
        self.design("one", "0.57.0")
        g, model = self.gen()
        import importlib
        page = importlib.import_module("runtime.provenance").render(g)
        self.assertIn("**Needs SolidCraft 0.57.0 or newer.**", page)

    def test_page_without_a_minimum_says_nothing(self):
        self.design("one")
        g, model = self.gen()
        import importlib
        self.assertNotIn("Needs SolidCraft", importlib.import_module("runtime.provenance").render(g))


class CheckSkipsOlderReleases(Fixture):
    def test_older_release_is_skipped_and_nothing_filed(self):
        self.design("one", "0.57.0")
        r = run_tool(self.root, "check", D, "--ver", "0.55.0")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("SKIP  t.s.g: needs SolidCraft 0.57.0 or newer", r.stdout)
        self.assertFalse((self.root / D / "checks" / "0.55.0").exists())

    def test_supported_release_is_not_skipped(self):
        self.design("one", "0.57.0")
        r = run_tool(self.root, "check", D, "--ver", "0.57.0")
        self.assertNotIn("SKIP", r.stdout)

    def test_disagreeing_designs_fail_the_check(self):
        self.design("one", "0.57.0")
        self.design("two", "0.64.0")
        r = run_tool(self.root, "check", D, "--ver", "0.64.0")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("different min_solidcraft", r.stdout)


class LintKeepsItConsistent(Fixture):
    def lint(self):
        r = run_tool(self.root, "lint", GIT_CEILING_DIRECTORIES=str(self.root.parent))
        return [l for l in r.stdout.splitlines() if "min_solidcraft" in l]

    def test_records_older_than_the_minimum_are_reported(self):
        self.design("one", "0.57.0")
        write(self.root, f"{D}/checks/0.55.0/A-1.txt", "1/1 passed\n")
        write(self.root, f"{D}/checks/0.57.0/A-1.txt", "1/1 passed\n")
        found = self.lint()
        self.assertEqual(len(found), 1, found)
        self.assertIn("checks/0.55.0/ is older than min_solidcraft 0.57.0", found[0])

    def test_disagreeing_designs_are_reported(self):
        self.design("one", "0.57.0")
        self.design("two")
        self.assertTrue(any("different min_solidcraft" in l for l in self.lint()))

    def test_consistent_declaration_is_clean(self):
        self.design("one", "0.57.0")
        self.design("two", "0.57.0")
        write(self.root, f"{D}/checks/0.57.0/A-1.txt", "1/1 passed\n")
        self.assertEqual(self.lint(), [])

"""CLI-free model helpers on temporary packages; no SolidCraft process is run."""
import copy, json, os, sys, tempfile, tomllib, unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from runtime import model


class Packages(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.gen = SimpleNamespace(dir=self.root, id="example.parts")

    def package(self, name, text='format = "solidcraft-generator/2"\nmodel = "part.sc"\n'):
        pkg = self.root / "parametric" / name
        pkg.mkdir(parents=True)
        (pkg / "generator.toml").write_text(text)
        return pkg

    def test_discovery_is_sorted_and_ignores_non_design_manifests(self):
        z = self.package("zeta")
        a = self.package("alpha")
        self.package("metadata", 'model = "ignored.sc"\n')
        self.package("nested/child")
        (self.root / "parametric" / "empty").mkdir()
        (self.root / "generator.toml").write_text('format = "outside"\n')
        self.assertEqual(model.package_dirs(self.gen), [a, z])

    def test_missing_or_empty_parametric_directory(self):
        for present in (False, True):
            with self.subTest(present=present):
                if present:
                    (self.root / "parametric").mkdir()
                with self.assertRaises(model.ModelError) as cm:
                    model.package_dirs(self.gen)
                self.assertEqual(str(cm.exception),
                                 "example.parts: no design: expected parametric/<design>/generator.toml")

    def test_only_manifests_without_format_are_not_designs(self):
        self.package("metadata", 'model = "part.sc"\n')
        with self.assertRaisesRegex(model.ModelError, "no design: expected"):
            model.package_dir(self.gen)

    def test_single_design(self):
        pkg = self.package("only")
        self.assertEqual(model.package_dirs(self.gen), [pkg])
        self.assertEqual(model.package_dir(self.gen), pkg)

    def test_multiple_designs_require_explicit_selection(self):
        self.package("alpha")
        self.package("beta")
        with self.assertRaises(model.ModelError) as cm:
            model.package_dir(self.gen)
        self.assertEqual(str(cm.exception), "example.parts: has 2 designs; pick one with design_for(code)")

    def test_malformed_manifest_is_not_silently_skipped(self):
        self.package("broken", 'format = [\n')
        with self.assertRaises(tomllib.TOMLDecodeError):
            model.package_dirs(self.gen)

    def test_manifest_and_paths(self):
        pkg = self.package("profile", 'format = "solidcraft-generator/2"\nmodel = "models/profile.v2.sc"\n'
                           '[parameters.length]\ndefault = 25\n')
        self.assertEqual(model.manifest(pkg), {"format": "solidcraft-generator/2", "model": "models/profile.v2.sc",
                                               "parameters": {"length": {"default": 25}}})
        self.assertEqual(model.model_path(pkg), pkg / "models" / "profile.v2.sc")
        self.assertEqual(model.recipe_path(pkg), pkg / "profile.v2.recipe.json")

    def test_missing_manifest(self):
        with self.assertRaises(FileNotFoundError):
            model.manifest(self.root)

    def test_paths_require_model_key(self):
        pkg = self.package("incomplete", 'format = "solidcraft-generator/2"\n')
        for function in (model.model_path, model.recipe_path):
            with self.subTest(function=function.__name__):
                with self.assertRaises(KeyError) as cm:
                    function(pkg)
                self.assertEqual(cm.exception.args, ("model",))


class Recipes(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.path = Path(t.name) / "part.recipe.json"

    def test_write_recipe_has_one_command_per_line_and_preserves_unicode(self):
        commands = [{"command": "design.new", "params": {"name": "pièce"}},
                    {"command": "feature.toggle", "params": {"enabled": False, "value": None}}]
        original = copy.deepcopy(commands)
        model.write_recipe(self.path, commands)
        self.assertEqual(self.path.read_text(), '{"commands": [\n'
                         '{"command": "design.new", "params": {"name": "pièce"}},\n'
                         '{"command": "feature.toggle", "params": {"enabled": false, "value": null}}\n]}\n')
        self.assertEqual(json.loads(self.path.read_text()), {"commands": commands})
        self.assertEqual(commands, original)

    def test_empty_recipe_overwrites_existing_file(self):
        self.path.write_text("old content")
        model.write_recipe(self.path, [])
        self.assertEqual(self.path.read_text(), '{"commands": [\n\n]}\n')
        self.assertEqual(json.loads(self.path.read_text()), {"commands": []})

    def test_strings_are_escaped_without_extra_command_lines(self):
        model.write_recipe(self.path, [{"text": 'a\n"b"\\c'}])
        self.assertEqual(len(self.path.read_text().splitlines()), 3)
        self.assertEqual(json.loads(self.path.read_text()), {"commands": [{"text": 'a\n"b"\\c'}]})

    def test_non_json_value_is_rejected_before_overwriting(self):
        self.path.write_text("keep")
        with self.assertRaisesRegex(TypeError, "not JSON serializable"):
            model.write_recipe(self.path, [{"bad": {1, 2}}])
        self.assertEqual(self.path.read_text(), "keep")

    def test_missing_parent_is_reported(self):
        with self.assertRaises(FileNotFoundError):
            model.write_recipe(self.path.parent / "missing" / "recipe.json", [])


class BodyReferences(unittest.TestCase):
    def test_only_exact_body_values_are_replaced_recursively(self):
        commands = [{"command": "inspect.measure", "params": {"body": "CODE", "name": "CODE",
                     "nested": [{"body": "CODE-extra"}, {"body": "CODE"}, "CODE"],
                     "child": {"body": "CODE"}, "count": 3, "enabled": True, "optional": None}}]
        original = copy.deepcopy(commands)
        self.assertEqual(model.subst(commands, "CODE", "inserted"),
                         [{"command": "inspect.measure", "params": {"body": "inserted", "name": "CODE",
                           "nested": [{"body": "CODE-extra"}, {"body": "inserted"}, "CODE"],
                           "child": {"body": "inserted"}, "count": 3, "enabled": True, "optional": None}}])
        self.assertEqual(commands, original)

    def test_empty_containers_and_scalar_roots(self):
        for value in ([], {}, "CODE", 0, False, None):
            with self.subTest(value=value):
                self.assertEqual(model.subst(value, "CODE", "new"), value)


class CheckerPart(unittest.TestCase):
    def test_delegates_code_and_options_to_parse_entry(self):
        calls = []
        def entry(name):
            self.assertEqual(name, "parse")
            def parse(code, **opts):
                calls.append((code, opts))
                return {"length": 25}
            return parse
        gen = SimpleNamespace(entry=entry)
        self.assertEqual(model.checker_part(gen, "PART-25"), {"length": 25})
        self.assertEqual(model.checker_part(gen, "PART-25", left=True), {"length": 25})
        self.assertEqual(calls, [("PART-25", {}), ("PART-25", {"left": True})])

    def test_checker_refusal_propagates(self):
        def parse(code):
            raise ValueError("length outside catalogue range")
        gen = SimpleNamespace(entry=lambda name: parse)
        with self.assertRaisesRegex(ValueError, "^length outside catalogue range$"):
            model.checker_part(gen, "PART-0")


class ParseOptions(unittest.TestCase):
    """generator.parse receives the order options of a codes.txt line, and no options key without them."""

    def test_options_reach_the_reader(self):
        import unittest.mock as mock
        from runtime import model
        sent = []
        def run(commands, *args, **kwargs):
            sent.append(commands[0]["params"])
            return [{"ok": True}], None
        with mock.patch.object(model, "_run", run), mock.patch.object(model, "build_design"), \
                mock.patch.object(model, "package_dirs", lambda gen: [Path("design")]):
            model.parse(None, "AB1", {"caps": True})
            model.parse(None, "AB1", {})
            model.parse(None, "AB1")
        self.assertEqual(sent[0]["options"], {"caps": True})
        self.assertEqual([("options" in s) for s in sent[1:]], [False, False])

if __name__ == "__main__":
    unittest.main()

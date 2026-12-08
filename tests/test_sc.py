"""SolidCraft command construction without invoking the CLI."""
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
import warnings
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]


def load_sc(env):
    stub = ModuleType("subprocess")
    stub.run = Mock(return_value=SimpleNamespace(stdout="SolidCraft 1.2.3"))
    stub.SubprocessError = subprocess.SubprocessError
    spec = importlib.util.spec_from_file_location("isolated_sc", ROOT / "runtime/sc.py")
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {"subprocess": stub}), patch.dict(os.environ, env, clear=True), patch("shutil.which", return_value="/bin/cli"):
        spec.loader.exec_module(module)
    return module, stub.run


class SolidCraft(unittest.TestCase):
    def setUp(self):
        self.sc, self.run = load_sc({"SC_VER": "2.3.4"})

    def test_import_version_and_override(self):
        self.run.assert_not_called()
        sc, run = load_sc({})
        self.assertEqual(sc.VER, "1.2.3")
        run.assert_called_once_with(["/bin/cli", "--version"], capture_output=True, text=True, timeout=60)
        sc, run = load_sc({"SC_VER": "9.0.0", "SC_CLI": "custom-cli", "SC_APP": "custom-app"})
        self.assertEqual((sc.CLI, sc.APP), ("custom-cli", "custom-app"))
        run.assert_not_called()

    def test_version_parsing_and_failures(self):
        for output, expected in [("release v0.58.12 extra", "0.58.12"), ("unknown", None)]:
            self.run.return_value = SimpleNamespace(stdout=output)
            self.assertEqual(self.sc._binary_version("cli"), expected)
        for error in (OSError("absent"), subprocess.TimeoutExpired("cli", 60)):
            self.run.side_effect = error
            self.assertIsNone(self.sc._binary_version("cli"))

    def test_find_precedence_and_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            binary = Path(d) / "3.0.0/solidcraft-3.0.0-linux-x86_64/bin/cli"
            binary.parent.mkdir(parents=True)
            binary.touch()
            with patch.dict(os.environ, {"SC_RELEASES": d}, clear=True), patch.object(self.sc.shutil, "which", return_value=None):
                self.assertEqual(self.sc._find("cli", "OVERRIDE", "3.0.0"), str(binary))
                self.assertEqual(self.sc._find("missing", "OVERRIDE", "3.0.0"), "missing")
                with patch.dict(os.environ, {"OVERRIDE": "chosen"}):
                    self.assertEqual(self.sc._find("cli", "OVERRIDE", "3.0.0"), "chosen")

    def test_slug(self):
        self.assertEqual(self.sc.slug("  A/B: C-_.é  "), "A_B__C-_.é")
        self.assertEqual(self.sc.slug("  "), "")

    def test_script_arguments_and_json(self):
        self.run.return_value = SimpleNamespace(returncode=0)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "output"
            result = self.sc.run_script([{"op": "example", "value": 7}], out, "part", ["--extra"])
            self.assertEqual(result, (str(out / "part.sc"), str(out / "part.results.json")))
            self.assertEqual(json.loads((out / "part.json").read_text()),
                             {"commands": [{"op": "example", "value": 7}]})
            self.run.assert_called_once_with(
                [self.sc.CLI, "run", str(out / "part.json"), "--save", str(out / "part.sc"),
                 "--results", "--json-out", str(out / "part.results.json"), "--quiet", "--extra"],
                capture_output=True, text=True)

    def test_failure_diagnostics_with_and_without_results(self):
        for present in (False, True):
            with self.subTest(results=present), tempfile.TemporaryDirectory() as d:
                if present:
                    (Path(d) / "bad.results.json").write_text("r" * 3001)
                self.run.return_value = SimpleNamespace(returncode=7, stdout="o" * 3001, stderr="e" * 3001)
                with warnings.catch_warnings(), patch.object(sys, "stderr", new_callable=io.StringIO) as err:
                    warnings.simplefilter("ignore", ResourceWarning)
                    with self.assertRaises(SystemExit) as caught:
                        self.sc.run_script([], d, "bad")
                    self.assertEqual(str(caught.exception), "solidcraft-cli failed (7) for bad")
                    self.assertEqual(err.getvalue(), "o" * 3000 + "e" * 3000 + ("r" * 3000 if present else ""))

    def test_launch_error_propagates(self):
        self.run.side_effect = FileNotFoundError("missing CLI")
        with tempfile.TemporaryDirectory() as d, self.assertRaisesRegex(FileNotFoundError, "missing CLI"):
            self.sc.run_script([], d, "part")


if __name__ == "__main__":
    unittest.main()

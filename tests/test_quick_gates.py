"""Offline workflow gates invoke supported tools and preserve report failures."""
import contextlib
import io
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/quick.yml"


def coverage_script():
    text = WORKFLOW.read_text()
    match = re.search(r"          python3 - <<'PYTHON'\n(.*?)          PYTHON", text, re.S)
    if not match:
        raise AssertionError("Missing coverage step Python block")
    return "\n".join(line[10:] for line in match[1].splitlines())


class QuickGates(unittest.TestCase):
    def test_tools_and_flags_exist(self):
        text = WORKFLOW.read_text()
        self.assertIn("tools/preview-fit --check $(dirname $changed)", text)
        self.assertIn("--diff-filter=AM", text)
        self.assertIn("'vendors/*/*/*/preview.png'", text)
        self.assertIn('glob("*/*/*/table-check.toml")', coverage_script())
        self.assertNotIn("--strict", coverage_script())
        for tool, flag in (("preview-fit", "--check"), ("table-check", "--coverage")):
            self.assertIn(f"tools/{tool}", text)
            self.assertTrue((ROOT / "tools" / tool).is_file())
            help_result = subprocess.run(
                [str(ROOT / "tools" / tool), "--help"],
                capture_output=True, text=True, check=True,
            )
            self.assertIn(flag, help_result.stdout)

    def test_coverage_summary_and_error_exit(self):
        mappings = sorted((ROOT / "vendors").glob("*/*/*/table-check.toml"))
        self.assertTrue(mappings)
        for error in (False, True):
            with self.subTest(error=error), tempfile.TemporaryDirectory(dir=ROOT / ".lane") as scratch:
                summary = Path(scratch) / "summary.md"
                def report(command, **kwargs):
                    self.assertEqual(command[:2], ["tools/table-check", "--coverage"])
                    self.assertTrue((ROOT / command[2] / "table-check.toml").is_file())
                    output = "".join(
                        f"{command[2]}: data/part.csv: {column}: {status}\n"
                        for column, status in (("L", "checked"), ("source", "unchecked (metadata)"),
                                               ("extra", "unmapped"))
                    )
                    return subprocess.CompletedProcess(command, int(error), output, "")
                with patch.dict(os.environ, GITHUB_STEP_SUMMARY=str(summary)), \
                        patch("subprocess.run", side_effect=report) as run, \
                        contextlib.redirect_stdout(io.StringIO()), \
                        self.assertRaises(SystemExit) as caught:
                    exec(compile(coverage_script(), str(WORKFLOW), "exec"), {})
                self.assertEqual(caught.exception.code, int(error))
                self.assertEqual(run.call_count, len(mappings))
                rows = summary.read_text()
                self.assertEqual(rows.count("| 1 | 1 | 1 |"), len(mappings))
                self.assertIn("| ERROR |" if error else "| OK |", rows)

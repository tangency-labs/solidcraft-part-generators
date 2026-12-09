"""Run tools/gen in an isolated repository, without invoking SolidCraft."""
import json, tempfile, unittest
from pathlib import Path
import toolrepo
from toolrepo import run_tool, write

# Only the SolidCraft boundary is replaced; registry discovery and CLI parsing are real.
MODEL = '''import json, os
from pathlib import Path
class ModelError(Exception): pass

def insert(g, code, out, name, step):
    mode = os.environ.get("INSERT_ERROR")
    if mode == "value": raise ValueError("unsupported length")
    if mode == "model": raise ModelError("recipe failed")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "call.json").write_text(json.dumps([g.id, code, str(out), name, str(step) if step else None]))
    path = out / (name + ".sc")
    path.write_text("native fixture")
    if step: Path(step).write_text("step fixture")
    return path, None

def first_body(path, work): return "body"

def spec_check(g, part, path, work, body, code):
    class Result:
        def print(self):
            ok = os.environ.get("CHECK_FAIL") != "1"
            print("1/1 passed" if ok else "0/1 passed")
            return ok
    return Result()
'''


def fixture(root, tool):
    toolrepo.copy_tools(root, [tool], runtime=True, schema=True)
    write(root, "runtime/model.py", MODEL)
    write(root, "runtime/sc.py", '''import re
VER = "0.57.0"
def slug(code): return re.sub(r"[^A-Za-z0-9_.-]+", "_", code)
''')


def generator(root, name="g"):
    d = f"vendors/v/s/{name}"
    write(root, f"{d}/generator.toml", f'''id = "v.s.{name}"
version = "1.2.3"
[entry]
parse = "reader:parse"
[[declares.matches]]
pattern = '^AB-[0-9]+$'
''')
    write(root, f"{d}/src/reader.py", 'def parse(code, **opts): return {"code": code}\n')
    write(root, f"{d}/codes.txt", "AB-1\n!AB-0\n")
    write(root, f"{d}/checks/0.57.0/AB-1.txt", "PASS  length\n1/1 passed\n")
    write(root, f"{d}/PROVENANCE.md", "Catalogue citation fixture.\n")
    return d


class Gen(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        fixture(self.root, "gen")
        generator(self.root)

    def test_default_output_and_no_step(self):
        r = run_tool(self.root, "gen", "AB-1")
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "out/AB-1.sc\n", ""))
        self.assertEqual(json.loads((self.root / "out/call.json").read_text()),
                         ["v.s.g", "AB-1", "out", "AB-1", None])
        self.assertFalse((self.root / "out/AB-1.step").exists())

    def test_custom_output_with_spaces_and_step(self):
        r = run_tool(self.root, "gen", "AB-2", "--out", "my parts", "--step")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "my parts/AB-2.sc\n")
        self.assertEqual(json.loads((self.root / "my parts/call.json").read_text()),
                         ["v.s.g", "AB-2", "my parts", "AB-2", "my parts/AB-2.step"])
        self.assertEqual((self.root / "my parts/AB-2.step").read_text(), "step fixture")

    def test_no_matching_generator(self):
        r = run_tool(self.root, "gen", "ZZ")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stderr, "ValueError: no generator declares a pattern that matches 'ZZ'\n")
        self.assertFalse((self.root / "out").exists())

    def test_ambiguous_code(self):
        generator(self.root, "h")
        r = run_tool(self.root, "gen", "AB-1")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stderr, "ValueError: 'AB-1' is claimed by several generators: v.s.g, v.s.h\n")

    def test_insert_errors_are_concise(self):
        for mode, message in [("value", "ValueError: unsupported length"), ("model", "ModelError: recipe failed")]:
            with self.subTest(mode=mode):
                r = run_tool(self.root, "gen", "AB-1", INSERT_ERROR=mode)
                self.assertEqual((r.returncode, r.stdout, r.stderr), (1, "", message + "\n"))

    def test_bad_arguments(self):
        for args, message in [((), "required: code"), (("AB-1", "--unknown"), "unrecognized arguments: --unknown")]:
            with self.subTest(args=args):
                r = run_tool(self.root, "gen", *args)
                self.assertEqual(r.returncode, 2)
                self.assertIn(message, r.stderr)


if __name__ == "__main__":
    unittest.main()

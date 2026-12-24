"""Helpers for the tool tests: a temporary repository holding copies of the tools under test, so that a tool's ROOT (the parent of
tools/) is the temporary folder. No SolidCraft needed."""
import os, shutil, subprocess, sys
import concurrent.futures.process, multiprocessing.context, multiprocessing.queues, multiprocessing.synchronize  # noqa: F401  run_tool restores sys.modules after each run; a second copy of these cannot pickle
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@users.noreply.github.com",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@users.noreply.github.com",
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
           # No background maintenance: it can still write to .git while the temporary folder is being deleted.
           "GIT_CONFIG_COUNT": "2", "GIT_CONFIG_KEY_0": "gc.auto", "GIT_CONFIG_VALUE_0": "0",
           "GIT_CONFIG_KEY_1": "maintenance.auto", "GIT_CONFIG_VALUE_1": "false"}


def env(**extra):
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e.update(GIT_ENV)
    # Scratch repositories may sit inside an ignored directory of this checkout.
    # Keep git from discovering the enclosing repository in no-git fixtures.
    e["GIT_CEILING_DIRECTORIES"] = str(REPO)
    e["SC_PARTS_PRIVATE_WORDS"] = os.devnull       # never read a maintainer's own words
    e.update(extra)
    return e


def git(root, *args, check=True, **extra):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=check, env=env(**extra))


def copy_tools(root, tools=(), runtime=False, schema=False):
    root = Path(root)
    (root / "tools").mkdir(parents=True, exist_ok=True)
    for t in tools:
        shutil.copy2(REPO / "tools" / t, root / "tools" / t)
    ign = shutil.ignore_patterns("__pycache__", "*.pyc")
    if runtime:
        shutil.copytree(REPO / "runtime", root / "runtime", ignore=ign, dirs_exist_ok=True)
    if schema:
        shutil.copytree(REPO / "schema", root / "schema", dirs_exist_ok=True)


def run_tool(root, name, *args, **extra):
    # Execute the script with a fresh import namespace, just as a new Python
    # process would, while keeping real subprocesses used by the tool intact.
    import contextlib
    import io
    import runpy
    from unittest.mock import patch
    root = Path(root).resolve()
    stdout, stderr = io.StringIO(), io.StringIO()
    modules = sys.modules.copy()
    path = sys.path[:]
    cwd = Path.cwd()
    for key in list(sys.modules):
        if key == "runtime" or key.startswith(("runtime.", "vendors.")) or key == "vendors":
            del sys.modules[key]
    status = 0
    try:
        os.chdir(root)
        with patch.dict(os.environ, env(**extra), clear=True), \
             patch.object(sys, "argv", [str(root / "tools" / name), *args]), \
             contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            try:
                runpy.run_path(str(root / "tools" / name), run_name="__main__")
            except Exception:
                import traceback
                traceback.print_exc(file=stderr)
                status = 1
            except SystemExit as ex:
                status = ex.code or 0
                if not isinstance(status, int):
                    print(status, file=stderr)
                    status = 1
    finally:
        os.chdir(cwd)
        sys.path[:] = path
        sys.modules.clear()
        sys.modules.update(modules)
    return subprocess.CompletedProcess([name, *args], status, stdout.getvalue(), stderr.getvalue())


def write(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p


class ReaderToolRepo:
    """Small generator and recorded CLI replies shared by check/parity script tests."""
    gen = 'vendors/t/s/g'

    def setUp(self):
        import tempfile
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        copy_tools(self.root, ['check', 'parity'], runtime=True)
        write(self.root, self.gen + '/generator.toml', '''id = "t.s.g"
[entry]
parse = "check:parse"
check = "check:check"
''')
        write(self.root, self.gen + '/codes.txt', '!BAD\nA\nB optional\n')
        write(self.root, self.gen + '/src/check.py', '''from runtime.check import Rows, run_measure

def parse(code, **opts):
    if code == 'BAD':
        raise ValueError('unsupported code')
    return {'code': code}

def check(part, host, out):
    measured = run_measure(host, [{'command': 'inspect.measure', 'params': {'body': part['code']}}], out, part['code'])[0]
    rows = Rows()
    rows.num('length', 12, measured['length'], 0.01, 'catalogue')
    return rows
''')
        write(self.root, self.gen + '/parametric/one/generator.toml',
              'format = "solidcraft-generator/2"\nmodel = "one.sc"\n')
        write(self.root, self.gen + '/parametric/one/one.recipe.json', '{"commands": []}')
        write(self.root, 'runtime/parity_codes/t_s_g.py', '''def codes(gen, n):
    return [('A', 'valid'), ('B', 'candidate:boundary'), ('BAD', 'invalid:syntax')]

def expected(part):
    return {'configuration': 'row', 'parameters': {'length': 12}, 'properties': {}}
''')
        self.replies = {
            'A': {'configuration': 'row', 'parameters': {'length': 12}, 'properties': {}},
            'B': {'configuration': 'row', 'parameters': {'length': 12}, 'properties': {}},
            'BAD': {'ok': False, 'message': 'unsupported code'},
        }
        self.length = 12
        self.cli = write(self.root, 'bin/solidcraft-cli', '''#!REPLACE_PYTHON
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
if args == ['--version']:
    print('SolidCraft 0.57.0')
    sys.exit(0)
commands = json.loads(Path(args[1]).read_text())['commands']
record = json.loads(Path(os.environ['REPLIES']).read_text())
results = []
for cmd in commands:
    name, params = cmd['command'], cmd.get('params', {})
    if name == 'generator.parse':
        results.append(record['parse'][params['code']])
    elif name == 'generator.insert':
        results.append({'ok': True})
    elif name == 'inspect.measure':
        results.append({'bodies': [{'name': 'Inserted'}]} if params.get('summary') else {'length': record['length']})
    else:
        raise AssertionError(name)
if '--save' in args:
    Path(args[args.index('--save') + 1]).write_text('fake model')
Path(args[args.index('--json-out') + 1]).write_text(json.dumps(results))
'''.replace('REPLACE_PYTHON', sys.executable))
        self.cli.chmod(0o755)

    def run_reader_tool(self, tool, *args, **extra):
        import json
        write(self.root, 'replies.json', json.dumps({'parse': self.replies, 'length': self.length}))
        settings = dict(PATH=str(self.cli.parent) + os.pathsep + os.environ.get('PATH', ''),
                        SC_CLI='solidcraft-cli', SC_VER='0.57.0', SC_RELEASES='',
                        REPLIES=str(self.root / 'replies.json'))
        settings.update(extra)
        return run_tool(self.root, tool, *args, **settings)

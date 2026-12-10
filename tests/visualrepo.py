"""Isolated script harness for visual tools; no desktop or SolidCraft required."""
import json
import tempfile
from pathlib import Path
import toolrepo


class VisualRepo:
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        toolrepo.copy_tools(self.root, ['preview', 'shots', 'render'])
        toolrepo.write(self.root, 'runtime/__init__.py', '')
        toolrepo.write(self.root, 'runtime/registry.py', '''from pathlib import Path
from types import SimpleNamespace
import json
ROOT = Path(__file__).resolve().parent.parent
class Generator:
    id = 'example.part'
    dir = ROOT / 'vendors/example'
    manifest = {'preview_code': 'PART 1'}
    def parse(self, code):
        if code not in ('PART 1', 'PART 2'):
            raise ValueError('unknown ordering code: ' + code)
        return {'code': code}
    def module(self, name):
        assert name == 'shots'
        return SimpleNamespace(views=lambda part: [('', {'eye': [1, 2, 3]}), ('side', {'eye': [3, 2, 1]})])
    def insert(self, code, directory, name):
        path = Path(directory) / (name + '.sc')
        path.write_text('inserted ' + code)
        return str(path), None
def generators():
    return [Generator()]
def find(code):
    g = Generator()
    g.parse(code)
    return g
''')
        toolrepo.write(self.root, 'runtime/sc.py', "CLI = 'fake-cli'\nAPP = 'fake-app'\ndef slug(code): return code.lower().replace(' ', '-')\n")
        toolrepo.write(self.root, 'runtime/model.py', '''import json
from pathlib import Path
def scene(g, code, work, name=None, commands=None):
    path = Path(work) / ((name or 'scene') + '.sc')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(commands))
    return g.parse(code), path
''')
        (self.root / 'vendors/example').mkdir(parents=True)
        toolrepo.write(self.root, 'tools/runner', '''import json, os, runpy, subprocess, sys, time
from pathlib import Path
from unittest.mock import patch
root = Path(__file__).resolve().parent.parent
name = sys.argv.pop(1)
sys.argv[0] = str(root / 'tools' / name)
calls = []
responses = json.loads(os.environ.get('RESPONSES', '[]'))
def run(args, **kwargs):
    calls.append(['process', args])
    if args[0] == 'import':
        if os.environ.get('FAIL_CAPTURE'):
            raise subprocess.CalledProcessError(1, args)
        Path(args[-1]).write_text('image')
    else:
        status, message = responses.pop(0) if responses else (0, '')
        if not status:
            Path(args[args.index('--out') + 1]).write_text('image')
        return subprocess.CompletedProcess(args, status, '', message)
    return subprocess.CompletedProcess(args, 0)
class Process:
    pid = 123
    def __init__(self, args, **kwargs): calls.append(['start', args])
    def terminate(self): calls.append(['terminate'])
def call(method, params=None, **kwargs):
    calls.append([method, params])
    return {'result': []}
try:
    with patch('subprocess.run', run), patch('subprocess.Popen', Process), patch('time.sleep'), patch('os.killpg'):
        if name == 'shots':
            ns = runpy.run_path(sys.argv[0])
            main = ns['main']
            main.__globals__.update(DEMO=str(root / 'demo'), LOCK=str(root / 'lock'), call=call)
            main()
        else:
            runpy.run_path(sys.argv[0], run_name='__main__')
finally:
    (root / 'calls.json').write_text(json.dumps(calls))
''')

    def script(self, name, *args, responses=(), **env):
        return toolrepo.run_tool(self.root, 'runner', name, *args, RESPONSES=json.dumps(responses), **env)

    def calls(self):
        return json.loads((self.root / 'calls.json').read_text())

"""Run the HIWIN code readers (generator.rhai) without SolidCraft, at the current files or at a released commit.

tests/rhai_reader.py plus what the HIWIN readers use on top of it: while, break, -=, replace() and make_upper() on a variable, ceil() and a few conversions.
Anything else still is an error. SolidCraft stays the authority; its spec check reads the codes.txt codes.
"""
import io
import math
import subprocess
import tarfile
import tempfile
from functools import lru_cache
from pathlib import Path

from tests import rhai_reader as base

ROOT = Path(__file__).resolve().parents[1]
METHODS = dict(base.METHODS, ceil=lambda v: float(math.ceil(v)), is_empty=lambda v: len(v) == 0, trim=str.strip, chars=list,
               values=lambda items: [items[key] for key in sorted(items)])


class _Break(Exception):
    pass


class Parser(base.Parser):
    def statement(self):
        if self.skip(';'):              # an empty statement, as after a closing brace
            return ('do', ('text', None))
        if self.skip('while'):
            return ('while', self.expression(), self.block())
        if self.skip('break'):
            self.take(';')
            return ('break',)
        start = self.at
        try:
            return super().statement()
        except SyntaxError:
            failed, self.at = self.at, start
            target = self.expression()
            if not self.peek('-='):
                self.at = failed
                raise
            self.take('-=')
            amount = self.expression()
            self.take(';')
            return ('set', target, '=', ('op', '-', target, amount))


class Reader(base.Reader):
    def __init__(self, design):
        self.design = Path(design)
        self.functions = Parser((self.design / 'generator.rhai').read_text()).functions()
        self.templates = base.fieldtemplate.load(self.design)
        self.tables = {}
        for path in (self.design / 'tables').glob('*.csv'):
            with path.open(newline='') as stream:
                rows = list(base.csv.reader(stream))
            self.tables[path.stem] = rows[0], {row[0].strip().lower(): dict(zip(rows[0], map(base.cell, row))) for row in rows[1:] if row}
        self.operations = self.matched = 0

    def step(self, node, scope):
        if node[0] == 'break':
            raise _Break
        if node[0] == 'while':
            while self.value(node[1], scope):
                try:
                    self.run(node[2], scope)
                except base._Continue:
                    continue
                except _Break:
                    break
            return None
        if node[0] == 'for':
            try:
                return super().step(node, scope)
            except _Break:
                return None
        return super().step(node, scope)

    def value(self, node, scope):
        if node[0] == 'method':
            name, target = node[1], node[2]
            if name == 'replace':           # Rhai changes the variable and returns ()
                old, new = (self.value(item, scope) for item in node[3])
                self.assign(target, '=', self.value(target, scope).replace(old, new), scope)
                return None
            if name in ('make_upper', 'make_lower'):        # these change the variable too
                self.assign(target, '=', getattr(self.value(target, scope), name[5:])(), scope)
                return None
            if name in METHODS and name not in base.METHODS:
                self.operations += 1
                return METHODS[name](self.value(target, scope), *(self.value(item, scope) for item in node[3]))
        return super().value(node, scope)

    def function(self, name, args):
        if name in ('floor', 'ceil', 'abs') and name not in self.functions:
            return METHODS[name](args[0])
        return super().function(name, args)


@lru_cache(maxsize=None)
def readers(folder):
    return {path.parent.name: Reader(path.parent) for path in sorted(Path(folder).glob('parametric/*/generator.rhai'))}


def read(folder, code):
    """-> (what the accepting design answers, None) or (None, the refusal SolidCraft shows)."""
    accepted, refused = [], []
    for reader in readers(folder).values():
        got = reader.parse(code)
        if got is not None:
            (accepted if got[1] is None else refused).append(got[0] if got[1] is None else got[1])
    if len(accepted) > 1:
        raise AssertionError(f'{code}: accepted by {len(accepted)} designs')
    if accepted:
        return accepted[0], None
    own = [m for m in refused if not m.startswith('This design accepts') and 'currently supports' not in m
           and not (m.startswith('`') and m.endswith(' ordering code'))]
    return None, (own or refused or ['no template'])[0]


def has_commit(commit):
    return subprocess.run(['git', '-C', str(ROOT), 'cat-file', '-e', commit + '^{commit}'], capture_output=True).returncode == 0


_KEPT = []


@lru_cache(maxsize=None)
def released(folder, commit):
    """A generator folder's designs as they were at a commit, in a scratch folder."""
    scratch = tempfile.TemporaryDirectory()
    _KEPT.append(scratch)
    data = subprocess.run(['git', '-C', str(ROOT), 'archive', '--format=tar', commit, f'{folder}/parametric'], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        tar.extractall(scratch.name, filter='data')
    return Path(scratch.name) / folder

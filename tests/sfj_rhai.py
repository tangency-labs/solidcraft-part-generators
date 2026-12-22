"""Run the shaft code readers without SolidCraft.

A small evaluator for the part of Rhai that parametric/*/generator.rhai of misumi.sfj.shaft uses: functions, let, if, for, return,
strings, arrays, object maps, table() and refuse(). Anything else is a SyntaxError, so a new construct cannot pass unnoticed.
SolidCraft stays the authority (tools/parity runs the real reader); this keeps the two readers in step in the unit tests.
"""
import csv
import operator
import re
from functools import lru_cache
from pathlib import Path

from runtime import fieldtemplate

TOKEN = re.compile(r'\s+|//[^\n]*|(?P<number>\d+\.\d+|\d+)|(?P<string>"(?:[^"\\]|\\.)*")|(?P<name>[A-Za-z_]\w*)'
                   r'|(?P<mark>#\{|&&|\|\||[=!<>+*-]=|[-+*/%<>=!(){}\[\],;:.])')
LEVELS = [('||',), ('&&',), ('==', '!='), ('<', '>', '<=', '>='), ('+', '-'), ('*', '/', '%')]
OPS = {'==': lambda a, b: type_of(a) == type_of(b) and a == b, '!=': lambda a, b: not (type_of(a) == type_of(b) and a == b),
       '<': operator.lt, '>': operator.gt, '<=': operator.le, '>=': operator.ge, '-': operator.sub, '*': operator.mul,
       '/': operator.truediv, '%': operator.mod}


class Refused(Exception):
    def __init__(self, kind, message):
        super().__init__(message)
        self.kind, self.message = kind, message


class _Return(Exception):
    pass


class _Continue(Exception):
    pass


def type_of(value):
    return 'number' if isinstance(value, (int, float)) and not isinstance(value, bool) else type(value).__name__


def text_of(value):
    if value is None:
        return ''
    if isinstance(value, bool):
        return 'true' if value else 'false'
    return str(value)


def add(a, b):
    return text_of(a) + text_of(b) if isinstance(a, str) or isinstance(b, str) else a + b


class Parser:
    def __init__(self, source):
        self.tokens, at = [], 0
        while at < len(source):
            found = TOKEN.match(source, at)
            if not found:
                raise SyntaxError(f'line {source.count(chr(10), 0, at) + 1}: {source[at:at + 30]!r}')
            if found.lastgroup:
                self.tokens.append((found.lastgroup, found.group()))
            at = found.end()
        self.tokens.append(('end', ''))
        self.at = 0

    def peek(self, *texts):
        kind, text = self.tokens[self.at]
        return kind != 'string' and text in texts

    def take(self, *texts):
        kind, text = self.tokens[self.at]
        if texts and not self.peek(*texts):
            raise SyntaxError(f'expected {texts}, found {text!r} (token {self.at})')
        self.at += 1
        return text

    def skip(self, text):
        found = self.peek(text)
        self.at += found
        return found

    def functions(self):
        out = {}
        while not self.tokens[self.at][0] == 'end':
            self.take('fn')
            name = self.take()
            self.take('(')
            out[name] = ([v[1] for v in self.items(')')], self.block())
        return out

    def items(self, end):
        out = []
        while not self.skip(end):
            out.append(self.expression())
            if not self.peek(end):
                self.take(',')
        return out

    def block(self):
        self.take('{')
        body = []
        while not self.skip('}'):
            body.append(self.statement())
        return body

    def condition(self):
        self.take('if')
        test, then, other = self.expression(), self.block(), []
        if self.skip('else'):
            other = [self.condition()] if self.peek('if') else self.block()
        return ('if', test, then, other)

    def statement(self):
        if self.peek('if'):
            node = self.condition()
            self.skip(';')
            return node
        if self.peek('{'):
            return ('if', ('text', True), self.block(), [])
        if self.skip('for'):
            name = self.take()
            self.take('in')
            return ('for', name, self.expression(), self.block())
        if self.skip('let'):
            name = self.take()
            self.take('=')
            node = ('let', name, self.expression())
        elif self.skip('return'):
            node = ('return', self.expression())
        elif self.skip('continue'):
            node = ('continue',)
        else:
            value = self.expression()
            if self.peek('=', '+='):
                node = ('set', value[1], self.take(), self.expression())
            elif self.peek('}'):
                return ('value', value)
            else:
                node = ('do', value)
        self.take(';')
        return node

    def expression(self, level=0):
        if level == len(LEVELS):
            return self.unary()
        left = self.expression(level + 1)
        while self.peek(*LEVELS[level]):
            left = ('op', self.take(), left, self.expression(level + 1))
        return left

    def unary(self):
        if self.peek('!', '-'):
            return ('unary', self.take(), self.unary())
        node = self.primary()
        while self.skip('.'):
            name = self.take()
            node = ('method', name, node, self.items(')')) if self.skip('(') else ('member', name, node)
        return node

    def primary(self):
        kind, text = self.tokens[self.at]
        self.at += 1
        if kind == 'number':
            return ('text', float(text) if '.' in text else int(text))
        if kind == 'string':
            return ('text', re.sub(r'\\(.)', r'\1', text[1:-1]))
        if kind == 'name' and text in ('true', 'false'):
            return ('text', text == 'true')
        if kind == 'name':
            return ('call', text, self.items(')')) if self.skip('(') else ('name', text)
        if text == '(':
            if self.skip(')'):
                return ('text', None)
            node = self.expression()
            self.take(')')
            return node
        if text == '[':
            return ('list', self.items(']'))
        if text == '#{':
            pairs = []
            while not self.skip('}'):
                key = self.take()
                self.take(':')
                pairs.append((key, self.expression()))
                if not self.peek('}'):
                    self.take(',')
            return ('map', pairs)
        raise SyntaxError(f'unexpected {text!r} (token {self.at - 1})')


METHODS = {
    'to_string': text_of, 'to_upper': str.upper, 'len': len, 'abs': abs, 'round': lambda v: float(int(v + 0.5)),
    'starts_with': str.startswith, 'ends_with': str.endswith, 'contains': lambda v, part: part in v,
    'split': lambda v, by: v.split(by), 'chars': list, 'push': list.append,
    'sub_string': lambda v, start, count=None: v[start:] if count is None else v[start:start + count],
}


class Reader:
    """One design: its code templates, tables and reader script."""

    def __init__(self, design):
        self.design = Path(design)
        self.functions = Parser((self.design / 'generator.rhai').read_text()).functions()
        self.templates = fieldtemplate.load(self.design)
        self.tables = {}
        for path in (self.design / 'tables').glob('*.csv'):
            with path.open(newline='') as stream:
                self.tables[path.stem] = {row['key']: row for row in csv.DictReader(stream)}

    def call(self, name, *args):
        names, body = self.functions[name]
        if len(names) != len(args):
            raise TypeError(f'{name} takes {len(names)} arguments')
        try:
            return self.run(body, dict(zip(names, args)))
        except _Return as done:
            return done.args[0]

    def run(self, body, scope):
        """The value of the closing expression; names declared in the block end with it."""
        outer, value = set(scope), None
        try:
            for node in body:
                value = self.step(node, scope)
        finally:
            for name in set(scope) - outer:
                del scope[name]
        return value

    def step(self, node, scope):
        kind = node[0]
        if kind == 'let':
            scope[node[1]] = self.value(node[2], scope)
        elif kind == 'set':
            if node[1] not in scope:
                raise NameError(node[1])
            new = self.value(node[3], scope)
            scope[node[1]] = add(scope[node[1]], new) if node[2] == '+=' else new
        elif kind == 'if':
            test = self.value(node[1], scope)
            if not isinstance(test, bool):
                raise TypeError('if needs a boolean')
            return self.run(node[2] if test else node[3], scope)
        elif kind == 'for':
            for item in self.value(node[2], scope):
                try:
                    self.run([('let', node[1], ('text', item))] + node[3], scope)
                except _Continue:
                    pass
        elif kind == 'return':
            raise _Return(self.value(node[1], scope))
        elif kind == 'continue':
            raise _Continue
        elif kind == 'value':
            return self.value(node[1], scope)
        else:
            self.value(node[1], scope)
        return None

    def value(self, node, scope):
        kind = node[0]
        if kind == 'text':
            return node[1]
        if kind == 'name':
            return scope[node[1]]
        if kind == 'op':
            left = self.value(node[2], scope)
            if node[1] in ('&&', '||'):
                return left if left is (node[1] == '||') else self.value(node[3], scope)
            right = self.value(node[3], scope)
            return add(left, right) if node[1] == '+' else OPS[node[1]](left, right)
        if kind == 'unary':
            value = self.value(node[2], scope)
            return not value if node[1] == '!' else -value
        if kind == 'member':
            return self.value(node[2], scope).get(node[1])
        if kind == 'list':
            return [self.value(item, scope) for item in node[1]]
        if kind == 'map':
            return {key: self.value(item, scope) for key, item in node[1]}
        args = [self.value(item, scope) for item in node[-1]]
        if kind == 'method':
            return METHODS[node[1]](self.value(node[2], scope), *args)
        if node[1] == 'refuse':
            raise Refused(*args)
        if node[1] == 'table':
            return self.tables[args[0]].get(args[1], {}).get(args[2])
        if node[1] == 'parse_float':
            return float(args[0])
        return self.call(node[1], *args)

    def parse(self, code):
        """-> (reply, None), (None, the refusal) or None when no template of the design fits the code."""
        try:
            found = self.templates.match(code)
        except fieldtemplate.Refusal as refusal:
            return None, refusal.message
        if found is None:
            return None
        try:
            return self.call('resolve', found[1]), None
        except Refused as refusal:
            return None, refusal.message


@lru_cache(maxsize=None)
def readers(root):
    return {path.parent.name: Reader(path.parent) for path in sorted(Path(root).glob('parametric/*/generator.rhai'))}


def read(root, code):
    """-> (designs that accept the code, {design: refusal of each design whose template fits it})."""
    accepted, refused = {}, {}
    for name, reader in readers(root).items():
        got = reader.parse(code)
        if got is not None:
            reply, message = got
            (accepted if message is None else refused)[name] = reply if message is None else message
    return accepted, refused

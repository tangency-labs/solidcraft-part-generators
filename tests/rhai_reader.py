"""Run a design's code reader (generator.rhai) without SolidCraft.

A small evaluator for the part of Rhai that the MISUMI readers use: functions, let, if, for, while, return, continue, break, strings, text templates,
arrays, object maps, ranges, table(), code_template() and refuse(). Anything else is an error, so a new construct cannot pass unnoticed.
Table cells arrive as SolidCraft hands them over (a numeric cell is a number, an empty one is ()). SolidCraft stays the authority (its spec
check reads the codes.txt codes); this keeps the readers in step with the checkers in the unit tests.
"""
import copy
import csv
import math
import operator
import re
from functools import lru_cache
from pathlib import Path

from runtime import fieldtemplate

TOKEN = re.compile(r'\s+|//[^\n]*|(?P<number>\d+\.\d+|\d+)|(?P<string>"(?:[^"\\]|\\.)*")|(?P<template>`[^`]*`)|(?P<name>[A-Za-z_]\w*)'
                   r'|(?P<mark>#\{|&&|\|\||\.\.|[=!<>+*-]=|[-+*/%<>=!(){}\[\],;:.])')
LEVELS = [('||',), ('&&',), ('==', '!='), ('<', '>', '<=', '>=', 'in'), ('+', '-'), ('*', '/', '%')]
RESERVED = set('public protected super new use module package var static shared with is goto exit match case default void null nil spawn thread go '
               'sync async await yield'.split())      # Rhai refuses these as names
OPERATIONS = 100_000            # SolidCraft stops a reader there; one evaluated node counts as one
INTEGER = re.compile(r'-?(?:0|[1-9][0-9]*)')
DECIMAL = re.compile(r'-?[0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?')


class Refused(Exception):
    def __init__(self, kind, message):
        super().__init__(message)
        self.kind, self.message = kind, message


class ScriptError(ValueError):
    """SolidCraft shows the user a raw script error here, not a sentence of the reader."""


class _Return(Exception):
    pass


class _Continue(Exception):
    pass


class _Break(Exception):
    pass


def type_of(value):
    for kind, name in ((bool, 'bool'), (int, 'i64'), (float, 'f64'), (str, 'string'), (list, 'array'), (dict, 'map')):
        if isinstance(value, kind):
            return name
    return '()'


def number(value):
    return type_of(value) in ('i64', 'f64')


def equal(a, b):
    return a == b if number(a) and number(b) or type_of(a) == type_of(b) else False


def text_of(value):
    if value is None:
        return ''
    if isinstance(value, bool):
        return 'true' if value else 'false'
    return str(value)


def compare(sign):
    def run(a, b):
        if not (number(a) and number(b) or isinstance(a, str) and isinstance(b, str)):
            raise TypeError(f'{type_of(a)} and {type_of(b)} have no order')
        return sign(a, b)
    return run


def add(a, b):
    if isinstance(a, str) or isinstance(b, str):
        return text_of(a) + text_of(b)
    if not (number(a) and number(b)):
        raise TypeError(f'{type_of(a)} + {type_of(b)}')
    return a + b


def divide(a, b):
    return int(a / b) if isinstance(a, int) and isinstance(b, int) else a / b


def remainder(a, b):
    """Two whole numbers give a whole number, with the sign of the first."""
    return a - b * divide(a, b) if isinstance(a, int) and isinstance(b, int) else math.fmod(a, b)


def contains(item, whole):
    return any(equal(item, other) for other in whole) if isinstance(whole, list) else item in whole


OPS = {'==': equal, '!=': lambda a, b: not equal(a, b), '<': compare(operator.lt), '>': compare(operator.gt), '<=': compare(operator.le),
       '>=': compare(operator.ge), '+': add, '-': operator.sub, '*': operator.mul, '/': divide, '%': remainder, 'in': contains}


class Parser:
    def __init__(self, source):
        self.tokens, at = [], 0
        while at < len(source):
            found = TOKEN.match(source, at)
            if not found:
                raise SyntaxError(f'line {source.count(chr(10), 0, at) + 1}: {source[at:at + 30]!r}')
            if found.lastgroup == 'name' and found.group() in RESERVED:
                raise SyntaxError(f'{found.group()} is a reserved word')
            if found.lastgroup:
                self.tokens.append((found.lastgroup, found.group()))
            at = found.end()
        self.tokens.append(('end', ''))
        self.at = 0

    def peek(self, *texts):
        kind, text = self.tokens[self.at]
        return kind not in ('string', 'template') and text in texts

    def take(self, *texts):
        kind, text = self.tokens[self.at]
        if texts and not self.peek(*texts):
            raise SyntaxError(f'expected {texts}, found {text!r} (token {self.at}: {self.tokens[max(0, self.at - 6):self.at + 3]})')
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
            other = [('value', self.condition())] if self.peek('if') else self.block()
        return ('if', test, then, other)

    def statement(self):
        if self.peek('if'):
            node = ('value', self.condition())
            if self.skip(';'):
                return ('do', node[1])
            return node
        if self.skip('for'):
            name = self.take()
            self.take('in')
            low = self.expression()
            if self.skip('..'):
                low = ('range', low, self.expression())
            return ('for', name, low, self.block())
        if self.skip('while'):
            return ('while', self.expression(), self.block())
        if self.skip('let'):
            name = self.take()
            self.take('=')
            node = ('let', name, self.expression())
        elif self.skip('return'):
            node = ('return', ('text', None) if self.peek(';') else self.expression())
        elif self.skip('continue'):
            node = ('continue',)
        elif self.skip('break'):
            node = ('break',)
        else:
            value = self.expression()
            if self.peek('=', '+=', '*='):
                node = ('set', value, self.take(), self.expression())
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
        while self.peek('.', '['):
            if self.take() == '[':
                node = ('index', node, self.expression())
                self.take(']')
                continue
            name = self.take()
            node = ('method', name, node, self.items(')')) if self.skip('(') else ('index', node, ('text', name))
        return node

    def primary(self):
        kind, text = self.tokens[self.at]
        if kind == 'name' and text == 'if':
            return self.condition()
        self.at += 1
        if kind == 'number':
            return ('text', float(text) if '.' in text else int(text))
        if kind == 'string':
            return ('text', re.sub(r'\\(.)', r'\1', text[1:-1]))
        if kind == 'template':
            parts = re.split(r'\$\{([^}]*)\}', text[1:-1])
            return ('join', [Parser(part).expression() if i % 2 else ('text', part) for i, part in enumerate(parts)])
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
                key = self.take().strip('"')
                self.take(':')
                pairs.append((key, self.expression()))
                if not self.peek('}'):
                    self.take(',')
            return ('map', pairs)
        raise SyntaxError(f'unexpected {text!r} (token {self.at - 1})')


def push(items, value):
    items.append(value)


def sub_string(text, start, count=None):
    if not isinstance(text, str) or start < 0:
        raise TypeError('sub_string needs a text and a start inside it')
    return text[start:] if count is None else text[start:start + count]


def split(text, by):
    if not isinstance(text, str):
        raise TypeError(f'split of {type_of(text)}')
    return ['', *text, ''] if by == '' else text.split(by)


def parse_int(text):
    """Rhai's parse_int(): a 64-bit whole number. Python's int() also reads 1_0 and any length."""
    if not isinstance(text, str) or not re.fullmatch(r'[+-]?[0-9]+', text.strip()) or not -2**63 <= int(text) < 2**63:
        raise ScriptError(f'parse_int({text!r})')
    return int(text)


def parse_float(text):
    """Rhai's parse_float(). Python's float() also reads 1_0."""
    if not isinstance(text, str) or not re.fullmatch(r'[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?', text.strip()):
        raise ScriptError(f'parse_float({text!r})')
    return float(text)


METHODS = {
    'to_string': text_of, 'to_upper': str.upper, 'to_lower': str.lower, 'len': len, 'abs': abs, 'floor': lambda v: float(math.floor(v)),
    'round': lambda v: float(math.floor(abs(v) + 0.5)) * (-1 if v < 0 else 1), 'to_float': float, 'to_int': int,
    'parse_int': parse_int, 'parse_float': parse_float, 'chars': list,
    'starts_with': str.startswith, 'ends_with': str.endswith, 'contains': lambda whole, item: contains(item, whole),
    'split': split, 'sub_string': sub_string, 'push': push, 'sort': list.sort, 'remove': lambda items, i: items.pop(i),
    'keys': lambda items: sorted(items),
}


def cell(text):
    """A table cell as SolidCraft types it."""
    text = text.strip()
    if not text:
        return None
    if INTEGER.fullmatch(text):
        return int(text)
    return float(text) if DECIMAL.fullmatch(text) and '.' in text else text


class Reader:
    """One design: its code templates, tables and reader script."""

    def __init__(self, design):
        self.design = Path(design)
        self.functions = Parser((self.design / 'generator.rhai').read_text()).functions()
        self.templates = fieldtemplate.load(self.design)
        self.tables = {}
        for path in (self.design / 'tables').glob('*.csv'):
            with path.open(newline='') as stream:
                rows = list(csv.reader(stream))
            self.tables[path.stem] = rows[0], {row[0].strip().lower(): dict(zip(rows[0], map(cell, row))) for row in rows[1:] if row}
        self.operations = self.matched = 0

    def call(self, name, *args):
        names, body = self.functions[name]
        if len(names) != len(args):
            raise TypeError(f'{name} takes {len(names)} arguments')
        try:
            return self.run(body, dict(zip(names, copy.deepcopy(args))))
        except _Return as done:
            return done.args[0]

    def run(self, body, scope):
        """The value of the closing expression; names declared in the block end with it."""
        outer, value = dict(scope), None
        declared = set()
        try:
            for node in body:
                if node[0] == 'let':
                    declared.add(node[1])
                value = self.step(node, scope)
        finally:
            for name in declared:
                if name in outer:
                    scope[name] = outer[name]
                else:
                    scope.pop(name, None)
        return value

    def step(self, node, scope):
        kind = node[0]
        if kind == 'let':
            scope[node[1]] = copy.deepcopy(self.value(node[2], scope))
        elif kind == 'set':
            self.assign(node[1], node[2], copy.deepcopy(self.value(node[3], scope)), scope)
        elif kind == 'for':
            items = self.value(node[2], scope)
            for item in list(items):
                try:
                    self.run([('let', node[1], ('text', item))] + node[3], scope)
                except _Continue:
                    pass
                except _Break:
                    break
        elif kind == 'while':
            while self.value(node[1], scope):
                try:
                    self.run(node[2], scope)
                except _Continue:
                    pass
                except _Break:
                    break
        elif kind == 'return':
            raise _Return(self.value(node[1], scope))
        elif kind == 'continue':
            raise _Continue
        elif kind == 'break':
            raise _Break
        elif kind == 'value':
            return self.value(node[1], scope)
        else:
            self.value(node[1], scope)
        return None

    def assign(self, target, how, new, scope):
        if target[0] == 'name':
            holder, key = scope, target[1]
            if key not in scope:
                raise NameError(key)
        elif target[0] == 'index':
            holder, key = self.value(target[1], scope), self.value(target[2], scope)
        else:
            raise SyntaxError(f'cannot assign to {target[0]}')
        holder[key] = OPS[how[0]](holder[key], new) if how in ('+=', '*=') else new

    def value(self, node, scope):
        self.operations += 1
        if self.operations > OPERATIONS:
            raise RuntimeError('too many operations')
        kind = node[0]
        if kind == 'text':
            return node[1]
        if kind == 'name':
            return scope[node[1]]
        if kind == 'join':
            return ''.join(text_of(self.value(part, scope)) for part in node[1])
        if kind == 'if':
            test = self.value(node[1], scope)
            if not isinstance(test, bool):
                raise TypeError('if needs a boolean')
            return self.run(node[2] if test else node[3], scope)
        if kind == 'range':
            return range(self.value(node[1], scope), self.value(node[2], scope))
        if kind == 'op':
            left = self.value(node[2], scope)
            if node[1] in ('&&', '||'):
                if not isinstance(left, bool):
                    raise TypeError(f'{node[1]} needs booleans')
                return left if left is (node[1] == '||') else self.value(node[3], scope)
            return OPS[node[1]](left, self.value(node[3], scope))
        if kind == 'unary':
            value = self.value(node[2], scope)
            return not value if node[1] == '!' else -value
        if kind == 'index':
            holder, key = self.value(node[1], scope), self.value(node[2], scope)
            if isinstance(holder, dict):
                return holder.get(key)          # a missing property reads as ()
            if not isinstance(holder, list) or not 0 <= key < len(holder):
                raise IndexError(key)
            return holder[key]
        if kind == 'list':
            return [self.value(item, scope) for item in node[1]]
        if kind == 'map':
            return {key: self.value(item, scope) for key, item in node[1]}
        args = [self.value(item, scope) for item in node[-1]]
        if kind == 'method':
            return METHODS[node[1]](self.value(node[2], scope), *args)
        return self.function(node[1], args)

    def function(self, name, args):
        if name == 'refuse':
            if args[0] not in ('invalid', 'not_modelled') or not isinstance(args[1], str):
                raise TypeError(f'refuse{tuple(args)}')
            raise Refused(*args)
        if name == 'table':
            columns, rows = self.tables[args[0]]
            if len(args) == 3 and args[2] not in columns:
                raise KeyError(f'the table {args[0]} has no column {args[2]}')
            row = rows.get(text_of(args[1]).lower())
            return row if row is None or len(args) == 2 else row[args[2]]
        if name == 'code_template':
            return self.templates.print({k: v for k, v in args[0].items() if v is not None}, self.matched)
        if name == 'type_of':
            return type_of(args[0])
        if name in ('parse_float', 'parse_int'):
            return METHODS[name](args[0])
        return self.call(name, *args)

    def parse(self, code):
        """-> (reply, None), (None, the refusal) or None when no template of the design fits the code."""
        self.operations = 0
        try:
            found = self.templates.match(code)
        except fieldtemplate.Refusal as refusal:
            return None, refusal.message
        if found is None:
            return None
        self.matched = found[0]
        try:
            return self.call('resolve', found[1]), None
        except Refused as refusal:
            return None, refusal.message


@lru_cache(maxsize=None)
def readers(root):
    return {path.parent.name: Reader(path.parent) for path in sorted(Path(root).glob('parametric/*/generator.rhai'))}


def read(root, code):
    """What SolidCraft answers over the designs of a generator: -> (the design that accepts the code, None) or (None, the refusal shown).
    A design's "is not a ... ordering code" counts only when no design has a reason of its own (runtime/model.py design_for)."""
    accepted, refused = [], []
    for name, reader in readers(root).items():
        got = reader.parse(code)
        if got is not None:
            (accepted if got[1] is None else refused).append(name if got[1] is None else got[1])
    if len(accepted) > 1:
        raise AssertionError(f'{code}: accepted by {accepted}')
    if accepted:
        return accepted[0], None
    own = [m for m in refused if not (m.startswith('`') and m.endswith(' ordering code'))]
    return None, (own or refused or ['no template'])[0]

"""Compare every value a design holds with the data/*.csv cell it stands for (tools/row-check).

A design holds catalog numbers in two places: the configuration rows of its recipe (`config.row`) and the tables its code reader looks
up (`parametric/<design>/tables/*.csv`). Both are written once and read by no other check unless a code of that row is in codes.txt.
`runtime/row_maps/<generator id>.toml` says which data column, or fixed formula of data columns, each parameter stands for. A parameter
that is in no map is reported, never skipped. A `suppress:` cell holds no value: it switches a feature on or off, and is listed as a switch
unless the map says what decides it. "{design}" in a file name is the design's own folder name. No SolidCraft: the recipe, the tables and the code reader are read as files.

Map file:

    [[rows]]                                  # configuration rows of these designs
    designs = ["scs-through"]
    match = "(?P<d>\\d+)-(?P<b>\\d+)"         # optional: only the row names that fit; the groups are names in formulas
    data = "through-holes.csv"                # or a list of files, or "/misumi/hfs/extrusion/data/series-common.csv" (another generator's,
                                              # below vendors/), or "python:module.NAME" (a list of rows the checker's src/ merges)
    key = "{D}-{B}"                           # made from a data row ...
    find = "{row}"                            # ... and equal to this, made from the row name (the default)
    same = true                               # every other parameter stands for the data column of its own name
    codes = ["SCSM{D}-{B}"]                   # ordering codes to try for a row no code of codes.txt builds; {types*} tries each of a|b|c
    no_code = "why"                           # instead of codes: no code can build these rows; an error when one of codes.txt does
    [rows.join.rail]                          # more data rows, their columns as rail.WR; same keys as above
    [rows.values]
    mount_d = "S"                             # parameter = data column or formula
    [rows.blank]
    pitch = "why"                             # the data cell may be empty: the row does not have this feature
    [rows.unchecked]
    slit_* = "why"                            # stands for no data value; listed with its reason

    [[tables]]                                # reader tables. One whose rows are whole rows of one data file needs no entry; one without an
                                              # entry is otherwise compared with what the generator's src/tables.py writes from data/ now
    designs = [...]
    table = "sizes.csv"
    match / data / key / join / values / blank / unchecked as above, the table's own columns as own.NAME; `find` is made from the table's own columns (default: its first)
    same = true                               # every other column stands for the data column of the same name
"""
from __future__ import annotations
import ast
import csv
import fnmatch
import json
import math
import re
import subprocess
import tomllib
from dataclasses import dataclass, field
from datetime import date
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

from runtime.registry import ROOT

MAPS = ROOT / 'runtime' / 'row_maps'
ALLOW = ROOT / 'tools' / 'row-check-allow.toml'
NUMBER = re.compile(r'([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)(?: ?(?:mm|deg))?')
REVISION = re.compile(r'if\(ge\(shape_revision, ?(\d+)\), ?(.+), ?([^,()]+)\)')
TOLERANCE = Fraction(1, 10**9)          # binary noise of a stored sum, far below any printed digit
CITATION = ('source', 'page', 'status')


class MapError(ValueError):
    """The map file is wrong, or a formula does not fit the data."""


@dataclass(frozen=True)
class Finding:
    generator: str
    design: str
    where: str              # "row 13-15" or "table sizes.csv 13-15"
    name: str               # the parameter or table column
    design_value: str
    table_value: str
    source: str = ''        # data file, formula and page

    @property
    def key(self):
        return self.generator, self.design, self.where, self.name

    def __str__(self):
        return (f'{self.generator} {self.design}, {self.where}, {self.name}: design {self.design_value}, table {self.table_value}'
                + (f' ({self.source})' if self.source else ''))


@dataclass
class Result:
    generator: str
    compared: int = 0
    findings: list = field(default_factory=list)
    unmapped: list = field(default_factory=list)     # (design, where, name, how many cells)
    unchecked: list = field(default_factory=list)    # (design, where, name, reason)
    start: list = field(default_factory=list)        # (design, parameter): the reader always sends it, the row value never reaches a part
    switches: list = field(default_factory=list)     # (design, how many): `suppress:` columns no map entry covers
    derived: list = field(default_factory=list)      # (design, table, data file or src/tables.py) matched without a map entry
    unbuilt: list = field(default_factory=list)      # (design, row, an offered code or None, why there is none)
    unread: list = field(default_factory=list)       # valid codes of codes.txt that no design's code reader accepts
    rows: int = 0


# ---- numbers and formulas ----

def number(value):
    """The exact number a cell writes, or None. A unit is dropped."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float, Fraction)):
        return Fraction(value)
    found = NUMBER.fullmatch(str(value).strip())
    return Fraction(found[1]) if found else None


def newest(value):
    """What a design value gives a part inserted now: the branch of the newest shape revision (docs/designs.md)."""
    while isinstance(value, str) and (found := REVISION.fullmatch(value.strip())):
        value = found[2]
    return value


def agree(have, want):
    if isinstance(want, bool):
        return str(have).lower() == str(want).lower()
    a, b = number(have), number(want)
    if a is None or b is None:
        return str(have).strip() == str(want).strip()
    if isinstance(want, float):         # an irrational result: the design keeps the digits it was written with
        digits = len(str(have).partition('.')[2]) if NUMBER.fullmatch(str(have).strip()) else 0
        return abs(a - b) <= max(TOLERANCE, Fraction(5, 10**(digits + 1)) + TOLERANCE if digits >= 4 else 0)
    return abs(a - b) <= TOLERANCE


def text(value):
    if isinstance(value, Fraction):
        return str(value.numerator) if value.denominator == 1 else format(float(value), '.10g')
    return format(value, '.10g') if isinstance(value, float) else str(value)


def _need(value):
    result = value if isinstance(value, float) else number(value)
    if result is None:
        raise MapError(f'{value!r} is not a number')
    return result


def _thread(value):
    found = re.fullmatch(r'M(\d+(?:\.\d+)?)(?:x.*)?', str(value))
    if not found:
        raise MapError(f'{value!r} is not a thread size')
    return found[1]


FUNCTIONS = {
    'thread': _thread,                                                      # M6 or M6x12 -> 6
    'item': lambda value, index, by='|': str(value).split(by)[int(index)],  # one element of a printed list or range
    'mid': lambda low, high: (_need(low) + _need(high)) / 2,
    'min': lambda *values: min(map(_need, values)),
    'max': lambda *values: max(map(_need, values)),
    'floor': lambda value: Fraction(math.floor(_need(value))),
    'round': lambda value, digits=0: Fraction(round(Fraction(_need(value)), int(digits))),
    'sin': lambda value: math.sin(math.radians(_need(value))),
    'cos': lambda value: math.cos(math.radians(_need(value))),
    'tan': lambda value: math.tan(math.radians(_need(value))),
    'text': text,
    'upper': lambda value: str(value).upper(),
    'replace': lambda value, old, new: str(value).replace(old, new),
    'only': lambda values, *shapes: '|'.join(v for v in str(values).split('|') if any(fnmatch.fnmatchcase(v, s) for s in shapes)),
    'without': lambda values, *shapes: '|'.join(v for v in str(values).split('|') if not any(fnmatch.fnmatchcase(v, s) for s in shapes)),
    'digits': lambda value, count: Fraction(format(float(_need(value)), f'.{int(count)}g')),          # rounded to significant digits
    'join': lambda by, *values: by.join(map(str, values)),
}
OPERATORS = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b, ast.Div: lambda a, b: a / b}


@lru_cache(maxsize=None)
def _tree(formula):
    try:
        return ast.parse(formula.strip(), mode='eval').body
    except SyntaxError as error:
        raise MapError(f'formula {formula!r}: {error.msg}') from None


def evaluate(formula, names, functions=None):
    """A formula of data columns: names, numbers, texts, + - * /, comparisons, `x if test else y`, `in (...)` and FUNCTIONS."""
    functions = {**FUNCTIONS, **(functions or {})}

    def run(node):
        if isinstance(node, ast.Constant):
            return Fraction(str(node.value)) if isinstance(node.value, (int, float)) and not isinstance(node.value, bool) else node.value
        if isinstance(node, ast.Name):
            if node.id not in names:
                raise MapError(f'formula {formula!r}: no column {node.id!r}')
            return names[node.id]
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            table = names.get(node.value.id)
            if not isinstance(table, dict) or node.attr not in table:
                raise MapError(f'formula {formula!r}: no column {node.value.id}.{node.attr}')
            return table[node.attr]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -_need(run(node.operand))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            return not run(node.operand)
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            a, b = _need(run(node.left)), _need(run(node.right))
            if isinstance(a, float) or isinstance(b, float):
                a, b = float(a), float(b)
            return OPERATORS[type(node.op)](a, b)
        if isinstance(node, ast.BoolOp):
            join = all if isinstance(node.op, ast.And) else any
            return join(run(value) for value in node.values)
        if isinstance(node, ast.IfExp):
            return run(node.body) if run(node.test) else run(node.orelse)
        if isinstance(node, ast.Tuple):
            return [run(item) for item in node.elts]
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            left, right, how = run(node.left), run(node.comparators[0]), node.ops[0]
            if isinstance(how, (ast.In, ast.NotIn)):
                if isinstance(right, str):
                    right = right.split('|')
                return any(agree(left, item) for item in right) == isinstance(how, ast.In)
            if isinstance(how, (ast.Eq, ast.NotEq)):
                return agree(left, right) == isinstance(how, ast.Eq)
            a, b = _need(left), _need(right)
            tests = {ast.Lt: a < b, ast.LtE: a <= b, ast.Gt: a > b, ast.GtE: a >= b}
            if type(how) in tests:
                return tests[type(how)]
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in functions and not node.keywords:
            return functions[node.func.id](*(run(argument) for argument in node.args))
        raise MapError(f'formula {formula!r}: not allowed: {ast.unparse(node)}')

    try:
        return run(_tree(formula))
    except (ZeroDivisionError, IndexError, TypeError) as error:
        raise MapError(f'formula {formula!r}: {error}') from None


def fill(template, names, functions=None):
    """A key such as "{D}-{B}": each {formula} replaced by its value."""
    return re.sub(r'\{([^{}]+)\}', lambda found: text(evaluate(found[1], names, functions)), template)


def offers(template, names, functions=None):
    """The codes a `codes` template writes: {types*} tries each element of a|b|c."""
    found = re.search(r'\{([^{}]+)\*\}', template)
    if not found:
        yield fill(template, names, functions)
        return
    for item in str(evaluate(found[1], names, functions)).split('|'):
        yield from offers(template[:found.start()] + item + template[found.end():], names, functions)


# ---- the files ----

def read_table(path):
    with open(path, newline='') as stream:
        rows = list(csv.reader(stream))
    return rows[0], [dict(zip(rows[0], row)) for row in rows[1:] if row]


def recipe_rows(design):
    return rows_of(json.loads(next(iter(sorted(design.glob('*.recipe.json')))).read_text())['commands'])


def rows_of(commands):
    """-> (parameter defaults, {row name: {column: value}}). A row made `from` another starts as a copy of it; in any other row a column
    that is left out keeps the parameter's own value."""
    defaults = {c['params']['name']: c['params'].get('expression') for c in commands if c['command'] == 'parameters.add'}
    rows, columns = {}, []
    for command in commands:
        if command['command'] == 'config.row':
            made = command['params']
            rows[made['name']] = {**rows.get(made.get('from'), {}), **made.get('values', {})}
            columns += [c for c in made.get('values', {}) if c not in columns]
    for name, values in rows.items():
        rows[name] = {c: values.get(c, defaults.get(c[6:]) if c.startswith('param:') else False) for c in columns}
    return defaults, rows


class Data:
    """The data rows of one generator."""

    def __init__(self, generator):
        self.generator = generator
        self.files, self.indexes = {}, {}

    def rows(self, source):
        if isinstance(source, list):
            return [row for name in source for row in self.rows(name)]
        if source not in self.files:
            if source.startswith('python:'):
                module, _, name = source[7:].rpartition('.')
                self.files[source] = [{k: '' if v is None else str(v) for k, v in row.items()}
                                      for row in getattr(self.generator.module(module), name)]
            else:
                path = ROOT / 'vendors' / source[1:] if source.startswith('/') else self.generator.dir / 'data' / source
                if not path.is_file():
                    raise MapError(f'no data file {source}')
                self.files[source] = [dict(row, _file=source) for row in read_table(path)[1]]
        return self.files[source]

    def cell(self, source, column, *pairs):
        """cell("common.csv", "value", "key^", "chamfer", "applies~", D): one cell, found by column/value pairs. `name*` matches an
        element of a|b|c, `name^` a beginning, `name<=` and `name>=` a limit (an empty one is none) and `name~` a number inside a printed range such as D6:D25."""
        found = self.matching(source, pairs)
        if len(found) != 1:
            raise MapError(f'{source}: {len(found)} rows for {" ".join(map(text, pairs))}')
        return found[0][column]

    def each(self, source, column, *pairs):
        """each("sizes.csv", "B", "D", D): that column of every row found, once each, as a|b|c."""
        return '|'.join(dict.fromkeys(row[column] for row in self.matching(source, pairs)))

    def matching(self, source, pairs):
        def fits(row, name, value):
            if name[-1] == '*':
                return text(value) in row[name[:-1]].split('|')
            if name[-2:] in ('<=', '>='):
                have = number(row[name[:-2]])
                return have is None or (have <= _need(value) if name[-2:] == '<=' else have >= _need(value))
            if name[-1] == '^':
                return row[name[:-1]].startswith(value)
            if name[-1] == '~':
                ends = re.fullmatch(r'[A-Za-z]*([\d.]+):[A-Za-z]*([\d.]+)', row[name[:-1]])
                return bool(ends) and Fraction(ends[1]) <= _need(value) <= Fraction(ends[2])
            return agree(row[name], value)

        return [row for row in self.rows(source) if all(fits(row, *pair) for pair in zip(pairs[::2], pairs[1::2]))]

    def find(self, spec, names):
        """The one data row whose key equals what is looked for, or None."""
        if 'data' not in spec:
            return {}
        source, key = spec['data'], spec.get('key', '{key}')
        where = spec.get('where')
        mark = json.dumps([source, key, where])
        if mark not in self.indexes:
            index = self.indexes[mark] = {}
            for row in self.rows(source):
                if where is None or evaluate(where, row):
                    index.setdefault(fill(key, row), []).append(row)
        wanted = fill(spec.get('find', '{row}'), names, self.functions)
        found = self.indexes[mark].get(wanted, [])
        if len(found) > 1:
            raise MapError(f'{source}: {len(found)} rows for {wanted}')
        return found[0] if found else None

    @property
    def functions(self):
        return {'cell': self.cell, 'each': self.each}


def resolve(data, spec, own, keep):
    """Names for the formulas: the data row's columns, the joined rows and `keep`. `own` is what the key is made from.
    -> (names, None) or (None, what is missing)."""
    row = data.find(spec, own)
    if row is None:
        return None, f'no row in {_named(spec["data"])}'
    if clash := set(row) & set(keep):
        raise MapError(f'a group of `match` has the name of a data column: {sorted(clash)[0]}')
    names = {**row, **keep}
    for label, joined in spec.get('join', {}).items():
        other = data.find(joined, names)
        if other is None:
            return None, f'no row in {_named(joined["data"])}'
        names[label] = other
    return names, None


def _named(source):
    return ' + '.join(source) if isinstance(source, list) else source


def cite(names, formula, spec):
    """Data file, formula and page of a compared value."""
    joined = [names[n] for n in spec.get('join', {}) if re.search(rf'\b{re.escape(n)}\.', formula)]
    row = joined[0] if joined else names
    origin = row.get('_file') or (spec['data'] if isinstance(spec.get('data'), str) else '')
    page = str(row.get('page') or row.get('cite') or '')
    source = str(row.get('source') or '')
    return ', '.join(filter(None, ('vendors' + origin if origin.startswith('/') else f'data/{origin}' if origin.endswith('.csv') else origin, formula, ' '.join(filter(None, (source, page))))))


def pattern(name, entries):
    """The entry of `entries` for a name, literal first, then the first wildcard that fits."""
    return name if name in entries else next((p for p in entries if fnmatch.fnmatchcase(name, p)), None)


# ---- one generator ----

def load_map(generator, maps=MAPS):
    path = Path(maps) / (generator.id + '.toml')
    if not path.is_file():
        return {}
    found = tomllib.loads(path.read_text())
    allowed = {'rows': {'designs', 'match', 'data', 'key', 'find', 'where', 'join', 'codes', 'no_code', 'same', 'values', 'sent', 'blank', 'unchecked'},
               'tables': {'designs', 'table', 'match', 'data', 'key', 'find', 'where', 'join', 'same', 'values', 'blank', 'unchecked'}}
    if set(found) - set(allowed):
        raise MapError(f'{path.name}: unknown section {sorted(set(found) - set(allowed))[0]!r}')
    for section, keys in allowed.items():
        for spec in found.get(section, []):
            if set(spec) - keys:
                raise MapError(f'{path.name}: unknown key {sorted(set(spec) - keys)[0]!r} in [[{section}]]')
            for kind in ('blank', 'unchecked'):
                if any(not str(reason).strip() for reason in spec.get(kind, {}).values()):
                    raise MapError(f'{path.name}: an entry of {kind} has no reason')
    return found


class Check:
    def __init__(self, generator, maps=MAPS, reader=None):
        self.generator, self.reader = generator, reader
        self.map = load_map(generator, maps)
        self.data = Data(generator)
        self.result = Result(generator.id)
        self.used = set()
        self.designs = {p.parent.name: p.parent for p in sorted((generator.dir / 'parametric').glob('*/*.recipe.json'))}
        self.read = self.codes()

    def codes(self):
        """{design: [(code, row, parameters)]} over the valid codes of codes.txt."""
        found = {name: [] for name in self.designs}
        if self.reader:
            for line in self.generator.codes():
                if line.valid:
                    read = self.reader(self.generator.dir, line.code)
                    if not read:
                        self.result.unread.append(line.code)
                    for design, row, sent in read:
                        found[design].append((line.code, row, sent))
        return found

    def specs(self, section, design, table=None):
        def named(source):
            return [named(s) for s in source] if isinstance(source, list) else source.replace('{design}', design)

        found = []
        for i, spec in enumerate(self.map.get(section, [])):
            if design in spec['designs'] and (table is None or spec['table'] == table):
                spec = dict(spec, **({'data': named(spec['data'])} if 'data' in spec else {}))
                if 'join' in spec:
                    spec['join'] = {label: dict(joined, data=named(joined['data'])) for label, joined in spec['join'].items()}
                found.append((i, spec))
        return found

    def add(self, design, where, name, have, want, source=''):
        self.result.findings.append(Finding(self.generator.id, design, where, name, text(have), text(want), source))

    def compare(self, design, where, name, have, formula, names, spec):
        blank = pattern(name, spec.get('blank', {}))
        try:
            want = evaluate(formula, names, self.data.functions)
        except MapError as error:
            if blank is None:
                raise MapError(f'{self.generator.id} {design}, {where}, {name}: {error}') from None
            want = ''
        if want == '' and blank is not None:
            return
        self.result.compared += 1
        if not agree(newest(have), want):
            self.add(design, where, name, newest(have), want if want != '' else 'blank', cite(names, formula, spec))

    def rows(self, design):
        _, rows = recipe_rows(self.designs[design])
        self.result.rows += len(rows)
        columns = list(next(iter(rows.values()))) if rows else []
        sent = [set(parameters) for _, _, parameters in self.read[design]]
        always = set.intersection(*sent) if sent else set()
        specs = self.specs('rows', design)
        missing, reasons, resolved = {}, {}, {}
        for row, values in rows.items():
            fits = []
            for index, spec in specs:
                found = re.fullmatch(spec.get('match', '.*'), row, re.S)
                if found:
                    fits.append((index, spec, {**found.groupdict(), 'row': row}))
            done = set()
            for index, spec, names in fits:
                names, gap = resolve(self.data, spec, names, names)
                if gap:
                    self.add(design, f'row {row}', '(row)', row, gap)
                    done |= set(columns)
                    continue
                resolved.setdefault(row, []).append((spec, names))
                sent_values = spec.get('sent', {}).get('values', {})
                for column in columns:
                    name = column.removeprefix('param:')
                    if name in sent_values:
                        if name not in always:
                            raise MapError(f'{self.generator.id} {design}: the reader does not always send {name!r}, so its row value '
                                           'reaches a part: map it under values')
                        done.add(column)        # a start value: what is sent is compared below
                    elif (entry := pattern(name, spec.get('values', {}))) is not None:
                        self.used.add(('rows', index, 'values', entry))
                        self.compare(design, f'row {row}', name, values[column], spec['values'][entry], names, spec)
                        done.add(column)
                    elif (entry := pattern(name, spec.get('unchecked', {}))) is not None:
                        self.used.add(('rows', index, 'unchecked', entry))
                        reasons[entry] = spec['unchecked'][entry]
                        done.add(column)
                    elif spec.get('same') and name in names and column != name:
                        self.compare(design, f'row {row}', name, values[column], name, names, spec)
                        done.add(column)
            for column in columns:
                if column not in done:
                    missing[column.removeprefix('param:')] = missing.get(column.removeprefix('param:'), 0) + 1
        self.sent(design, resolved)
        if switches := [name for name in missing if name.startswith('suppress:')]:
            self.result.switches.append((design, len(switches)))
        for name, count in missing.items():
            if name in switches:
                continue
            (self.result.start.append((design, name)) if name in always else self.result.unmapped.append((design, 'rows', name, count)))
        self.result.unchecked += [(design, 'rows', name, reason) for name, reason in reasons.items()]
        if self.reader:
            built = {row for _, row, _ in self.read[design]}
            self.result.unbuilt += [(design, row, *self.offer(design, row, resolved.get(row, []))) for row in rows if row not in built]
            for row, found in resolved.items():
                if row in built and any('no_code' in spec for spec, _ in found):
                    raise MapError(f'{self.generator.id} {design}: the map says no code builds row {row}, and codes.txt has one')
            for code, row, _ in self.read[design]:
                if row not in rows:
                    self.add(design, f'code {code}', '(row)', row, 'no such configuration row')

    def sent(self, design, resolved):
        """Compare what the code reader sends with the data of the ordered code, for the names of [rows.sent]: their row values are
        start values that never reach a part, so the row says nothing about them. `code` is a pattern whose groups name the data row."""
        for code, row, parameters in self.read[design]:
            for spec, names in resolved.get(row, []):
                if 'sent' not in spec:
                    continue
                wanted = spec['sent']
                found = re.match(wanted['code'], code)
                if not found:
                    raise MapError(f'{self.generator.id} {design}: the pattern of [rows.sent] does not read {code}')
                groups = {**found.groupdict(), 'row': row}
                ordered = {**spec, 'find': wanted['find'], 'join': wanted.get('join', {})}
                names, gap = resolve(self.data, ordered, groups, groups)
                if gap:
                    self.add(design, f'code {code}', '(row)', row, gap)
                    continue
                for name, formula in wanted['values'].items():
                    self.compare(design, f'code {code}', name, parameters[name], formula, names, ordered)

    def offer(self, design, row, resolved):
        """-> (a code the generator reads as this row, or None; when none: what the reader makes of the code offered for it)."""
        other = 'no code found'
        for spec, names in resolved:
            other = spec.get('no_code', other)
            for template in spec.get('codes', []):
                for code in offers(template, names, self.data.functions):
                    read = [(d, r) for d, r, _ in self.reader(self.generator.dir, code)]
                    if read == [(design, row)]:
                        return code, ''
                    if read:
                        other = f'no code: the reader builds {code} with ' + (f'row {read[0][1]}' if read[0][0] == design else read[0][0])
        return None, other

    def derive(self, design, path, header, rows):
        """A table whose every row is, column by column, a row of one data file. -> its name, or None."""
        wanted = {tuple(row[c] for c in header) for row in rows}
        for file in sorted((self.generator.dir / 'data').glob('*.csv')):
            have = self.data.rows(file.name)
            if have and set(header) <= set(have[0]) and wanted <= {tuple(row[c] for c in header) for row in have}:
                return file.name
        return None

    def nearest(self, header, rows):
        """The data file with this table's columns that holds most of its rows: what a changed cell is compared with."""
        best = None
        for file in sorted((self.generator.dir / 'data').glob('*.csv')):
            have = self.data.rows(file.name)
            if not have or not set(header) <= set(have[0]):
                continue
            keys = [row[header[0]] for row in have]
            whole = {tuple(row[c] for c in header) for row in have}
            same = sum(tuple(row[c] for c in header) in whole for row in rows)
            if len(set(keys)) == len(keys) and same * 2 >= len(rows) and (best is None or same > best[0]):
                best = same, file.name
        return best and best[1]

    def written(self, design, path, header, rows):
        """Compare a table with what the generator's own src/tables.py makes of data/ now. -> False when it makes no such table."""
        try:
            made = self.generator.module('tables').tables(design).get(path.name)
        except ModuleNotFoundError:
            made = None
        if made is None or [str(c) for c in made[0]] != header:
            return False
        made = {str(row[0]): dict(zip(header, map(str, row))) for row in made[1:]}
        for row in rows:
            label = row[header[0]]
            where = f'table {path.name} {label}'
            if label not in made:
                self.add(design, where, '(row)', label, 'no row in src/tables.py')
                continue
            for column in header:
                self.result.compared += 1
                if row[column] != made[label][column]:
                    self.add(design, where, column, row[column], made[label][column] or 'blank', 'src/tables.py')
        self.result.derived.append((design, path.name, 'src/tables.py'))
        return True

    def tables(self, design):
        for path in sorted((self.designs[design] / 'tables').glob('*.csv')):
            header, rows = read_table(path)
            specs = self.specs('tables', design, path.name)
            if not specs:
                source = self.derive(design, path, header, rows) or self.nearest(header, rows)
                if source is None and self.written(design, path, header, rows):
                    continue
                if source is None:
                    self.result.unmapped.append((design, path.name, '(table)', len(rows)))
                    continue
                self.result.derived.append((design, path.name, source))
                specs = [(None, {'data': source, 'key': '{' + header[0] + '}', 'find': '{row}', 'same': True})]
                if len({row[header[0]] for row in self.data.rows(source)}) != len(self.data.rows(source)):
                    self.result.compared += len(rows) * len(header)       # whole rows found: every cell compared
                    continue
            missing, reasons = {}, {}
            for row in rows:
                label, done = row[header[0]], set()
                where = f'table {path.name} {label}'
                for index, spec in specs:
                    if not re.fullmatch(spec.get('match', '.*'), label, re.S):
                        continue
                    names, gap = resolve(self.data, spec, {**row, 'row': label}, {'own': row, 'row': label})
                    if gap:
                        self.add(design, where, '(row)', label, gap)
                        done |= set(header)
                        continue
                    for column in header:
                        if (entry := pattern(column, spec.get('values', {}))) is not None:
                            self.used.add(('tables', index, 'values', entry))
                            self.compare(design, where, column, row[column], spec['values'][entry], names, spec)
                        elif (entry := pattern(column, spec.get('unchecked', {}))) is not None:
                            self.used.add(('tables', index, 'unchecked', entry))
                            reasons[entry] = spec['unchecked'][entry]
                        elif spec.get('same') and column in names:
                            self.compare(design, where, column, row[column], column, names, spec)
                        else:
                            continue
                        done.add(column)
                for column in header:
                    if column not in done:
                        missing[column] = missing.get(column, 0) + 1
            self.result.unmapped += [(design, path.name, name, count) for name, count in missing.items()]
            self.result.unchecked += [(design, path.name, name, reason) for name, reason in reasons.items()]

    def run(self):
        for design in self.designs:
            self.rows(design)
            self.tables(design)
        for section in ('rows', 'tables'):
            for index, spec in enumerate(self.map.get(section, [])):
                for name in set(spec['designs']) - set(self.designs):
                    raise MapError(f'{self.generator.id}: the map names a design that does not exist: {name}')
                for kind in ('values', 'unchecked'):
                    for entry in spec.get(kind, {}):
                        if (section, index, kind, entry) not in self.used:
                            raise MapError(f'{self.generator.id}: the map entry {entry!r} for {", ".join(spec["designs"])} stands for nothing')
        return self.result


def check(generator, maps=MAPS, reader=None):
    return Check(generator, maps, reader).run()


# ---- the known open differences ----

def load_allow(path=ALLOW):
    """-> {finding key: entry}. Each entry gives the generator, design, where, name, both values, the date it was opened and why."""
    entries = {}
    for entry in tomllib.loads(Path(path).read_text()).get('allow', []) if Path(path).is_file() else []:
        need = ('generator', 'design', 'where', 'name', 'design_value', 'table_value', 'since', 'reason')
        lack = [k for k in need if not str(entry.get(k, '')).strip()]
        if lack or not isinstance(entry['since'], date):
            raise MapError(f'{Path(path).name}: an entry needs {lack[0] if lack else "since = a date (YYYY-MM-DD)"}')
        key = tuple(entry[k] for k in need[:4])
        if key in entries:
            raise MapError(f'{Path(path).name}: two entries for {" ".join(key)}')
        entries[key] = entry
    return entries


def judge(findings, allow, generators):
    """-> (findings that are not allowed, allowed ones, entries no longer needed). An entry covers one exact pair of values; one for a
    generator that was not checked in this run is left alone."""
    known, open_ = [], []
    for finding in findings:
        entry = allow.get(finding.key)
        same = entry and (str(entry['design_value']), str(entry['table_value'])) == (finding.design_value, finding.table_value)
        (known if same else open_).append(finding)
    needed = {finding.key for finding in known}
    return open_, known, [entry for key, entry in allow.items() if key not in needed and entry['generator'] in generators]


def design_value_at(root, ref, folder, finding):
    """The value a release's own files hold at the place of a finding, or None when it has no such place."""
    def show(path):
        got = subprocess.run(['git', '-C', str(root), 'show', f'{ref}:{path}'], capture_output=True, text=True)
        return got.stdout if got.returncode == 0 else None

    base = f'{Path(folder).as_posix()}/parametric/{finding.design}'
    kind, _, rest = finding.where.partition(' ')
    if kind == 'table':
        name, _, key = rest.partition(' ')
        found = show(f'{base}/tables/{name}')
        rows = list(csv.reader(found.splitlines())) if found else []
        row = next((dict(zip(rows[0], r)) for r in rows[1:] if r and r[0] == key), None)
        return None if row is None else key if finding.name == '(row)' else row.get(finding.name)
    names = subprocess.run(['git', '-C', str(root), 'ls-tree', '--name-only', ref, base + '/'], capture_output=True, text=True).stdout.split('\n')
    recipe = next((n for n in names if n.endswith('.recipe.json')), None)
    if kind != 'row' or recipe is None:
        return None
    values = rows_of(json.loads(show(recipe))['commands'])[1].get(rest)
    if values is None or finding.name == '(row)':
        return None if values is None else rest
    found = values.get('param:' + finding.name, values.get(finding.name))
    return None if found is None else text(newest(found))

"""Offline package-limit audit; does not build or certify geometry.

Run from the repository root with python3 followed by this file's path.
"""
import ast
import csv
import json
from pathlib import Path
import re
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[5]
GEN = Path(__file__).resolve().parents[1]


# SolidCraft expression units and Rhai keywords cannot be user identifiers.
UNIT_NAMES = {'m', 'mm', 'cm', 'km', 'in', 'ft', 'deg', 'rad', 'kg', 'g', 's'}
RESERVED = set("thread fn let const import export private static shared go spawn sync async await yield package super module default void null case public protected new use with is var match goto exit print debug eval".split())


def reader_errors(source):
    """Check mutating string calls and declaration/map-key identifiers."""
    # Ignore comments and strings so refusal prose cannot look like code.
    code = re.sub(r'//[^\n]*|"(?:\\.|[^"\\])*"', lambda m: ' ' * len(m[0]), source)
    errors = []
    for match in re.finditer(r'\b(?:let|const|fn)\s+(\w+)|\b(\w+)\s*:(?!=)', code):
        name = match[1] or match[2]
        if name in RESERVED:
            errors.append(f'reserved identifier {name}')
    for match in re.finditer(r'\.(trim|make_upper|make_lower|pad|truncate)\s*\(', code):
        # A mutator must be a standalone statement on a variable. Its return
        # value is unit, so using it in a chain or assignment loses the text.
        start = max(code.rfind(';', 0, match.start()), code.rfind('\n', 0, match.start()))+1
        prefix = code[start:match.start()].strip()
        end = code.find(')', match.end())
        suffix = code[end+1:].lstrip() if end >= 0 else ''
        if not re.fullmatch(r'[A-Za-z_]\w*', prefix) or not suffix.startswith(';'):
            errors.append(f'{match[1]} must be a standalone variable mutation')
    return errors


def check_import_errors(source):
    """Require the measurement helper at module scope, as CI loads it there."""
    try:
        module = ast.parse(source)
    except SyntaxError as error:
        return [f'check module syntax error on line {error.lineno}']
    for node in module.body:
        if (isinstance(node, ast.ImportFrom) and node.level == 0
                and node.module == 'runtime.check'
                and any(alias.name == 'run_measure' and alias.asname in (None, 'run_measure')
                        for alias in node.names)):
            return []
    return ['check module must import run_measure from runtime.check at top level']


def configuration_expressions(command):
    """Collect numeric expressions in nested configuration rules.

    Text parameters and suppression flags are not numeric expressions.
    """
    kind, values = command['command'], command['params']
    if kind == 'config.rule':
        def walk(node):
            if isinstance(node, dict):
                if 'expression' in node:
                    yield node['expression']
                for key, value in node.items():
                    if key != 'expression':
                        yield from walk(value)
            elif isinstance(node, list):
                for value in node:
                    yield from walk(value)
        yield from walk(values['rules'])


def expression_errors(expression, parameters):
    """Report undeclared names, including those nested in rule conditions."""
    code = re.sub(r'(?<![A-Za-z_])(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?', ' ', str(expression))
    names = set(re.findall(r'\b[A-Za-z_]\w*\b', code))
    unknown = names - parameters - {'mm', 'deg', 'pi', 'sin', 'cos', 'tan', 'sqrt', 'abs', 'min', 'max'}
    return [f'undeclared expression names {sorted(unknown)}'] if unknown else []


def audit(generator=GEN):
    from runtime.rhai_depth import depths
    import importlib.util
    spec = importlib.util.spec_from_file_location("cg_reader_depth", generator / "src/reader_depth.py")
    guard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)

    failures = []
    # The published package includes source and data as well as designs.
    for path in sorted(generator.rglob('*')):
        if path.is_file() and '__pycache__' not in path.parts and path.stat().st_size >= 200*1024:
            failures.append(f'{path.relative_to(generator)}: {path.stat().st_size} bytes exceeds file limit')
    manifest = tomllib.loads((generator / 'generator.toml').read_text())
    for entry, target in manifest['entry'].items():
        module = target.split(':')[0]
        if not (generator / 'src' / (module + '.py')).is_file():
            failures.append(f'entry {entry}: missing module {module}')
        elif entry == 'check':
            failures.extend(check_import_errors(
                (generator / 'src' / (module + '.py')).read_text()))
    for package in sorted((generator / 'parametric').iterdir()):
        if not package.is_dir():
            continue
        reader = (package / 'generator.rhai').read_text()
        failures.extend(f'{package.name}: {error}' for error in reader_errors(reader))
        for name, depth, _ in guard.budgets(reader):
            if depth > 10:
                failures.append(f"{package.name} {name}: conservative depth {depth} exceeds 10")
        metadata = tomllib.loads((package / 'generator.toml').read_text())
        for name, row in metadata.get('rows', {}).items():
            if row.get('status') not in {'verified', 'needs_review', 'not_modelled'}:
                failures.append(f'{package.name}: invalid design row status for {name}')
        for name, param in metadata.get('parameters', {}).items():
            if param.get('type') not in {'choice', 'map', 'int', 'decimal', 'text'}:
                failures.append(f'{package.name}: unsupported parameter type for {name}')
        for table in (package / 'tables').glob('*.csv'):
            if not re.fullmatch(r'[A-Za-z0-9_]+', table.stem):
                failures.append(f'{package.name}: invalid table name {table.stem}')
            with table.open(newline='') as stream:
                if any(len(cell) > 512 for row in csv.reader(stream) for cell in row):
                    failures.append(f'{package.name}: oversized table cell in {table.name}')
        for line, depth, inside in depths(reader):
            limit = 14 if inside else 12
            if depth > limit:
                failures.append(f'{package.name} reader line {line}: depth {depth} exceeds {limit}')
        commands = json.loads((package / (package.name + '.recipe.json')).read_text())['commands']
        parameters = {c['params']['name'] for c in commands if c['command'] == 'parameters.add'}
        rows = {c['params']['name'] for c in commands if c['command'] == 'config.row'}
        features = {c['params']['name'] for c in commands if 'name' in c['params']}
        for name in sorted(parameters & UNIT_NAMES):
            failures.append(f'{package.name}: parameter name is a unit: {name}')
        if len(parameters) > 64:
            failures.append(f'{package.name}: {len(parameters)} parameters exceeds 64')
        for command in commands:
            kind, values = command['command'], command['params']
            if kind == 'config.activate' and values.get('name', values.get('row')) not in rows:
                failures.append(f'{package.name}: activation names no row')
            if kind == 'config.column':
                target = values.get('target', values.get('name', ''))
                prefix, _, name = target.partition(':')
                if name not in (parameters if prefix == 'param' else features):
                    failures.append(f'{package.name}: unknown column target {target}')
            if kind == 'config.row':
                for key in values['values']:
                    prefix, target = key.split(':', 1)
                    if target not in (parameters if prefix == 'param' else features):
                        failures.append(f'{package.name}: unknown configuration target {key}')
            if kind == 'config.rule':
                def condition_errors(condition):
                    if condition['type'] == 'parameter' and condition['parameter'] not in parameters:
                        failures.append(f'{package.name}: rule names undeclared parameter {condition["parameter"]}')
                    for child in condition.get('conditions', []):
                        condition_errors(child)
                    if 'condition' in condition:
                        condition_errors(condition['condition'])
                for rule in values['rules']:
                    condition_errors(rule['condition'])
                    effect = rule['effect']
                    if effect['type'] == 'drive_suppression' and effect['feature'] not in features:
                        failures.append(f'{package.name}: rule names missing feature {effect["feature"]}')
            expressions = list(configuration_expressions(command))
            if kind == 'parameters.add' and values.get('unit') != 'text':
                expressions.append(values['expression'])
            if kind.startswith('solid.'):
                for key in ('length', 'width', 'height', 'diameter', 'radius', 'corner', 'base'):
                    value = values.get(key, [])
                    expressions.extend(value if isinstance(value, list) else [value])
            for expression in expressions:
                failures.extend(f'{package.name}: {error}'
                                for error in expression_errors(expression, parameters))
    return failures


if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))
    errors = audit()
    for error in errors:
        print(error)
    print(f'Package audit: {len(errors)} failures')
    raise SystemExit(bool(errors))

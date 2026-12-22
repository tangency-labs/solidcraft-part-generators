"""Offline QE package limits; does not establish SolidCraft build correctness."""
import ast
import csv
import json
import re
import tomllib
from pathlib import Path

from .reader_depth import violations

ROOT = Path(__file__).resolve().parents[1]
IDENTIFIER = re.compile(r'\b[A-Za-z_][A-Za-z_0-9]*\b')
# QE expressions use arithmetic only: do not silently whitelist function names.


RESERVED = frozenset("thread fn let const import export private static shared go spawn sync async await yield package super module default void null case public protected new use with is var match goto exit print debug eval".split())
UNIT_NAMES = frozenset("m mm cm km in ft yd deg rad".split())
PARAMETER_TYPES = frozenset(('choice', 'map', 'int', 'decimal', 'text'))


def reader_errors(source):
    # Remove comments and strings before looking for declarations or calls.
    code = re.sub(r'//[^\n]*|"(?:\\.|[^"\\])*"', ' ', source)
    errors = []
    for name in re.findall(r'\b(?:let|const)\s+(\w+)|\b(\w+)\s*:', code):
        token = next(item for item in name if item)
        if token in RESERVED:
            errors.append(f'reserved identifier {token}')
    # In-place methods produce no usable chained return value.
    pattern = r'\.\s*(trim|make_upper|pad|truncate)\s*\('
    for match in re.finditer(pattern, code):
        depth = 1
        index = match.end()
        while index < len(code) and depth:
            if code[index] == '(':
                depth += 1
            elif code[index] == ')':
                depth -= 1
            index += 1
        if depth == 0 and code[index:].lstrip().startswith('.'):
            errors.append(f'in-place string method in chain: {match.group(1)}')
    return errors


def check_entry_errors(source):
    """The host discovers measurement support from a direct module import.

    An import hidden in a function or conditional does not satisfy that
    contract. Aliasing run_measure also leaves the expected name unavailable.
    Parse without executing the checker or importing optional proof packages.
    """
    try:
        module = ast.parse(source)
    except SyntaxError:
        return ['check entry: invalid Python syntax']
    for node in module.body:
        if isinstance(node, ast.ImportFrom) and node.level == 0:
            if node.module == 'runtime.check' and any(
                    item.name == 'run_measure' and item.asname in (None, 'run_measure')
                    for item in node.names):
                return []
    return ['check entry: missing top-level run_measure import from runtime.check']


def manifest_errors(manifest):
    return [f'unsupported parameter type {name}: {definition.get("type")}'
            for name, definition in manifest.get('parameters', {}).items()
            if definition.get('type') not in PARAMETER_TYPES]


def expression_errors(value, names):
    if not isinstance(value, str):
        return []
    # A unit straight after a number, as in (1 mm), is not a parameter.
    value = re.sub(r'(?<=\d)\s+mm\b', '', value)
    # The one conditional form there is: a shape revision (docs/designs.md).
    value = value.replace('if(ge(shape_revision, ', 'shape_revision*(')
    return sorted(set(IDENTIFIER.findall(value)) - names)


def recipe_errors(commands):
    errors = []
    declarations = [c['params']['name'] for c in commands
                    if c['command'] == 'parameters.add']
    names = set(declarations)
    for name in sorted(names & (RESERVED | UNIT_NAMES)):
        errors.append(f'forbidden parameter name {name}')
    if len(declarations) > 64:
        errors.append('more than 64 parameters')
    if len(names) != len(declarations):
        errors.append('duplicate parameter declaration')
    rows = {c['params']['name'] for c in commands if c['command'] == 'config.row'}
    features = {c['params']['name'] for c in commands
                if c['command'].startswith('solid.') and 'name' in c['params']}
    expression_keys = {'expression', 'length', 'width', 'height', 'diameter',
                       'radius', 'corner', 'base', 'points'}

    def check_expression(value, where):
        if isinstance(value, list):
            for item in value:
                check_expression(item, where)
        else:
            for name in expression_errors(value, names):
                errors.append(f'{where}: undeclared parameter {name}')

    for c in commands:
        kind, params = c['command'], c['params']
        if kind == 'parameters.add' and params.get('unit') == 'text':
            continue
        for key in expression_keys & params.keys():
            check_expression(params[key], kind)
        if kind == 'config.configure':
            for name in params.get('params', []):
                if name not in names:
                    errors.append(f'{kind}: unknown parameter {name}')
            for name in params.get('features', []):
                if name not in features:
                    errors.append(f'{kind}: unknown feature {name}')
        if kind == 'config.row':
            for target, value in params['values'].items():
                prefix, name = target.split(':', 1)
                allowed = names if prefix == 'param' else features
                if name not in allowed:
                    errors.append(f'{kind}: unknown target {target}')
                if prefix == 'param':
                    check_expression(value, kind)
        if kind == 'config.activate' and params.get('name') not in rows:
            errors.append(f'{kind}: unknown row {params.get("name")}')
        if kind == 'config.column':
            target = params.get('parameter', params.get('name'))
            if target not in names:
                errors.append(f'{kind}: unknown parameter {target}')
        if kind == 'config.rule':
            for rule in params['rules']:
                condition, effect = rule['condition'], rule['effect']
                while condition.get('type') == 'not':
                    condition = condition['condition']
                if condition.get('parameter') not in names:
                    errors.append(f'{kind}: unknown condition parameter')
                check_expression(condition.get('expression'), kind)
                if effect.get('feature') not in features:
                    errors.append(f'{kind}: unknown effect feature')
    return errors


def audit(root=ROOT):
    errors = []
    for path in sorted(root.rglob('*')):
        # Four-block recipes include independent top, side and end cap ports.
        if path.is_file() and path.stat().st_size >= 240*1024:
            errors.append(f'{path.relative_to(root)}: file must be under 240 KiB')
        if path.suffix == '.csv' and path.parent.name == 'tables':
            if not re.fullmatch(r'[A-Za-z0-9_]+', path.stem):
                errors.append(f'{path.relative_to(root)}: invalid table name')
            with path.open(newline='') as stream:
                for line, row in enumerate(csv.reader(stream), 1):
                    if any(len(cell) > 512 for cell in row):
                        errors.append(f'{path.relative_to(root)}:{line}: table cell exceeds 512 characters')
        if path.suffix == '.rhai':
            for error in reader_errors(path.read_text()):
                errors.append(f'{path.relative_to(root)}: {error}')
            for line, depth, budget in violations(path.read_text()):
                errors.append(f'{path.relative_to(root)}:{line}: depth {depth} > {budget}')
        if path.name.endswith('.recipe.json'):
            commands = json.loads(path.read_text())['commands']
            config_rows = {c['params']['name'] for c in commands
                           if c['command'] == 'config.row'}
            package = tomllib.loads((path.parent/'generator.toml').read_text())
            for error in manifest_errors(package):
                errors.append(f'{path.relative_to(root)}: {error}')
            for name, row in package.get('rows', {}).items():
                if row.get('status') not in ('verified', 'needs_review', 'not_modelled'):
                    errors.append(f'{path.relative_to(root)}: invalid row status {name}')
                if name not in config_rows:
                    errors.append(f'{path.relative_to(root)}: missing manifest row {name}')
            for error in recipe_errors(commands):
                errors.append(f'{path.relative_to(root)}: {error}')
    manifest = tomllib.loads((root/'generator.toml').read_text())
    for entry, target in manifest['entry'].items():
        module = target.split(':', 1)[0]
        module_path = root/'src'/f'{module}.py'
        if not module_path.is_file():
            errors.append(f'entry {entry}: missing module {module}')
        elif entry == 'check':
            errors.extend(check_entry_errors(module_path.read_text()))
    return errors


if __name__ == '__main__':
    failures = audit()
    print('\n'.join(failures) if failures else 'QE package limits: PASS')
    raise SystemExit(bool(failures))

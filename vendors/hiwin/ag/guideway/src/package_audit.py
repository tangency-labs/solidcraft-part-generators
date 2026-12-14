"""Offline package limits; does not build or validate an inserted model."""
import ast
import csv
import json
import re
import tomllib
from pathlib import Path

from runtime.rhai_depth import _strip, depths

BASE = Path(__file__).resolve().parents[1]
RESERVED = set('thread fn let const import export private static shared go spawn sync async await yield package super module default void null case public protected new use with is var match goto exit print debug eval'.split())
UNITS = {'m', 'mm', 'cm', 'in', 'ft', 'deg', 'rad', 'kg', 'g', 's'}


def reader_depths(source):
    """Conservative bracket/operator estimate including map and block nesting.

    The shared estimator counts calls, method arguments, arrays and binary
    chains. Add open braces (except the enclosing function body) so nested
    maps and if/else blocks cannot evade the stricter AG gate. Native parsing
    in CI remains authoritative.
    """
    braces = {}
    nesting = 0
    for number, line in enumerate(_strip(source).splitlines(), 1):
        peak = nesting
        for char in line:
            nesting += (char == '{') - (char == '}')
            peak = max(peak, nesting)
        braces[number] = peak
    return [(line, depth + max(0, braces[line] - int(inside)), inside)
            for line, depth, inside in depths(source)]


def audit(base=BASE):
    """Return actionable errors for the AG package's static host constraints."""
    errors = []
    for path in sorted(base.rglob('*')):
        if not path.is_file() or '__pycache__' in path.parts:
            continue
        relative = path.relative_to(base)
        # the SolidCraft package is the design folders under parametric/; preview.png, shots/ and PROOF pages are not in it
        if relative.parts[0] == 'parametric' and path.stat().st_size >= 200 * 1024:
            errors.append(f'{relative}: file must be under 200 KiB')
        if path.name == 'generator.toml' and path.parent != base:
            design = tomllib.loads(path.read_text())
            for name, spec in design.get('parameters', {}).items():
                if spec.get('type') not in {'choice', 'map', 'int', 'decimal', 'text'}:
                    errors.append(f'{relative}: invalid parameter type for {name}')
        if path.suffix == '.rhai':
            source = _strip(path.read_text())
            # Declarations and literal map keys must be legal Rhai names.
            names = re.findall(r'\b(?:let|const|fn)\s+([A-Za-z_][A-Za-z_0-9]*)', source)
            names += re.findall(r'(?:#\{|,)\s*([A-Za-z_][A-Za-z_0-9]*)\s*:', source)
            for name in names:
                if name in RESERVED:
                    errors.append(f'{relative}: reserved Rhai identifier {name}')
            for number, line in enumerate(source.splitlines(), 1):
                if re.search(r'\b(?:for|while|loop)\b', line) and not re.match(
                        r'\s*(?:for|while|loop)\b', line):
                    errors.append(f'{relative}:{number}: loop must start a line')
            for table in re.findall(r'table\("([^"\n]+)"', source):
                if not re.fullmatch(r'[A-Za-z0-9_]+', table):
                    errors.append(f'{relative}: invalid table name {table}')
            if re.search(r'\.(trim|make_upper|pad|truncate)\([^)]*\)\s*\.', source):
                errors.append(f'{relative}: in-place string method in chain')
            for line, depth, inside in reader_depths(path.read_text()):
                limit = 14 if inside else 12
                if depth > limit:
                    errors.append(f'{relative}:{line}: depth {depth} exceeds {limit}')
        if path.suffix == '.csv':
            with path.open(newline='') as stream:
                for line, cells in enumerate(csv.reader(stream), 1):
                    if any(len(cell) > 512 for cell in cells):
                        errors.append(f'{relative}:{line}: cell exceeds 512 characters')
    manifest = tomllib.loads((base / 'generator.toml').read_text())
    for name, entry in manifest['entry'].items():
        module = entry.split(':')[0]
        if not (base / 'src' / (module + '.py')).is_file():
            errors.append(f'entry {name}: missing module {module}')
    check_module = manifest['entry']['check'].split(':')[0]
    check_path = base / 'src' / (check_module + '.py')
    if check_path.is_file():
        tree = ast.parse(check_path.read_text())
        if not any(isinstance(node, ast.ImportFrom)
                   and node.module == 'runtime.check'
                   and any(alias.name == 'run_measure' for alias in node.names)
                   for node in tree.body):
            errors.append('entry check: top-level run_measure import missing')
    for recipe in sorted(base.glob('parametric/*/*.recipe.json')):
        commands = json.loads(recipe.read_text())['commands']
        parameters = {c['params']['name']: c['params'] for c in commands
                      if c['command'] == 'parameters.add'}
        rows = {c['params']['name'] for c in commands if c['command'] == 'config.row'}
        if len(parameters) > 64:
            errors.append(f'{recipe.name}: {len(parameters)} parameters exceeds 64')
        for name in parameters:
            if name in RESERVED:
                errors.append(f'{recipe.name}: parameter {name} is a reserved word')
            if name in UNITS:
                errors.append(f'{recipe.name}: parameter {name} is a unit name')
        # The AG recipe uses arithmetic expressions, with text confined to
        # explicitly declared text parameters. Inspect expression-bearing fields
        # only: names and body references are not parameter expressions.
        def expression(value):
            if isinstance(value, (list, dict)):
                for item in (value.values() if isinstance(value, dict) else value):
                    expression(item)
            elif isinstance(value, str):
                for identifier in re.findall(r'[A-Za-z_][A-Za-z_0-9]*', value):
                    if identifier not in parameters and identifier not in UNITS:
                        errors.append(f'{recipe.name}: undeclared expression name {identifier}')
        for command in commands:
            kind, params = command['command'], command['params']
            if kind == 'parameters.add' and params.get('unit') != 'text':
                expression(params['expression'])
            if kind.startswith('sketch.'):
                for key in ('points', 'center', 'diameter', 'radius'):
                    if key in params:
                        expression(params[key])
            if kind == 'sketch.create' and isinstance(params.get('plane'), dict):
                expression(params['plane']['origin'])
            if kind == 'sketch.point':
                expression(params['point'])
            if kind == 'solid.box':
                for key in ('length', 'width', 'height', 'corner'):
                    expression(params[key])
            if kind == 'solid.pattern.rectangular':
                expression(params['count1'])
            if kind == 'solid.cylinder':
                for key in ('diameter', 'height', 'base'):
                    expression(params[key])
            if kind == 'solid.extrude':
                expression(params['distance'])
            if kind == 'config.activate' and params['row'] not in rows:
                errors.append(f'{recipe.name}: unknown active row {params["row"]}')
            if kind == 'config.configure':
                for target in params.get('params', []):
                    if target not in parameters:
                        errors.append(f'{recipe.name}: unknown configured parameter {target}')
            if kind == 'config.column':
                target = params.get('parameter', params.get('target', params.get('name', '')))
                target = target.removeprefix('param:')
                if target not in parameters:
                    errors.append(f'{recipe.name}: unknown column target {target}')
            if kind == 'config.row':
                for target, value in params['values'].items():
                    if target.startswith('param:'):
                        name = target.removeprefix('param:')
                        if name not in parameters:
                            errors.append(f'{recipe.name}: unknown row parameter {name}')
                        elif parameters[name].get('unit') != 'text':
                            expression(value)
    return errors


if __name__ == '__main__':
    issues = audit()
    print('\n'.join(issues) if issues else 'AG package limits: PASS')
    raise SystemExit(bool(issues))

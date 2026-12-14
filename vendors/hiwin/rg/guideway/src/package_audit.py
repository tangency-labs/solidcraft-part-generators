"""Offline package limits; run with python3 -m vendors.hiwin.rg.guideway.src.package_audit."""
import ast
import csv
import json
from pathlib import Path
import re
import tomllib

from .reader_depth import budgets

UNIT_NAMES = {'m', 'mm', 'cm', 'in', 'ft', 'deg', 'rad'}
RESERVED_NAMES = set((
    'thread fn let const import export private static shared go spawn sync async '
    'await yield package super module default void null case public protected new '
    'use with is var match goto exit print debug eval'
).split())

ROOT = Path(__file__).resolve().parents[1]
EXPRESSION_KEYS = {
    'expression', 'length', 'width', 'height', 'diameter', 'depth', 'corner',
    'base', 'point', 'origin', 'plane', 'spacing1', 'spacing2', 'count1',
    'count2', 'cb_diameter', 'cb_depth',
}


def expression_tokens(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from expression_tokens(item)
    elif isinstance(value, list):
        for item in value:
            yield from expression_tokens(item)
    elif isinstance(value, str):
        yield from re.findall(r'\b[A-Za-z_]\w*\b', value)


def package_metadata_errors(root):
    """Validate parser limits that do not require a geometry build."""
    errors = []
    for manifest in sorted(root.glob('parametric/*/generator.toml')):
        data = tomllib.loads(manifest.read_text())
        prefix = str(manifest.relative_to(root))
        for name, spec in data.get('parameters', {}).items():
            if spec.get('type') not in {'choice', 'map', 'int', 'decimal', 'text'}:
                errors.append(f'{prefix}: unsupported parameter type for {name}')
        for name, row in data.get('rows', {}).items():
            if row.get('status') not in {'verified', 'needs_review', 'not_modelled'}:
                errors.append(f'{prefix}: unsupported row status for {name}')
        for table in sorted((manifest.parent/'tables').glob('*.csv')):
            if not re.fullmatch(r'[A-Za-z0-9_]+', table.stem):
                errors.append(f'{table.relative_to(root)}: table name is not plain')
            with table.open(newline='', encoding='utf-8') as stream:
                for line, row in enumerate(csv.reader(stream), 1):
                    if any(len(cell) > 512 for cell in row):
                        errors.append(f'{table.relative_to(root)}:{line}: cell exceeds 512 characters')
        reader = manifest.parent/'generator.rhai'
        errors.extend(f'{reader.relative_to(root)}: {error}'
                      for error in reader_syntax_errors(reader.read_text()))
        if chained_string_mutations(reader.read_text()):
            errors.append(f'{reader.relative_to(root)}: in-place string method used in a chain')
    return errors


def reader_syntax_errors(source):
    """Check names and loop layout after masking strings and comments.

    Preserve line breaks so a comment cannot conceal a loop on the same line.
    Map keys are checked separately from declarations; member access is legal.
    """
    code = re.sub(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/',
                  lambda m: re.sub(r'[^\n]', ' ', m.group()), source, flags=re.S)
    errors = []
    declarations = re.findall(r'\b(?:let|const|fn|for)\s+([A-Za-z_]\w*)', code)
    keys = re.findall(r'(?:#\{|,)\s*([A-Za-z_]\w*)\s*:', code)
    arguments = []
    for match in re.finditer(r'\bfn\s+[A-Za-z_]\w*\s*\(([^)]*)\)', code):
        arguments.extend(re.findall(r'[A-Za-z_]\w*', match.group(1)))
    for name in sorted(set(declarations + keys + arguments) & RESERVED_NAMES):
        errors.append('reserved Rhai name '+name)
    errors.extend(map_expression_errors(code))
    for line, text in enumerate(code.splitlines(), 1):
        for loop in re.finditer(r'\b(?:for|while|loop)\b', text):
            if text[:loop.start()].strip():
                errors.append(f'line {line}: loop must start on its own line')
    return errors


def map_expression_errors(code):
    """Reject conditional expressions anywhere inside a Rhai map value.

    The caller masks comments and strings while preserving line breaks. Track
    ordinary blocks separately so nested maps and conditional blocks cannot
    accidentally close an enclosing map.
    """
    stack = []
    errors = []
    for token in re.finditer(r"#\{|[{}]|\bif\b", code):
        value = token.group()
        if value in ('#{', '{'):
            stack.append(value)
        elif value == '}':
            if stack:
                stack.pop()
        elif '#{' in stack:
            line = code.count('\n', 0, token.start()) + 1
            errors.append(f'line {line}: inline if-expression inside map literal')
    return errors


def package_file_errors(root):
    """Only the inserted SolidCraft package has the per-file size budget."""
    return [f'{path.relative_to(root)}: file exceeds package limit'
            for path in sorted((root/'parametric').rglob('*'))
            if path.is_file() and path.stat().st_size >= 200*1024]


def chained_string_mutations(source):
    """Find mutations with another method on either side, including nested args.

    Match balanced parentheses rather than a flat argument regex: pad(width())
    is still a mutation. Mask literals and both Rhai comment forms first.
    """
    code = re.sub(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/',
                  lambda m: ' ' * len(m.group()), source, flags=re.S)
    mutations = []
    for match in re.finditer(r'\.(trim|make_upper|pad|truncate)\s*\(', code):
        depth = 1
        end = match.end()
        while end < len(code) and depth:
            depth += (code[end] == '(') - (code[end] == ')')
            end += 1
        # A previous call's closing parenthesis is enough to establish a chain;
        # property access on a map (f.code.trim()) is a valid standalone call.
        before = code[:match.start()].rstrip()
        after = code[end:].lstrip()
        if before.endswith(')') or (not depth and after.startswith('.')):
            mutations.append(match.group(1))
    return mutations


def parameter_name_errors(names, prefix):
    return [f'{prefix}: forbidden parameter name {name}'
            for name in sorted(set(names) & (UNIT_NAMES | RESERVED_NAMES))]


def configuration_errors(commands, prefix):
    """Check configuration references against the recipe's actual declarations."""
    parameters = {c['params']['name'] for c in commands
                  if c['command'] == 'parameters.add'}
    features = {c['params']['name'] for c in commands
                if c['command'].startswith('solid.') and 'name' in c['params']}
    errors = []
    def target_error(target):
        kind, separator, name = target.partition(':')
        known = parameters if kind == 'param' else features if kind == 'suppress' else set()
        if not separator or name not in known:
            errors.append(f'{prefix}: unknown configuration target {target}')
    for command in commands:
        params = command['params']
        if command['command'] == 'config.configure':
            for name in params.get('params', []):
                target_error('param:'+name)
            for name in params.get('features', []):
                target_error('suppress:'+name)
        elif command['command'] == 'config.column':
            target_error(params.get('target', ''))
        elif command['command'] == 'config.row':
            for target, value in params.get('values', {}).items():
                target_error(target)
                if target.startswith('param:') and value == '':
                    errors.append(f'{prefix}: empty parameter value for {target}; use NONE')
    return errors


def entry_errors(root):
    """Require real entry modules and an unconditional measurement import."""
    entry = tomllib.loads((root/'generator.toml').read_text())['entry']
    errors = []
    for key, value in entry.items():
        if not isinstance(value, str):
            continue
        module = value.split(':')[0]
        path = root/'src'/(module.replace('.', '/')+'.py')
        if not path.is_file():
            errors.append('Missing entry '+value)
            continue
        if key == 'check':
            tree = ast.parse(path.read_text())
            imported = any(
                isinstance(node, ast.ImportFrom) and node.module == 'runtime.check'
                and any(alias.name == 'run_measure' and alias.asname in (None, 'run_measure')
                        for alias in node.names)
                for node in tree.body)
            if not imported:
                errors.append('Check entry must import run_measure from runtime.check at top level')
    return errors


def audit(root=ROOT):
    """Return failures without running SolidCraft or importing PDF packages."""
    errors = package_metadata_errors(root)
    errors.extend(package_file_errors(root))
    for path in sorted(root.glob('parametric/*/*.recipe.json')):
        commands = json.loads(path.read_text())['commands']
        declared = {c['params']['name'] for c in commands
                    if c['command'] == 'parameters.add'}
        rows = {c['params']['name'] for c in commands
                if c['command'] == 'config.row'}
        prefix = str(path.relative_to(root))
        errors.extend(parameter_name_errors(declared, prefix))
        errors.extend(configuration_errors(commands, prefix))
        if len(declared) > 64:
            errors.append(f'{prefix}: parameter count {len(declared)} exceeds 64')
        for command in commands:
            params = command['params']
            for key, value in params.items():
                if key in EXPRESSION_KEYS:
                    for token in expression_tokens(value):
                        if token not in declared and token not in {'mm', 'deg', 'X', 'Y', 'Z'}:
                            errors.append(f'{prefix}: undeclared {token}')
            if command['command'] == 'config.activate':
                if params.get('row', params.get('name')) not in rows:
                    errors.append(f'{prefix}: unknown activated row')
        reader = path.parent/'generator.rhai'
        for name, actual, limit in budgets(reader.read_text()):
            if actual > limit:
                errors.append(f'{reader.relative_to(root)}: {name} depth {actual} exceeds {limit}')
    errors.extend(entry_errors(root))
    return errors


if __name__ == '__main__':
    failures = audit()
    print('\n'.join(failures) if failures else 'Package audit passed')
    raise SystemExit(bool(failures))

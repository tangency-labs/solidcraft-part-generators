"""Offline package limits; run with python3 -m vendors.hiwin.rg.guideway.src.package_audit."""
import json
from pathlib import Path
import re
import tomllib

from .reader_depth import budgets

ROOT = Path(__file__).resolve().parents[1]
EXPRESSION_KEYS = {
    'expression', 'length', 'width', 'height', 'diameter', 'depth', 'corner',
    'base', 'point', 'origin', 'plane', 'spacing1', 'spacing2', 'count1',
    'count2', 'cb_diameter', 'cb_depth',
}


def expression_tokens(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in EXPRESSION_KEYS:
                yield from expression_tokens(item)
    elif isinstance(value, list):
        for item in value:
            yield from expression_tokens(item)
    elif isinstance(value, str):
        yield from re.findall(r'\b[A-Za-z_]\w*\b', value)


def audit(root=ROOT):
    """Return failures without running SolidCraft or importing PDF packages."""
    errors = []
    for path in sorted(root.rglob('*')):
        if (path.is_file() and '__pycache__' not in path.parts
                and path.stat().st_size >= 200*1024):
            errors.append(f'{path.relative_to(root)}: file exceeds package limit')
    for path in sorted(root.glob('parametric/*/*.recipe.json')):
        commands = json.loads(path.read_text())['commands']
        declared = {c['params']['name'] for c in commands
                    if c['command'] == 'parameters.add'}
        rows = {c['params']['name'] for c in commands
                if c['command'] == 'config.row'}
        prefix = str(path.relative_to(root))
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
            if command['command'] == 'config.column':
                target = params.get('target', '').removeprefix('param:')
                if target not in declared:
                    errors.append(f'{prefix}: unknown column target {target}')
        reader = path.parent/'generator.rhai'
        for name, actual, limit in budgets(reader.read_text()):
            if actual > limit:
                errors.append(f'{reader.relative_to(root)}: {name} depth {actual} exceeds {limit}')
    entry = tomllib.loads((root/'generator.toml').read_text())['entry']
    for value in entry.values():
        if isinstance(value, str):
            module = value.split(':')[0]
            if not (root/'src'/(module.replace('.', '/')+'.py')).exists():
                errors.append('Missing entry '+value)
    return errors


if __name__ == '__main__':
    failures = audit()
    print('\n'.join(failures) if failures else 'Package audit passed')
    raise SystemExit(bool(failures))

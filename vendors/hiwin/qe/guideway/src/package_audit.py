"""Offline QE package limits; does not establish SolidCraft build correctness."""
import json
import re
import tomllib
from pathlib import Path

from .reader_depth import violations

ROOT = Path(__file__).resolve().parents[1]
IDENTIFIER = re.compile(r'\b[A-Za-z_][A-Za-z_0-9]*\b')
# QE expressions use arithmetic only: do not silently whitelist function names.


def expression_errors(value, names):
    if not isinstance(value, str):
        return []
    return sorted(set(IDENTIFIER.findall(value)) - names)


def recipe_errors(commands):
    errors = []
    declarations = [c['params']['name'] for c in commands
                    if c['command'] == 'parameters.add']
    names = set(declarations)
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
        if path.is_file() and path.stat().st_size >= 200*1024:
            errors.append(f'{path.relative_to(root)}: file must be under 200 KiB')
        if path.suffix == '.rhai':
            for line, depth, budget in violations(path.read_text()):
                errors.append(f'{path.relative_to(root)}:{line}: depth {depth} > {budget}')
        if path.name.endswith('.recipe.json'):
            commands = json.loads(path.read_text())['commands']
            config_rows = {c['params']['name'] for c in commands
                           if c['command'] == 'config.row'}
            package = tomllib.loads((path.parent/'generator.toml').read_text())
            for name in package.get('rows', {}):
                if name not in config_rows:
                    errors.append(f'{path.relative_to(root)}: missing manifest row {name}')
            for error in recipe_errors(commands):
                errors.append(f'{path.relative_to(root)}: {error}')
    manifest = tomllib.loads((root/'generator.toml').read_text())
    for entry, target in manifest['entry'].items():
        module = target.split(':', 1)[0]
        if not (root/'src'/f'{module}.py').is_file():
            errors.append(f'entry {entry}: missing module {module}')
    return errors


if __name__ == '__main__':
    failures = audit()
    print('\n'.join(failures) if failures else 'QE package limits: PASS')
    raise SystemExit(bool(failures))

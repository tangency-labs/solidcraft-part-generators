"""Conservative length checks for recipe geometry; unsupported syntax is counted."""
import ast
import re

LENGTHS = {'mm', 'cm', 'm', 'in', 'ft'}
SCALARS = {'', 'none'}
SIZE_KEYS = {'length', 'width', 'height', 'depth', 'diameter', 'radius',
             'distance', 'offset', 'spacing1', 'spacing2', 'cb_diameter', 'cb_depth'}
POINT_KEYS = {'points', 'point', 'center', 'corner', 'base', 'position', 'at',
              'from', 'to', 'origin', 'start', 'end', 'through'}


class Unknown(Exception):
    """The deliberately small checker cannot judge this expression."""


class Mismatch(ValueError):
    """An addition or subtraction combines different dimensions."""


def dimension(expression, parameters):
    """Return the length exponent. Bare numeric geometry uses design units."""
    if isinstance(expression, (int, float)):
        return 1
    source = str(expression)
    source = re.sub(r'(?<=\d)\s+(mm|cm|m|in|ft)\b', r'*__length', source)
    tree = ast.parse(source, mode='eval').body

    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return 0
        if isinstance(node, ast.Name):
            if node.id == '__length':
                return 1
            value = parameters.get(node.id)
            if value is None:
                raise Unknown()
            return value
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            return visit(node.operand)
        if isinstance(node, ast.BinOp):
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Mult):
                return left + right
            if isinstance(node.op, ast.Div):
                return left - right
            if isinstance(node.op, (ast.Add, ast.Sub)):
                if left != right and (not any(isinstance(n, ast.Name) for n in ast.walk(node.left))
                                      or not any(isinstance(n, ast.Name) for n in ast.walk(node.right))):
                    raise Unknown()  # Bare additive literals depend on engine coercion.
                if left != right:
                    raise Mismatch('addition/subtraction has incompatible units')
                return left
        raise Unknown()

    # Constant-only expressions are interpreted in the design's length units, and so is one made of bare numbers
    # and unitless parameters alone ("-5*apc"): no length in it, so SolidCraft reads the result in design units.
    value = visit(tree)
    names = [n.id for n in ast.walk(tree) if isinstance(n, ast.Name)]
    return 1 if value == 0 and all(n != '__length' and parameters.get(n) == 0 for n in names) else value


def geometry_expressions(commands):
    """Yield command index, field path and length-valued geometry arguments."""
    def leaves(value, path):
        if isinstance(value, list):
            for i, item in enumerate(value):
                yield from leaves(item, f'{path}[{i}]')
        elif isinstance(value, (str, int, float)) and not isinstance(value, bool):
            yield path, value

    for index, command in enumerate(commands):
        if command['command'].startswith(('parameters.', 'config.')):
            continue
        for key, value in command.get('params', {}).items():
            if key in SIZE_KEYS or (key in POINT_KEYS and isinstance(value, list)):
                for path, expression in leaves(value, key):
                    yield index, path, expression
            if key == 'plane' and isinstance(value, dict):
                for field in ('origin', 'offset'):
                    if field in value:
                        for path, expression in leaves(value[field], f'plane.{field}'):
                            yield index, path, expression


def check(commands):
    parameters = {}
    for command in commands:
        if command['command'] == 'parameters.add':
            p = command['params']
            # SolidCraft defaults an omitted unit to length, not scalar.
            unit = p.get('unit', 'mm')
            parameters[p['name']] = 1 if unit in LENGTHS else 0 if unit in SCALARS else None
    errors, skipped, checked = [], 0, 0
    for index, field, expression in geometry_expressions(commands):
        try:
            exponent = dimension(expression, parameters)
            if exponent != 1:
                raise Mismatch(f'expected length, got length exponent {exponent}')
        except (Unknown, SyntaxError):
            skipped += 1
            continue
        except Mismatch as exc:
            errors.append((index, field, expression, str(exc)))
        checked += 1
    return errors, checked, skipped

"""The features a recipe leaves switched on for one ordering code, with their numbers worked out. No SolidCraft and no geometry.

`features(commands, reply)` takes the commands of a recipe and what the code reader answers (`configuration`, `parameters`): the defaults, then
the configuration row, then the reader's own values, as SolidCraft applies them. It returns {feature name: numbers} for `solid.*` commands.
"""
import json
import math
from pathlib import Path

NUMBERS = ('diameter', 'height', 'length', 'width', 'distance', 'bottom_diameter', 'top_diameter')
LISTS = ('base', 'corner')
FUNCTIONS = {'__builtins__': {}, 'sqrt': math.sqrt, 'cos': lambda t: math.cos(t), 'sin': lambda t: math.sin(t)}


def load(package):
    package = Path(package)
    return json.loads(next(package.glob('*.recipe.json')).read_text())['commands']


def number(expression, values):
    if isinstance(expression, (int, float)):
        return float(expression)
    return float(eval(expression, FUNCTIONS, values))


def values(commands, reply):
    out, texts = {}, {}
    row = next(c['params']['values'] for c in commands
               if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    sent = {**{k[6:]: v for k, v in row.items() if k.startswith('param:')}, **reply['parameters']}
    for command in commands:
        if command['command'] != 'parameters.add':
            continue
        p = command['params']
        given = sent.get(p['name'], p['expression'])
        if p.get('unit') == 'text':
            texts[p['name']] = str(given)
        else:
            out[p['name']] = number(given, out)
    return out, texts


def features(commands, reply):
    numbers, _ = values(commands, reply)
    row = next(c['params']['values'] for c in commands
               if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    off = {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}
    out, sketch = {}, None
    for command in commands:
        kind, p = command['command'], command['params']
        if kind == 'sketch.create':
            sketch = p['name']
            continue
        if not kind.startswith('solid.') or p['name'] in off:
            continue
        found = {'command': kind, 'axis': p.get('axis'), 'operation': p.get('operation', 'new'), 'sketch': p.get('sketch', sketch)}
        found.update({k: number(p[k], numbers) for k in NUMBERS if k in p})
        found.update({k: [number(v, numbers) for v in p[k]] for k in LISTS if k in p})
        out[p['name']] = found
    return out


def outline(commands, sketch, numbers):
    """The points of the one closed `sketch.line` of a sketch, worked out."""
    current = None
    for command in commands:
        if command['command'] == 'sketch.create':
            current = command['params']['name']
        elif command['command'] == 'sketch.line' and current == sketch:
            return [tuple(number(v, numbers) for v in point) for point in command['params']['points']]
    raise ValueError(f'no lines in {sketch}')

"""Where a recipe's threads are picked, worked out without SolidCraft.

`picks` follows a recipe to each `solid.thread`: the parameters in force there and the cylinders that are not suppressed.
A pick and `from` take numbers only, and the pick has to lie on a wall that exists at that step.
"""
import math

AXES = 'XYZ'


def value(expression, parameters):
    if not isinstance(expression, str):
        return float(expression)
    return float(eval(expression.replace(' mm', ''), {'__builtins__': {}, 'sqrt': math.sqrt}, parameters))


def cylinder(params, parameters):
    base = [value(v, parameters) for v in params['base']]
    return {'name': params.get('name'), 'axis': AXES.index(params['axis']), 'base': base,
            'radius': value(params['diameter'], parameters) / 2, 'height': value(params['height'], parameters),
            'operation': params['operation'], 'body': params.get('body_name') or (params.get('targets') or [None])[0]}


def revolved(points, name, body, parameters):
    """The straight steps of a profile turned about X."""
    out = []
    for line in points:
        at = [[value(v, parameters) for v in point] for point in line]
        for (x1, r1), (x2, r2) in zip(at, at[1:]):
            if abs(r1 - r2) < 1e-9 and r1 > 0 and abs(x1 - x2) > 1e-9:
                out.append({'name': name, 'axis': 0, 'base': [min(x1, x2), 0.0, 0.0], 'radius': r1,
                            'height': abs(x2 - x1), 'operation': 'new', 'body': body})
    return out


def picks(commands):
    """(thread parameters, parameters in force, live cylinders) at each thread."""
    parameters, features, off, lines = {}, [], set(), []
    for command in commands:
        kind, p = command['command'], command['params']
        if kind in ('parameters.add', 'parameters.change') and p.get('unit') != 'text':
            parameters[p['name']] = value(p['expression'], parameters)
        elif kind == 'timeline.suppress':
            (off.add if p['suppressed'] else off.discard)(p['feature'])
        elif kind == 'sketch.line':
            lines.append(p['points'])
        elif kind in ('solid.cylinder', 'solid.revolve'):
            features.append((kind, p, list(lines) if kind == 'solid.revolve' else None))
        elif kind == 'solid.thread':
            live = []
            for feature, params, sketch in features:
                if params.get('name') in off:
                    continue
                if feature == 'solid.cylinder':
                    live.append(cylinder(params, parameters))
                else:
                    live += revolved(sketch, params.get('name'), params.get('body_name'), parameters)
            yield p, dict(parameters), live


def pick_of(thread):
    return thread['faces'][0]['point'] if 'faces' in thread else thread['face']


def walls(point, cylinders):
    """The cylinders whose wall passes through the point."""
    out = []
    for c in cylinders:
        along = point[c['axis']] - c['base'][c['axis']]
        radial = math.dist([v for i, v in enumerate(point) if i != c['axis']],
                           [v for i, v in enumerate(c['base']) if i != c['axis']])
        if -1e-6 <= along <= c['height'] + 1e-6 and abs(radial - c['radius']) < 1e-4:
            out.append(c)
    return out


def check_picks(test, commands, name):
    """Every pick and `from` is finite numbers, and the pick is on a wall of a live cylinder. Returns how many."""
    count = 0
    for thread, _, live in picks(commands):
        count += 1
        with test.subTest(recipe=name, thread=thread.get('name')):
            for point in (pick_of(thread), thread.get('from', [0, 0, 0])):
                test.assertEqual(len(point), 3)
                test.assertTrue(all(type(v) in (int, float) and math.isfinite(v) for v in point), point)
            test.assertTrue(walls(pick_of(thread), live), ('no wall at', pick_of(thread)))
    return count

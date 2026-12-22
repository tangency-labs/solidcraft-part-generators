"""Evaluate the boxes and X cylinders of a recipe offline: is a point inside the material? No CAD is built.

Enough for designs made of `solid.box` and `solid.cylinder` along X. Any other solid makes `inside` raise, never guess.
"""
import json
import math


class Recipe:
    def __init__(self, path):
        self.commands = json.loads(path.read_text())['commands']
        self.defaults = {c['params']['name']: c['params']['expression'] for c in self.commands
                         if c['command'] == 'parameters.add' and c['params'].get('unit') == 'mm'}
        self.rows = {c['params']['name']: {k.removeprefix('param:'): v for k, v in c['params']['values'].items()}
                     for c in self.commands if c['command'] == 'config.row'}

    def values(self, row, **extra):
        raw = {**self.defaults, **self.rows[row], **extra}
        out = {}
        while len(out) < len(raw):
            before = len(out)
            for name, text in raw.items():
                if name not in out:
                    try:
                        out[name] = self.number(text, out)
                    except NameError:
                        pass
            if len(out) == before:
                raise ValueError('unresolved parameters: %s' % (set(raw) - set(out)))
        return out

    @staticmethod
    def number(text, values):
        return float(eval(str(text), {'__builtins__': {}, 'sqrt': math.sqrt}, values))

    def feature(self, name):
        return next(c['params'] for c in self.commands if c['params'].get('name') == name)

    def span(self, name, values):
        """The (low, high) corner of a box."""
        p = self.feature(name)
        low = [self.number(v, values) for v in p['corner']]
        return low, [a + self.number(p[k], values) for a, k in zip(low, ('length', 'width', 'height'))]

    def inside(self, point, values):
        """Apply every solid in recipe order; a point exactly on a boundary raises."""
        solid = False
        for command in self.commands:
            kind, p = command['command'], command['params']
            if not kind.startswith('solid.'):
                continue
            if kind == 'solid.box':
                low, high = self.span(p['name'], values)
            elif kind == 'solid.cylinder' and p['axis'] == 'X':
                base = [self.number(v, values) for v in p.get('base', [0, 0, 0])]
                reach = math.hypot(point[1] - base[1], point[2] - base[2])
                low = [base[0], 0]
                high = [base[0] + self.number(p['height'], values), self.number(p['diameter'], values) / 2]
                point_ = [point[0], reach]
                low[1] = -1
            else:
                raise ValueError('not evaluated here: ' + kind)
            at = point if kind == 'solid.box' else point_
            if any(abs(a - e) < 1e-9 for a, lo, hi in zip(at, low, high) for e in (lo, hi)
                   if all(l - 1e-9 <= b <= h + 1e-9 for b, l, h in zip(at, low, high))):
                raise ValueError('point on a boundary of ' + p['name'])
            if all(lo < a < hi for a, lo, hi in zip(at, low, high)):
                solid = p.get('operation', 'add') == 'add'
        return solid

"""What SolidCraft would answer about a part, worked out from its recipe: bodies, faces and face distances. No CAD is built.

For tests of a checker on a whole part, its mirror image or a part with a feature on the wrong side. Every flat and round face of every
feature is sampled on an even grid; the samples that still have material on one side only are the face that is left. Its plane, axis,
radius and normal are exact. The centroid of a round face is exact along its axis; that of a flat face
is exact where the face is whole or trimmed evenly, else good to a grid step. Areas and
volumes are not a number and edges and threads are missing, so rows that need them fail here: use recorded replies (tests/fixtures) for them.
"""
import json
import math
from contextlib import contextmanager
from unittest.mock import patch

from tests import hiwin_rhai
from tests.recipe_mirror import EPS, SEAM, Model, minus


class Built:
    def __init__(self, model):
        self.model, self.known = model, {}

    def answer(self, command):
        p = command['params']
        if command['command'] == 'model.faces':
            return {'faces': self.faces(p['body'])}
        if command['command'] == 'inspect.measure' and p.get('items'):
            return self.distance(*p['items']) if len(p['items']) == 2 else {'items': [{'area_mm2': math.nan}]}
        if command['command'] == 'inspect.measure':
            found = [{'name': name, 'closed': True, 'volume_mm3': math.nan, 'bbox': {'min': list(low), 'max': list(high)}}
                     for name, (low, high) in self.model.boxes().items()]
            return {'bodies': found, 'body_count': len(found), 'total': {}}
        return {key: [] for key in ('edges', 'threads', 'items', 'faces')}

    def body(self, name):
        """A checker of a part with one body asks for it by its ordering code."""
        return name if name in self.model.bodies else next(iter(self.model.boxes()))

    def distance(self, a, b):
        planes = [next((f for f in self.faces(i['body']) if f.get('plane_normal') and self.on(f, i['point'], self.body(i['body']))), None)
                  for i in (a, b)]
        if None in planes or abs(abs(sum(x * y for x, y in zip(*(f['plane_normal'] for f in planes)))) - 1) > 1e-6:
            return {}
        n = planes[0]['plane_normal']
        along = sum(x * y for x, y in zip(minus(planes[1]['centroid'], planes[0]['centroid']), n))
        return {'distance_mm': abs(along), 'delta': [along * x for x in n], 'angle_deg': 180.0, 'items': [{'planar': True}] * 2}

    def on(self, face, point, body):
        n = face['plane_normal']
        return abs(sum(a * b for a, b in zip(minus(point, face['centroid']), n))) < 1e-4 and self.side(point, n, body) is not None

    def side(self, point, n, body):
        """1 when the material lies behind the face, -1 when it lies on the side of n, None when both sides are the same."""
        point = [a + SEAM * (i + 1) for i, a in enumerate(point)]
        ahead, behind = (body in self.model.held([p + s * EPS * a for p, a in zip(point, n)]) for s in (1, -1))
        return None if ahead == behind else 1 if behind else -1

    def faces(self, name):
        name = self.body(name)
        if name not in self.known:
            self.known[name] = [f for _, _, targets, shape in self.model.steps if name in targets for f in self.left(shape, name)]
        return self.known[name]

    def left(self, shape, body):
        for kind, samples, more in shape.walls():
            kept = []
            for point, n in samples:
                side = self.side(point, n, body)
                if side is not None:
                    kept.append((point, [side * a for a in n]))
            if kept:
                middle = [sum(p[i] for p, _ in kept) / len(kept) for i in range(3)]
                face = {'centroid': middle if kind == 'flat' else self.round_middle(samples, body)}
                yield {**face, 'plane_normal': kept[0][1]} if kind == 'flat' else {**face, 'cylinder': {k: list(v) if k != 'radius' else v
                                                                                                       for k, v in more.items()}}


    def round_middle(self, samples, body):
        """The centroid of what is left of a round wall. A cutter usually starts outside the stock, so each line along the axis is
        followed to the point where its wall ends, not only to the last sample on it."""
        rows = math.isqrt(len(samples))
        total, weight = [0.0] * 3, 0.0
        for line in range(rows):
            along = samples[line::rows]
            n, step = along[0][1], minus(along[1][0], along[0][0])

            def at(u):                                  # u counts samples along the axis, the wall runs from -1/2 to rows - 1/2
                return [p + u * s for p, s in zip(along[0][0], step)]

            def left(u):
                return self.side(at(u), n, body) is not None

            def edge(on, off):
                for _ in range(16):
                    half = (on + off) / 2
                    on, off = (half, off) if left(half) else (on, half)
                return on
            held = [left(u) for u in range(rows)]
            for first in (u for u in range(rows) if held[u] and not (u and held[u - 1])):
                last = next((u for u in range(first, rows) if u + 1 == rows or not held[u + 1]), first)
                low = edge(first, first - 1 if first else -.5)
                high = edge(last, last + 1 if last + 1 < rows else rows - .5)
                total = [t + (high - low) * p for t, p in zip(total, at((low + high) / 2))]
                weight += high - low
        return [t / weight for t in total]


def built(generator, code):
    """The part of an ordering code: the design and values its own code reader picks, evaluated from the recipe."""
    for design, reader in hiwin_rhai.readers(generator.dir).items():
        got = reader.parse(code)
        if got is not None and got[1] is None:
            recipe = generator.dir / f'parametric/{design}/{design}.recipe.json'
            return Built(Model(json.loads(recipe.read_text())['commands'], got[0].get('configuration'), got[0]['parameters']))
    raise ValueError(f'{code}: no design of {generator.id} reads it offline')


@contextmanager
def answers(generator, change=lambda replies: replies, source=None):
    """The generator's checker measures `source` after `change`: a Built part, recorded replies, or recorded replies per measurement name."""
    def measure(design, commands, out, name):
        return change([source.answer(c) for c in commands] if isinstance(source, Built) else source[name] if isinstance(source, dict) else source)
    entry = generator.manifest['entry']['check'].split(':')[0]
    with patch.object(generator.module(entry), 'run_measure', measure):
        yield


def rows(generator, code, change=lambda replies: replies, source=None):
    """The checker's rows for this code, measured on `source` after `change`."""
    with answers(generator, change, source or built(generator, code)):
        return generator.check(generator.parse(code), 'unused.sc', 'unused').rows


def failed(found):
    return {row[1] for row in found if row[0] is False}

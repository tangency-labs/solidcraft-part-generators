"""Recipe-based selectors only; catalog expectations stay in the checker."""
import json
import math
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=None)
def recipe_commands(blocks):
    name = 'rg-block-1' if blocks == 0 else f'rg-set-{blocks}'
    path = Path(__file__).resolve().parents[1]/'parametric'/name/(name+'.recipe.json')
    return json.loads(path.read_text())['commands']


def configured(part):
    commands = recipe_commands(0 if part.kind == 'block' else part.n_blocks)
    # The code reader selects the base block row for standalone suffix variants.
    key = part.code if part.kind != 'block' else part.series+part.size+part.load+part.mount
    row = next(c['params']['values'] for c in commands
               if c['command'] == 'config.row' and c['params']['name'] == key)
    env = {k.removeprefix('param:'): float(v) for k, v in row.items()
           if k.startswith('param:')}
    return commands, env


def expression(value, env):
    # Expressions are trusted repository recipe arithmetic, never ordering input.
    return eval(str(value).replace('^', '**'), {'__builtins__': {}}, dict(env, sqrt=math.sqrt))


def bore_rim_height(part, body, y, center=False):
    """Intersect the configured underside line with the outward bore rim.

    This is selection geometry, not a catalog measurement or expected value.
    Taking the line from the recipe avoids duplicating its slope/run formula.
    """
    commands, env = configured(part)
    if part.n_blocks == 100:
        body = 'Block 1'  # Pattern instances share the seed profile.
    side = 'left' if y < 0 else 'right'
    name = (body+' rail channel drawn clearance' if center else
            body+' '+side+' flange underside drawn slope')
    index = next(i for i, c in enumerate(commands) if c['params'].get('name') == name)
    points = [[expression(q, env) for q in p]
              for p in commands[index+1]['params']['points']]
    if center:
        heights = [a[1]+(y-a[0])*(b[1]-a[1])/(b[0]-a[0])
                   for a, b in zip(points, points[1:]+points[:1])
                   if a[0] != b[0] and min(a[0], b[0]) <= y <= max(a[0], b[0])]
        return max(heights)
    a, b = points[:2]
    z = a[1]+(y-a[0])*(b[1]-a[1])/(b[0]-a[0])
    return max(env['block_bottom'], z)

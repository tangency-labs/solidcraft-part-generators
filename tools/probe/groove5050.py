"""Second probe: the full recipe, inserted the way a member does it, with one thing changed at a time."""
import copy, json, re, sys, tempfile
from pathlib import Path
sys.path.insert(0, '.')
from runtime import model, registry
gen = registry.find('HFS6-5050-500')
PKG = next(p for p in model.package_dirs(gen) if p.name == 'hfs-other-shapes')
SRC = json.loads(model.recipe_path(PKG).read_text())
RX = re.compile(r'if\(ge\(shape_revision, 2\), (.+?), (.+?)\)')

def span(C, name):
    i = next(k for k, c in enumerate(C) if c['command'] == 'sketch.create' and c['params'].get('name') == name)
    return i, next(k for k in range(i, len(C)) if C[k]['command'] == 'sketch.finish')

def walk(x, f):
    if isinstance(x, str): return f(x)
    if isinstance(x, list): return [walk(i, f) for i in x]
    if isinstance(x, dict): return {k: walk(v, f) for k, v in x.items()}
    return x

def bores(n):
    """The bore points fixed at revision n instead of driven by the parameter."""
    def f(C):
        i, j = span(C, 'Profile5050')
        for c in C[i:j]: c['params'] = walk(c['params'], lambda s: (lambda m: float(m[3 - n].replace(' mm', '')) if m else s)(RX.fullmatch(s)))
    return f

pr = gen.module('profiles'); EX = []
from math import cos, sin
for loop in pr.free_of(pr.P['5050']).loops.values():
    for s in loop:
        if s[0] == 'L': EX += [s[1], s[2]]
        elif s[0] == 'A': EX += [(s[1][0] + s[2] * cos(s[3] + f * s[4]), s[1][1] + s[2] * sin(s[3] + f * s[4])) for f in (0, .5, 1)]

def each(C, f):
    i, j = span(C, 'Profile5050')
    for c in C[i:j]: c['params'] = walk(c['params'], lambda s: (lambda m: f(float(m[1].replace(' mm', '')), float(m[2].replace(' mm', '')), s) if m else s)(RX.fullmatch(s)))

def exact(C):
    """Revision 2 end points with all digits; the middle of an arc is recomputed on its circle."""
    from math import atan2, cos, sin, pi, hypot
    i, j = span(C, 'Profile5050'); hit = miss = 0
    def best(q):
        e = min(EX, key=lambda e: hypot(e[0] - q[0], e[1] - q[1])); return e if hypot(e[0] - q[0], e[1] - q[1]) < 2e-6 else None
    for c in C[i:j]:
        P = c['params']
        for q in [q for q in P.get('points', []) if isinstance(q, list)] + [P[k] for k in ('end', 'start', 'through') if isinstance(P.get(k), list)]:
            m = [RX.fullmatch(s) if isinstance(s, str) else None for s in q]
            if not all(m): continue
            e = best([float(x[1].replace(' mm', '')) for x in m])
            if e is None: miss += 1; continue
            hit += 1
            for k in (0, 1): q[k] = f'if(ge(shape_revision, 2), {e[k]:.15g} mm, {m[k][2]})'
    print('exact points', hit, 'not found', miss)

def explicit(C):
    """Every segment names its own start point; none refers to the end of the one before."""
    i, j = span(C, 'Profile5050'); at = {}; nl = na = 0; first = {}
    val = lambda q: at[q] if isinstance(q, str) else q
    for c in C[i:j]:
        P = c['params']
        if c['command'] == 'sketch.line':
            pts = [val(q) for q in P['points']]; drv = 'shape_revision' in json.dumps(pts)
            for a, b in zip(pts, pts[1:]): nl += 1; at[f'l{nl}.start'] = a; at[f'l{nl}.end'] = b
            if drv: P['points'] = pts
        elif c['command'] == 'sketch.arc.three_point':
            a, b = val(P['start']), val(P['end']); na += 1; at[f'a{na}.start'] = a; at[f'a{na}.end'] = b
            if 'shape_revision' in json.dumps([a, b]): P['start'], P['end'] = a, b

def plus(C): each(C, lambda n, o, s: f'{o!r} mm + (shape_revision - 1) * {n - o:.7f} mm')
def same(C): each(C, lambda n, o, s: n if n == o else s)

V = {'as it is': [], 'exact points': [exact], 'explicit starts': [explicit], 'exact and explicit': [exact, explicit],
     'base plus delta': [plus], 'equal values as plain numbers': [same]}
for n, fs in V.items():
    d = copy.deepcopy(SRC)
    for f in fs: f(d['commands'])
    assert not fs or d != SRC, n
    model.recipe_path(PKG).write_text(json.dumps(d))
    if '--dry' in sys.argv: print('variant', n); continue
    try: model.build_design(PKG, True)
    except model.ModelError as ex: print(f'FAIL {n}: the recipe itself: {str(ex)[:300]}', flush=True); continue
    for code in ('HFS6-5050-500', 'KHFS6-5050-4000'):
        with tempfile.TemporaryDirectory() as t:
            try: model.insert(gen, code, t); print(f'OK   {n}: {code}', flush=True)
            except model.ModelError as ex: print(f"FAIL {n}: {code}: {str(ex).count('Bad Gap')} gaps, {str(ex)[-160:]!r}", flush=True)
model.recipe_path(PKG).write_text(json.dumps(SRC))

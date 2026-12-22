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

def cut(**kw):
    def f(C):
        i = next(k for k, c in enumerate(C) if c['params'].get('name') == 'Groove5050' and c['command'] == 'solid.extrude')
        C[i]['params'].update({k: v for k, v in kw.items() if k != 'offset'})
        if 'offset' in kw: C[span(C, 'Groove5050Sketch')[0]]['params']['offset'] = kw['offset']
    return f

def off(C):
    """The groove never switched on for the 5050."""
    for c in C:
        for r in c['params'].get('rules', []) if c['command'] == 'config.rule' else []:
            if r['id'].startswith('Groove5050'):
                r.update(json.loads(json.dumps(r).replace('"expression": "14"', '"expression": "99"')))

def before(C):
    """The groove right after the 5050's own extrusion, before its taps."""
    i, j = span(C, 'Groove5050Sketch')
    k = next(k for k in range(j, len(C)) if C[k]['params'].get('name') == 'Groove5050' and C[k]['command'] == 'solid.extrude')
    part = C[i:k + 1]; del C[i:k + 1]
    e = next(k for k, c in enumerate(C) if c['params'].get('name') == 'Extrusion5050')
    C[e + 1:e + 1] = part

V = {'as it is': [], 'groove off': [off], 'bores fixed at 2': [bores(2)], 'bores fixed at 1': [bores(1)],
     'groove without overhang': [cut(offset='0', distance='length')], 'groove before the taps': [before]}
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

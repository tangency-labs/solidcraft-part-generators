"""Which part of the 5050's shape revision 2 does an older SolidCraft refuse? Builds the profile alone, in variants."""
import copy, json, os, re, subprocess, sys
from pathlib import Path
C = json.load(open('vendors/misumi/hfs/extrusion/parametric/hfs-other-shapes/hfs-other-shapes.recipe.json'))['commands']
RX = re.compile(r'if\(ge\(shape_revision, 2\), (.+?)(?: mm)?, (.+?)(?: mm)?\)')

def plain(x, rev):
    if isinstance(x, str):
        m = RX.fullmatch(x)
        return float(m[1 if rev == 2 else 2]) if m else x
    if isinstance(x, list): return [plain(i, rev) for i in x]
    if isinstance(x, dict): return {k: plain(v, rev) for k, v in x.items()}
    return x

def sketch(name, rev=2):
    i = next(k for k, c in enumerate(C) if c['command'] == 'sketch.create' and c['params'].get('name') == name)
    j = next(k for k in range(i, len(C)) if C[k]['command'] == 'sketch.finish')
    return [{'command': c['command'], 'params': plain(copy.deepcopy(c['params']), rev)} for c in C[i:j + 1]]

def cut(sk, off='-1', ln='length + 2', n=''):
    sk = copy.deepcopy(sk); sk[0]['params'].update(name='G' + n, offset=off)
    return sk + [{'command': 'solid.extrude', 'params': {'sketch': 'G' + n, 'distance': ln, 'operation': 'cut', 'targets': ['E'], 'name': 'Cut' + n}}]

def inline(sk):
    """The groove drawn in the profile's own wall lines (y or z = 16), no Boolean."""
    out, new, old, made, ref, hits = [], 0, 0, 0, {}, 0
    h = 0.3 * 3 ** .5
    fix = lambda p: re.sub(r'^l(\d+)', lambda m: f'l{ref[int(m[1])]}', p) if isinstance(p, str) else p
    for c in sk:
        c = copy.deepcopy(c); p = c['params']
        if c['command'] == 'sketch.line':
            pts, res = p['points'], [fix(p['points'][0])]
            for a, b in zip(pts, pts[1:]):
                if not isinstance(a, str) and not isinstance(b, str):
                    for ax in (0, 1):
                        w = 1 - ax
                        if abs(abs(a[w]) - 16) < 1e-6 and a[w] == b[w] and abs(abs(a[ax] - b[ax]) - 9.174) < 1e-3:
                            s = 1 if b[ax] > a[ax] else -1; m = 10 if a[ax] > 0 else -10; sg = 1 if a[w] > 0 else -1
                            for d, y in ((-s * h, 16), (0, 15.7), (s * h, 16)):
                                q = [0, 0]; q[ax] = m + d; q[w] = sg * y; res.append(q)
                            new += 3; hits += 1
                old += 1; new += 1; ref[old] = new; res.append(b)
            if p.get('closed'): old += 1; new += 1; ref[old] = new
            p['points'] = res
        else:
            for k in ('start', 'end', 'through'):
                if k in p: p[k] = fix(p[k])
        out.append(c)
    assert hits == 8, hits
    return out

G, P1, P2 = sketch('Groove5050Sketch'), sketch('Profile5050', 1), sketch('Profile5050', 2)
ex = [{'command': 'solid.extrude', 'params': {'distance': 'length', 'name': 'E', 'body_name': 'E'}}]
half = lambda a, b: [G[0]] + G[1 + a:1 + b] + [G[-1]]
one = [x for i in range(8) for x in cut(half(i, i + 1), n=str(i))]
V = {'profile 2, no groove': P2 + ex, 'profile 1 + groove': P1 + ex + cut(G), 'as released (2 + groove)': P2 + ex + cut(G),
     '2 + groove, no overhang': P2 + ex + cut(G, '0', 'length'), '2 + eight single cuts': P2 + ex + one,
     '2, groove in the profile': inline(P2) + ex}
out = Path('probe-out'); out.mkdir(exist_ok=True)
for ln in (500, 4000):
    for n, cmds in V.items():
        f = out / (re.sub(r'\W+', '-', n) + f'-{ln}.json')
        f.write_text(json.dumps({'commands': [{'command': 'parameters.add', 'params': {'name': 'length', 'expression': str(ln), 'unit': 'mm'}}] + cmds}))
        r = subprocess.run([os.environ['SC_CLI'], 'run', str(f), '--save', str(f.with_suffix('.sc')), '--quiet'], capture_output=True, text=True)
        t = r.stdout + r.stderr
        msg = next((l for l in t.splitlines() if 'rror' in l or 'fail' in l), '')
        print(f"{'OK  ' if r.returncode == 0 else 'FAIL'} {ln} {n}: exit {r.returncode}, {t.count('Bad Gap')} gaps {msg[:240]}", flush=True)

"""Control for the 5050 difference: the same saved part, updated with designs whose geometry inputs are all the released ones."""
import json, re, shutil, sys, tarfile, io, subprocess
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
ROOT = Path.cwd(); sys.path.insert(0, str(ROOT))
L = SourceFileLoader("held_parts", "tools/held-parts"); held = module_from_spec(spec_from_loader("held_parts", L)); L.exec_module(held)
rebuild, model = held.rebuild, held.model
D = "vendors/misumi/hfs/extrusion/parametric/hfs-other-shapes"
W = Path(sys.argv[1]).resolve(); old = W / "old"; old.mkdir(parents=True)
tarfile.open(fileobj=io.BytesIO(subprocess.run(["git", "archive", "v0.5.7", D], capture_output=True, check=True).stdout)).extractall(old)
R = "hfs-other-shapes.recipe.json"
def profile(cmds):
    i = next(i for i, c in enumerate(cmds) if c["command"] == "sketch.create" and c["params"].get("name") == "Profile5050")
    return range(i, next(k for k in range(i, len(cmds)) if cmds[k]["command"] == "solid.extrude"))
def variant(name, change):
    f = W / name / "hfs-other-shapes"; shutil.copytree(old / D, f)
    r = json.loads((f / R).read_text()); change(r["commands"]); (f / R).write_text(json.dumps(r)); return f
def comment(c): c[0]["params"]["comment"] += " (control)"
def as_text(c):          # the released numbers, written as expressions
    comment(c)
    def t(x): return f"{x!r} mm" if isinstance(x, (int, float)) else [t(y) for y in x] if isinstance(x, list) else x
    for k in profile(c):
        for key in ("points", "end", "through", "start"):
            if key in c[k]["params"]: c[k]["params"][key] = t(c[k]["params"][key])
sets = {"comment only": variant("c", comment), "same numbers as expressions": variant("x", as_text), "this release": ROOT / D}
for code in ("HFS6-5050-500", "KHFSB6-5050-4000", "HFSB6-50100-500"):
    pkg = W / "pkg" / "hfs-other-shapes"; shutil.rmtree(pkg, ignore_errors=True); pkg.mkdir(parents=True)
    rebuild.replace_contents(pkg, old / D); model.build_design(pkg, force=True)
    s = W / f"{code}.sc"; rebuild.run([{"command": "generator.insert", "params": {"generator": str(pkg), "code": code}}], save=s)
    a = rebuild.measure(s); print(code, "inserted with v0.5.7", json.dumps(list(a.values())[0]), "| measured again equal:", a == rebuild.measure(s), flush=True)
    for name, src in sets.items():
        rebuild.replace_contents(pkg, src)
        try: model.build_design(pkg, force=True)
        except Exception as e: print("  ", name, "does not build:", str(e)[:300], flush=True); continue
        t = W / f"{code}-{name.split()[0]}.sc"
        rebuild.run([{"command": "component.update_links", "params": {}}], design=s, save=t); b = rebuild.measure(t)
        print("  ", name, json.dumps(list(b.values())[0]), "->", rebuild.differences(a, b) or "unchanged", flush=True)

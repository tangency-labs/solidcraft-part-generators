"""Saved extrusions of v0.5.7 updated with candidate designs, and new ones inserted with them. argv: work folder, group."""
import io, json, shutil, subprocess, sys, tarfile
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
L = SourceFileLoader("held_parts", "tools/held-parts"); held = module_from_spec(spec_from_loader("held_parts", L)); L.exec_module(held)
rebuild, model = held.rebuild, held.model
D = "vendors/misumi/hfs/extrusion/parametric/hfs-other-shapes"
W, group = Path(sys.argv[1]).resolve(), sys.argv[2]
REFS = {"old": "v0.5.7", "release": "101d4ff6017d81266b71545f9cc11921d247a266", "fix": "fa191dba1a68064b3be093331745b8dfd319dfe0", "walls": "89cb8d44d1ba43dfdefa391c9d1beb909ea00315"}
GROUPS = {"5050a": (["HFS6-5050-500", "KHFSB6-5050-4000"], ["fix", "walls"]), "5050b": (["HFS6-5050-400-LTP-RTP", "HFS6-5050-3990-TPW"], ["fix", "walls"]),
          "walls": (["KHFS6-60120-4000", "KHFSB6-50100-4000", "KHFS6-606030-4000", "KEFS6-30300-4000"], ["release", "walls"])}
codes, tries = GROUPS[group]; bad = 0
def folder(ref):
    f = W / ref
    if not f.exists():
        f.mkdir(parents=True); tarfile.open(fileobj=io.BytesIO(subprocess.run(["git", "archive", REFS[ref], D], capture_output=True, check=True).stdout)).extractall(f)
    return f / D
pkg = W / "pkg" / "hfs-other-shapes"
def use(ref):
    pkg.mkdir(parents=True, exist_ok=True); rebuild.replace_contents(pkg, folder(ref)); model.build_design(pkg, force=True)
def insert(code, file): rebuild.run([{"command": "generator.insert", "params": {"generator": str(pkg), "code": code}}], save=file); return rebuild.measure(file)
def attempt(what, f):
    global bad
    try: return f()
    except (SystemExit, Exception) as e: bad += 1; print("FAIL", what, str(e)[:420], flush=True); return None
def vol(m): return {k: round(v["volume_mm3"], 4) for k, v in m.items()}
use("old"); before = {c: attempt(f"{c} insert v0.5.7", lambda: insert(c, W / f"{c}.sc")) for c in codes}; fresh = {}
for ref in dict.fromkeys(["release", *tries]):
    if attempt(f"build {ref}", lambda: use(ref) or 1) is None: continue
    for c in codes:
        if ref in tries and before[c]:
            t = W / f"{c}-{ref}.sc"
            now = attempt(f"{c} saved, {ref}", lambda: (rebuild.run([{"command": "component.update_links", "params": {}}], design=W / f"{c}.sc", save=t), rebuild.measure(t))[1])
            if now: d = rebuild.differences(before[c], now); bad += bool(d); print("FAIL" if d else "ok  ", c, "saved,", ref, vol(now), d or "unchanged", flush=True)
        new = attempt(f"{c} new, {ref}", lambda: insert(c, W / f"{c}-{ref}-new.sc"))
        if new:
            fresh[ref, c] = new; r = fresh.get(("release", c)); d = [x for x in rebuild.differences(r, new) if ref != "release"] if r else []
            print("note" if d else "ok  ", c, "new,", ref, vol(new), d or "", flush=True)
raise SystemExit(f"control: {bad} failed" if bad else 0)

"""What an update of the installed library from 0.5.9 to a generators-only 0.6.0 does to designs that use its parts."""
import json, os, shutil, subprocess, sys, tempfile, time, tomllib, zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
loader = SourceFileLoader("rebuild_check", str(ROOT / "tools/rebuild-check"))
rb = module_from_spec(spec_from_loader("rebuild_check", loader)); loader.exec_module(rb)
CLI = os.environ["SC_CLI"]
zip059, new, work = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
libs = Path(os.environ["XDG_DATA_HOME"]) / "solidcraft/parts-libraries"
old_dir, new_dir = libs / "part-generators/0.5.9", libs / "part-generators/0.6.0"

def cli(cmds, design=None, save=None):
    with tempfile.TemporaryDirectory() as d:
        s, r = Path(d) / "s.json", Path(d) / "r.json"
        s.write_text(json.dumps({"commands": cmds}))
        a = [CLI, "run", str(s), "--results", "--json-out", str(r), "--quiet"] + (["--in", str(design)] if design else []) + (["--save", str(save)] if save else [])
        p = subprocess.run(a, capture_output=True, text=True)
        body = json.loads(r.read_text()) if r.is_file() else {}
    err = (body.get("error") if isinstance(body, dict) else None) or ((p.stderr or p.stdout)[-600:] if p.returncode else None)
    return (body.get("results") if isinstance(body, dict) else body), err

def listed(label):
    t = time.time(); res, err = cli([{"command": "generator.list", "params": {}}])
    if err: print(label, "LIST FAILED", err); return []
    ids = [g["id"] for g in res[0]["generators"]]
    print(f"{label}: generator.list gives {len(ids)} packages, skipped {len(res[0]['skipped'])}, {time.time()-t:.1f} s", flush=True)
    for line in res[0]["skipped"][:5]: print("   skipped", line[:200])
    return ids

def measured(design):
    try: return rb.measure(design)
    except SystemExit as e: return {"error": str(e)[:300]}

print("SolidCraft", subprocess.run([CLI, "--version"], capture_output=True, text=True).stdout.strip())
with zipfile.ZipFile(zip059) as z:
    print("0.5.9 zip entries", len(z.namelist()), "(installer limit in the source: 20000)")
    old_dir.mkdir(parents=True); z.extractall(old_dir)
top = old_dir / "Catalog parts"
have = sorted(p.name for p in (top / "Generators").iterdir() if p.is_dir())
print("0.5.9 packages in the zip", len(have))
ids = listed("0.5.9 installed")
print("not listed:", len(set(have) - set(ids)), sorted(set(have) - set(ids))[:4], "...")

jobs = []
for folder in sorted({p.parent for p in top.glob("*/*/*.sc") if p.parts[len(top.parts)] != "Generators"}):
    part = sorted(folder.glob("*.sc"))[0]
    jobs.append(("file", str(part.relative_to(top)), [{"command": "component.insert_design", "params": {"path": str(part)}}]))
from runtime import registry
owner = {q.parent.name: g for g in registry.generators() for q in g.dir.glob("parametric/*/generator.toml")}
owner |= {tomllib.loads(q.read_text())["id"]: g for g in registry.generators() for q in g.dir.glob("parametric/*/generator.toml")}
def first_code(i):
    codes = [c.code for c in owner[i].codes() if c.valid] if i in owner else []
    for at in range(0, len(codes), 100):
        res, err = cli([{"command": "generator.parse", "params": {"generator": i, "code": c}} for c in codes[at:at+100]])
        for c, r in zip(codes[at:at+100], res or []):
            if isinstance(r, dict) and r.get("ok"): return i, c
    return i, None
with ThreadPoolExecutor(4) as pool: found = list(pool.map(first_code, ids))
print("packages without a code of ours:", [i for i, c in found if not c][:20])
jobs += [("generator", i + " " + c, [{"command": "generator.insert", "params": {"generator": i, "code": c}}]) for i, c in found if c]
print("designs to make", Counter(j[0] for j in jobs), flush=True)

def make(k):
    kind, name, cmds = jobs[k]
    d = work / str(k); d.mkdir(parents=True)
    _, err = cli(cmds, save=d / "full.sc")
    if err: return k, None, f"insert failed: {str(err)[:300]}"
    _, err = cli([{"command": "file.save", "params": {"path": str(d / "light.sc"), "linked_bodies": False}}], design=d / "full.sc")
    return k, measured(d / "full.sc"), f"light save failed: {str(err)[:300]}" if err else None
def sweep(fn, ks):
    with ThreadPoolExecutor(4) as pool: return list(pool.map(fn, ks))
base, bad = {}, []
for k, m, err in sweep(make, range(len(jobs))):
    if err: bad.append((jobs[k][:2], err))
    if m and "error" not in m: base[k] = m
print("designs saved and measured", len(base), "problems", len(bad))
for b in bad[:12]: print("  ", b)

def again(k):
    d = work / str(k); out = {}
    for f in ("full", "light"):
        if not (d / f"{f}.sc").is_file(): continue
        m = measured(d / f"{f}.sc")
        out[f + " open"] = [m["error"]] if "error" in m else rb.differences(base[k], m)
        res, err = cli([{"command": "component.update_links", "params": {}}], design=d / f"{f}.sc", save=d / "u.sc")
        if err: out[f + " update"] = ["refused: " + json.dumps(err)[:300]]
        else:
            m = measured(d / "u.sc")
            out[f + " update"] = ([m["error"]] if "error" in m else rb.differences(base[k], m)) or (["failed list: " + json.dumps(res[0]["failed"])[:300]] if res[0].get("failed") else [])
            (d / "u.sc").unlink()
    return k, out
def phase(label):
    tally, shown = Counter(), Counter()
    for k, out in sweep(again, sorted(base)):
        for what, diff in out.items():
            key = (jobs[k][0], what, "same" if not diff else "DIFFERENT")
            tally[key] += 1
            if diff and shown[key] < 3: shown[key] += 1; print("   ", key, jobs[k][1], diff[:2])
    print(f"== {label}")
    for key in sorted(tally): print("  ", *key, tally[key])
    sys.stdout.flush()

shutil.copytree(new, new_dir / "Catalog parts")
print("0.5.9 folder after the update:", top.is_dir(), " folders:", sorted(p.name for p in new_dir.parent.iterdir()))
ids6 = listed("0.5.9 and 0.6.0 installed")
new_ids = sorted(p.name for p in (new_dir / "Catalog parts/Generators").iterdir())
print("0.6.0 packages", len(new_ids), "not listed", len(set(new_ids) - set(ids6)))
lost = sorted(set(ids) - set(ids6)); print("listed with 0.5.9 but not with 0.6.0:", len(lost), lost[:5])
phase("after the update, 0.5.9 folder still there")
aside = work / "old"; old_dir.rename(aside)
phase("after the update, 0.5.9 folder deleted by hand")
new_dir.rename(work / "new")
for i in range(0, len(new_ids), 250):
    to = libs / f"part-generators-{i//250+1}/0.6.0/Catalog parts/Generators"; to.mkdir(parents=True)
    for n in new_ids[i:i+250]: shutil.copytree(work / "new/Catalog parts/Generators" / n, to / n)
got = listed("0.6.0 as several libraries of at most 250 packages")
print("not listed", len(set(new_ids) - set(got)))

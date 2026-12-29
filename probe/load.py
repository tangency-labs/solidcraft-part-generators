"""Time and memory of generator.list, and of finding a code without naming its generator, by number of installed packages.
Source packages with an empty stand-in for the model file: listing reads the manifest, tables and script, not the model."""
import json, os, re, shutil, subprocess, sys, tomllib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
CLI, base = os.environ["SC_CLI"], Path(sys.argv[1])
src = sorted(p.parent for p in ROOT.glob("vendors/*/*/*/parametric/*/generator.toml"))
def run(home, cmds):
    s, r = base / "s.json", base / "r.json"
    s.write_text(json.dumps({"commands": cmds})); r.unlink(missing_ok=True)
    p = subprocess.run(["/usr/bin/time", "-f", "T %e %M", CLI, "run", str(s), "--results", "--json-out", str(r), "--quiet"],
                       capture_output=True, text=True, env=os.environ | {"XDG_DATA_HOME": str(home)})
    t = re.search(r"T ([\d.]+) (\d+)", p.stderr)
    body = json.loads(r.read_text()) if r.is_file() else {}
    return float(t[1]), int(t[2]) / 1024, body, p.stderr[-300:]
base.mkdir(parents=True, exist_ok=True)
for n in (0, 100, 256, 500, len(src)):
    home = base / f"h{n}"
    for i, d in enumerate(src[:n]):
        to = home / f"solidcraft/parts-libraries/lib{i // 250}/1.0.0/G/Generators" / f"{i:03}-{d.name}"
        shutil.copytree(d, to, ignore=shutil.ignore_patterns("*.recipe.json", "*.py"))
        m = tomllib.loads((to / "generator.toml").read_text())
        if not (to / m["model"]).exists(): (to / m["model"]).write_bytes(b"")
    home.mkdir(parents=True, exist_ok=True)
    runs = [run(home, [{"command": "generator.list", "params": {}}]) for _ in range(5)]
    body = runs[0][2]; res = (body.get("results") or [{}]) if isinstance(body, dict) else body
    got = res[0] or {}
    print(f"{n} packages installed: listed {len(got.get('generators', []))}, skipped {len(got.get('skipped', []))}, "
          f"median {sorted(r[0] for r in runs)[2]:.2f} s, peak {max(r[1] for r in runs):.0f} MB", [s[:160] for s in got.get("skipped", [])[:2]], flush=True)
    code = [run(home, [{"command": "generator.insert", "params": {"code": "HFS5-2020-300"}}]) for _ in range(5)]
    print(f"    find a code without naming a generator: median {sorted(r[0] for r in code)[2]:.2f} s, peak {max(r[1] for r in code):.0f} MB", str(code[0][2])[:200], flush=True)

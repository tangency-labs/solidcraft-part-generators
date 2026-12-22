"""Insert one code in SolidCraft the way a user gets it (generator.insert of the generator's design, runtime/model.py) and
record what the proof page needs: the generator's own spec check, the section edges, the measured body, pictures."""
from __future__ import annotations
import json, subprocess
from pathlib import Path
from runtime import registry, sc, model
from runtime.check import run_measure

def checker_part(gen, code):
    """What the checker expects for `code`: the generator's own reading of the code (entry `parse`; nothing is built)."""
    return gen.parse(code)

def spec_rows(gen, code, host: Path, out: Path, body: str):
    """The generator's spec check on the inserted part, every row: (ok, item, spec, got, tolerance, source, note)."""
    part = checker_part(gen, code)
    R = model.spec_check(gen, part, host, out, body, code)
    return [list(r) for r in R.rows], part

def extra_commands(gen, code) -> dict:
    """{name: command} of the measurements a generator's proof needs beyond the first body's edges and faces, such as another body's
    faces or the threads: records(code) in its src/proof.py, when it has one."""
    try:
        hook = gen.module("proof")
    except ModuleNotFoundError as ex:
        if ex.name != f"{gen.pkg}.proof":
            raise
        return {}
    return hook.records(code) if hasattr(hook, "records") else {}

def build(code: str, out: Path) -> dict:
    gen = registry.find(code)
    out.mkdir(parents=True, exist_ok=True)
    host, rep = gen.insert(code, out, "host")
    m = run_measure(str(host), [{"command": "inspect.measure", "params": {}}], str(out), "measure")[0]
    body = m["bodies"][0]["name"]
    rows, part = spec_rows(gen, code, host, out, body)
    r = run_measure(str(host), [{"command": "model.edges", "params": {"body": body}}, {"command": "model.faces", "params": {"body": body}},
                                {"command": "component.properties", "params": {}}, {"command": "document.metadata", "params": {}}],
                    str(out), "geometry")
    ver = subprocess.run([sc.CLI, "--version"], capture_output=True, text=True).stdout.strip()
    pkg = model.package_dirs(gen)
    rec = {"code": code, "generator": gen.manifest["id"], "generator_version": gen.manifest.get("version"), "solidcraft": ver,
           "inserted_by": f"generator.insert of the design parametric/{rep.get('design')}/ (model built from its recipe)",
           "insert_reply": rep, "designs": [p.name for p in pkg], "body": body, "measure": m, "spec_rows": rows,
           "edges": r[0], "faces": r[1], "properties": r[2], "document_metadata": r[3], "host": str(host)}
    extra = extra_commands(gen, code)
    if extra:
        rec["records"] = dict(zip(extra, run_measure(str(host), list(extra.values()), str(out), "records")))
    (out / "build.json").write_text(json.dumps(rec, indent=1, default=str))
    return rec

def shots(code: str, host: Path, out: Path, width=1200, height=750) -> list[str]:
    """Pictures of the inserted part from the cameras of the generator's src/shots.py views(part): `solidcraft-cli snapshot`,
    SolidCraft's own renderer, headless (no window or display needed). tools/shots takes app-window screenshots instead."""
    gen = registry.find(code)
    views = gen.module("shots").views(checker_part(gen, code))
    names = []
    for suffix, cam in views:
        name = f"shot-{suffix or 'part'}.png"
        r = subprocess.run([sc.CLI, "snapshot", "--in", str(host), "--out", str(out / name), "--width", str(width),
                            "--height", str(height), "--camera", json.dumps(cam)], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f"snapshot failed for view {suffix!r}: {(r.stderr or r.stdout)[-600:]}")
        names.append(name)
    return names

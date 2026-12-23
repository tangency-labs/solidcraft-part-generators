"""A generator is a SolidCraft design you insert: type the ordering code, get the part.

A generator holds one or more **designs**. Each design is a package folder, `parametric/<design>/`, holding what SolidCraft's
own generator loader reads: generator.toml (format solidcraft-generator/2: the code template, the parameters, the configuration
rows), the code reader (a small Rhai script that turns an ordering code into a configuration row and parameter values), the
tables it reads, and the model `<design>.sc`. One design covers every shape its configuration table can drive (one sketch per
profile, features switched on by row and by parameter). A shape no configuration table of that design can reach (a different
topology, say 1-slot against 2-slot profiles) is a second design next to it, with its own recipe and code reader. For any
ordering code exactly one design's reader accepts it: that pair (design, row and parameter values) is the part.

The model is never committed. Its source is the **recipe**, `<name>.recipe.json`: the SolidCraft command list that makes it
(`{"commands": [...]}`, the format `solidcraft-cli run` takes). `build()` runs the recipe once with solidcraft-cli and writes the
model next to it (git ignores it); CI builds it on every pull request and uploads it, a release builds it again and attaches it.
An author who works in SolidCraft's window or through MCP edits the design there, then writes the recipe back as the command
list that rebuilds it (see skills/prove-a-part).

Everything that makes a part goes through SolidCraft: `parse()` is SolidCraft's generator.parse (code -> row and parameters, or
the refusal and its message), `insert()` is generator.insert into a new design. Python never builds geometry; the generator's
Python is its checker (src/check.py), which reads the catalog tables and its own reading of the code (the `parse` entry).
"""
from __future__ import annotations
import hashlib, json, os, subprocess, tempfile, tomllib
from pathlib import Path
from . import holes, sc

class ModelError(RuntimeError):
    pass

def package_dirs(gen) -> list[Path]:
    """The generator's designs: every parametric/*/generator.toml with a `format` line."""
    found = [m.parent for m in sorted((gen.dir / "parametric").glob("*/generator.toml")) if "format" in tomllib.loads(m.read_text())]
    if not found:
        raise ModelError(f"{gen.id}: no design: expected parametric/<design>/generator.toml")
    return found

def package_dir(gen) -> Path:
    """The generator's only design (callers that handle several use package_dirs and design_for)."""
    d = package_dirs(gen)
    if len(d) != 1:
        raise ModelError(f"{gen.id}: has {len(d)} designs; pick one with design_for(code)")
    return d[0]

def manifest(pkg: Path) -> dict:
    return tomllib.loads((pkg / "generator.toml").read_text())

def recipe_path(pkg: Path) -> Path:
    return pkg / (Path(manifest(pkg)["model"]).stem + ".recipe.json")

def model_path(pkg: Path) -> Path:
    return pkg / manifest(pkg)["model"]

def write_recipe(path: Path, commands: list) -> None:
    """Write a recipe one command per line, so it reads top to bottom and a change shows as the lines it touches."""
    lines = [json.dumps(c, ensure_ascii=False, separators=(", ", ": ")) for c in commands]
    Path(path).write_text('{"commands": [\n' + ",\n".join(lines) + "\n]}\n")

def _stamp(pkg: Path) -> str:
    """What the built model depends on: the recipe and the SolidCraft build that ran it."""
    ver = subprocess.run([sc.CLI, "--version"], capture_output=True, text=True).stdout.strip()
    return hashlib.sha256(recipe_path(pkg).read_bytes() + ver.encode()).hexdigest()

def build_design(pkg: Path, force: bool = False) -> Path:
    """Run one design's recipe with solidcraft-cli and write its model into the package folder (skipped when up to date)."""
    rec = recipe_path(pkg); out = model_path(pkg); stamp = pkg / ".model-stamp"
    if not rec.is_file():
        raise ModelError(f"no recipe {rec}")
    want = _stamp(pkg)
    if not force and out.is_file() and stamp.is_file() and stamp.read_text() == want:
        return out
    with tempfile.TemporaryDirectory() as d:
        res = Path(d) / "r.json"
        r = subprocess.run([sc.CLI, "run", str(rec), "--save", str(out), "--results", "--json-out", str(res), "--quiet"],
                           capture_output=True, text=True)
        err = None
        if res.is_file():
            body = json.loads(res.read_text())
            err = body.get("error") if isinstance(body, dict) else None
        if r.returncode or err:
            raise ModelError(f"{rec.name}: the recipe failed: {err or (r.stderr or r.stdout)[-1500:]}")
    stamp.write_text(want)
    return out

def build(gen, force: bool = False) -> list[Path]:
    """Build the model of every design of the generator."""
    return [build_design(p, force) for p in package_dirs(gen)]

def _run(cmds, save=None, extra=()):
    with tempfile.TemporaryDirectory() as d:
        script = Path(d) / "s.json"; res = Path(d) / "r.json"
        script.write_text(json.dumps({"commands": cmds}))
        a = [sc.CLI, "run", str(script), "--results", "--json-out", str(res), "--quiet", *extra] + (["--save", str(save)] if save else [])
        r = subprocess.run(a, capture_output=True, text=True)
        body = json.loads(res.read_text()) if res.is_file() else {}
    err = body.get("error") if isinstance(body, dict) else None
    out = body.get("results") if isinstance(body, dict) else body
    if r.returncode and not err:
        err = (r.stderr or r.stdout).strip()[-1500:] or f"solidcraft-cli exited {r.returncode}"
    return out, err

NO_MATCH = " ordering code"       # SolidCraft's refusal when a code fits none of a design's templates: "`X` is not a <name> ordering code"

def _parse_one(pkg: Path, code: str, options: dict | None = None):
    build_design(pkg)
    params = {"generator": str(pkg.resolve()), "code": code}
    if options:
        params["options"] = options
    out, err = _run([{"command": "generator.parse", "params": params}])
    rep = out[0] if out else None
    if err or rep is None or (isinstance(rep, dict) and rep.get("ok") is False):
        return None, str(err or (rep or {}).get("message") or rep)
    return rep, None

def design_for(gen, code: str, options: dict | None = None):
    """-> (design folder, generator.parse reply) of the one design whose code reader accepts `code`, or (None, refusal message).
    Two designs accepting one code is an error in the generator."""
    ok, msgs = [], []
    for pkg in package_dirs(gen):
        rep, msg = _parse_one(pkg, code, options)
        (ok.append((pkg, rep)) if rep is not None else msgs.append(msg))
    if len(ok) > 1:
        raise ModelError(f"{code}: accepted by several designs ({', '.join(p.name for p, _ in ok)}): each code must have one")
    if ok:
        return ok[0]
    real = [m for m in msgs if not (m.startswith("`") and NO_MATCH in m.split(":")[0])]
    return None, (real or msgs or ["refused"])[0]

def parse(gen, code: str, options: dict | None = None):
    """SolidCraft's generator.parse, with the order options a codes.txt line names: -> (reply, None) from the design that accepts the code, or (None, the refusal message)."""
    pkg, rep = design_for(gen, code, options)
    return (rep, None) if pkg is not None else (None, rep)

def insert(gen, code: str, out_dir, name: str | None = None, step: Path | None = None) -> tuple[Path, dict]:
    """generator.insert of the design that accepts the code, into a new design saved as out_dir/<name>.sc (and a STEP file when
    asked). -> (design path, insert reply). Raises ModelError with SolidCraft's message when every design refuses the code."""
    pkg, rep0 = design_for(gen, code)
    if pkg is None:
        raise ModelError(rep0)
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / ((name or sc.slug(code)) + ".sc")
    out, err = _run([{"command": "generator.insert", "params": {"generator": str(pkg.resolve()), "code": code}}], save=path,
                    extra=(["--out", str(step)] if step else []))
    rep = out[0] if out else None
    if err or rep is None or (isinstance(rep, dict) and rep.get("ok") is False):
        raise ModelError(str(err or (rep or {}).get("message") or rep))
    rep = dict(rep) if isinstance(rep, dict) else {"reply": rep}
    rep["design"] = pkg.name
    return path, rep

def scene(gen, code: str, out_dir, name: str | None = None, more=()) -> tuple[object, Path]:
    """What shots, previews and renders show: the inserted part, then the generator's shots-only extras (src/shots.py
    `extras(code)`: a base plate, a mating part; never in the part a user gets) and `more` commands, in a copy of the design.
    -> (the checker's part, for the views; design path)."""
    part = gen.parse(code)
    name = name or sc.slug(code)
    path, _ = insert(gen, code, out_dir, name)
    sm = gen.module("shots")
    extra = list(getattr(sm, "extras", lambda c: [])(code)) + list(more)
    if extra:
        path, _ = sc.run_script(extra, str(out_dir), name + "-scene", ["--in", str(path)])
    return part, Path(path)

def checker_part(gen, code: str, **opts):
    """The checker's own reading of the code (generator.toml [entry] parse): what the spec check expects. Nothing is built."""
    return gen.entry("parse")(code, **opts) if opts else gen.entry("parse")(code)

def spec_check(gen, part, host: Path, out_dir, body: str, code: str):
    """The generator's spec check (src/check.py) on an inserted part. The check names the body after the code; the inserted body
    keeps the model's own name, so `body` references are renamed on the way in."""
    mod = gen.module(gen.manifest["entry"]["check"].split(":")[0])
    orig = mod.run_measure
    mod.run_measure = lambda s, cmds, o, nm: orig(s, subst(cmds, code, body), o, nm)
    try:
        result = gen.check(part, str(host), str(out_dir))
    finally:
        mod.run_measure = orig
    return holes.add_row(result, gen, code, host, out_dir)

def subst(o, old, new):
    """Rename `body` references from `old` to `new` in a command list."""
    if isinstance(o, dict): return {k: (new if k == "body" and v == old else subst(v, old, new)) for k, v in o.items()}
    if isinstance(o, list): return [subst(v, old, new) for v in o]
    return o

def first_body(host: Path, out_dir) -> str:
    from .check import run_measure
    m = run_measure(str(host), [{"command": "inspect.measure", "params": {"summary": True}}], str(out_dir), "bodies")[0]
    return m["bodies"][0]["name"]

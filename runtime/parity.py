"""Reader parity: the Rhai code reader (what SolidCraft runs) and the checker's own reading (the generator's `parse` entry) must
agree on every code. tools/check compares them on codes.txt only; this runs both on many generated codes (runtime/parity_codes/)
and reports every code where one accepts and the other refuses, where the resolved row or parameters differ, and where a refusal
reads differently. The Rhai side is SolidCraft's generator.parse, so it needs solidcraft-cli (a build machine, see docs/designs.md)."""
from __future__ import annotations
import importlib, re
from dataclasses import dataclass, field
from . import model

SCRIPT_ERROR = re.compile(r"generator script:|script failed:|script does not parse|\(line \d+, position \d+\)|[Ss]yntax error|exceeds maximum|[Ff]unction not found|[Vv]ariable not found")
CHUNK = 100

@dataclass
class Result:
    code: str
    kind: str
    rhai: dict | None = None        # SolidCraft's reply when it accepted
    rhai_msg: str | None = None     # its refusal when it did not
    py: dict | None = None          # the checker's reading, in the reply's shape
    py_msg: str | None = None
    verdict: str = ""
    detail: list = field(default_factory=list)

def maker(gen):
    name = gen.id.replace(".", "_").replace("-", "_")
    try:
        return importlib.import_module(f"runtime.parity_codes.{name}")
    except ModuleNotFoundError as ex:
        if ex.name != f"runtime.parity_codes.{name}":
            raise
        raise SystemExit(f"{gen.id}: no code maker: add runtime/parity_codes/{name}.py (see runtime/parity_codes/__init__.py)")

def _parse_batch(pkg, codes):
    """-> {code: (reply, None) | (None, message)} for one design: many generator.parse commands in one solidcraft-cli run; a run
    that fails as a whole is halved until the code that fails it is alone."""
    cmds = [{"command": "generator.parse", "params": {"generator": str(pkg.resolve()), "code": c}} for c in codes]
    out, err = model._run(cmds)
    if not err and isinstance(out, list) and len(out) == len(codes):
        res = {}
        for c, rep in zip(codes, out):
            if rep is None or (isinstance(rep, dict) and rep.get("ok") is False):
                res[c] = (None, str((rep or {}).get("message") or rep))
            elif isinstance(rep, dict):
                res[c] = (rep, None)
            else:
                res[c] = (None, "reader execution failed: malformed reply")
        return res
    if len(codes) == 1:
        return {codes[0]: (None, "reader execution failed: " + str(err or "no reply"))}
    mid = len(codes) // 2
    return {**_parse_batch(pkg, codes[:mid]), **_parse_batch(pkg, codes[mid:])}

def rhai_side(gen, codes):
    """-> {code: (reply, None) | (None, message)}: the design whose reader accepts it, else the first real refusal."""
    pkgs = model.package_dirs(gen)
    for p in pkgs:
        model.build_design(p)
    per = [{} for _ in pkgs]
    for i, p in enumerate(pkgs):
        for k in range(0, len(codes), CHUNK):
            per[i].update(_parse_batch(p, codes[k:k + CHUNK]))
    res = {}
    for c in codes:
        ok = [(p, r[c][0]) for p, r in zip(pkgs, per) if r[c][0] is not None]
        if len(ok) > 1:
            res[c] = (None, f"accepted by several designs: {', '.join(p.name for p, _ in ok)}")
        elif ok:
            res[c] = (dict(ok[0][1]), None)
        else:
            msgs = [r[c][1] for r in per]
            real = [m for m in msgs if not (m.startswith("`") and model.NO_MATCH in m.split(":")[0])]
            res[c] = (None, (real or msgs)[0])
    return res

def _norm(v):
    if isinstance(v, (list, tuple)):
        return [_norm(x) for x in v]
    if isinstance(v, bool):
        return 1.0 if v else 0.0
    s = str(v).strip()
    if s.endswith(" mm"):
        s = s[:-3]
    try:
        return round(float(s), 9)
    except ValueError:
        return s

def _pick(rep, *names):
    for n in names:
        if isinstance(rep, dict) and n in rep:
            return rep[n]
    return None

def compare(res: Result, expected=None):
    """Fill res.verdict / res.detail from the two readings."""
    res.detail = []
    if res.py_msg and res.py_msg.startswith("CRASH "):
        res.verdict = "reader-failed"; res.detail = [res.py_msg[:300]]; return
    if res.rhai_msg is not None and (SCRIPT_ERROR.search(res.rhai_msg) or
            res.rhai_msg.startswith(("reader execution failed:", "accepted by several designs:"))):
        res.verdict = "reader-failed"; res.detail = [res.rhai_msg[:300]]; return
    if res.rhai is not None and res.py is None:
        res.verdict = "rhai-accepts-python-refuses"; res.detail = [f"python: {res.py_msg}"]; return
    if res.rhai is None and res.py is not None:
        res.verdict = "python-accepts-rhai-refuses"; res.detail = [f"rhai: {res.rhai_msg}"]; return
    if res.rhai is None:
        # a code that fits none of the design's templates is refused by SolidCraft before the script runs: not the script's text
        template = (res.rhai_msg or "").startswith("`") and model.NO_MATCH in res.rhai_msg.split(":")[0]
        res.verdict = "both-refuse" if template or _norm(res.rhai_msg) == _norm(res.py_msg) else "both-refuse-text-differs"
        if res.verdict != "both-refuse":
            res.detail = [f"rhai:   {res.rhai_msg}", f"python: {res.py_msg}"]
        return
    diffs = []
    rc = _pick(res.rhai, "configuration", "row", "config")
    if rc is None or _norm(rc) != _norm(res.py["configuration"]):
        diffs.append(f"configuration: rhai {rc!r}, python {res.py['configuration']!r}")
    for part, label in (("parameters", ("parameters", "params")), ("properties", ("properties",))):
        theirs = _pick(res.rhai, *label)
        if not isinstance(theirs, dict):
            diffs.append(f"{part}: rhai has no mapping")
            continue
        for k, want in res.py[part].items():
            if k not in theirs:
                diffs.append(f"{part}.{k}: rhai has none, python {want!r}")
            elif _norm(theirs[k]) != _norm(want):
                diffs.append(f"{part}.{k}: rhai {theirs[k]!r}, python {want!r}")
        if part == "parameters":
            for k in theirs:
                if k not in res.py[part]:
                    diffs.append(f"{part}.{k}: rhai {theirs[k]!r}, python has none")
    res.verdict = "params-differ" if diffs else "agree"
    res.detail = diffs

def run(gen, n=8, only=None) -> list[Result]:
    mk = maker(gen)
    items = mk.codes(gen, n)
    if only:
        items = [(c, k) for c, k in items if only in k]
    if not items:
        raise ValueError("no codes selected for parity")
    rh = rhai_side(gen, [c for c, _ in items])
    results = []
    for code, kind in items:
        r = Result(code, kind)
        r.rhai, r.rhai_msg = rh[code]
        try:
            r.py = mk.expected(gen.parse(code))
        except ValueError as ex:
            r.py_msg = f"{type(ex).__name__}: {ex}"
        except Exception as ex:     # a crash in the checker's reading is a finding too
            r.py_msg = f"CRASH {type(ex).__name__}: {ex}"
        if r.py_msg and r.rhai_msg:      # compare the text without the exception class
            r.py_msg = re.sub(r"^\w+: ", "", r.py_msg)
        compare(r, None)
        results.append(r)
    return results

BAD = ("reader-failed", "rhai-accepts-python-refuses", "python-accepts-rhai-refuses", "params-differ")

def report(gen, results, ver) -> str:
    from collections import Counter
    cnt = Counter(r.verdict for r in results)
    kinds = Counter(r.kind.split(":")[0] for r in results)
    L = [f"# Reader parity: {gen.id} (SolidCraft {ver})", "",
         f"{len(results)} codes ({kinds['valid']} valid by construction, {kinds['invalid']} targeted invalid, {kinds['candidate']} boundary/alteration probes). "
         f"The Rhai reader is SolidCraft's generator.parse; the other is the checker's `parse` entry.", "",
         "| Result | Codes |", "|---|---|"]
    for v in ("agree", "both-refuse", *BAD, "both-refuse-text-differs"):
        L.append(f"| {v} | {cnt[v]} |")
    for v in BAD + ("both-refuse-text-differs",):
        rows = [r for r in results if r.verdict == v]
        if not rows:
            continue
        L += ["", f"## {v} ({len(rows)})", ""]
        for r in rows[:60]:
            L.append(f"- `{r.code}` ({r.kind})")
            L += [f"  - {d}" for d in r.detail[:6]]
        if len(rows) > 60:
            L.append(f"- ... and {len(rows) - 60} more (all in the JSON)")
    # the valid-by-construction codes that both refuse, and invalid ones both accept: the generator or the maker is off
    odd = [r for r in results if r.verdict in ("agree",) and r.kind.startswith("invalid")]
    odd2 = [r for r in results if r.verdict.startswith("both-refuse") and r.kind == "valid"]
    for title, rows in (("Targeted invalid codes that both readers accept", odd), ("Valid-by-construction codes that both readers refuse", odd2)):
        if rows:
            L += ["", f"## {title} ({len(rows)})", ""]
            for r in rows[:40]:
                L.append(f"- `{r.code}` ({r.kind})" + (f": {r.rhai_msg}" if r.rhai_msg else ""))
            if len(rows) > 40:
                L.append(f"- ... and {len(rows) - 40} more")
    return "\n".join(L) + "\n"

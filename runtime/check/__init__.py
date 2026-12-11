"""The spec-check harness every generator uses: Rows (PASS/FAIL per dimension: spec, measured, tolerance, source id),
run_measure (solidcraft-cli on a built design) and small helpers over `model.faces` replies.

Each generator has a `src/check.py` with `check(part, sc_path, out_dir) -> Rows`; `tools/check` runs it for every code in codes.txt.
"""
from __future__ import annotations
import argparse, json, math, os, subprocess, sys
from runtime.sc import CLI

CONFLICT = "CONFLICT"
GAP = "GAP"

def within(got, spec, tol) -> bool:
    """got lies in spec +- tol. A value exactly on the edge passes even when float error puts it a hair outside
    (10.05 against 10.0 +- 0.05): the allowance is 1e-9 of the tolerance, or 1e-12 absolute, whichever is larger."""
    return got is not None and abs(got - spec) <= tol + max(abs(tol) * 1e-9, 1e-12)

def label(ok) -> str:
    """A row's status word: PASS, FAIL, CONFLICT or GAP (declarations are never counted as passes)."""
    return ok if ok in (CONFLICT, GAP) else ("PASS" if ok else "FAIL")

class Rows:
    def __init__(self): self.rows = []
    def gap(self, name, spec, got, src, why):
        """A declared modelling omission, shown with both values and excluded from passes.

        Missing measurements still fail; a gap must not hide a broken build.
        """
        if not why.strip():
            raise ValueError("a declared gap needs a reason")
        self.rows.append((GAP if got is not None else False, name, f"{spec:.4g}",
                          "-" if got is None else f"{got:.4f}", "", src, "DECLARED GAP: " + why))
    def conflict(self, name, spec, got, tol, src, why):
        """A row whose printed value contradicts the source's own other printed values (declared in the generator's data, with the
        reason). It is shown as CONFLICT, is not counted as a pass, and does not fail the code. If the measured value comes within the
        band after all, the declaration no longer holds and the row FAILS, so a stale declaration cannot hide anything."""
        within_ = within(got, spec, tol)
        self.rows.append((False if within_ else CONFLICT, name, f"{spec:.4g}", "-" if got is None else f"{got:.4f}", f"+-{tol:g}", src,
                          ("declared source conflict no longer holds (the value is within its band): remove the declaration" if within_
                           else "SOURCE CONFLICT: " + why)))
    def num(self, name, spec, got, tol, src, note=""):
        ok = within(got, spec, tol)
        self.rows.append((ok, name, f"{spec:.4g}", "-" if got is None else f"{got:.4f}", f"+-{tol:g}", src, note))
    def true(self, name, cond, src, note=""):
        self.rows.append((bool(cond), name, "yes", "yes" if cond else "no", "", src, note))
    def at_least(self, name, spec, got, src, note=""):
        self.rows.append((got is not None and got >= spec, name, f">={spec}", "-" if got is None else str(got), "", src, note))
    def eq(self, name, spec, got, src, note=""):
        self.rows.append((spec == got, name, str(spec), str(got), "", src, note))
    def print(self):
        w = max(len(r[1]) for r in self.rows)
        for ok, n, s, g, t, src, note in self.rows:
            print(f"{label(ok):<8}  {n:<{w}}  spec {s:>9}  got {g:>10}  {t:<8} [{src}] {note}".rstrip())
        bad = sum(1 for r in self.rows if not r[0])
        nc = sum(1 for r in self.rows if r[0] == CONFLICT)
        ng = sum(1 for r in self.rows if r[0] == GAP)
        n = len(self.rows) - nc - ng
        print(f"{n - bad}/{n} passed" + (f", {nc} declared source conflict{'s' if nc > 1 else ''} (CONFLICT rows: shown, not counted)" if nc else "")
              + (f", {ng} declared gap{'s' if ng > 1 else ''} (GAP rows: shown, not counted)" if ng else ""))
        return bad == 0

def run_measure(sc_path, cmds, out_dir, name):
    # The pid keeps names unique when several processes measure into one out_dir (else they truncate each other's script).
    script = os.path.join(out_dir, f"{name}.{os.getpid()}.measure.json")
    res = os.path.join(out_dir, f"{name}.{os.getpid()}.measure.res.json")
    with open(script, "w") as f:
        json.dump({"commands": cmds}, f, indent=1)
    r = subprocess.run([CLI, "run", script, "--in", sc_path, "--results", "--json-out", res, "--quiet"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("measure failed: " + r.stdout[-2000:] + r.stderr[-2000:])
    return json.load(open(res))

def faces_of(res_faces):
    return res_faces[0]["faces"]

def cyl_groups(faces):
    """radius (rounded) -> list of (origin, axis)"""
    g = {}
    for f in faces:
        c = f.get("cylinder")
        if c:
            g.setdefault(round(c["radius"], 3), []).append((c["origin"], c["axis"]))
    return g

def hole_cylinders(faces, tol=0.005):
    """One cylinder representative per (axis line, radius), in millimetres.

    Split walls may have opposite axis directions and origins at different
    positions along the same line. Normalize direction and project the origin
    onto the plane through zero perpendicular to that line before comparing.
    Keep the first representative; do not round or average measured dimensions.
    Call separately for each body. Coaxial surfaces of different radii remain
    separate (for example a counterbore and its bore).
    """
    groups = []
    for face in faces:
        cylinder = face.get("cylinder")
        if not cylinder:
            continue
        axis = cylinder["axis"]
        length = math.sqrt(sum(v*v for v in axis))
        unit = [v/length for v in axis]
        dominant = max(range(3), key=lambda i: abs(unit[i]))
        if unit[dominant] < 0:
            unit = [-v for v in unit]
        origin = cylinder["origin"]
        along = sum(a*b for a, b in zip(origin, unit))
        projected = [o-along*a for o, a in zip(origin, unit)]
        for representative in groups:
            if abs(cylinder["radius"]-representative["radius"]) > tol:
                continue
            if math.dist(unit, representative["axis"]) > 1e-6:
                continue
            if math.dist(projected, representative["origin"]) <= tol:
                break
        else:
            groups.append(dict(cylinder, axis=unit, origin=projected))
    return groups

def uniq(vals, tol=1e-3):
    out = []
    for v in sorted(vals):
        if not out or abs(v - out[-1]) > tol:
            out.append(v)
    return out

def find_key(o, k):
    if isinstance(o, dict):
        if k in o and isinstance(o[k], str): return o[k]
        for v in o.values():
            r = find_key(v, k)
            if r: return r
    elif isinstance(o, list):
        for v in o:
            r = find_key(v, k)
            if r: return r
    return None

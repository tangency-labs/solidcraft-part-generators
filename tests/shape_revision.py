"""Helpers for the shape revisions of a recipe (docs/designs.md): the commands as they evaluate at one revision, and what the released recipe was."""
import copy, dataclasses, hashlib, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_IF = re.compile(r"if\(ge\(shape_revision, (\d+)\), (-?[0-9.]+(?:e-?\d+)?) mm, (-?[0-9.]+(?:e-?\d+)?) mm\)")

_IF_EXPRESSION = re.compile(r"if\(ge\(shape_revision, (\d+)\), ([^,]+), ([^,]+)\)")      # expressions over other parameters, without a comma of their own


def commands(package):
    """The recipe of one design folder."""
    return json.loads(next((ROOT/package).glob("*.recipe.json")).read_text(encoding="utf-8"))["commands"]


def _value(v, revision):
    if isinstance(v, str):
        m = _IF.fullmatch(v)
        if m:
            return float(m.group(2 if revision >= int(m.group(1)) else 3))
        m = _IF_EXPRESSION.fullmatch(v)
        if m:
            return m.group(2 if revision >= int(m.group(1)) else 3)
        assert "shape_revision" not in v or v == "shape_revision", f"unknown form of an expression over shape_revision: {v}"
        return v
    if isinstance(v, list):
        return [_value(x, revision) for x in v]
    if isinstance(v, dict):
        return {k: _value(x, revision) for k, x in v.items()}
    return v


def at(cmds, revision):
    """The commands with every `if(ge(shape_revision, N), new, released)` replaced by what it is at `revision`; rules are left as they are."""
    return [c if c["command"] == "config.rule" else _value(copy.deepcopy(c), revision) for c in cmds]


def added(cmds, last_row):
    """The commands after the last released configuration row: whatever a later shape revision adds."""
    i = max(j for j, c in enumerate(cmds) if c["command"] == "config.row" and c["params"]["name"] == last_row)
    return cmds[i + 1:]


def released(cmds, last_row, new_parameters=()):
    """What a saved part gets: revision 1, without the parameter itself, without `new_parameters` (others that came with a revision and that
    revision 1 must not read) and without the commands added after the last released row."""
    n = len(cmds) - len(added(cmds, last_row))
    return [c for c in at(cmds[:n], 1) if not (c["command"] == "parameters.add" and c["params"]["name"] in ("shape_revision", *new_parameters))]


def digest(cmds):
    """SHA-256 of a command list: numbers as floats, a text that is one number as that number, so only a different value or order changes it."""
    def norm(v):
        if isinstance(v, bool) or v is None:
            return v
        if isinstance(v, (int, float)):
            return float(v)
        if isinstance(v, str):
            try:
                return float(v)
            except ValueError:
                return v
        if isinstance(v, list):
            return [norm(x) for x in v]
        return {k: norm(x) for k, x in v.items()}
    return hashlib.sha256(json.dumps(norm(cmds), sort_keys=True).encode()).hexdigest()


def without_grooves(pr, key):
    """(section, area) of an HFS profile without its slot-floor grooves: what the profile sketch draws at the newest revision, before the groove cut.
    `pr` is the generator's src.profiles."""
    p = pr.P[key]
    q = dataclasses.replace(p, groove_angle=0.0, slot=dataclasses.replace(p.slot, groove_d=0.0, groove_w=0.0, side_at=0.0, side_d=0.0, side_angle=0.0))
    pr._FREE.pop(p.skey, None)
    try:
        return pr.free_of(q), pr.expected_area(q)
    finally:
        pr._FREE.pop(p.skey, None)

"""[[holes]] in review.toml: how many holes the catalog page shows, compared with the holes SolidCraft finds in the finished part.

A recipe and its check written from one reading can share one mistake: a circle taken for a bore is then drilled and expected. The
number of holes is the plainest thing a second person can count on the page without knowing the recipe, and SolidCraft counts them in
the part by itself (`inspect.holes`), whatever feature made them. So the second reader counts, not the writer:

    [[holes]]
    codes = "HBLDSWT8-45(-SET)?"      # a regular expression for the whole ordering code; every valid code matches one entry
    holes = 4
    source = "S1"
    page = "2820"
    note = "two counterbored screw holes in each leg"

What counts as one hole:
- one axis line through one wall: a stepped or countersunk hole is one, a tapped hole is one, a shaft bore is one;
- a bore that crosses open space counts once for each wall it is cut into: a clamp screw hole across a slit is two, and so is a screw hole
  with an access bore in a wall further out. Bores on one axis that meet end to end (a counterbore on its hole) are one;
- an access opening that leaves through a slanted face or an edge and has no closed wall of its own is no hole;
- a bore counts in the body it is cut into, also when another body fills it: a bearing's seat in its housing, a stud's hole in a foot;
- a round channel with a slot along its side is one hole when its round wall goes more than half way around, and none when it is flatter;
- slots, hexagon sockets and keyways are not holes;
- holes of parts that are not modeled (loose screws, nuts) are not counted.
A part without holes has `holes = 0`. `holes` is what the page shows; what cannot be counted from it is named in the note. Where the part leaves some of them out on purpose,
`not_modeled` says how many, the note says which, and the generator's not_guaranteed or README names them. Where SolidCraft's hole list
shows one hole as several pieces (a groove splits a bore), `list_splits` says how many extra pieces, and the note says which. The check
expects holes - not_modeled + list_splits. `not_modeled` is only for holes the part does not have, never for one it has and the list leaves
out, and the generator's not_guaranteed then names something as not modeled, not drawn or left out.
`uncounted = "why, in one line"` stands in place of `holes` where the page cannot be counted, or where it can but SolidCraft's hole list
leaves a bore out; the reason then names the page's number and the row of the check that measures that bore. The check says "never
checked" with the reason.
Where an older SolidCraft release splits a stepped or grooved bore of the very same solid differently, `since = "0.70"` in the entry names
the first release the count is compared on; before it the row is "never checked". Only with proof that both releases measure the same part.
It cannot be newer than the newest release CI checks against (the sc_ver matrix in .github/workflows/generator.yml).
A generator from before this rule is named in tools/holes-exempt.toml; that list only gets shorter (tests/test_holes.py has its limit)."""
import re
import tomllib
from pathlib import Path

from . import sc
from .check import GAP, run_measure

COUNTED = {"codes": str, "holes": int, "source": str, "page": str, "note": str}
UNCOUNTED = {"codes": str, "uncounted": str, "source": str, "page": str}
OPTIONAL = {"since": str, "not_modeled": int, "list_splits": int}
NAME = "number of holes, counted on the page"
SINCE = (0, 57)       # SolidCraft 0.55.0 lists fewer or more bores than the part has (slotted bores are missing)
ROOT = Path(__file__).resolve().parent.parent
EXEMPT = ROOT / "tools" / "holes-exempt.toml"


LEFT_OUT = re.compile(r"\b(not (modeled|drawn|cut)|left out)\b", re.I)


def newest_release():
    """(major, minor) of the newest SolidCraft in CI's matrix; tests/test_solidcraft_versions.py holds the other places to it."""
    matrix = re.search(r"^ +sc_ver: \[(.*?)\]", (ROOT / ".github/workflows/generator.yml").read_text(), re.M)[1]
    return max(tuple(int(n) for n in v.split(".")[:2]) for v in re.findall(r"\d+\.\d+\.\d+", matrix))


def expected(row):
    """How many holes SolidCraft's list should show for a counted entry."""
    return row["holes"] - row.get("not_modeled", 0) + row.get("list_splits", 0)


def table(folder):
    path = Path(folder) / "review.toml"
    return tomllib.loads(path.read_text()).get("holes", []) if path.is_file() else []


def rows_for(rows, code):
    return [r for r in rows if re.fullmatch(r["codes"], code)]


def problems(gen, exempt=None):
    """What is wrong with the generator's counts; an empty list when they are complete or the generator is exempt."""
    if exempt is None:
        exempt = tomllib.loads(EXEMPT.read_text())["exempt"] if EXEMPT.is_file() else []
    rows = table(gen.dir)
    if not rows:
        return [] if gen.id in exempt else ["review.toml has no [[holes]]: the second reader counts the holes on the page (runtime/holes.py says how)"]
    out = [f"review.toml has [[holes]]: remove {gen.id} from tools/holes-exempt.toml"] if gen.id in exempt else []
    known = {s.get("id") for s in tomllib.loads((gen.dir / "sources.toml").read_text()).get("source", [])}
    for r in rows:
        fields = UNCOUNTED if "uncounted" in r else COUNTED
        extra = {} if "uncounted" in r else OPTIONAL
        wrong = [f for f, kind in fields.items() if type(r.get(f)) is not kind or r[f] == ""] + sorted(set(r) - set(fields) - set(extra))
        wrong += [f for f, kind in extra.items() if f in r and type(r[f]) is not kind]
        wrong += ["since"] if type(r.get("since")) is str and "since" in extra and not re.fullmatch(r"\d+\.\d+", r["since"]) else []
        if wrong:
            return out + [f"review.toml [[holes]] {r.get('codes')!r}: missing, empty, of the wrong type or unknown: {', '.join(wrong)}"]
        if "since" in r and tuple(int(n) for n in r["since"].split(".")) > newest_release():
            out.append(f"review.toml [[holes]] {r['codes']!r}: since {r['since']} is newer than the newest release CI checks against")
        if "not_modeled" in r and not (1 <= r["not_modeled"] <= r["holes"] and "not modeled" in r["note"]):
            out.append(f"review.toml [[holes]] {r['codes']!r}: not_modeled is 1 to holes, and the note says which are not modeled")
        if "list_splits" in r and not (r["list_splits"] >= 1 and "split" in r["note"]):
            out.append(f"review.toml [[holes]] {r['codes']!r}: list_splits is 1 or more, and the note says which hole is split")
        if r["source"] not in known:
            out.append(f"review.toml [[holes]] {r['codes']!r}: source {r['source']!r} is not in sources.toml")
        try:
            re.compile(r["codes"])
        except re.error as ex:
            return out + [f"review.toml [[holes]] {r['codes']!r}: {ex}"]
    if any("not_modeled" in r for r in rows):
        texts = tomllib.loads((gen.dir / "generator.toml").read_text()).get("guarantee", {}).get("not_guaranteed", [])
        if not any(LEFT_OUT.search(t) for t in texts):
            out.append("review.toml [[holes]] uses not_modeled, but not_guaranteed in generator.toml names nothing as not modeled, not drawn or left out")
    used = set()
    for code in (c.code for c in gen.codes() if c.valid):
        hits = rows_for(rows, code)
        used |= {r["codes"] for r in hits}
        if len(hits) != 1:
            out.append(f"review.toml [[holes]]: {code} matches {len(hits)} entries, not one")
    out += [f"review.toml [[holes]] {r['codes']!r} matches no code of codes.txt" for r in rows if r["codes"] not in used]
    return out


def add_row(result, gen, code, host, out_dir, measure=run_measure, ver=None):
    """Append the comparison to a spec check's rows. Nothing happens for a generator without counts."""
    rows = table(gen.dir) if hasattr(gen, "dir") else []      # tests use bare stand-ins without a folder
    if not rows or not hasattr(result, "rows"):
        return result
    hits = rows_for(rows, code)
    if len(hits) != 1:
        result.true(NAME, False, "review.toml", f"{len(hits)} entries match this code")
        return result
    row = hits[0]
    source = f"{row['source']} p.{row['page']}"
    want = None if "uncounted" in row else expected(row)
    if "uncounted" in row:
        result.rows.append((GAP, NAME, "-", "-", "", source, row["uncounted"]))
        return result
    ver = ver or sc.VER
    release = tuple(int(n) for n in re.findall(r"\d+", ver)[:2])
    if release >= SINCE and "since" in row and release < tuple(int(n) for n in row["since"].split(".")):
        result.rows.append((GAP, NAME, str(want), "-", "", source, f"SolidCraft {ver} splits this bore differently in its hole list; compared from {row['since']}.0 on"))
        return result
    if release < SINCE:
        result.rows.append((GAP, NAME, str(want), "-", "", source, f"SolidCraft {ver} does not list holes reliably; compared from 0.57.0 on"))
        return result
    try:
        found = measure(str(host), [{"command": "inspect.holes", "params": {}}], str(out_dir), "holes")[0]
    except SystemExit as ex:
        if "inspect.holes" not in str(ex) or "nknown command" not in str(ex):
            raise
        result.rows.append((GAP, NAME, str(want), "-", "", source, "this SolidCraft release cannot list holes"))
        return result
    places = ["(" + ", ".join(f"{v + 0.0:.4g}" for v in h["center"]) + f") d {h['diameter']:.4g}" for h in found["holes"]]
    if found.get("unchecked"):
        result.true(NAME, False, source, "a body could not be inspected")
        return result
    note = row["note"]
    if "not_modeled" in row:
        note = f"the page shows {row['holes']}, {row['not_modeled']} of them not modeled: {note}"
    result.eq(NAME, want, len(places), source, note if want == len(places) else "found: " + "; ".join(places))
    return result

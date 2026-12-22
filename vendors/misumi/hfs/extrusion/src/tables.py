"""The design's tables (parametric/hfs-extrusion/tables/*.csv), written from data/*.csv by tools/tables: the rows the code reader
(generator.rhai) looks up. data/ is the single source of every number; these tables are never typed by hand."""
from __future__ import annotations
from runtime.table import read_csv
from . import ext
from .profiles import DATA, CONFLICTS, EDITION, groove_src, ROWS
from .common import SECTION_COLS, LOBED_COLS

# the designs: hfs-extrusion draws the slot-cell profiles from parametric values, hfs-other-shapes the free sections of S33 p.2689 from their sketches
OTHER = "hfs-other-shapes"

def readings(keep) -> list:
    """Every type and size the generator makes, whichever design draws it: what a code with a missing hyphen is compared with (generator.rhai is_code)."""
    rows = [["key", "own", "free", "fixed", "tap_depth", "wrench_h", "wrench_j", "wrench_k", "wrench_d"]]
    for k, p in ext.P.items():
        for t in ext.types_for(k):
            free = f"{t}:{k}" not in ext.FIXED_ONLY
            wrench = [*p.wrench_hjk, "|".join(str(d) for d in p.wrench_d)] if p.wrench_modelled else [""] * 4
            rows.append([f"{t}:{ext.token_of(k)}", "1" if k in keep else "0", "1" if free else "0",
                         "|".join(str(v) for v in ext.FIXED.get((t, k), [])), p.tap[1] if p.tap[0] else "", *wrench])
    return rows

def tables(design: str) -> dict:
    other = design == OTHER
    keep = [k for k, p in ext.P.items() if p.free == other]                    # the profiles this design draws
    prof = [r for r in ROWS if r["key"] in keep]     # profiles.csv merged with series-common.csv: every shared value, once, in each profile's row (RULING E)
    # SolidCraft caps a design table at 64 columns: the geometry only the 2525 and 2550 have goes in a table of its own (lobed.csv)
    cols = [c for c in SECTION_COLS if c != "key"] if not other else \
        [c for c in SECTION_COLS if c in ("tap_thread", "tap_depth", "wrench_h", "wrench_j", "wrench_k", "wrench_d", "groove_d", "groove_angle", "wrench_modelled", "mill_d")]
    # source_conflict: 1 when data/conflicts.csv declares the profile's printed area in conflict (the part text says so); 2 when its moments are declared too
    # groove_page: how the part text names the page that prints the groove when it is not the profile's own ("" = its own page)
    # groove_tail (the free design only): what the part text adds to the sentence on the printed groove (ext.groove_tail)
    # part_note (the free design only): the part text's sentence about what is drawn and not printed (ext.free_note), so the code reader says what the checker says
    sections = [["key"] + cols + ["source_conflict", "groove_page"] + (["groove_tail", "part_note"] if other else []) + ["source", "page", "status"]] + [
        [r["key"]] + [r[c] for c in cols] + [("2" if (r["key"], "moments") in CONFLICTS else "1") if (r["key"], "area") in CONFLICTS else "", groove_src(r["key"])[1]]
        + ([ext.groove_tail(r["key"]) if ext.P[r["key"]].groove_angle else "", ext.free_note(r["key"])] if other else [])
        + [r["cite"].split(" ", 1)[0], EDITION.get(r["cite"].split(" ", 1)[0], "") + r["cite"].split(" ", 1)[1], "verified"] for r in prof]
    src = lambda r: r["cite"].split(" ", 1)[0]
    lobed = [["key"] + LOBED_COLS + ["source", "page", "status"]] + [
        [r["key"]] + [r[c] for c in LOBED_COLS] + [src(r), EDITION.get(src(r), "") + r["cite"].split(" ", 1)[1], "verified"] for r in prof if r["pk_skin"]]
    types = [["key", "type", "series", "material", "surface", "source", "page", "status"]]
    for r in read_csv(DATA / "types.csv"):
        mine = [p for p in r["profiles"].split("|") if p in keep] if r["profiles"] else []
        if r["profiles"] and not mine:
            continue                                        # a type row of the other design's profiles
        keys = [f'{r["type"]}:{p}' for p in mine] if r["profiles"] else [r["type"]]
        types += [[k, r["type"], r["series"], r["material"], r["surface"], r["source"], r["page"], r["status"]] for k in keys]
    not_sold = [r for r in read_csv(DATA / "not_sold.csv") if r["size"] in keep]      # each design refuses the sizes it draws
    params = [["name", "value", "unit", "source", "page", "status"]]
    params += [[r["name"], r["value"], r["unit"], r["source"], r["page"], r["status"]] for r in read_csv(DATA / "params.csv")]
    # HFSR5 is a "valid type, not drawn" for the first design (the catalogue's other-type list it always was in), the second design draws it
    mykeys = set(keep)
    mytypes_of = {sd: {t for t in ext.TYPES_OF[sd] if any(p in mykeys for p, q in ext.P.items() if q.series == sd and t in ext.listed_for(p))} for sd in (5, 6, 8)}
    mytypes = set().union(*mytypes_of.values())
    pre = lambda sd: [(f"types{sd}", sorted(mytypes_of[sd])), ("other_types", sorted(set(ext.OTHER_TYPES) | ({"HFSR5"} if not other else set()))) if sd == 5 else None,
                      (f"profiles{sd}", sorted(k for k in mykeys if ext.P[k].series == sd and not ext.P[k].mill_axis)), (f"not_yet{sd}", sorted(ext.NOT_YET[sd]))]
    derived = [d for sd in (5, 6, 8) for d in pre(sd) if d]      # per series: the types, the profiles and the valid profiles not modelled yet (the 6 series has the 3030, 3060, 3090 and 30120 so far)
    # the lists a refusal prints: the whole generator, so both designs and the checker say the same
    derived += [(f"all_types{sd}", sorted(ext.TYPES_OF[sd])) for sd in (5, 6, 8)] + [(f"all_sizes{sd}", ext.sizes_of(sd)) for sd in (5, 6, 8)]
    derived += [(f"types_{p}", ext.types_for(p)) for p in sorted(mykeys)]      # the types the catalogue sells in each profile
    derived += [(f"fixed_{t}_{p}", [str(v) for v in ls]) for (t, p), ls in sorted(ext.FIXED.items()) if p in mykeys]   # K lengths (data/fixed.csv)
    # which design owns a code: the (type, size) pairs and the types only the other design sells. A design refuses a code of the other design with the
    # host's own "not an ... ordering code" message, so the other design's refusal (or acceptance) is the one that counts.
    theirs = {k for k, p in ext.P.items() if p.free != other}
    their_pairs = sorted(f"{t}:{ext.token_of(k)}" for k in theirs for t in ext.listed_for(k))
    their_types = {t for k in theirs for t in ext.listed_for(k)}
    # one row per type (other_pairs_<type>: the size tokens), since SolidCraft refuses a table cell over 512 characters
    pair_types = sorted({p.split(":")[0] for p in their_pairs})
    derived += [("other_pair_types", pair_types)] + [(f"other_pairs_{t}", sorted(p.split(":", 1)[1] for p in their_pairs if p.split(":")[0] == t)) for t in pair_types]
    # the sizes of each series only the other design draws: it answers for them whatever the type
    sizes = lambda keys, sd: {ext.token_of(k) for k in keys if ext.P[k].series == sd and not ext.P[k].mill_axis}
    derived += [(f"other_sizes{sd}", sorted(sizes(theirs, sd) - sizes(mykeys, sd))) for sd in (5, 6, 8)]
    derived += [("other_only_types", sorted(their_types - (mytypes - {"HFSR5"} if not other else mytypes)))]
    where = "p.2689 (the other shapes; the 6 series: S34 p.571, S36 p.573 to p.577)" if other else "p.529 / p.530 (the 2060 and 2080 rows: S31 p.2688)"
    params += [[n, "|".join(v), "", "S33" if other else "S1", where, "labeled"] for n, v in derived]
    params += [["not_sold_types", "|".join(sorted({r["type"] for r in not_sold})), "",
                "|".join(sorted({r["source"] for r in not_sold})),
                "; ".join(sorted({r["page"] for r in not_sold})), "published"]]
    # the HFSP5 sizes this design draws (milled_sizes: every size the page sells, for the refusal that lists them): the HFS5 section each is cut from (the reader looks its section up by that key), the milled depth, the axis the
    # two milled faces are normal to, and the printed A and T (data/milled.csv, merged with series-common.csv mill_d)
    milled = [["key", "size", "base", "axis", "mill", "a", "t", "source", "page", "status"]] + [
        [k, p.size, p.base, p.mill_axis, repr(p.mill), repr(p.size_a), repr(p.size_t), p.page.split(" ", 1)[0], p.edition + p.page.split(" ", 1)[1], "verified"]
        for k, p in sorted(ext.P.items()) if p.mill_axis and k in mykeys]
    params += [["milled_sizes", "|".join(sorted(p.size for p in ext.P.values() if p.mill_axis)), "", "S35", "p.2690 product table", "labeled"]]
    out = {"readings.csv": readings(keep), "sections.csv": sections, "types.csv": types, "params.csv": params}
    if not_sold:
        header = ["key", "type", "size", "message", "source", "page", "status"]
        out["not_sold.csv"] = [header] + [[r[c] for c in header] for r in not_sold]
    if any(len(r) > 1 for r in milled[1:]):
        out["milled.csv"] = milled
    if not other:
        out["lobed.csv"] = lobed
    return out

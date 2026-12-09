"""The design's tables (parametric/hfs-extrusion/tables/*.csv), written from data/*.csv by tools/tables: the rows the code reader
(generator.rhai) looks up. data/ is the single source of every number; these tables are never typed by hand."""
from __future__ import annotations
from runtime.table import read_csv
from . import ext
from .profiles import DATA, CONFLICTS, EDITION, GROOVE_SRC, ROWS
from .common import SECTION_COLS, LOBED_COLS

# the designs: hfs-extrusion draws the slot-cell profiles from parametric values, hfs-other-shapes the free sections of S33 p.2689 from their sketches
OTHER = "hfs-other-shapes"

def tables(design: str) -> dict:
    other = design == OTHER
    keep = [k for k, p in ext.P.items() if p.free == other]                    # the profiles this design draws
    prof = [r for r in ROWS if r["key"] in keep]     # profiles.csv merged with series-common.csv: every shared value, once, in each profile's row (RULING E)
    # SolidCraft caps a design table at 64 columns: the geometry only the 2525 and 2550 have goes in a table of its own (lobed.csv)
    cols = [c for c in SECTION_COLS if c != "key"] if not other else \
        [c for c in SECTION_COLS if c in ("tap_thread", "tap_depth", "wrench_h", "wrench_j", "wrench_k", "wrench_d", "groove_d", "groove_angle", "wrench_modelled")]
    # source_conflict: 1 when data/conflicts.csv declares the profile's printed area in conflict (the part text says so); 2 when its moments are declared too
    # groove_page: how the part text names the page that prints the groove when it is not the profile's own ("" = its own page)
    sections = [["key"] + cols + ["source_conflict", "groove_page", "source", "page", "status"]] + [
        [r["key"]] + [r[c] for c in cols] + [("2" if (r["key"], "moments") in CONFLICTS else "1") if (r["key"], "area") in CONFLICTS else "", GROOVE_SRC[r["cite"].split(" ", 1)[0]][1],
                                             r["cite"].split(" ", 1)[0], EDITION.get(r["cite"].split(" ", 1)[0], "") + r["cite"].split(" ", 1)[1], "verified"] for r in prof]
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
    params = [["name", "value", "unit", "source", "page", "status"]]
    params += [[r["name"], r["value"], r["unit"], r["source"], r["page"], r["status"]] for r in read_csv(DATA / "params.csv")]
    # HFSR5 is a "valid type, not drawn" for the first design (the catalogue's other-type list it always was in), the second design draws it
    mykeys = set(keep)
    mytypes = {t for t in ext.TYPES5 if any(p in mykeys for p in ext.PROFILES[5] if t in ext.types_for(p))}
    derived = [("types5", sorted(mytypes)), ("other_types", sorted(set(ext.OTHER_TYPES) | ({"HFSR5"} if not other else set()))), ("profiles5", sorted(mykeys)),
               ("not_yet5", sorted(ext.NOT_YET[5]))]
    derived += [(f"types_{p}", ext.types_for(p)) for p in sorted(mykeys)]      # the types the catalogue sells in each profile
    derived += [(f"fixed_{t}_{p}", [str(v) for v in ls]) for (t, p), ls in sorted(ext.FIXED.items()) if p in mykeys]   # K lengths (data/fixed.csv)
    # which design owns a code: the (type, size) pairs and the types only the other design sells. A design refuses a code of the other design with the
    # host's own "not an ... ordering code" message, so the other design's refusal (or acceptance) is the one that counts.
    theirs = {k for k, p in ext.P.items() if p.free != other}
    their_pairs = sorted(f"{t}:{ext.token_of(k)}" for k in theirs for t in ext.types_for(k))
    their_types = {t for k in theirs for t in ext.types_for(k)}
    derived += [("other_pairs", their_pairs), ("other_only_types", sorted(their_types - (mytypes - {"HFSR5"} if not other else mytypes)))]
    where = "p.2689 (the other shapes)" if other else "p.529 / p.530 (the 2060 and 2080 rows: S31 p.2688)"
    params += [[n, "|".join(v), "", "S33" if other else "S1", where, "labelled"] for n, v in derived]
    out = {"sections.csv": sections, "types.csv": types, "params.csv": params}
    if not other:
        out["lobed.csv"] = lobed
    return out

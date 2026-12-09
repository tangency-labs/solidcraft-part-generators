"""The design's tables (parametric/hfs-extrusion/tables/*.csv), written from data/*.csv by tools/tables: the rows the code reader
(generator.rhai) looks up. data/ is the single source of every number; these tables are never typed by hand."""
from __future__ import annotations
from runtime.table import read_csv
from . import ext
from .profiles import DATA, CONFLICTS, EDITION, GROOVE_SRC, ROWS
from .common import SECTION_COLS, LOBED_COLS

def tables(design: str) -> dict:
    prof = ROWS                      # profiles.csv merged with series-common.csv: every shared value, once, in each profile's row (RULING E)
    # SolidCraft caps a design table at 64 columns: the geometry only the 2525 and 2550 have goes in a table of its own (lobed.csv)
    cols = [c for c in SECTION_COLS if c != "key"]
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
        keys = [f'{r["type"]}:{p}' for p in r["profiles"].split("|")] if r["profiles"] else [r["type"]]
        types += [[k, r["type"], r["series"], r["material"], r["surface"], r["source"], r["page"], r["status"]] for k in keys]
    params = [["name", "value", "unit", "source", "page", "status"]]
    params += [[r["name"], r["value"], r["unit"], r["source"], r["page"], r["status"]] for r in read_csv(DATA / "params.csv")]
    derived = [("types5", sorted(ext.TYPES5)), ("other_types", sorted(ext.OTHER_TYPES)), ("profiles5", sorted(ext.PROFILES[5])),
               ("not_yet5", sorted(ext.NOT_YET[5]))]
    derived += [(f"types_{p}", ext.types_for(p)) for p in sorted(ext.PROFILES[5])]      # the types the catalogue sells in each profile
    derived += [(f"fixed_{t}_{p}", [str(v) for v in ls]) for (t, p), ls in sorted(ext.FIXED.items())]   # K lengths (data/fixed.csv)
    params += [[n, "|".join(v), "", "S1", "p.529 / p.530 (the 2060 and 2080 rows: S31 p.2688)", "labelled"] for n, v in derived]
    return {"sections.csv": sections, "lobed.csv": lobed, "types.csv": types, "params.csv": params}

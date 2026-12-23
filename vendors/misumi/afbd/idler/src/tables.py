"""Reader tables of the design, written from data/ (tools/tables): the types, the sizes with what the part text states, and the values each W has."""
from .catalogue import NOT_MODELED, SIZES, TYPES, WIDTHS


def _belt(row):
    codes = [f"{unit} code {row[column]}" for unit, column in (("inch", "belt_inch"), ("mm", "belt_mm")) if row[column] != "none"]
    return ", ".join(codes)


def tables(design):
    if design != "smooth-idler":
        raise ValueError(design)
    type_columns = ["key", "flanged", "column", "ring", "material", "flange_material", "bearing_material", "surface", "page"]
    return {
        "types.csv": [type_columns] + [[str(t[c]) for c in type_columns] for t in TYPES.values()],
        "other_types.csv": [["key", "page"]] + [[k, str(t["page"])] for k, t in NOT_MODELED.items()],
        "sizes.csv": [["key", "bearings", "ring_rtws", "ring_rtwn", "aluminum", "steel", "belt"]] + [
            [k, f"{r['bearing']}ZZ" + (" x 2" if r["table"] == "both" else ""), r["ring_rtws"] or "none", r["ring_rtwn"] or "none", "yes", r["steel"], _belt(r)]
            for k, r in SIZES.items()],
        "widths.csv": [["key", "nominals"]] + [["W" + w, "|".join(v) + "|"] for w, v in WIDTHS.items()],
        "lists.csv": [["key", "items"], ["widths", "|".join(WIDTHS)], ["types", "|".join(TYPES)]],
    }

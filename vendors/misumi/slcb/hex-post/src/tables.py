"""Reader tables of the designs, written from data/ (tools/tables)."""
from .catalogue import DRAWING, NOT_PRINTED, SHORT_STUD, SIZES, TAP, TOLERANCE, TYPES, shown

FORMS = {"slcb-tapped-post": ("small", "selectable", "length", "threads"), "slcb-stud-post": ("stud",)}
COLUMNS = ("form", "only_b", "not_b", "threads_type", "configurable_type", "material", "surface", "page")


def tables(design):
    if design not in FORMS:
        raise ValueError(design)
    forms = FORMS[design]
    out = {"types.csv": [["key", *COLUMNS]] + [[t, *(r[c] for c in COLUMNS)] for t, r in TYPES.items() if r["form"] in forms]}
    out["sizes.csv"] = [["key", "lengths", "thread", "depth", "threads"]] + [
        [f"{form}-{b}", *(r.get(c, "") for c in ("lengths", "M", "depth", "threads"))]
        for form in forms for b, r in SIZES[form].items()]
    out["taps.csv"] = [["key", "drill"]] + [[k, r["drill"]] for k, r in TAP.items()]
    out["lists.csv"] = [["key", "items"]] + [[form, "|".join(SIZES[form])] for form in forms]
    out["tolerance.csv"] = [["key", "l_from", "l_to", "normal", "lkc"]] + [
        [k, *(r[c] for c in ("l_from", "l_to", "normal", "lkc"))] for k, r in TOLERANCE.items()]
    if design == "slcb-stud-post":
        out["short.csv"] = [["key", "depth"]] + [[k, r["depth"]] for k, r in SHORT_STUD.items()]
    else:
        out["ranges.csv"] = [["key", "l_min", "l_max"]] + [
            [f"{form}-{b}", r["l_min"], r["l_max"]] for form in ("length", "threads") for b, r in SIZES[form].items()]
        out["drawing.csv"] = [["key", "value"]] + [[k, shown(v)] for k, v in DRAWING.items()]
        out["absent.csv"] = [["key", "page", "reason"]] + [[k, r["page"], r["reason"]] for k, r in NOT_PRINTED.items()]
    return out

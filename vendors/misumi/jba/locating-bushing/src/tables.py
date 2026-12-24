"""Reader tables of the four designs, written from data/ (tools/tables). The outside and bore deviations are the middle of the printed limits."""
from .catalogue import BORE, DESIGNS, DRAWING, MADE, NOT_OFFERED, OUTSIDE, STOCK, TYPES, band


def _text(value):
    return f"{value:g}" if isinstance(value, float) else str(value)


def _middle(table, nominal, prefix):
    return f"{sum(band(table, nominal, prefix)) / 2:.4f}"


def _limits(table, nominal, prefix):
    low, high = band(table, nominal, prefix)
    return "/".join(f"{v:+.3f}" if v else "0" for v in (high, low))


def _sizes(data, groups, bore, flanged):
    size = "d" if data is STOCK else "D"
    names = ["lengths", "starred", "not_for"] if data is STOCK else ["p_min", "p_max", "l_min", "l_max"]
    names = ["D", *names, "R"] + (["T"] if flanged else [])
    fits = ["p6", "m6"] if data is STOCK else ["p6", "m6", "h7"]
    head = ["key", *names, *fits, *bore, *(f + "_limits" for f in [*fits, *bore])]
    rows = []
    for r in data.values():
        if r["group"] in groups:
            tables = [(OUTSIDE, r["D"], f) for f in fits] + [(BORE, r.get("d"), b) for b in bore]
            rows.append([r["key"], *(_text(r[n]) for n in names), *(_middle(*t) for t in tables), *(_limits(*t) for t in tables)])
    return [head, *rows], {g: "|".join(str(r[size]) for r in data.values() if r["group"] == g) for g in groups}


def tables(design):
    groups = [g for g, d in DESIGNS.items() if d == design]
    if not groups:
        raise ValueError(design)
    data = MADE if design.endswith("-configurable") else STOCK
    columns = ["group", "fit", "bore_fit", "material", "surface", "hardness", "page"] + ([] if data is MADE else ["size_other", "star_other"])
    sizes, lists = _sizes(data, groups, [] if data is MADE else ["plain", "nickel"], design.startswith("jba-flanged"))
    out = {"types.csv": [["key", *columns]] + [[k, *(str(t[c]) for c in columns)] for k, t in TYPES.items() if t["group"] in groups],
           "sizes.csv": sizes, "lists.csv": [["key", "items"], *([g, items] for g, items in lists.items())]}
    if data is MADE:
        out["drawing.csv"] = [["key", "value"]] + [[k, _text(v)] for k, v in DRAWING.items()]
    if design == "jba-flanged-configurable":
        out["older.csv"] = [["key", "other", "page"]] + [[k, r["other"], str(r["page"])] for k, r in NOT_OFFERED.items()]
    return out

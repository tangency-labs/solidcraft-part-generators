"""Reader tables of the design, written from data/ (tools/tables): one row per D and B of each series with the types that have a dot, the
D and B lists, and the types."""
from .catalogue import DRAWING, LINES, TYPES, diameters, starred, widths

PREFIX = {"standard": "S", "wide": "W", "compact": "J"}


def tables(design):
    if design != "set-screw-collar":
        raise ValueError(design)
    sizes = [["key", "star", "line_all_star", "dots"]]
    for series, rows in LINES.items():
        types = [t for t, kind in TYPES.items() if kind["series"] == series]
        for row in rows.values():
            every = all(starred(row, b) for b in row["B"].split("|"))
            for b in row["B"].split("|"):
                sizes.append([f"{PREFIX[series]}{row['D']}-{b}", "yes" if starred(row, b) else "no", "yes" if every else "no",
                              "|".join(t for t in types if row[t] == "yes")])
    return {
        "sizes.csv": sizes,
        "widths.csv": [["key", "B_list"]] + [[f"{PREFIX[s]}{d}", "|".join(widths(s, d))] for s in LINES for d in diameters(s)],
        "types.csv": [["key", "series", "prefix", "material", "surface", "accessory", "page"]] + [
            [t, k["series"], PREFIX[k["series"]], k["material"], k["surface"], k["accessory"], k["page"]] for t, k in TYPES.items()],
        "lists.csv": [["key", "items"]] + [[s, "|".join(diameters(s))] for s in LINES] + [
            [f"{s}_types", "|".join(t for t, k in TYPES.items() if k["series"] == s)] for s in LINES],
        "drawing.csv": [["key", "value"]] + [[k, f"{DRAWING[k]:g}"] for k in ("knob_d_min", "knob_d_max", "knob_b_min", "knob_b_max")],
    }

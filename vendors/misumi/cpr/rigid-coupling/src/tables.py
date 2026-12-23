"""Reader tables of the two designs, written from data/ (tools/tables)."""
from .catalogue import FIGURE, SCALED, SIZES, TYPES, bores, sizes_of


def tables(design):
    if design not in SIZES:
        raise ValueError(design)
    head, rows = ["key", "bores"], [[k, "|".join(bores(design, k))] for k in SIZES[design]]
    if design == "clamp":
        head.append("relief_tenths")
        rows = [r + [round(10 * float(SCALED[design][r[0]]["relief"]))] for r in rows]
    out = {
        "sizes.csv": [head] + rows,
        "types.csv": [["key", "design", "sizes", "material", "finish", "screws"]] +
                     [[k, r["design"], "|".join(sizes_of(k)), r["material"], r["finish"], r["screws"]] for k, r in TYPES.items()],
    }
    if design == "clamp":
        # hundredths of a point as drawn: the groove end against d2
        out["figure.csv"] = [["key", "value"]] + [[k, round(100 * FIGURE[k])] for k in ("clamp_relief", "clamp_d2")]
    return out

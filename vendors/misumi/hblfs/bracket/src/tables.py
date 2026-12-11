"""Reproducible design tables; shared values come from the extrusion data."""
from .bracket import DATA, read, series_values


def tables(design):
    if design != "hblfs-bracket":
        raise ValueError(design)
    out = {}
    for name in ("sizes", "types", "accessories", "compatibility", "casting", "materials"):
        rows = read(DATA / (name + ".csv"))
        cols = list(rows[0])
        out[name + ".csv"] = [cols] + [[r[c] for c in cols] for r in rows]
    cols = ["key", "mouth", "lip", "cavity", "depth", "core"]
    out["series.csv"] = [cols] + [[s] + [series_values(s)[c] for c in cols[1:]] for s in ("6", "8")]
    return out

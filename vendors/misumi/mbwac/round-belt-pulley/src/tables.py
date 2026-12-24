"""Reader tables of the two designs, written from data/ (tools/tables)."""
from .catalogue import NOT_OFFERED, SIZES, TYPES, cut_diameter, dc_radii, pitches, radii, radii_of


def tables(design):
    if design not in SIZES:
        raise ValueError(design)
    rows = SIZES[design].values()
    own = ["bore_min", "bore_max"] if design == "pulley" else ["bearing"]
    outside = "D1" if design == "pulley" else "D"
    all_pitches = sorted({r["PD"] for r in rows}, key=int)
    types = [[k, r["type"], "", ""] for k, r in NOT_OFFERED.items() if TYPES[r["type"]]["design"] == design]
    return {
        "sizes.csv": [["key", *own, "rim_d", "cut", "belt"]] + [
            [r["key"], *(r[c] for c in own), r[outside], "yes" if cut_diameter(design, r) else "no", r["belt"]]
            for r in rows],
        "cuts.csv": [["key", "dc_d"]] + [[r["key"], f"{cut_diameter(design, r):g}"] for r in rows if cut_diameter(design, r)],
        "radii.csv": [["key", "pitches"]] + [[r, "|".join(pitches(design, r))] for r in radii(design)],
        "pitches.csv": [["key", "radii"]] + [[p, "|".join(radii_of(design, p))] for p in all_pitches],
        "types.csv": [["key", "meant", "material", "surface"]] + [
            [k, k, r["material"], r["surface"]] for k, r in TYPES.items() if r["design"] == design] + types,
        "lists.csv": [["key", "items"], ["radii", "|".join(radii(design))], ["dc_radii", "|".join(dc_radii(design))]],
    }

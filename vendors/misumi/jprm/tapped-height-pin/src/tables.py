"""Reader tables of the two designs, written from data/ (tools/tables). L ranges are in hundredths of a millimeter, W in mm."""
from .catalogue import DRAWING, FLATS, HEXES, ROUNDS, TYPES, scaled


def _size(key, row):
    return [key, str(scaled(row["L_min"], 2)), str(scaled(row["L_max"], 2)), f"{row['M']}, {row['l']} mm deep"]


def tables(design):
    hexagon = {"jprm-hex": True, "jprm-round": False}[design]
    out = {"types.csv": [["key", "shape", "material", "surface", "hardness"]] + [
        [k, t["shape"], t["material"], t["surface"], t["hardness"]] for k, t in TYPES.items() if (t["shape"] == "hex") == hexagon]}
    if hexagon:
        out["sizes.csv"] = [["key", "L_min", "L_max", "tap"]] + [_size(k, r) for k, r in HEXES.items()]
        out["lists.csv"] = [["key", "items"], ["hex", ", ".join(HEXES)]]
        return out
    out["sizes.csv"] = [["key", "L_min", "L_max", "tap", "W_min", "W_max"]] + [
        [*_size("F" + k, r), "0", "0"] for k, r in ROUNDS.items()] + [[*_size("W" + k, r), str(r["W_min"]), str(r["W_max"])] for k, r in FLATS.items()]
    out["lists.csv"] = [["key", "items"], ["round", ", ".join(ROUNDS)], ["flats", ", ".join(FLATS)]]
    out["drawing.csv"] = [["key", "value"], *([k, str(DRAWING[k])] for k in ("chamfer", "chamfer_small"))]
    return out

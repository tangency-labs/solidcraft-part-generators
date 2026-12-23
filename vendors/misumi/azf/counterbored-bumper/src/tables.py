"""Reader tables of the two designs, written from data/ (tools/tables)."""
from .catalogue import BANDS, COLLARS, COLLAR_TYPES, COLORS, LIMITS, TYPES, offered_diameters


def _pick(rows, columns):
    return [["key", *columns]] + [[k, *(str(r[c]) for c in columns)] for k, r in rows.items()]


def tables(design):
    if design == "bumper":
        return {
            "types.csv": _pick(TYPES, ["material", "hardness", "color", "color_field", "d_max", "l_max", "page"]),
            "bands.csv": _pick(BANDS, ["d_min", "d_max", "d_step", "v_min", "v_max", "h_min", "l_min", "l_max"]),
            "limits.csv": [["key", "value"]] + [[k, str(v)] for k, v in LIMITS.items()],
            "colors.csv": _pick(COLORS, ["name"]),
            "lists.csv": [["key", "items"], ["bands", "|".join(BANDS)], ["colors", "|".join(COLORS)], ["diameters", offered_diameters()]],
        }
    if design == "collar":
        return {
            "types.csv": [["key", "material", "surface", "page", "numbers"]] + [
                [k, r["material"], r["surface"], str(r["page"]), "|".join(n for n, c in COLLARS.items() if k in c["types"].split("|"))]
                for k, r in COLLAR_TYPES.items()],
            "sizes.csv": _pick(COLLARS, ["types"]),
        }
    raise ValueError(design)

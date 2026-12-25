"""Reader tables of the two designs, written from data/ (tools/tables)."""
from .catalogue import SIZES, TYPES, example, form, heights, letter

INNER = {"spgcc-spring-washer": "N", "spgcc-tapped-spring-washer": "M"}


def tables(design):
    types = [k for k in TYPES if letter(k) == INNER[design]]
    series = {TYPES[k]["series"] for k in types}
    return {
        "types.csv": [["key", "material", "surface", "series", "flange", "page", "sizes", "form", "example"]] + [
            [k, *(TYPES[k][c] for c in ("material", "surface", "series", "flange", "page")), "|".join(heights(k)), form(k), example(k)] for k in types],
        "sizes.csv": [["key", "d_min", "d_max", "offered", "L", "T", "B"]] + [
            [k, *(r[c] for c in ("d_min", "d_max", "offered", "L", "T", "B"))] for k, r in SIZES.items() if r["series"] in series],
    }

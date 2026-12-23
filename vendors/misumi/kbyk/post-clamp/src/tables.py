"""Reader tables of the two designs, written from data/ (tools/tables)."""
from .catalogue import COMPONENTS, LENGTHS, PARALLEL, PARALLEL_D, PARALLEL_TYPES, SQUARE, SQUARE_TYPES


def _text(value):
    return "" if value is None else str(value)


def _types(columns, types):
    return [["key", *columns, "page"]] + [[k, *(_text(t[c]) for c in columns), str(t["page"])] for k, t in types.items()]


def tables(design):
    if design == "kbyk-parallel-clamp":
        sets = [t for t, kind in PARALLEL_TYPES.items() if kind["post"] == "yes"]
        return {
            "types.csv": _types(["post", "material", "surface", "post_material", "post_surface"], PARALLEL_TYPES),
            "sizes.csv": [["key", "B"]] + [[k, str(r["B"])] for k, r in PARALLEL.items()],
            "lengths.csv": [["key", *sets]] + [[d, *(LENGTHS[d][t] for t in sets)] for d in PARALLEL_D],
            "lists.csv": [["key", "items"], ["d", "|".join(PARALLEL_D)]],
            "components.csv": [["key", "material"]] + [[k, c["material"]] for k, c in COMPONENTS.items()],
        }
    if design == "kbyk-square-clamp":
        return {
            "types.csv": _types(["right_bore", "material", "surface", "accessories"], SQUARE_TYPES),
            "sizes.csv": [["key", "W"]] + [[k, str(r["W"])] for k, r in SQUARE.items()],
            "lists.csv": [["key", "items"], ["d", "|".join(SQUARE)]],
        }
    raise ValueError(design)

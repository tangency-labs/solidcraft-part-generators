"""Reader tables of the design, written from data/ (tools/tables): the types, the offered lengths of each type and D, the sizes."""
from .catalogue import DRAWN, TYPES, offered


def tables(design):
    if design != "round-magnet":
        raise ValueError(design)
    types = ["key", "material", "heat_c", "surface", "magnetized", "pole_color"]
    lengths = [["key", "L_list"]]
    for typ in TYPES:
        lengths += [[f"{typ}-{D}", "|".join(values)] for D, values in offered(typ).items()]
    return {"types.csv": [types + ["D_list"]] + [[kind[c] for c in types] + ["|".join(offered(typ))] for typ, kind in TYPES.items()],
            "lengths.csv": lengths,
            "sizes.csv": [["key", "D", "L"]] + [[r["key"], r["D"], r["L"]] for r in DRAWN]}

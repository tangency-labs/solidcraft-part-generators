"""Reader tables of each design, written from data/ (tools/tables): the types, the loads and the sizes with a reason of their own."""
from .catalogue import REFUSED, TYPES, load, sizes

DRAWN = {
    "bms-hex-plunger": "The body with its hex socket and the ball.",
    "bms-slotted-plunger": "The body with its slot (depth scaled from the drawing) and the ball.",
    "bms-adjustable-plunger": "The body with its threaded bore, the ball and both nuts at the shipping position C; the screwdriver slits are not drawn.",
}


def drawn(typ, kind):
    if kind["row"] == "R":
        return "The body with its hex socket and the h hole (length scaled from the drawing), and the ball."
    return DRAWN[kind["design"]]


def tables(design):
    types = {t: k for t, k in TYPES.items() if k["design"] == design}
    if not types:
        raise ValueError(design)
    columns = ["key", "row", "name", "material", "ball", "spring", "surface", "sizes", "page"]
    return {
        "types.csv": [columns + ["drawn"]] + [[k[c] for c in columns] + [drawn(t, k)] for t, k in types.items()],
        "loads.csv": [["key", "load"]] + [[t + s, load(t, s)] for t in types for s in sizes(t)],
        "refused.csv": [["key", "reason", "instead"]] + [[k, r["reason"], r["instead"]] for k, r in REFUSED.items() if k[:-1] in types],
    }

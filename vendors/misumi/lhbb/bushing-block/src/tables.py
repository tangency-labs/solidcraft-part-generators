"""Reader tables of the design, written from data/ (tools/tables): the types, the sizes with their bushing and the lists of dr by block style and by type."""
from .catalogue import NOT_MODELED, SIZES, TYPES, offered_as, sizes_of


def tables(design):
    if design != "bushing-block":
        raise ValueError(design)
    styles = ("double", "medium", "long")
    return {
        "types.csv": [["key", "style", "bushing", "holes", "temperature", "material", "surface"]]
        + [[k, t["style"], t["bushing"], t["holes"], t["temperature"], t["material"], t["surface"]] for k, t in TYPES.items()],
        "sizes.csv": [["key", "double", "medium", "long", "thread", "P"]]
        + [[k, *(r[f"L_{s}"] for s in styles), r["M"], r["P"]] for k, r in SIZES.items()],
        "clamp.csv": [["key", "page"]] + [[k, str(t["page"])] for k, t in NOT_MODELED.items()],
        "lists.csv": [["key", "items", "last"]] + [[k, "|".join(v), v[-1]] for k, v in
                                                   [(s, sizes_of(s)) for s in styles] + [(typ, offered_as(typ)) for typ in TYPES]],
    }

"""Reader tables of the two designs, written from data/ (tools/tables): the types, the listed D and P or L, the included screws and the limits."""
from .catalogue import DESIGNS, SIZES, TYPES, lengths, offered


def _limits(upper, lower):
    return f"{upper:+g}/{lower:+g} mm".replace("/+0 ", "/0 ")


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    types = {k: t for k, t in TYPES.items() if t["design"] == design}
    sizes = SIZES[design]
    makers = {d: [t for t in types if d in offered(t)] for d in sizes}
    return {
        "design.csv": [["key", "value"], ["letter", DESIGNS[design]]],
        "types.csv": [["key", "material", "surface", "sizes", "screw_note"]] + [
            [k, t["material"], t["surface"], str(t["sizes"]), t["screw_note"] or ""] for k, t in types.items()],
        "sizes.csv": [["key", "lengths", "makers", "screws", "bore_limits", "rod_limits"]] + [
            [d, "|".join(lengths(design, d)), "|".join(makers[d]), f"{r['screws']} hex socket head cap screw{'s' if r['screws'] > 1 else ''} {r['screw']}",
             _limits(r["D_upper"], 0), _limits(r["D1_upper"], r["D1_lower"])] for d, r in sizes.items()],
    }

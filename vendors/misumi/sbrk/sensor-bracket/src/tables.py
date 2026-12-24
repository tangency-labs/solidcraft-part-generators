"""Reader tables of the five designs, written from data/ (tools/tables): the types, the offered codes with the reason of the ones that are not
made, and for the rods the printed ranges."""
from .catalogue import DRAWING, FINITE, REASON, RODS, TYPES, made, offered

KIND = ["key", "base", "form", "page"]
TEXTS = ["material", "surface", "accessory"]
ROD = ["key", "base", "M", "L_min", "L_max", "tail"]


def tables(design):
    figure = design.removeprefix("sbrk-")
    kinds = {t: k for t, k in TYPES.items() if k["figure"] == figure}
    if not kinds or design == figure:
        raise ValueError(design)
    rod = figure == "flag-rod"
    line = lambda t, k: [str(k[c]) for c in KIND] + ["" if rod else offered(t)] + [str(k[c]) for c in TEXTS]
    out = {"types.csv": [KIND + ["offered"] + TEXTS] + [line(t, k) for t, k in kinds.items()]}
    if rod:
        out["rods.csv"] = [ROD] + [[str(r[c]) for c in ROD] for r in RODS.values()]
        out["drawing.csv"] = [["key", "value"]] + [[k, str(DRAWING[k])] for k in ("rod_flat", "dgsf_flat_gap")]
    else:
        out["parts.csv"] = [["key", "part_type", "made", "reason"]] + [
            [key, r["part_type"], "yes" if made(r) else "no", "" if made(r) else REASON + offered(r["part_type"])] for key, r in FINITE.items() if r["part_type"] in kinds]
    return out

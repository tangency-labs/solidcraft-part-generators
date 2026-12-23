"""Reader tables of the four designs, written from data/ (tools/tables): the types of the design and their lengths."""
from .catalogue import NAMES, TYPES, lengths_of, page_number, pitch_of, sizes

TITLES = {"strcb-stopper-bolt": "stopper bolt", "strcb-stopper-screw": "stopper screw",
          "strcb-round-head": "round head locating bolt", "strcb-round-tip": "round tip locating bolt"}


def tables(design):
    if design not in NAMES:
        raise ValueError(design)
    columns = ["key", "sizes", "suffix", "page", "lc", "m3", "base", "title", "material", "hardness", "surface", "nut"]
    types, lengths = [columns], [["key", "lengths", "pitch"]]
    for key, kind in TYPES.items():
        if kind["design"] != design:
            continue
        suffix = kind["thread"] + ("H" if kind["socket"] == "yes" and design != "strcb-stopper-screw" else "")
        title = ("hex socket " if kind["socket"] == "yes" and design != "strcb-stopper-screw" else "") + TITLES[design]
        row = dict(kind, suffix=suffix, page=page_number(key), lc="yes" if kind["group"] == "ST" else "no", title=title)
        types.append([row[c] for c in columns])
        lengths += [[key + size, "|".join(lengths_of(key, size)), str(pitch_of(key, size))] for size in sizes(key)]
    return {"types.csv": types, "lengths.csv": lengths}

"""Reader tables of the three designs, written from data/ (tools/tables): the types, and per size the printed lengths or length ranges."""
from .catalogue import HEADS, LISTS, RANGES, TYPES

DESIGNS = {"button-cover-screw": ("CBBT", "FCBBS"), "socket-cover-screw": ("FGUTM", "FGUTS", "GUTBG", "GUTBT"),
           "knurled-cover-screw": ("FRNCS",)}
RANGE = ("thread_min", "thread_max", "length_min", "length_max")


def _limits(key):
    """Shortest and longest thread length and L of a size: the printed range, or the ends of the printed lists."""
    if key in RANGES:
        return [str(RANGES[key][c]) for c in RANGE]
    threads, lengths = list(LISTS[key]), [length for listed in LISTS[key].values() for length in listed]
    return [pick(texts, key=float) for texts in (threads, lengths) for pick in (min, max)]


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    types = DESIGNS[design]
    families = {TYPES[t]["family"] for t in types}
    columns = ["name", "family", "style", "material", "surface", "strength_class", "page"]
    sizes = lambda family: "|".join(f"M{r['M']}" for r in HEADS.values() if r["family"] == family)
    return {
        "types.csv": [["key", *columns, "sizes"]] + [[t, *(str(TYPES[t][c]) for c in columns), sizes(TYPES[t]["family"])] for t in types],
        # lists: <thread length>:<L>/<L>, one entry per printed thread length; empty for the types with length ranges. The reader judges a code
        # of a type with lists by the list alone.
        "sizes.csv": [["key", "lists", *RANGE]] + [
            [key, "|".join(f"{t}:{'/'.join(v)}" for t, v in LISTS.get(key, {}).items()),
             *_limits(key)] for key, r in HEADS.items() if r["family"] in families],
    }

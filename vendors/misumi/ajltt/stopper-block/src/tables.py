"""Reader tables of the designs, written from data/ (tools/tables)."""
from .catalogue import DESIGNS, PITCH, SIZES, TAPS, TWO, TYPES, UNLISTED


def _types(design):
    return [["key", "thread", "material", "surface", "page"]] + [
        [k, t["thread"], t["material"], t["surface"], str(t["page"])] for k, t in TYPES.items() if t["design"] == design]


def tables(design):
    name = design.removeprefix("ajltt-")
    if name not in DESIGNS:
        raise ValueError(design)
    out = {"types.csv": _types(name)}
    if name == "two-hole":
        out["sizes.csv"] = [["key", "M_list", "MS_list", "MA_list", "heights", "d1", "d2", "l"]] + [
            [str(k), *(str(r[c]) for c in ("M_list", "MS_list", "MA_list", "heights", "d1", "d2", "l"))] for k, r in TWO.items()]
        out["holes.csv"] = [["key", "designation", "tap", "code"]] + [
            [k, t["designation"], f"{t['tap']:g}", str(int(k.rstrip("F")) + (100 if k.endswith("F") else 0))] for k, t in TAPS.items()]
        out["lists.csv"] = [["key", "items"], ["no", "|".join(str(k) for k in TWO)]]
        return out
    out["sizes.csv"] = [["key", "heights", "L", "L_stainless"]] if name == "side-counterbored" else [["key", "heights"]]
    for m, row in SIZES[name].items():
        extra = [str(row["L"]), str(row["L_stainless"])] if name == "side-counterbored" else []
        out["sizes.csv"].append([str(m), row["heights"], *extra])
    out["lists.csv"] = [["key", "items"], ["m", "|".join(str(m) for m in SIZES[name])]]
    if name == "parallel":
        out["unlisted.csv"] = [["key", "message"]] + [[k, v] for k, v in UNLISTED.items()]
    return out

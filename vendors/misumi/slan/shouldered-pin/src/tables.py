"""Reader tables of the shouldered pin design, written from data/ (tools/tables). P is in tenths of a millimeter."""
import math

from .catalogue import ANGLES, FLAT, LANDS, LIMITS, MC_SIZES, THREAD_LENGTHS, THREADED, TYPES, WRENCH, _items, _t


def _lands(d_code):
    rows = [r for r in LANDS.values() if str(r["D"]) == d_code]
    return ["|".join(str(_t(r["p_max"])) for r in rows), "|".join(str(r["W"]) for r in rows)]


def tables(design):
    if design != "slan-shouldered-pin":
        raise ValueError(design)
    sizes = [["key", "p_min", "p_max", "lengths", "lengths_open", "h", "h1", "ball_r", "m", "l1", "fc_max", "land_p", "land_w"]]
    for kind, table in (("threaded", THREADED), ("flat", FLAT)):
        for key, r in table.items():
            threaded = kind == "threaded"
            limited = _items(r["l_round_only"]) if threaded else []
            lengths = _items(r["l_list"]) if threaded else [str(r["L"])]
            m = int(r["M"]) if threaded else 0
            sizes.append([f"{kind}-{key}", str(_t(r["p_min"])), str(_t(r["p_max"])), ", ".join(lengths),
                          ", ".join(v for v in lengths if v not in limited), str(r["H"]), f"{WRENCH[str(r['H'])]:g}", str(r["R"]),
                          str(m), str(r["l1"]), str(int(m * THREAD_LENGTHS[str(m)])) if threaded else "0", *_lands(key)])
    return {
        "types.csv": [["key", "kind", "shape", "material", "surface", "dicoat"]]
                     + [[k, r["kind"], r["shape"], r["material"], r["surface"], str(r["dicoat"])] for k, r in TYPES.items()],
        "sizes.csv": sizes,
        "angles.csv": [["key", "tan_limit", "tan_half", "tip_b"]]
                      + [[k, str(r["tan_half"]), f"{math.tan(math.radians(int(k) / 2)):.10f}", r["tip_b"]] for k, r in ANGLES.items()],
        "limits.csv": [["key", "value"]] + [[k, f"{v:g}"] for k, v in LIMITS.items()],
        "lists.csv": [["key", "items"], ["threaded", ", ".join(THREADED)], ["flat", ", ".join(FLAT)], ["angles", ", ".join(ANGLES)],
                      ["angles_b", ", ".join(k for k, r in ANGLES.items() if r["tip_b"] == "yes")], ["mc", ", ".join(map(str, MC_SIZES))]],
    }

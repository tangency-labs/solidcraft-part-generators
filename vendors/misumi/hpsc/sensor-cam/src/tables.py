"""Reader tables of the design, written from data/ (tools/tables)."""
from .catalogue import BORES, SIZES, TYPES, bores

FORMS = {"solid": "solid disc", "slit": "disc with one slit", "sector": "disc with an open sector"}


def tables(design):
    if design != "hpsc-sensor-cam":
        raise ValueError(design)
    pairs = [[key, f"2, {r['M']}", f"B {SIZES[str(r['D'])]['B']:g} x A {SIZES[str(r['D'])]['A']:g} mm"] for key, r in BORES.items()]
    return {"types.csv": [["key", "form", "text", "with_angle", "finish"]] + [[k, r["form"], FORMS[r["form"]], r["with_angle"], r["finish"]] for k, r in TYPES.items()],
            "sizes.csv": [["key", "bores"]] + [[k, "|".join(bores(k))] for k in SIZES],
            "pairs.csv": [["key", "thread", "hub"]] + pairs}

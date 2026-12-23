"""Reader tables of the design, written from data/ (tools/tables): per type and D the listed bores and the LDC range, the keyway of each
keyed bore, the spacers and the sizes the alterations add."""
from .catalogue import KEYWAYS, LDC, RULES, SIZES, SPACERS


def tables(design):
    if design != "cpj-jaw-coupling":
        raise ValueError(design)
    sizes = [["key", "bores", "min", "max"]]
    for key, row in SIZES.items():
        ldc = LDC[str(row["D"])]
        sizes.append([key, row["bores"], ldc["min"], ldc["max"]])
    keyed = sorted({int(b) for r in SIZES.values() if r["type"] == "CPJK" for b in r["bores"].split("|")})
    keyways = [["key", "b", "t"]]
    for bore in keyed:
        row = next(r for r in KEYWAYS.values() if float(r["low"]) <= bore <= float(r["high"]))
        keyways.append([str(bore), row["b"], row["t"]])
    return {"sizes.csv": sizes, "keyway.csv": keyways,
            "spacers.csv": [["key", "color", "hardness"]] + [[k, r["color"], r["hardness"]] for k, r in SPACERS.items()],
            "rules.csv": [["key", "value"]] + [[k, v] for k, v in RULES.items()]}

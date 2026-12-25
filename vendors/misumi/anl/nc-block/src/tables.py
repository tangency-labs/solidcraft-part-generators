"""Reader tables of the design, written from data/ (tools/tables): what the part is called and made of, and why a printed number is not made."""
from .catalogue import DOWELS, MATERIALS, REFUSED, SELECTION, SPECS

HOLES = {"through3": "three holes through the short leg", "through4": "four holes through the short leg",
         "tapped4": "four holes, one of them under the upright leg"}


def tables(design):
    if design != "anl-nc-block":
        raise ValueError(design)
    tapped = {"M10": "M10x1.5, tapped", "M8": "M8x1.25, tapped"}
    rows = [["key", "page", "material", "coating", "holes", "size", "selection_hole", "dowel_hole"]]
    for key, row in SPECS.items():
        material, dowel = MATERIALS[row["material"]], DOWELS[row["dowel"]]
        chosen = tapped.get(row["selection"]) or f"diameter {SELECTION[row['selection']]['diameter']}, through"
        rows.append([key, row["page"], material["material"], material["coating"], HOLES[row["form"]],
                     f"A {row['A']} x B {row['B']} x W {row['series']} mm", chosen,
                     f"diameter {dowel['nominal']} F7 (+{dowel['lower']:.3f}/+{dowel['upper']:.3f})"])
    return {"specs.csv": rows, "refused.csv": [["key", "reason", "page"]] + [[k, r["reason"], r["page"]] for k, r in REFUSED.items()]}

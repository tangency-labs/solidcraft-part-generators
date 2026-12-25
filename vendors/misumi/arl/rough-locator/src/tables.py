"""Reader tables of the three designs, written from data/ (tools/tables). All three hold every printed code, so each design knows which are its own."""
from .catalogue import DRAWING, FINISHES, REFUSED, SIZES, SPECS

DESIGNS = ("arl-inside-locator", "arl-outside-locator", "arl-straight-locator")
FORMS = {"inside": "L-shaped, bent toward the foot", "outside": "L-shaped, bent away from the foot", "straight": "without a foot"}


def tables(design):
    if design not in DESIGNS:
        raise ValueError(design)
    rows = [["key", "row", "shape", "page", "A", "form", "thickness", "slot", "material", "finish"]]
    for key, row in SPECS.items():
        size, finish = SIZES[row["size"]], FINISHES[row["hardened"]]
        rows.append([key, row["spec"].removesuffix("H"), row["shape"], row["page"], str(row["A"]), FORMS[row["shape"]],
                     f"{size['T_min']:.1f} to {size['T_max']:.1f} mm", f"{size['S_min']:.1f} to {size['S_max']:.1f} x {DRAWING['slot']:.1f} mm",
                     finish["material"], finish["finish"]])
    return {"specs.csv": rows, "refused.csv": [["key", "reason", "page"]] + [[k, r["reason"], r["page"]] for k, r in REFUSED.items()]}

"""Reader table of the design, written from data/ (tools/tables): what the part is called and made of. The sizes are in the recipe's rows."""
from .catalogue import DOWELS, MATERIALS, SELECTION, SPECS


def tables(design):
    if design != "ani-nc-block":
        raise ValueError(design)
    selection = {"M10": "M10x1.5, tapped through", "M8": "M8x1.25, tapped through"}
    rows = [["key", "page", "material", "coating", "holes", "size", "selection_hole", "dowel_hole"]]
    for key, row in SPECS.items():
        material, dowel = MATERIALS[row["material"]], DOWELS[row["dowel"]]
        chosen = selection.get(row["selection"]) or f"diameter {SELECTION[row['selection']]['diameter']}, through"
        rows.append([key, row["page"], material["material"], material["coating"], str(row["holes"]), f"{row['A']} x {row['B']} x {row['B']} mm",
                     chosen, f"diameter {dowel['nominal']} F7 (+{dowel['lower']:.3f}/+{dowel['upper']:.3f})"])
    return {"specs.csv": rows}

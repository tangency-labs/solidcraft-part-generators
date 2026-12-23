"""Reader tables of the designs, written from data/ (tools/tables): the types, the sizes with their stated values, and the answers for codes
that stand for another one. Each design gets only its own types and sizes."""
from .catalogue import SIZES, TYPES, design as design_of, near, sizes

SHOWN = {
    "slotted": "Seen from the front, the round holes are in the left leaf and the slots in the right one. The page does not say which leaf holds the pin, so the pin is a body of its own. "
               "The gaps beside the knuckles are read from the drawing; the seam of the rolled knuckles is left out.",
    "heavy": "Seen from the front, the left leaf has the two outer knuckles and the right leaf the middle one. The page does not say which leaf holds the pin, so the pin is a body of its own. "
             "Knuckle lengths, gaps, corner radii and the 90 degree countersink are read from the drawing.",
    "aluminum": "Seen from the front with the pin pointing up, the {hand} half carries the pin. "
                "Pin diameter and length, knuckle length, gaps, the parts below the knuckle and the 90 degree countersink are read from the drawing (appearance, approximate).",
    "cast": "Seen from the front with the cap up, the {hand} half has the lower knuckle and carries the pin (the page does not say which half holds it). "
            "Knuckle length, gaps, corner radii and the step in the back face are read from the drawing (appearance, approximate).",
}
SHOWN["mixed"] = SHOWN["cast"].replace("carries the pin (", "carries the pin; it is the J1/F1 half (").replace(
    "Knuckle length,", "Counterbore depth of the J1/F1 half, knuckle length,")


def tables(design):
    own = {k: t for k, t in TYPES.items() if design_of(k) == design}
    if not own:
        raise ValueError(design)
    families = list(dict.fromkeys(t["family"] for t in own.values()))
    return {
        "types.csv": [["key", "page", "sets", "material", "finish", "bushings", "hand", "shown", "sizes"]] + [
            [k, str(t["page"]), t["sets"], t["material"], t["finish"], t["bushings"], t["hand"], SHOWN[t["family"]].format(hand=t["hand"]), "|".join(sizes(k))]
            for k, t in own.items()],
        "sizes.csv": [["key", "load_n", "mass_grams"]] + [[k, str(r["load_n"]), str(r["mass"])] for f in families for k, r in SIZES[f].items()],
        "near.csv": [["key", "answer"]] + [[f"{k} {no}", text] for k in own for no, text in near(k).items()] + (
            [] if any(near(k) for k in own) else [["none", "none"]]),
    }

"""Reader tables of the designs, written from data/ (tools/tables): the types, the sizes with their stated values, and the answers for codes
that stand for another one. Each design gets only its own types and sizes."""
from .catalogue import SIZES, TYPES, design as design_of, near, sizes

SHOWN = {
    "offset": "Seen from the front, the holes of the two leaves are offset in height; knuckle lengths are the equal parts drawn. "
              "Pin diameter and gaps are scaled from the drawing (appearance, approximate).",
    "stepped": "Seen from the front, the right leaf is stepped down and has the two end knuckles. "
               "Knuckle lengths are scaled from the drawing and the bend radius is left out.",
    "double": "Seen from the front, both leaves are stepped down, the right one farther, and the right leaf has three of the five knuckles. "
              "Knuckle lengths and corner radius are scaled from the drawing; bend radii are left out.",
    "spring": "Drawn open flat as on the page, not in its free state. Seen from the front, the left leaf has the two end knuckles. "
              "The spring and its arms are not modeled; knuckle lengths are scaled from the drawing.",
    "torque": "Seen from the front, the upright is on the right vane. The barrel, its length and the upright are appearance, approximate; "
              "the friction parts are not modeled.",
    "adjustable": "Seen from the front, the left leaf has the two end knuckles. The adjusting screw, the bushings and the friction parts are not modeled.",
}


def rating(family, row):
    """The load, spring load or torque the page states, in words; never checked."""
    if family == "offset":
        return f"allowable load {row['load_n']:g} N for two hinges"
    if family in ("stepped", "double"):
        return f"allowable load {row['load_kg']:g} kg for two hinges"
    if family == "spring":
        return f"spring load {row['load_kgf']:g} kgf for two hinges"
    if family == "torque":
        return f"rated torque {row['torque_nm']} N m ({row['torque_kgfcm']:g} kgf cm) for one hinge, +40 to -20 percent"
    return f"allowable load {row['load_kg']:g} kg ({row['load_n']:g} N) for two hinges, rated torque {row['torque_nm']} N m for one hinge"


def tables(design):
    own = {t: k for t, k in TYPES.items() if any(design_of(t, no) == design for no in sizes(t))}
    if not own:
        raise ValueError(design)
    return {
        "types.csv": [["key", "page", "sets", "material", "finish", "shown", "sizes"]] + [
            [t, str(k["page"]), str(k["sets"] or ""), k["material"], k["finish"], SHOWN[k["family"]], "|".join(sizes(t))] for t, k in own.items()],
        "sizes.csv": [["key", "mass_grams", "rating"]] + [
            [f"{t} {no}", f"{SIZES[k['family']][no]['mass']:g}", rating(k["family"], SIZES[k["family"]][no])]
            for t, k in own.items() for no in sizes(t) if design_of(t, no) == design],
        "near.csv": [["key", "answer"]] + [[f"{t} {no}", text] for t in own for no, text in near(t).items()],
    }

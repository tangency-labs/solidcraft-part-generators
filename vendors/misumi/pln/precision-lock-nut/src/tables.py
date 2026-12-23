"""Reader tables of the design, written from data/ (tools/tables): the types, the sizes and the printed list of sizes."""
from .catalogue import SIZES, THREAD_CLASS, TYPES


def tables(design):
    if design != "precision-lock-nut":
        raise ValueError(design)
    columns = ["grade", "perpendicularity", "material", "hardness", "surface", "page"]
    return {
        "types.csv": [["key", *columns]] + [[k, *(t[c] for c in columns)] for k, t in TYPES.items()],
        "sizes.csv": [["key", "thread", "pitches", "set_screws", "torque", "screw_places"]] + [
            [k, f"M{r['M']} x {r['pitch']}, {THREAD_CLASS}", "|".join(dict.fromkeys((r["pitch"], r["pitch"].removesuffix(".0")))),
             f"{r['screws']} x M{r['m']}", f"{r['torque']} N-m",
             "measured from the drawing" if r["screws"] == "3" else "a choice (appearance, approximate), because the page does not draw a nut with two"]
            for k, r in SIZES.items()],
        "lists.csv": [["key", "items"], ["sizes", "|".join(SIZES)]],
    }

"""Reader tables of the two designs, written from data/ (tools/tables). L and E ranges are in tenths of a millimeter."""
from .catalogue import ANGLES, DRAWING, GRADES, LIMITS, SIZES, TIP_TAPS, TYPES, longest_tip, scaled


def tables(design):
    tip = {"lpsta-taper": "taper", "lpsta-sphere": "sphere"}[design]
    out = {
        "types.csv": [["key", "form", "letter", "material", "surface", "hardness"]] + [
            [k, t["form"], "T" if t["form"] == "tapped" else "D", t["material"], t["surface"], t["hardness"]] for k, t in TYPES.items() if t["tip"] == tip],
        "sizes.csv": [["key", "L_min", "L_max", "thread"]] + [
            [k, str(scaled(r["L_min"], 1)), str(scaled(r["L_max"], 1)), f"{r['M']}, {r['l']} mm deep" if r["M"] else "none"] for k, r in SIZES.items()],
        "lists.csv": [["key", "items"], *([letter, ", ".join(k[1:] for k in SIZES if k[0] == letter)] for letter in "DT")],
        "limits.csv": [["key", *GRADES]] + [
            [k, *(f"{name}, {r[g.lower() + '_lower']:+.3f} to {r[g.lower() + '_upper']:+.3f} mm" for g, name in GRADES.items())] for k, r in LIMITS.items()],
    }
    if tip == "taper":
        out["lists.csv"] += [["A", ", ".join(ANGLES)], ["MH", ", ".join(TIP_TAPS)]]
        out["angles.csv"] = [["key", "tan"]] + [[k, str(r["tan"])] for k, r in ANGLES.items()]
        # the largest E for every D and angle: to the smallest printed tip, and to the tip that still takes the MH thread
        out["tips.csv"] = [["key", "e_max", "e_max_mh"]] + [
            [f"{d}-{a}", str(longest_tip(int(d), a, DRAWING["tip_min"])),
             str(longest_tip(int(d), a, TIP_TAPS[d]["size"] + DRAWING["tap_wall"]) if d in TIP_TAPS else 0)] for d in LIMITS for a in ANGLES]
        out["tip_taps.csv"] = [["key", "thread", "shortest"]] + [
            [k, f"{r['M']}, {r['l2']} mm deep", str(r["l2"] + DRAWING["tap_rest"])] for k, r in TIP_TAPS.items()]
    return out

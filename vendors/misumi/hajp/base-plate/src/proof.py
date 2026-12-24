"""Proof page of a base plate: the drawing of its hole layout on p.2921 and the printed dimensions; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_2920_003.pdf"
STROKE_PT = .567
# PDF points of each plan view; one drawing serves every No. of its layout, so its proportions fit one of them at most.
CLIPS = {"HAJP": [658, 131, 716, 189], "small": [811, 135, 888, 193], "8": [967, 135, 1067, 210], "groups": [650, 273, 723, 362],
         "6060": [802, 273, 889, 360], "ten": [959, 276, 1064, 381], "HAJPD": [692, 410, 838, 453]}


def layout(part):
    if part.family != "HAJPC":
        return part.family
    return {"5": "small", "6": "small", "2525": "small", "8": "8", "54040": "groups", "5050": "groups", "6060": "6060"}.get(part.no, "ten")


def drawing(code):
    part = parse(code)
    a, b = part.size["A"], part.size["B"]
    return dict(url=URL, page=0, clip=CLIPS[layout(part)], stroke_pt=STROKE_PT, size_mm=(a, b), origin_mm=(a / 2, b / 2), plane="z", at=part.size["T"] / 4,
                pad=.35, schematic=True, source_html="MISUMI 2019 US p.2921")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part = parse(code)
    box = build["properties"]["bodies"][0]["bbox"] if build else None
    return [dict(item=f"{letter} {text}", tier=1, printed=part.size[letter], drawing=None, ours=box["max"][i] - box["min"][i] if box else None, tol=.002,
                 note="S1 p.2921") for i, (letter, text) in enumerate((("A", "left to right"), ("B", "bottom to top"), ("T", "thickness")))]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    out = ["p.2921 has one drawing for each hole layout, not one for each No., so no drawing match is claimed. The spec check measures every hole.",
           "The page prints a mass but no density, so there is no mass check."]
    if parse(code).family == "HAJPD":
        out.append("The angle of the slanted ends is not printed; it follows from A, B, L1, L2 and L6. So does the distance of the d holes from the slanted edge, from "
                   "the chain L3 + L4 + L3.")
    return out

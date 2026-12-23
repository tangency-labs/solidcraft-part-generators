"""Proof page: the front views of pp.314 and 315 (one schematic for all sizes of a type) and the printed envelope; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_0314.pdf"
# PDF points from the top left: the front view of each type.
VIEWS = {"standard": [340.6, 108.2, 393.6, 164.3], "slit": [350.9, 403.1, 395.2, 459.2],
         "side-slit": [919.3, 115.8, 983.6, 167.0], "split": [906.8, 398.8, 974.7, 452.8]}


def drawing(code):
    part = parse(code)
    L, H1 = part.spec["L"], part.spec["H1"]
    return dict(url=URL, page=0, clip=VIEWS[part.design], stroke_pt=.567, size_mm=(L, H1), origin_mm=(-L / 2, H1 / 2), plane="y", at=-.5, pad=.35,
                schematic=True, source_html=f"MISUMI 2019 US p.{part.page}, front view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part, span = parse(code), [None] * 3
    if build:
        boxes = [b["bbox"] for b in build["properties"]["bodies"]]
        span = [max(b["max"][i] for b in boxes) - min(b["min"][i] for b in boxes) for i in range(3)]
    s = part.spec
    return [dict(item=item, tier=1, printed=printed, drawing=None, ours=ours, tol=.005, note=f"S1 p.{part.page}")
            for item, printed, ours in (("L overall width", s["L"], span[0]), ("W depth", s["W"], span[1]), ("H1 overall height", s["H1"], span[2]))]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["The page prints one front view for all sizes of a type, scaled here to this size's L and H1; its other proportions do not follow the size, "
            "so no drawing match is claimed.",
            "The mass column is printed and not compared."]

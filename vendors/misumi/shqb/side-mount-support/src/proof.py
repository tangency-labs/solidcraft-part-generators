"""Proof page: the front views of pp.322 and 323 (one schematic for all sizes) and the printed envelope; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_0322.pdf"
# PDF points from the top left: the outline of the front view of each type.
VIEWS = {"standard": [396.9, 115.8, 443.0, 179.9], "slit": [397.2, 390.2, 443.7, 454.7],
         "side-slit": [962.7, 117.6, 1009.2, 182.0], "split": [961.6, 392.9, 1007.9, 457.0]}
STROKE = .567


def drawing(code):
    part = parse(code)
    return dict(url=URL, page=0, clip=VIEWS[part.design], stroke_pt=STROKE, size_mm=(part.spec["L"], part.top), origin_mm=(0, part.top / 2),
                plane="x", at=.5, pad=.35, schematic=True, source_html=f"MISUMI 2019 US p.{part.spec['page']}, front view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part, span = parse(code), [None] * 3
    if build:
        boxes = [b["bbox"] for b in build["properties"]["bodies"]]
        span = [max(b["max"][i] for b in boxes) - min(b["min"][i] for b in boxes) for i in range(3)]
    return [dict(item=item, tier=1, printed=printed, drawing=None, ours=ours, tol=.005, note=f"S1 p.{part.spec['page']}")
            for item, printed, ours in (("L overall width", part.spec["L"], span[1]), ("H1 overall height", part.top, span[2]),
                                        ("T thickness", part.thickness, span[0]))]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["The page prints one front view for all sizes of a type, scaled here to this size's L and H1; its other proportions do not follow the size, "
            "so no drawing match is claimed.",
            "No weight or density is printed on the page, so there is no mass check."]

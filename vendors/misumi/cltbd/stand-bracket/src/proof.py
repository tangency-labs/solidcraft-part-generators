"""Proof page: the view of the mounting plane on pp.2250 and 2251 (one schematic for all sizes) and the printed envelope; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_2250.pdf"
# PDF points from the top left: the view of each type across the post axis and B, and its outline width.
VIEWS = {"cltbd-cast": ([237.6, 197.8, 264.0, 234.0], .484), "cltbd-dowel": ([238.2, 286.9, 264.5, 323.1], .484),
         "cltbd-slotted": ([350.8, 550.5, 381.5, 594.1], .567), "cltbd-compact": ([911.5, 179.1, 954.6, 240.6], .567),
         "cltbd-block": ([1018.8, 518.0, 1077.0, 548.0], .567)}


def envelope(part):
    """B, the size across the post and the size away from the mounting face, each with its printed letter."""
    s = part.spec
    return (("B", s["B"]), ("A", s["A"]), ("L", s["L"])) if part.flanged else (("B", s["B"]), ("E", s["E"]), ("A", s["A"]))


def drawing(code):
    part = parse(code)
    clip, stroke = VIEWS[part.design]
    return dict(url=URL, page=0, clip=clip, stroke_pt=stroke, size_mm=tuple(v for _, v in envelope(part)[:2]), origin_mm=(0, 0), plane="z", at=3, pad=.35,
                schematic=True, source_html=f"MISUMI 2019 US p.{part.spec['page']}, view of the mounting holes")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part, span = parse(code), [None] * 3
    if build:
        boxes = [b["bbox"] for b in build["properties"]["bodies"]]
        span = [max(b["max"][i] for b in boxes) - min(b["min"][i] for b in boxes) for i in range(3)]
    names = ("along the post", "across the post", "mounting face to the free end")
    return [dict(item=f"{letter} {name}", tier=1, printed=printed, drawing=None, ours=ours, tol=.005, note=f"S1 p.{part.spec['page']}")
            for (letter, printed), name, ours in zip(envelope(part), names, span)]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["The page prints one view for all sizes of a type, scaled here to this size's outline; its other proportions do not follow the size, "
            "so no drawing match is claimed.",
            "The section is 3 mm above the mounting face, past the relief of the cast types.",
            "No weight or density is printed on the page, so there is no mass check."]

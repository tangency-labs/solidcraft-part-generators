"""Proof page of a slot cover: the section of its size on p.2902, p.2903 or p.2904 and the printed dimensions; loaded on demand."""
from .catalogue import parse

URLS = {"S1": "https://us.misumi-ec.com/pdf/fa/2019/2019_US_2902.pdf", "S2": "https://us.misumi-ec.com/pdf/fa/2019/2019_US_2904_001.pdf"}
STROKE_PT = .567
# PDF points from the top left corner of the spread: the outline of each section.
VIEWS = {"Z6": [237, 243, 256, 261], "Z8": [350, 239, 373, 263], "Z845": [477, 238, 499, 263],
         "M5": [154, 329, 176, 345], "M6": [298, 329, 325, 344], "M8": [472, 328, 503, 352],
         "A5": [693, 224, 722, 249], "A6": [813, 222, 842, 251],
         "B5": [720, 324, 748, 341], "B6": [858, 324, 892, 340], "B8": [1030, 322, 1070, 349],
         "V5": [720, 404, 748, 416], "V6": [858, 404, 890, 416],
         "J5": [165, 617, 186, 634], "J6": [294, 611, 320, 637], "J8": [464, 608, 495, 639]}


def span(part):
    """The overall width of the section: across the barbs or the leg tips where they stand out."""
    return max(part.printed[k] for k in ("width", "barb_w", "tip_w", "foot_w") if k in part.printed)


def drawing(code):
    part = parse(code)
    height = part.printed["height"]
    return dict(url=URLS[part.source], page=0, clip=VIEWS[part.figure], stroke_pt=STROKE_PT, size_mm=(span(part), height),
                origin_mm=(0, -height / 2), plane="z", at=0, pad=.35, schematic=True,
                source_html=f"MISUMI 2019 US p.{part.page}, section of {part.part_type}{part.size}")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part = parse(code)
    box = build["properties"]["bodies"][0]["bbox"] if build else None
    size = lambda axis: box["max"][axis] - box["min"][axis] if box else None
    return [dict(item=item, tier=1, printed=printed, drawing=None, ours=size(axis), tol=.005, note=f"{part.source} p.{part.page}")
            for item, printed, axis in (("overall width", span(part), 0), ("total height", part.printed["height"], 1), ("length", part.length, 2))]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["The section is a sketch, not to scale in every number: the printed sizes win, so no drawing match is claimed.",
            "Sizes without a printed number are scaled from the same section (data/scaled.csv) and rounded down to 0.1 mm.",
            "No weight is printed for the covers, so there is no mass check."]

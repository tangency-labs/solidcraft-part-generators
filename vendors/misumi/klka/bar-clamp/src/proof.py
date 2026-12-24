"""Proof page: the front views of p.2274 (one schematic per figure) and the printed envelope; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_2274.pdf"
# PDF points from the top left: the outline of the front view of each figure.
VIEWS = {"one screw": [265.8, 205.3, 313.3, 226.0], "two screws": [392.1, 203.2, 446.9, 228.0], "bar": [404.7, 533.7, 491.6, 558.9]}
STROKE = .567


def envelope(part):
    s = part.spec
    return s["E"] + (s["A"] if part.design == "arm" else s["G"]) + part.length, s["B"]


def drawing(code):
    part = parse(code)
    figure = "bar" if part.design == "bar" else "two screws" if part.spec["S"] else "one screw"
    width, height = envelope(part)
    return dict(url=URL, page=0, clip=VIEWS[figure], stroke_pt=STROKE, size_mm=(width, height), origin_mm=(width / 2 - part.spec["E"], 0),
                plane="y", at=0, pad=.35, schematic=True, source_html="MISUMI 2019 US p.2274, front view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part, span = parse(code), [None] * 3
    if build:
        boxes = [b["bbox"] for b in build["properties"]["bodies"]]
        span = [max(b["max"][i] for b in boxes) - min(b["min"][i] for b in boxes) for i in range(3)]
    letters = "E + A + P" if part.design == "arm" else "E + G + L"
    width, height = envelope(part)
    return [dict(item=item, tier=1, printed=printed, drawing=None, ours=ours, tol=.005, note="S1 p.2274")
            for item, printed, ours in ((f"{letters} overall length", width, span[0]), ("B width", height, span[1]), ("B height", height, span[2]))]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["The page prints one front view per figure for several sizes, scaled here to this size's overall length and B; its other proportions do "
            "not follow the size, so no drawing match is claimed.",
            "No weight or density is printed on the page, so there is no mass check."]

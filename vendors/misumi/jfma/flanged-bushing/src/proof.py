"""Proof page of a flanged oil-free bushing: the end view of p.465 (one schematic per flange) and the printed dimensions; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_0464.pdf"
VIEWS = {"round": [874.7, 461.2, 933.1, 519.6], "two holes": [945.3, 461.2, 990.9, 519.6], "four holes": [1007.8, 461.2, 1053.4, 519.6]}  # PDF points
STROKE_PT = .567


def drawing(code):
    part = parse(code)
    view = "round" if part.shape == "round" else "two holes" if len(part.holes) == 2 else "four holes"
    return dict(url=URL, page=0, clip=VIEWS[view], stroke_pt=STROKE_PT, size_mm=tuple(map(float, part.across)), origin_mm=(0, 0), plane="x",
                at=(part.cbore_depth + part.thickness) / 2, pad=.35, schematic=True,
                source_html=f"MISUMI 2019 US p.465, {part.shape} flange, end view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part = parse(code)
    box = build["properties"]["bodies"][0]["bbox"] if build else None
    span = lambda axis: box["max"][axis] - box["min"][axis] if box else None
    row = lambda item, printed, axis: dict(item=item, tier=1, printed=printed, drawing=None, ours=span(axis), tol=.005, note="S1 p.465")
    return [row("L overall length", part.length, 0), row("H" if part.shape == "round" else "D + 6", part.across[0], 1),
            row("H flange diameter", part.across[1], 2)]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["S1 p.465 prints one end view per flange and number of holes, so no drawing match is claimed.",
            "No weight or density is printed on the page, so there is no mass check."]

"""Proof page of a cover screw: the end view of the head (one schematic for all sizes of a type) and the printed dimensions; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_2400_001.pdf"
STROKE_PT = .567
END_VIEW = {"CBBT": [248.5, 116.4, 277.5, 145.4], "FCBBS": [354.9, 466.1, 383.6, 494.8], "FGUT": [364, 299.6, 388.1, 323.7],
            "FRNCS": [341.5, 360.7, 393.1, 412.3], "GUTBG": [740.6, 130.7, 774.6, 164.7],
            "GUTBT": [751.6, 445.5, 777.2, 471.1]}                                          # PDF points: the end views of the heads


def drawing(code):
    part = parse(code)
    return dict(url=URL, page=0, clip=END_VIEW[part.family], stroke_pt=STROKE_PT, size_mm=(part.A, part.A), origin_mm=(0, 0), plane="x",
                at=-part.E / 2, pad=.35, schematic=True, source_html=f"MISUMI 2019 US p.{part.page}, end view")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"])


def dimensions(code, props, drw, build=None):
    part = parse(code)
    box = build["properties"]["bodies"][0]["bbox"] if build else None
    rows = []
    for item, printed, ours in (("A head diameter", part.A, box["max"][1] - box["min"][1] if box else None),
                                ("head height, seat to top face", part.E + part.collar_h, -box["min"][0] if box else None),
                                ("L, seat to tip", part.length, box["max"][0] if box else None)):
        rows.append(dict(item=item, tier=1, printed=printed, drawing=None, ours=ours, tol=.005, note=f"S1 p.{part.page}"))
    return rows


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["One figure is printed for all sizes of a type, so no drawing match is claimed.",
            "No weight or density is printed on the page, so there is no mass check."]

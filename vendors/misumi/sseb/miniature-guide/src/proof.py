"""Proof page: the rail end face at x = 0 over the rail in the end view of the block's own page, drawn as the H13 size; loaded on demand."""
from .catalogue import parse

URL = "https://us.misumi-ec.com/pdf/fa/2019/2019_US_%s_001.pdf"
VIEWS = {                                         # PDF points: block and rail from the end; the rail alone; its line width
    "SSEB": ("0614", [125, 272, 185, 304], [142.7, 285.9, 167.35, 301.4]),
    "SSEBS": ("0610", [163, 259, 224, 291], [181.1, 273.2, 205.9, 288.8]),
    "SSEBM": ("0618", [126, 288, 210, 320], [155.65, 302.0, 180.5, 317.6]),
}
STROKE_PT = .567


def drawing(code):
    part = parse(code)
    size, (page, view, rail) = part.size, VIEWS[part.block]
    return dict(url=URL % page, page=0, clip=view, rail=rail, stroke_pt=STROKE_PT, size_mm=(size["W1"], size["H1"]), origin_mm=(0, size["H1"] / 2),
                plane="x", at=0, pad=.3, schematic=True, source_html=f"MISUMI 2019 US p.{part.page}, end view (the H13 size)")


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    x0, y0, x1, y1 = spec["rail"]
    paths = [p for p in dr.page_paths(str(pdf), spec["page"])
             if all(x0 <= q[0] <= x1 and y0 <= q[1] <= y1 for item in p["items"] for q in item[1:])]
    return dr.outline(pdf, spec["page"], spec["clip"], spec["stroke_pt"], spec["size_mm"], spec["origin_mm"], paths=paths)


def dimensions(code, props, drw, build=None):
    part = parse(code)
    size = part.size
    x0, x1, y0, y1 = props["bbox"]
    return [dict(item=item, tier=1, printed=printed, drawing=None, ours=ours, tol=.005, note=f"{part.source} p.{part.page}; rail end face at x = 0")
            for item, printed, ours in (("W1 rail width", size["W1"], x1 - x0), ("H1 rail height", size["H1"], y1 - y0))]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    part = parse(code)
    size = part.size
    return [f"{part.source} p.{part.page} draws one guide for all sizes, the H13 size at true scale; for the other sizes the overlay is information only.",
            "The ball grooves on the rail sides are drawn without dimensions and not modeled, so no outline match is claimed.",
            "The blocks are not in this section; their printed dimensions are rows of the spec check.",
            f"{part.source} p.{part.page} prints {size['block_kg']} kg per block and {size['rail_kgm']} kg/m for the rail; grooves, balls and end caps are not "
            "modeled and no density is printed, so there is no mass check."]

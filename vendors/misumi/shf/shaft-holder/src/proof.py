"""Per-size diagnostic overlays of the shared US p.307 front views."""
from .holder import parse, SIZES, WIDE_SIZES, DOWEL_SIZES, SIDE_SIZES, SIDE_WIDE_SIZES

# The catalog prints one schematic for all sizes. Keep each size's
# calibration explicit; configurable H is applied only when resolving a code.
DRAWINGS = {
    size: dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_0306.pdf',
               page=0, clip=[895, 144, 941, 180], stroke_pt=.539)
    for size in SIZES
}


WIDE_DRAWINGS = {size: dict(url="https://us.misumi-ec.com/pdf/fa/2019/2019_US_0306.pdf",
    page=0, clip=[851, 513, 916, 571], stroke_pt=.569) for size in WIDE_SIZES}

DOWEL_DRAWINGS = {size: dict(url="https://us.misumi-ec.com/pdf/fa/2019/2019_US_0306.pdf",
    page=0, clip=[983, 144, 1026, 180], stroke_pt=.539) for size in DOWEL_SIZES}

SIDE_DRAWINGS = {size: dict(url="https://us.misumi-ec.com/pdf/fa/2019/2019_US_0308.pdf",
    page=0, clip=[324, 115, 394, 180], stroke_pt=.567) for size in SIDE_SIZES}

SIDE_WIDE_DRAWINGS = {size: dict(url="https://us.misumi-ec.com/pdf/fa/2019/2019_US_0308.pdf",
    page=0, clip=[306, 420, 357, 466], stroke_pt=.510) for size in SIDE_WIDE_SIZES}

# Published front-view datums, in PDF points (top-left origin). Width endpoints
# are the base corners on the printed L extension lines; bore centers are on
# the printed H/h extension line. These are not outline bounding boxes.
# Sources: S307 US p.307 standard/dowel/wide; S308 US p.308 side/side-wide.
DATUMS = {
    "standard": (897.1086, 937.3629, 178.501, 917.2357, 159.864),
    "dowel": (984.2866, 1024.5408, 178.501, 1004.4147, 159.864),
    "wide": (852.0427, 915.1757, 570.396, 883.6097, 535.1432),
    "side": (324.6598, 393.8648, 177.4846, 359.2623, 135.7241),
    "side-wide": (306.6502, 356.4572, 465.4523, 331.5537, 435.3968),
}

def drawing(code):
    part = parse(code)
    height = part.height + float(part.spec['top_extra'])
    metadata = SIDE_WIDE_DRAWINGS if part.part_type.startswith("SHWT") and part.part_type.endswith("N") else SIDE_DRAWINGS if part.part_type.startswith('SHWT') else WIDE_DRAWINGS if part.part_type.endswith('N') else DOWEL_DRAWINGS if part.part_type.endswith('K') else DRAWINGS
    view = ("side-wide" if metadata is SIDE_WIDE_DRAWINGS else
            "side" if metadata is SIDE_DRAWINGS else "wide" if metadata is WIDE_DRAWINGS
            else "dowel" if metadata is DOWEL_DRAWINGS else "standard")
    return dict(metadata[part.size], datums=DATUMS[view], schematic=True,
                size_mm=(float(part.spec['L']), height),
                origin_mm=(0, height/2), plane='x', at=0, pad=.1,
                source_html=('MISUMI 2019 US p.308 side slit front view' if part.part_type.startswith('SHWT') else 'MISUMI 2019 US p.307 slit support front view'))


def outline_paths(paths, spec):
    """Select visible outline ink only, never fills, thin leaders or hidden lines.

    Text is excluded by pdfvec. The five tightly clipped views contain only
    the modeled profile at their heavy stroke width (including the shaft bore
    and slit). Keep all paths separately for the source panel.
    """
    from runtime.proof.pdfvec import in_clip
    return [p for p in paths if p['op'] in ('stroke', 'fillstroke')
            and abs(p['width'] - spec['stroke_pt']) <= .01
            and in_clip(p, spec['clip'])]


def register(paths, spec, height):
    """Map printed L and H/h datums exactly; disclose unequal axis scales."""
    from runtime.proof.pdfvec import in_clip
    left, right, base, cx, cy = spec['datums']
    sx = (right-left) / spec['size_mm'][0]
    sy = (base-cy) / height
    tr = lambda q: ((q[0]-cx)/sx, (base-q[1])/sy)
    selected = outline_paths(paths, spec)
    if not selected:
        raise ValueError('No visible SHF outline at the catalog stroke width')
    segs = [[it[0], [tr(q) for q in it[1:]]] for p in selected for it in p['items']]
    # Compare the unwarped schematic proportions with this row, using L's
    # scale. Cubic sampling avoids treating Bezier control points as extrema.
    from runtime.proof.drawing import sample
    raw = [[it[0], list(it[1:])] for p in selected for it in p['items']]
    curves = [it for it in raw if it[0] == 'c']
    pts = sample(curves)
    bore = max(q[1] for q in pts)-min(q[1] for q in pts)
    top = min(q[1] for q in sample(raw))
    errors = dict(bore=bore/sx-float(spec['bore_mm']),
                  H=(base-cy)/sx-height,
                  H1=(base-top)/sx-spec['size_mm'][1])
    stroke = spec['stroke_pt']/min(sx, sy)
    return dict(segments=segs, pt_per_mm=sx, scale_x_vs_y=sx/sy,
                stroke_mm=stroke, centre_pt=[cx, base], origin_mm=[0, 0],
                axis_pt_per_mm=[sx, sy], proportion_errors_mm=errors,
                raster_clip_mm=[[(spec["clip"][0]-cx)/sx, (base-spec["clip"][3])/sx],
                                [(spec["clip"][2]-cx)/sx, (base-spec["clip"][1])/sx]],
                raster_transform=[1, 0, 0, sx/sy, 0, 0],
                not_to_scale=any(abs(e) > spec['stroke_pt']/sx for e in errors.values()),
                clip_mm=[tr((spec['clip'][0], spec['clip'][3])),
                         tr((spec['clip'][2], spec['clip'][1]))],
                all_paths_mm=[[p['op'], p['width']/sx,
                    [[it[0], [tr(q) for q in it[1:]]] for it in p['items']]]
                    for p in paths if in_clip(p, spec['clip'])])


def outline(code, pdf, spec):
    from runtime.proof.pdfvec import page_paths
    part = parse(code)
    return register(page_paths(str(pdf), spec['page']),
                    dict(spec, bore_mm=float(part.size)), part.height)


def dimensions(code, props, drw):
    part = parse(code)
    u0, u1, v0, v1 = props['bbox']
    return [dict(item=name, tier=1, printed=expected, drawing=None,
                 ours=actual, tol=.005,
                 note=(part.spec['source']+' US p.308' if part.part_type.startswith('SHWT') else 'S307 US p.307')+' printed label; shared schematic is diagnostic')
            for name, expected, actual in (
                ('L', float(part.spec['L']), u1-u0),
                ('H1', part.height+float(part.spec['top_extra']), v1-v0))]


def independent(code, props, build):
    return []  # No mass or density is printed for standard SHST.


def notes(code, props, drw):
    return [
        ('This borrowed drawing is not to scale for this size. The overlay is diagnostic.'
         if drw.get('not_to_scale') else
         'This borrowed drawing is a shared schematic; the overlay is diagnostic.'),
        f"Unwarped proportions minus printed values (mm): {drw.get('proportion_errors_mm', {})}.",
        'The catalog reuses one schematic front view for multiple sizes. '
        'This overlay is diagnostic, not a drawing-match claim. Printed dimensions '
        'win; no geometry was tuned to this drawing.',
        f"Registration on printed L, base bottom and bore center H/h gives x/y scale ratio "
        f"{drw['scale_x_vs_y']:.6f} (1 would be to scale). Half-stroke uncertainty "
        f"is {drw['stroke_mm']/2:.6f} mm using the wider transformed stroke.",
        'The section is the existing extrusion start face x=0. Hidden clamp and '
        'mounting lines are excluded by clip and stroke width. No axes swap is required.',
        'No drawn-only dimension or back-solve is claimed. Outline distance is a '
        'diagnostic comparison because the shared schematic is not a size-specific drawing.',
        'No printed mass or cited density is available; no mass check is claimed.',
    ]

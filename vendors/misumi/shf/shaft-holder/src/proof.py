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
    page=0, clip=[859, 500, 916, 570], stroke_pt=.539) for size in WIDE_SIZES}

DOWEL_DRAWINGS = {size: dict(url="https://us.misumi-ec.com/pdf/fa/2019/2019_US_0306.pdf",
    page=0, clip=[971, 144, 1017, 180], stroke_pt=.539) for size in DOWEL_SIZES}

SIDE_DRAWINGS = {size: dict(url="https://us.misumi-ec.com/pdf/fa/2019/2019_US_0308.pdf",
    page=0, clip=[324, 115, 394, 180], stroke_pt=.539) for size in SIDE_SIZES}

SIDE_WIDE_DRAWINGS = {size: dict(url="https://us.misumi-ec.com/pdf/fa/2019/2019_US_0308.pdf",
    page=0, clip=[306, 420, 357, 466], stroke_pt=.539) for size in SIDE_WIDE_SIZES}

def drawing(code):
    part = parse(code)
    height = part.height + float(part.spec['top_extra'])
    metadata = SIDE_WIDE_DRAWINGS if part.part_type.startswith("SHWT") and part.part_type.endswith("N") else SIDE_DRAWINGS if part.part_type.startswith('SHWT') else WIDE_DRAWINGS if part.part_type.endswith('N') else DOWEL_DRAWINGS if part.part_type.endswith('K') else DRAWINGS
    return dict(metadata[part.size], size_mm=(float(part.spec['L']), height),
                origin_mm=(0, height/2), plane='x', at=0, pad=.1,
                source_html=('MISUMI 2019 US p.308 side slit front view' if part.part_type.startswith('SHWT') else 'MISUMI 2019 US p.307 slit support front view'))


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    # Front-view axes already agree with the YZ section: Y right, Z up.
    # Preserve isotropic scaling so schematic distortion remains visible.
    return dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                      spec['size_mm'], spec['origin_mm'])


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
        'The catalog reuses one schematic front view for multiple sizes. '
        'This overlay is diagnostic, not a drawing-match claim. Printed dimensions '
        'win; no geometry was tuned to this drawing.',
        f"Two-axis calibration from printed L and H1 gives x/y scale ratio "
        f"{drw['scale_x_vs_y']:.6f} (1 would be to scale). Half-stroke uncertainty "
        f"is {drw['stroke_mm']/2:.6f} mm at the mean scale.",
        'The section is the existing extrusion start face x=0. Hidden clamp and '
        'mounting lines are excluded by stroke width. No axes swap is required.',
        'No drawn-only dimension or back-solve is claimed. Outline distance is a '
        'diagnostic comparison because the shared schematic is not a size-specific drawing.',
        'No printed mass or cited density is available; no mass check is claimed.',
    ]

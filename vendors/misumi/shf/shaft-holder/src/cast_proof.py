"""Diagnostic p.303 view preparation; pending SHA recipes are still refused.

Clips and outline strokes were inspected with tools/proof strokes on the
cited spread. This module neither inserts a design nor claims an overlay.
"""
from .holder import cast_order, CAST_TYPES, CAST_STANDARD_SIZES, CAST_WIDE_SIZES

URL = 'https://us.misumi-ec.com/pdf/fa/2019/2019_US_0302.pdf'
DRAWINGS = {
    family: {size: dict(url=URL, page=0, clip=list(clip), stroke_pt=stroke)
             for size in sizes}
    for family, sizes, clip, stroke in (
        ('standard', CAST_STANDARD_SIZES, (935, 114, 991, 172), .567),
        ('wide', CAST_WIDE_SIZES, (836, 509, 889, 574), .541),
    )
}


def drawing(code):
    """Select the printed ordering number, including alternate center heights."""
    typ, spec = cast_order(code)
    family = CAST_TYPES[typ]['family']
    height = float(spec['H1'])
    metadata = DRAWINGS[family][spec['key']]
    return dict(metadata, clip=list(metadata['clip']),
                size_mm=(float(spec['L']), height), origin_mm=(0, height/2),
                plane='x', at=0, pad=.1,
                source_html='MISUMI 2019 US p.303 precision-cast '+family+' front view')


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    # PDF right/up agrees with the intended YZ section. Keep isotropic
    # scaling: independently stretching the axes would hide distortion.
    return dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                      spec['size_mm'], spec['origin_mm'])


def notes(code, props, drw):
    typ, spec = cast_order(code)
    material = CAST_TYPES[typ]['material']
    mass = spec['mass_aluminum_g' if material.startswith('Aluminum') else 'mass_steel_g']
    return [
        'Pending SHA geometry: view metadata alone is not a built overlay or a drawing-match claim.',
        'The catalog shares one schematic across sizes. Printed L and H1 calibrate both axes; '
        f"x/y scale ratio {drw['scale_x_vs_y']:.6f}; half-stroke uncertainty "
        f"{drw['stroke_mm']/2:.6f} mm at the mean scale. No anisotropic rescaling is applied.",
        'The intended section is the extrusion start face x=0, with Y right and Z up. '
        'An inserting recipe must establish that face before this metadata can be used for proof.',
        'No drawn-only dimension, back-solve or cast-character geometry is claimed.',
        f'Printed mass {mass} g for {material}; density is not cited. '
        'Mass remains a declared runtime GAP in cast_check, regardless of volume.',
    ]

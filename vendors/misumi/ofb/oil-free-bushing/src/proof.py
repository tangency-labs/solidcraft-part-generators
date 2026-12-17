"""Diagnostic front sections from the US straight-bushing catalog artwork.

PDF dependencies are loaded only when an outline is requested. Each size uses
its own printed D scale; the reused artwork is not a dimensional bore claim.
"""
from . import g6_flange_proof, f7_flange_proof
from .straight import SIZES, catalogue
from . import thrust_proof, bronze_proof, brass_flange_proof, bronze_flange_proof

URL = 'https://us.misumi-ec.com/pdf/fa/2019/2019_US_0442_001.pdf'
CLIPS = {'MPBZ': [382, 128, 424, 169],
         'MPBZU': [911, 131, 947, 166]}
DRAWINGS = {
    key: dict(url=URL, page=0, clip=CLIPS[key[0]].copy(), stroke_pt=.567,
              size_mm=(float(row['outer_mm']), float(row['outer_mm'])),
              origin_mm=(0, 0))
    for key, row in SIZES.items()
}

DRAWINGS.update(g6_flange_proof.DRAWINGS)
DRAWINGS.update(f7_flange_proof.DRAWINGS)
DRAWINGS.update(thrust_proof.DRAWINGS)
DRAWINGS.update(bronze_proof.DRAWINGS)
DRAWINGS.update(brass_flange_proof.DRAWINGS)
DRAWINGS.update(bronze_flange_proof.DRAWINGS)


def is_thrust(code):
    return code.strip().upper().startswith(("MPGZ", "MPKZ"))


def drawing(code):
    if code.strip().upper().startswith(('MPTSZ', 'MPTNZ')):
        return f7_flange_proof.drawing(code)
    if code.strip().upper().startswith(('MPTP', 'MPTNP')):
        return g6_flange_proof.drawing(code)
    if code.strip().upper().startswith(('SHTZ', 'SHTNZ')):
        return bronze_flange_proof.drawing(code)
    if code.strip().upper().startswith('MPTZ'):
        return brass_flange_proof.drawing(code)
    if code.strip().upper().startswith(('SHBZ', 'SHBR', 'SHFZ')):
        return bronze_proof.drawing(code)
    if is_thrust(code):
        return thrust_proof.drawing(code)
    row = catalogue(code)
    return dict(DRAWINGS[row['type'], row['size']], plane='x', at=0, pad=.1,
                source_html='MISUMI 2019 US p.' + row['page'])


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                      spec['size_mm'], spec['origin_mm'])


def dimensions(code, props, drw, build=None):
    if build is not None:
        # The section at X=0 is the end face, whose outline lies inside the
        # printed end rounds. Diameters and flats are the inserted body's
        # envelope across Y and Z.
        body = build['properties']['bodies'][0]['bbox']
        props = dict(props, bbox=[body['min'][1], body['max'][1],
                                  body['min'][2], body['max'][2]])
    if code.strip().upper().startswith(('MPTSZ', 'MPTNZ')):
        return f7_flange_proof.dimensions(code, props, drw)
    if code.strip().upper().startswith(('MPTP', 'MPTNP')):
        return g6_flange_proof.dimensions(code, props, drw)
    if code.strip().upper().startswith(('SHTZ', 'SHTNZ')):
        return bronze_flange_proof.dimensions(code, props, drw)
    if code.strip().upper().startswith('MPTZ'):
        return brass_flange_proof.dimensions(code, props, drw)
    if code.strip().upper().startswith(('SHBZ', 'SHBR', 'SHFZ')):
        return bronze_proof.dimensions(code, props, drw)
    if is_thrust(code):
        return thrust_proof.dimensions(code, props, drw)
    row = catalogue(code)
    nominal = float(row['outer_mm'])
    lo = nominal + float(row['outer_lower_mm'])
    hi = nominal + float(row['outer_upper_mm'])
    u0, u1, v0, v1 = props['bbox']
    return [dict(item='D outside diameter ' + axis, tier=1,
                 printed=(lo+hi)/2, drawing=None, ours=value, tol=(hi-lo)/2,
                 note='Printed m6 limits; measured on the inserted body. Bore and end details require the independent spec check.')
            for axis, value in [('Y', u1-u0), ('Z', v1-v0)]]


def independent(code, props, build):
    if code.strip().upper().startswith(('MPTSZ', 'MPTNZ')):
        return f7_flange_proof.independent(code, props, build)
    if code.strip().upper().startswith(('MPTP', 'MPTNP')):
        return g6_flange_proof.independent(code, props, build)
    if code.strip().upper().startswith(('SHTZ', 'SHTNZ')):
        return bronze_flange_proof.independent(code, props, build)
    if code.strip().upper().startswith('MPTZ'):
        return brass_flange_proof.independent(code, props, build)
    if code.strip().upper().startswith(('SHBZ', 'SHBR', 'SHFZ')):
        return bronze_proof.independent(code, props, build)
    if is_thrust(code):
        return thrust_proof.independent(code, props, build)
    catalogue(code)
    return []


def notes(code, props, drw):
    if code.strip().upper().startswith(('MPTSZ', 'MPTNZ')):
        return f7_flange_proof.notes(code, props, drw)
    if code.strip().upper().startswith(('MPTP', 'MPTNP')):
        return g6_flange_proof.notes(code, props, drw)
    if code.strip().upper().startswith(('SHTZ', 'SHTNZ')):
        return bronze_flange_proof.notes(code, props, drw)
    if code.strip().upper().startswith('MPTZ'):
        return brass_flange_proof.notes(code, props, drw)
    if code.strip().upper().startswith(('SHBZ', 'SHBR', 'SHFZ')):
        return bronze_proof.notes(code, props, drw)
    if is_thrust(code):
        return thrust_proof.notes(code, props, drw)
    row = catalogue(code)
    return [
        'Diagnostic overlay only: shared schematic front artwork, scaled separately for each listed size using printed D in both axes. Bore proportions are not guaranteed by this artwork; printed F7/m6 limits win.',
        f"Front artwork x/y scale ratio: {drw.get('scale_x_vs_y', 1):.6f}. Half-stroke outline uncertainty: {drw.get('stroke_mm', 0)/2:.6f} mm. No drawn-only feature value or back-solve is inferred.",
        'Section X=0 is the existing front face. End treatments and inlet guides remain unmodeled GAPs in the independent checker; this front overlay cannot validate their axial extents.',
        'No independent mass or density is published on printed US p.' + row['page'] + '; no mass check or assumed density.',
        'SolidCraft insertion, native section extraction and the rendered overlay require CI validation. No public proof is claimed by this hook alone.',
    ]

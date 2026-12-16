"""Diagnostic assembly end-view overlays; imports remain usable without pypdf.

The catalog reuses artwork across sizes. Isotropic scaling preserves distortion;
these overlays are not evidence that an interior section matches an end cap.
"""
from .catalogue import parse

URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
# Clips are page points, top-left origin. Full-document PDF index = printed + 2.
# tools/proof strokes on the supplied single-page PDFs confirmed 0.41 pt
# in all five distinct clips (page 0 locally, indices 131/132 in the full PDF).
DRAWINGS = {
    'QWH17CA': dict(page=131, clip=[217, 162, 291, 188]),
    'QWH21CA': dict(page=131, clip=[216, 348, 294, 379]),
    'QWH27CA': dict(page=131, clip=[206, 566, 295, 606]),
    'QWH35CA': dict(page=131, clip=[206, 566, 295, 606]),
    'QWW17CC': dict(page=132, clip=[197, 262, 278, 287]),
    'QWW21CC': dict(page=132, clip=[164, 507, 278.5, 542]),
    'QWW27CC': dict(page=132, clip=[164, 507, 278.5, 542]),
    'QWW35CC': dict(page=132, clip=[164, 507, 278.5, 542]),
}
for _spec in DRAWINGS.values():
    _spec.update(url=URL, stroke_pt=.41)


# Source end views: S129 p.129 and S130 p.130.
BORROWED = {'QWH35CA': ('H27', 'H35', 129),
            'QWW21CC': ('W35', 'W21', 130),
            'QWW27CC': ('W35', 'W27', 130)}


def drawing(code):
    part = parse(code)
    if part.kind != 'assembly':
        raise ValueError('pp.129–130 end views show an assembly, not a standalone rail or block')
    if part.special_block or part.special_rail or part.options or part.mounting != 'R':
        raise ValueError('pp.129–130 end views show standard top-mounted assemblies without options')
    spec = part.spec
    return dict(DRAWINGS[part.model],
                borrowed_drawing=(dict(vendor='HIWIN', drawn=BORROWED[part.model][0],
                                       requested=BORROWED[part.model][1], page=BORROWED[part.model][2])
                                  if part.model in BORROWED else None), size_mm=(float(spec['W']), float(spec['H'])),
                origin_mm=(0, float(spec['H'])/2), plane='y',
                at=part.block_starts()[0], pad=.1,
                source_html='HIWIN G99TE24-2410 (2024), printed p.' +
                ('129' if part.model.startswith('QWH') else '130'))


def outline(code, pdf, spec):
    """Map end-view (X, Z) artwork into the section engine's (Z, X)."""
    from runtime.proof import drawing as dr
    result = dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                        spec['size_mm'], spec['origin_mm'])
    return section_axes(result)


def section_axes(result):
    """Swap both vector coordinates and raster placement, preserving scale."""
    def swap(point):
        return (point[1], point[0])

    def segments(items):
        return [[kind, [swap(point) for point in points]] for kind, points in items]

    result['segments'] = segments(result['segments'])
    result['all_paths_mm'] = [[op, width, segments(items)]
                              for op, width, items in result['all_paths_mm']]
    # SVG uses (u, -v), so swapping world axes negates both off-diagonals.
    result['raster_clip_mm'] = result['clip_mm']
    result['raster_transform'] = [0, -1, -1, 0, 0, 0]
    result['clip_mm'] = [swap(point) for point in result['clip_mm']]
    return result


def dimensions(code, props, drw):
    # The shared section engine records only one body. Its bounds cannot
    # establish the assembly envelope; use independent named-body bounds.
    return []


def independent(code, props, build):
    """Measure assembly W/H from all named load-bearing bodies, not one section."""
    import math
    from .check import body_names

    part = parse(code)
    drawing(code)  # Only the standard assembly has this printed end view.
    names = ['Rail'] + [name for name, _ in body_names(part)]
    bodies = build.get('measure', {}).get('bodies', [])
    boxes = []
    for name in names:
        matches = [body for body in bodies if body.get('name') == name]
        if len(matches) != 1 or not matches[0].get('closed'):
            raise ValueError(f'QW envelope: expected one closed {name} body')
        box = matches[0].get('bbox', {})
        lo, hi = box.get('min'), box.get('max')
        if (not lo or not hi or len(lo) != 3 or len(hi) != 3
                or not all(math.isfinite(v) for v in [*lo, *hi])
                or any(a >= b for a, b in zip(lo, hi))):
            raise ValueError(f'QW envelope: {name} has no finite solid bounds')
        boxes.append((lo, hi))
    spans = {label: max(hi[axis] for lo, hi in boxes) -
             min(lo[axis] for lo, hi in boxes) for label, axis in [('W', 0), ('H', 2)]}
    return [dict(item=label + ', mm', published=float(part.spec[label]), ours=value,
                 tol_pct=.005 / float(part.spec[label]) * 100,
                 how='Named Rail and Block body bounds from inspect.measure; '
                     'HIWIN G99TE24-2410 (2024), printed p.' + ('129' if part.model.startswith('QWH') else '130'))
            for label, value in spans.items()]


def notes(code, props, drw):
    ratio = drw['scale_x_vs_y']
    uncertainty = drw['stroke_mm']/2
    return [
        f'End-view x/y scale ratio: {ratio:.6f}; isotropic scale retained.',
        f'Half-stroke uncertainty at this size: +/-{uncertainty:.6f} mm.',
        'Runtime limitation: the proof build records edges of only the first body, and the section engine '
        'requires edges on the selected plane. The selected plane is the actual end face. '
        'These hooks do not establish a combined assembly section. '
        'The artwork vectors and raster are mapped from (X, Z) to the Y-plane axes (Z, X). Body '
        'selection must be resolved and end-face edges validated in CI before these diagnostic overlays can be used as proof.',
        'Printed W and H set the two axis scales; they are not independent drawing checks.',
        'The end view shows end caps, hidden lines and fittings; the plane at the first '
        'end face selects existing boundary edges rather than requesting an unsupported interior slice. Projected fittings and hidden lines '
        'are not section boundaries. Block and rail sections were read from these views, '
        'so agreement is not an independent confirmation.',
        'H35 uses the 27 artwork and W21 and W27 the 35 artwork, scaled between printed dimensions.',
        'No density or material composition is cited; printed masses remain GAPs, with no pass credit.',
    ]


def audit_drawings(pages):
    """Audit local single-page catalog PDFs without building a model.

    Retain the stroke dump's measured scales, including distortion when artwork
    is reused for another size. This is source evidence, not a geometry proof.
    """
    from pathlib import Path
    import subprocess

    root = Path(__file__).resolve().parents[5]
    records = []
    for model, view in DRAWINGS.items():
        code = model + '1R1000ZAC'
        spec = drawing(code)
        printed_page = view['page'] - 2
        pdf = Path(pages).resolve() / f'hiwin2024_p{printed_page}.pdf'
        reply = subprocess.run(
            [str(root / 'tools/proof'), 'strokes', str(pdf), '0',
             ','.join(str(v) for v in view['clip']), '--dump', str(view['stroke_pt']),
             '--size', ','.join(str(v) for v in spec['size_mm'])],
            cwd=root, capture_output=True, text=True, check=True)
        header = next(iter(reply.stdout.splitlines()), '')
        if not header.startswith('# ') or 'x/y scale ratio' not in header:
            raise ValueError(f'{model}: stroke dump did not report drawing scales')
        records.append(dict(model=model, source='S129' if printed_page == 129 else 'S130',
                            page=printed_page, clip=view['clip'], stroke_pt=view['stroke_pt'],
                            size_mm=spec['size_mm'], scales=header[2:]))
    return records


def component_sections(code, host, out):
    """Capture every load-bearing body's measured end face for local diagnostics.

    Unlike the shared proof build, this explicitly selects each component. It
    does not merge sections taken at different Y positions or compare a bare
    block with assembly artwork. Call only after insertion in a CI proof job.
    """
    import math
    from runtime.check import run_measure
    from .check import body_names, require_supported
    from runtime.proof.section import properties

    part = parse(code)
    require_supported(part)
    names = [] if part.kind == 'block' else ['Rail']
    if part.kind == 'block':
        names.append('Block')
    elif part.kind == 'assembly':
        names.extend(name for name, _ in body_names(part))
    commands = [{'command': 'inspect.measure', 'params': {}}]
    commands.extend({'command': 'model.edges', 'params': {'body': name}} for name in names)
    replies = run_measure(str(host), commands, str(out), 'qw-end-sections')
    if len(replies) != len(commands):
        raise ValueError('QW end sections: incomplete measurement reply')
    bodies = replies[0].get('bodies', [])
    records = []
    for name, edges in zip(names, replies[1:]):
        matches = [body for body in bodies if body.get('name') == name]
        if len(matches) != 1 or not matches[0].get('closed'):
            raise ValueError(f'QW end sections: expected one closed {name} body')
        box = matches[0].get('bbox', {})
        lo, hi = box.get('min'), box.get('max')
        if (not lo or not hi or len(lo) != 3 or len(hi) != 3
                or not all(math.isfinite(v) for v in [*lo, *hi])
                or any(a >= b for a, b in zip(lo, hi))):
            raise ValueError(f'QW end sections: {name} has no finite solid bounds')
        # The existing boundary is selected from measured bounds, never from
        # the reader's display spacing or the catalog dimensions.
        at = lo[1]
        records.append(dict(body=name, plane='y', at=at,
                            properties=properties(edges, 'y', at),
                            status='diagnostic',
                            note='Measured component end face; no assembly drawing match claimed'))
    return records


def write_end_view(code, host, out, pdf):
    """Write a local diagnostic overlay of measured rail and first block ends.

    Each component keeps its measured X/Z coordinates. Its Y end position is
    projected away, so this is an end view, never a claimed common section.
    The SVG contains catalog vectors and must not be published or committed.
    """
    from pathlib import Path
    from runtime.proof.drawing import bezier
    from runtime.proof.section import polyline

    spec = drawing(code)  # Reject standalone parts and unsupported artwork.
    sections = component_sections(code, host, out)
    selected = [r for r in sections if r['body'] in ('Rail', 'Block')]
    if {r['body'] for r in selected} != {'Rail', 'Block'}:
        raise ValueError('QW end view needs measured Rail and Block sections')
    drw = outline(code, pdf, spec)
    points = drw['clip_mm']
    u0, u1 = min(p[0] for p in points), max(p[0] for p in points)
    v0, v1 = min(p[1] for p in points), max(p[1] for p in points)
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{u0} {-v1} {u1-u0} {v1-v0}">',
             '<title>Diagnostic projected component ends; not a common section or validated proof</title>']

    def path(points, color, width):
        coords = ' '.join(f'{u:.6f},{-v:.6f}' for u, v in points)
        lines.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="{width}"/>')

    for kind, control in drw['segments']:
        path(control if kind == 'l' else [bezier(control, i/96) for i in range(97)],
             '#555', drw['stroke_mm'])
    for record in selected:
        for loop in record['properties']['loops']:
            path(polyline(loop), '#d23' if record['body'] == 'Block' else '#26b', .06)
    lines.append('</svg>')
    target = Path(out) / 'qw-diagnostic-end-view.svg'
    target.write_text('\n'.join(lines) + '\n')
    return target


if __name__ == '__main__':
    import argparse
    import json
    parser = argparse.ArgumentParser(description='Audit QW end-view scales from local catalog pages')
    parser.add_argument('pages', help='Directory containing hiwin2024_p129.pdf and hiwin2024_p130.pdf')
    print(json.dumps(audit_drawings(parser.parse_args().pages), indent=2))

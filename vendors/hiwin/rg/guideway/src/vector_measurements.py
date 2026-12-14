"""Diagnostic two-axis scales from catalog vectors, never from model geometry.

The same schematic is reused for all sizes. These measurements quantify that
reuse; they do not turn the schematic into a dimensioned roller profile.
PDF imports are deferred so public-code checks need no PDF packages.
"""
from .catalogue import parse
from .proof import DRAWINGS


def scales(paths, spec, width, height):
    """Measure the selected stroke envelope against printed W and H.

    Half a stroke on each axis is the reading uncertainty in millimeters.
    Keep both scales: averaging them would hide schematic distortion.
    """
    x0, y0, x1, y1 = spec['clip']
    def in_clip(path, clip):
        return all(x0 <= q[0] <= x1 and y0 <= q[1] <= y1
                   for item in path['items'] for q in item[1:])
    points = [q for path in paths
              if path['op'] in ('stroke', 'fillstroke')
              and in_clip(path, spec['clip'])
              and abs(path['width']-spec['stroke_pt']) <= .01
              for item in path['items'] for q in item[1:]]
    if not points:
        raise ValueError('No diagnostic outline strokes in the catalog clip')
    x0, x1 = min(q[0] for q in points), max(q[0] for q in points)
    y0, y1 = min(q[1] for q in points), max(q[1] for q in points)
    sx, sy = (x1-x0)/width, (y1-y0)/height
    if sx <= 0 or sy <= 0:
        raise ValueError('Diagnostic outline must span both axes')
    return dict(scale_x=sx, scale_y=sy, scale_x_vs_y=sx/sy,
                uncertainty_x=spec['stroke_pt']/2/sx,
                uncertainty_y=spec['stroke_pt']/2/sy,
                bbox_pt=[x0, y0, x1, y1])


def measure(pdf, code, page=None):
    """Use page=0 for a supplied single-page excerpt; default is public PDF."""
    from runtime.proof.pdfvec import page_paths
    part = parse(code)
    if not part.block:
        raise ValueError('No isolated rail end view is printed')
    spec = DRAWINGS[part.series, part.size]
    return scales(page_paths(str(pdf), spec['page'] if page is None else page),
                  spec, part.block['W'], part.block['H'])


def map_diagnostic(result, measured):
    """Map both overlay layers to separate printed W/H scales.

    This is a diagnostic normalization, never a drawn-only measurement.
    Preserve the original raster frame and report the original scale ratio.
    """
    mean = result['pt_per_mm']
    ax, ay = mean/measured['scale_x'], mean/measured['scale_y']
    ox, oy = result['origin_mm']
    def point(q):
        return (ox+(q[0]-ox)*ax, oy+(q[1]-oy)*ay)
    def segments(items):
        return [[kind, [point(q) for q in points]] for kind, points in items]
    result['raster_clip_mm'] = result['clip_mm']
    # Raster coordinates are SVG (x, -y), unlike vector section coordinates.
    result['raster_transform'] = [ax, 0, 0, ay, ox*(1-ax), -oy*(1-ay)]
    result['segments'] = segments(result['segments'])
    result['all_paths_mm'] = [[op, width*max(ax, ay), segments(items)]
                              for op, width, items in result['all_paths_mm']]
    result['clip_mm'] = [point(q) for q in result['clip_mm']]
    result['stroke_mm'] *= max(ax, ay)
    result.update(measured)
    return result


def report(excerpts):
    """Return per-size scale evidence from the supplied single-page excerpts.

    Read each schematic once. Every size retains its own printed W/H frame;
    sharing one scale across sizes would conceal the reused drawing's distortion.
    This reports envelope evidence only, not measured roller or flange geometry.
    """
    from pathlib import Path
    from runtime.proof.pdfvec import page_paths
    paths_by_page = {}
    rows = []
    for (series, size), spec in DRAWINGS.items():
        printed = spec['page']-2
        if printed not in paths_by_page:
            pdf = Path(excerpts)/f'hiwin2024_p{printed}.pdf'
            paths_by_page[printed] = page_paths(str(pdf), 0)
        part = parse(f'{series}{size}C'+('A' if series == 'RGH' else 'C'))
        evidence = scales(paths_by_page[printed], spec,
                          part.block['W'], part.block['H'])
        rows.append(dict(series=series, size=size, source='S17', page=printed,
                         status='diagnostic', **evidence))
    return rows


def main():
    """Write local JSON evidence; catalog drawings are never exported."""
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('excerpts', help='Directory containing single-page catalog PDFs')
    args = parser.parse_args()
    print(json.dumps(report(args.excerpts), indent=2))


if __name__ == '__main__':
    main()

"""Catalog end views, each scaled by two printed dimensions.

Plain rail ends come from page 149. Block end views come from pages 145-148,
one per family. The reference is the complete recipe end silhouette, including
the steel wings, caps and bearing opening, rather than a single cap section.
This diagnostic does not replace independent measured spec checks.

PDF dependencies are lazy: the checker and grammar remain standard-library only.
The source draws one schematic end view for six sizes. Its per-size distortion
is diagnostic; no drawing match or drawn-only dimension is claimed.
"""
from .guideway import parse, BLOCKS, sealed_length
from .check import BOTTOM

URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
# Full catalog: printed page + 3, converted to a zero-based PDF index.
# The local single-page extracts use index 0 for tools/proof strokes only.
DRAWINGS = {
    size: dict(url=URL, page=151, clip=[201, 108, 250, 157], stroke_pt=.5,
               size_mm=(float(row['WR']), float(row['HR'])),
               origin_mm=(0, float(row['HR'])/2))
    for size, row in BOTTOM.items()
}


# Rail-only clip within the CGH end view. Bounds exclude the block's edges;
# tools/proof strokes confirms the rail outline uses 0.5 pt strokes.
TOP_DRAWINGS = {
    size: dict(url=URL, page=147, clip=[144.4, 377.4, 189.4, 419.6], stroke_pt=.5,
               size_mm=(float(BLOCKS[f'CGH{size}CA']['WR']),
                        float(BLOCKS[f'CGH{size}CA']['HR'])),
               origin_mm=(0, float(BLOCKS[f'CGH{size}CA']['HR'])/2))
    for size in BOTTOM
}


# Outline bounds of each page's end view (0.5 pt strokes) plus 1 pt, in page
# points with a top-left origin. Printed page -> (catalog page index, clip).
END_VIEWS = {'145': (147, [120, 346, 214, 421]), '146': (148, [86, 349, 181, 414]),
             '147': (149, [114, 339, 245, 404]), '148': (150, [83, 343, 215, 408])}
BLOCK_DRAWINGS = {
    model: dict(url=URL, page=END_VIEWS[row['page']][0], clip=END_VIEWS[row['page']][1],
                stroke_pt=.5, size_mm=(float(row['W']), float(row['H'])),
                origin_mm=(0, float(row['H'])/2))
    for model, row in BLOCKS.items()
}


def drawing(code):
    part = parse(code)
    if part.kind == 'block':
        printed = BLOCKS[part.model]['page']
        # Stored edges show the rear cap face at the measured body Y maximum.
        # The steel/cap junction has ledge loops, not a full steel section.
        rear = sealed_length(part.model, part.options)
        return dict(BLOCK_DRAWINGS[part.model], plane='y', at=rear, pad=.1,
                    source_html=f'HIWIN G99TE24-2410 (2024), printed p.{printed}, end view')
    if part.kind != 'rail' or part.options:
        raise ValueError('Drawing overlay currently covers block end views and plain rail '
                         'ends only; the proof sections one body, so a rail with blocks is not overlaid.')
    drawings = DRAWINGS
    page = '149'
    return dict(drawings[str(part.size)], plane='y', at=0, pad=.1,
                source_html=f'HIWIN G99TE24-2410 (2024), printed p.{page}, rail end view')


def block_outline(segments, tolerance, stroke=0):
    """Keep the widest connected catalog contour, including both bottom edges.

    End-view bolts, seal details and the visible rail are separate contours.
    Endpoint tolerance covers PDF coordinate rounding, not model differences.
    """
    import math
    pending = set(range(len(segments)))
    groups = []
    while pending:
        group = {pending.pop()}
        todo = list(group)
        while todo:
            i = todo.pop()
            ends = (segments[i][1][0], segments[i][1][-1])
            hit = {j for j in pending
                   if any(math.dist(a, b) < tolerance for a in ends
                          for b in (segments[j][1][0], segments[j][1][-1]))}
            pending -= hit
            group |= hit
            todo.extend(hit)
        groups.append(group)
    def width(group):
        xs = [p[0] for i in group for p in segments[i][1]]
        return max(xs) - min(xs)
    selected = set(max(groups, key=width))
    # The CGL outer flank is split from the top at an overlapping stroke.
    # Recover each outer side by its longest vertical stroke near that bound,
    # then keep its endpoint-connected bottom chamfer. Inner seals are shorter.
    xs = [p[0] for i in selected for p in segments[i][1]]
    base = min(p[1] for i in selected for p in segments[i][1])
    height = max(p[1] for i in selected for p in segments[i][1]) - min(
        p[1] for i in selected for p in segments[i][1])
    for bound in (min(xs), max(xs)):
        sides = [i for i, (kind, points) in enumerate(segments)
                 if kind == 'l' and abs(points[0][0]-points[1][0]) < tolerance
                 and abs(points[0][0]-bound) <= max(tolerance, 2*stroke)
                 and min(p[1] for group in groups if i in group
                         for j in group for p in segments[j][1]) >= base-stroke-tolerance]
        if any(i in selected and math.dist(*segments[i][1]) > height/4
               for i in sides):
            continue
        if sides:
            side = max(sides, key=lambda i: math.dist(*segments[i][1]))
            selected |= next(group for group in groups if side in group)
    bottom = min(p[1] for i in selected for p in segments[i][1])
    outer_width = width(selected)
    # The bearing opening meets the underside but is separated by the seal's
    # printed offset. Keep that contour too, never the rail below the base.
    openings = [g for g in groups if width(g) < .9 * outer_width
                and width(g) > .3 * outer_width
                and abs(min(p[1] for i in g for p in segments[i][1]) - bottom) < stroke
                and max(p[1] for i in g for p in segments[i][1])
                    < max(p[1] for i in selected for p in segments[i][1])-stroke]
    if openings:
        selected |= max(openings, key=width)
    # Some base strokes are disconnected from the cap contour in the PDF.
    # Preserve strokes along every outer bound, including the complete base.
    bounds = [(min(p[axis] for i in selected for p in segments[i][1]),
               max(p[axis] for i in selected for p in segments[i][1])) for axis in (0, 1)]
    selected |= {i for i, (_, points) in enumerate(segments)
                 if any(all(abs(p[axis] - bound) < tolerance for p in points)
                        for axis in (0, 1) for bound in bounds[axis])}
    return [segment for i, segment in enumerate(segments) if i in selected]


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    result = dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                        spec['size_mm'], spec['origin_mm'])
    if parse(code).kind == 'block':
        # The runtime reads this same spec after outline() to label the verdict.
        # Evaluate the actual PDF scales, never the padded clip rectangle.
        spec['schematic'] = bool(proportion_disagreements(code, result))
        result['segments'] = block_outline(result['segments'], .01 / result['pt_per_mm'], result['stroke_mm'])
    # runtime.proof.section uses (Z, X) for a Y-normal section. The PDF
    # end view uses (X, Z); swap both vector and raster coordinates.
    def swap(point):
        return (point[1], point[0])
    def segments(items):
        return [[kind, [swap(point) for point in points]] for kind, points in items]
    result['segments'] = segments(result['segments'])
    result['all_paths_mm'] = [[op, width, segments(items)]
                              for op, width, items in result['all_paths_mm']]
    result['raster_clip_mm'] = result['clip_mm']
    result['raster_transform'] = [0, -1, -1, 0, 0, 0]
    result['clip_mm'] = [swap(point) for point in result['clip_mm']]
    return result


def proportion_disagreements(code, drw):
    """Printed envelope values missed by more than one isotropic line width."""
    part = parse(code)
    if part.kind != 'block':
        return []
    row = BLOCKS[part.model]
    ratio = drw['scale_x_vs_y']
    # sx/s = 2r/(r+1), sy/s = 2/(r+1), where s = (sx+sy)/2.
    factors = (2 * ratio / (ratio + 1), 2 / (ratio + 1))
    return [(label, float(row[label]), float(row[label]) * factor)
            for label, factor in zip(('W', 'H'), factors)
            if abs(float(row[label]) * (factor - 1)) > drw['stroke_mm']]


def dimensions(code, props, drw):
    part = parse(code)
    z0, z1, x0, x1 = props['bbox']
    if part.kind == 'block':
        row = BLOCKS[part.model]
        labels = [('W', float(row['W']), x1-x0),
                  ('H-H1', float(row['H'])-float(row['H1']), z1-z0)]
        note = f"Printed label wins over schematic end-view proportions; p.{row['page']}."
    else:
        spec = (BOTTOM[str(part.size)] if part.mounting == 'T'
                else BLOCKS[f'CGH{part.size}CA'])
        labels = [('WR', float(spec['WR']), x1-x0), ('HR', float(spec['HR']), z1-z0)]
        note = f"Printed label wins over schematic end-view proportions; {spec['source']} p.{spec['page']}."
    return [dict(item=label, tier=1, printed=printed, drawing=None, ours=value, tol=1e-6,
                 note=note)
            for label, printed, value in labels]


def independent(code, props, build):
    # No density is cited. The spec checker emits the mass GAP explicitly.
    return []


def notes(code, props, drw):
    part = parse(code)
    ratio = drw['scale_x_vs_y']
    uncertainty = drw['stroke_mm']/2
    if part.kind == 'block':
        row = BLOCKS[part.model]
        first = (f"Full recipe end outline compared with the p.{row['page']} end view. Caps, steel wings, underside and bearing opening are included in the recipe reference. The view also "
                 'draws the rail; rail lines have no counterpart in a block-only part.')
        second = ('Recipe-to-vector diagnostic; measured spec checks remain separate. Two-axis calibration uses printed W and H. The end cap is 0.5 mm below the steel top; '
                  'the CGW cap is narrower than the steel wings. These differences remain visible.')
    else:
        page = '149'
        first = (f'End section X/Z at the first rail end compared with the p.{page} end view. Hidden '
                 'mounting-hole lines use a thinner stroke and are excluded.')
        second = 'Two-axis calibration uses printed WR and HR.'
    scale_notes = []
    disagreements = proportion_disagreements(code, drw)
    if disagreements:
        from runtime.proof.compare import overlay_note
        scale_notes = [overlay_note({'schematic': True}),
                       'The overlay is not to scale for this size. ' +
                       '; '.join(f"printed {label}={printed:g} mm versus isotropic drawing {drawn:.3f} mm"
                                 for label, printed, drawn in disagreements) +
                       f" (p.{row['page']}; line width {drw['stroke_mm']:.3f} mm)."]
    return scale_notes + [
        first,
        f'{second} Horizontal/vertical scale ratio = {ratio:.6f}. The overlay preserves the mean isotropic scale; it does not stretch the outline to fit.',
        f'Half-stroke uncertainty at that scale = {uncertainty:.6f} mm. No drawn-only value has been back-solved.',
        'The catalog supplies a generic schematic end view, with no designated size; it does not establish a size-25 drawing. One schematic drawing serves several sizes with different proportions. Outline distance is diagnostic; no drawing match is claimed.',
        'Printed mass remains a declared GAP: no stated, cited material density is available. No mass pass is claimed.',
    ]


def write_end_views(build, pdf, output):
    """Local all-body end projection, separate from the section proof page.

    The output includes catalog vectors and must stay in a local proof folder.
    """
    from .end_projection import write_from_build
    return write_from_build(build, pdf, output)

def reference(code, build):
    """Full recipe outline, explicitly distinct from measured spec checks."""
    from .outline_reference import properties
    return properties(code)

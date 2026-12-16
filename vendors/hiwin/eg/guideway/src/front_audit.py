"""Measure EG front-view walls from S15 printed pp.57–59 vectors.

This is drawing evidence, not a builder. Run with the supplied source-page
folder; the output is a drawing-free Markdown report. No back-solving.
"""
import argparse
from pathlib import Path

from .catalogue import _EGW, _EGH
from . import proof
from runtime.table import num

FRONT_VIEWS = proof.FRONT_VIEWS
CLIP = FRONT_VIEWS["A"][1]


def slope_widths(segments, width, height):
    """Find the two long outer slopes; reject missing or ambiguous artwork.

    Select by topology and relative location, not by a desired measurement.
    Cubic corner transitions are excluded: the reported endpoints belong to
    the straight sloping wall and do not claim a flange shoulder or radius.
    """
    sides = {-1: [], 1: []}
    for kind, points in segments:
        if kind != 'l':
            continue
        a, b = sorted(points, key=lambda p: p[1])
        if b[1]-a[1] < height*.3 or abs(b[0]-a[0]) < .1:
            continue
        for sign in sides:
            if all(sign*p[0] > width*.3 for p in (a, b)):
                sides[sign].append((a, b))
    if any(len(items) != 1 for items in sides.values()):
        raise ValueError('Expected exactly one long outer slope on each side')
    left, right = sides[-1][0], sides[1][0]
    return dict(lower_width=right[0][0]-left[0][0],
                upper_width=right[1][0]-left[1][0],
                lower_height=(left[0][1]+right[0][1])/2+height/2,
                upper_height=(left[1][1]+right[1][1])/2+height/2)


def top_chamfers(segments, width, height):
    """Select the two straight outer top corners, excluding internal details.

    The top endpoint must lie at the printed top extent and each entire
    segment in its outer fifth. Reject missing or duplicated source lines.
    """
    sides = {-1: [], 1: []}
    for kind, points in segments:
        if kind != 'l':
            continue
        a, b = sorted(points, key=lambda p: p[1])
        if abs(b[1]-height/2) > height*1e-5 or b[1] <= a[1]:
            continue
        for sign in sides:
            if all(sign*p[0] > width*.4 for p in (a, b)):
                run = sign*(a[0]-b[0])
                if run > 0:
                    sides[sign].append((run, b[1]-a[1]))
    if any(len(items) != 1 for items in sides.values()):
        raise ValueError('Expected exactly one outer top chamfer on each side')
    return dict(left_run=sides[-1][0][0], left_drop=sides[-1][0][1],
                right_run=sides[1][0][0], right_drop=sides[1][0][1])


def bottom_chamfers(segments, width, height):
    """Read bottom corners independently, by reflecting only the audit axes."""
    reflected = [(kind, [(x, -y) for x, y in points])
                 for kind, points in segments]
    return top_chamfers(reflected, width, height)


def audit(pages, measure=None, mount="A", bottom=False):
    printed, clip = FRONT_VIEWS[mount]
    if measure is None:
        measure = proof.outline
    table = _EGH if mount == "H" else _EGW
    series = "EGH" if mount == "H" else "EGW"
    for size, row in table.items():
        width, height = num(row['W']), num(row['H'])-num(row['H1'])
        spec = dict(page=0, clip=clip, stroke_pt=.5,
                    size_mm=(width, height), origin_mm=(0, 0))
        suffix = 'SA' if mount == 'H' else 'S'+mount
        result = measure(series+size+suffix, Path(pages)/f'hiwin2024_p{printed:03}.pdf', spec)
        select = slope_widths
        if mount == 'H':
            select = bottom_chamfers if bottom else top_chamfers
        values = select(result['segments'], width, height)
        # A width uses two independently stroked endpoints: sum their
        # half-stroke bounds, rather than quoting a one-endpoint uncertainty.
        yield dict(size=size, **values, ratio=result['scale_x_vs_y'],
                   uncertainty=result['stroke_axes_mm'][0],
                   vertical_uncertainty=result['stroke_axes_mm'][1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pages', type=Path)
    parser.add_argument("--mount", choices=tuple(FRONT_VIEWS), default="A")
    parser.add_argument("--bottom", action="store_true", help="Measure EGH bottom corners")
    args = parser.parse_args()
    if args.bottom and args.mount != "H":
        parser.error("--bottom requires --mount H")
    printed, clip = FRONT_VIEWS[args.mount]
    if args.mount == 'H':
        position = 'bottom' if args.bottom else 'top'
        print(f'# EGH drawn-only {position} corner audit\n')
        print('S15 G99TE24-2410 (2024), printed p.57 front section; 0.5 pt stroke.')
        print(f'PDF clip {clip} pt. Independent axes W and H−H1.')
        print(f'Straight {position} corner lines only; not a complete profile or printed dimensions.\n')
        print('| Size | Left run mm | Left drop mm | Right run mm | Right drop mm | Run uncertainty mm | Drop uncertainty mm | x/y ratio |')
        print('| --- | --- | --- | --- | --- | --- | --- | --- |')
        for row in audit(args.pages, mount='H', bottom=args.bottom):
            keys = ('left_run', 'left_drop', 'right_run', 'right_drop',
                    'uncertainty', 'vertical_uncertainty', 'ratio')
            print('| '+row['size']+' | '+' | '.join(f'{row[k]:.6f}' for k in keys)+' |')
        print('\nUncertainties sum two endpoint half-stroke bounds per axis. Unequal x/y ratios')
        print('show that the schematic is not to scale. No back-solving or geometry-match claim.')
        print('The EGH steel profile consumes these readings; other profile details remain unaudited.')
        return
    print(f'# EGW-{args.mount} drawn-only front wall audit\n')
    print(f'S15 G99TE24-2410 (2024), printed p.{printed}, front section, 0.5 pt stroke;')
    print(f'PDF clip {clip} pt. W and H−H1 set independent axes.')
    print('Widths join the left/right endpoints of the straight outer sloping walls;')
    print('corner curves are excluded. These are drawn-only values, not printed dimensions.')
    print('The catalog reuses this schematic across sizes and loads. Ratios other than')
    print('1 indicate unequal axis scales. No back-solving, tuning or geometry-match claim.\n')
    print('| Size | Lower endpoint width mm | Upper endpoint width mm | Lower height above H1 mm | Upper height above H1 mm | Width uncertainty mm | Height uncertainty mm | x/y scale ratio |')
    print('| --- | --- | --- | --- | --- | --- | --- | --- |')
    for row in audit(args.pages, mount=args.mount):
        print(f"| {row['size']} | {row['lower_width']:.6f} | {row['upper_width']:.6f} | "
              f"{row['lower_height']:.6f} | {row['upper_height']:.6f} | "
              f"±{row['uncertainty']:.6f} | ±{row['vertical_uncertainty']:.6f} | {row['ratio']:.6f} |")
    print('\nWidth uncertainty sums the two horizontal half-stroke bounds. These readings')
    print('do not locate the flange underside: printed T1 wins over the schematic.')
    print('The recipe consumes the widths and endpoint heights in data/egw_walls.csv.')


if __name__ == '__main__':
    main()

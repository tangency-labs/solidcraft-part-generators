"""Measure the EGW front-view slopes from S15 printed pp.58–59 vectors.

This is drawing evidence, not a builder. Run with the supplied source-page
folder; the output is a drawing-free Markdown report. No back-solving.
"""
import argparse
from pathlib import Path

from .catalogue import _EGW
from . import proof
from runtime.table import num

CLIP = [63, 358, 157, 394]
FRONT_VIEWS = {"A": (58, CLIP), "B": (59, [89, 349, 185, 384])}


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
                upper_width=right[1][0]-left[1][0])


def audit(pages, measure=None, mount="A"):
    printed, clip = FRONT_VIEWS[mount]
    if measure is None:
        measure = proof.outline
    for size, row in _EGW.items():
        width, height = num(row['W']), num(row['H'])-num(row['H1'])
        spec = dict(page=0, clip=clip, stroke_pt=.5,
                    size_mm=(width, height), origin_mm=(0, 0))
        result = measure('EGW'+size+'S'+mount, Path(pages)/f'hiwin2024_p{printed:03}.pdf', spec)
        values = slope_widths(result['segments'], width, height)
        # A width uses two independently stroked endpoints: sum their
        # half-stroke bounds, rather than quoting a one-endpoint uncertainty.
        yield dict(size=size, **values, ratio=result['scale_x_vs_y'],
                   uncertainty=result['stroke_axes_mm'][0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pages', type=Path)
    parser.add_argument("--mount", choices=tuple(FRONT_VIEWS), default="A")
    args = parser.parse_args()
    printed, clip = FRONT_VIEWS[args.mount]
    print(f'# EGW-{args.mount} drawn-only front wall audit\n')
    print(f'S15 G99TE24-2410 (2024), printed p.{printed}, front section, 0.5 pt stroke;')
    print(f'PDF clip {clip} pt. W and H−H1 set independent axes.')
    print('Widths join the left/right endpoints of the straight outer sloping walls;')
    print('corner curves are excluded. These are drawn-only values, not printed dimensions.')
    print('The catalog reuses this schematic across sizes and loads. Ratios other than')
    print('1 indicate unequal axis scales. No back-solving, tuning or geometry-match claim.\n')
    print('| Size | Lower endpoint width mm | Upper endpoint width mm | Width uncertainty mm | x/y scale ratio |')
    print('| --- | --- | --- | --- | --- |')
    for row in audit(args.pages, mount=args.mount):
        print(f"| {row['size']} | {row['lower_width']:.6f} | {row['upper_width']:.6f} | "
              f"±{row['uncertainty']:.6f} | {row['ratio']:.6f} |")
    print('\nWidth uncertainty sums the two horizontal half-stroke bounds. These readings')
    print('do not locate the flange underside: printed T1 wins over the schematic.')
    print('They are not yet consumed by the recipe. EGH needs a separate audit.')


if __name__ == '__main__':
    main()

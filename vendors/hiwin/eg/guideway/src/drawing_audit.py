"""Reproduce per-size schematic scale evidence without building a model.

Run as a package module with the repository root on PYTHONPATH. The input
folder holds the supplied single-page PDFs, named hiwin2024_p058.pdf, etc.
The report contains no drawing artwork and makes no geometry-match claim.
"""
import argparse
from pathlib import Path

from . import proof


def cases():
    for size in sorted(proof.DRAWINGS):
        yield 'EGR'+size+'R1000'
    for series, size, load, mount in sorted(proof.BLOCK_DRAWINGS):
        yield series+size+load+mount


def audit(pages, measure=None):
    if measure is None:
        measure = lambda code, path, spec: proof.outline(code, path, spec)
    for code in cases():
        spec = proof.drawing(code)
        printed = spec['page']-2  # Runtime PDF index is zero-based; printed + 3.
        path = Path(pages) / f'hiwin2024_p{printed:03}.pdf'
        local = dict(spec, page=0)
        measured = measure(code, path, local)
        yield dict(code=code, page=printed,
                   width=spec['size_mm'][0], height=spec['size_mm'][1],
                   ratio=measured['scale_x_vs_y'],
                   uncertainty=max(measured['stroke_axes_mm'])/2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pages', type=Path)
    args = parser.parse_args()
    print('# EG schematic scale audit\n')
    print('S15, G99TE24-2410 (2024), printed pp.57–59. Two printed dimensions')
    print('set independent axes. Uncertainty is the larger half-stroke width.')
    print('Each size reuses schematic artwork: a ratio different from 1 means')
    print('the drawing is not to scale for that size. No back-solving or geometry match.\n')
    print('| Code | Printed page | Axis dimensions mm | x/y scale ratio | Uncertainty mm |')
    print('| --- | --- | --- | --- | --- |')
    for row in audit(args.pages):
        print(f"| {row['code']} | {row['page']} | {row['width']:g} × {row['height']:g} | "
              f"{row['ratio']:.6f} | ±{row['uncertainty']:.6f} |")


if __name__ == '__main__':
    main()

"""Reproduce diagnostic front calibration from locally supplied catalog PDFs.

Run as a module with a directory containing 0294.pdf and 0296.pdf. Output is
CSV for comparison with data/front-calibration.csv; no files are changed.
"""

def spans(paths, clip, stroke):
    """Find the outer path and four equal smallest cubic mounting circles."""
    from runtime.proof.pdfvec import in_clip
    boxes = []
    for path in paths:
        if path['op'] not in ('stroke', 'fillstroke') or not in_clip(path, clip):
            continue
        if abs(path['width']-stroke) > .01:
            continue
        points = [q for item in path['items'] for q in item[1:]]
        box = (min(q[0] for q in points), min(q[1] for q in points),
               max(q[0] for q in points), max(q[1] for q in points))
        boxes.append((box, path['items']))
    if len(boxes) != 7:
        raise ValueError('expected flange, sleeve, bore and four mounting paths')
    boxes.sort(key=lambda item: (item[0][2]-item[0][0])*(item[0][3]-item[0][1]))
    holes = boxes[:4]
    if any(len(items) != 4 or any(item[0] != 'c' for item in items)
           for box, items in holes):
        raise ValueError('mounting paths must be four-cubic circles')
    widths = [box[2]-box[0] for box, _ in holes]
    heights = [box[3]-box[1] for box, _ in holes]
    if max(widths+heights)-min(widths+heights) > stroke:
        raise ValueError('mounting circles differ by more than one stroke')
    centers = [(box[1]+box[3])/2 for box, _ in holes]
    outer = boxes[-1][0]
    return (outer[2]-outer[0], outer[3]-outer[1], max(centers)-min(centers))


def main():
    import csv
    import sys
    from pathlib import Path
    from runtime.proof.pdfvec import page_paths
    from .proof import DRAWINGS, THICK_DRAWINGS, SQUARE_DRAWINGS, THICK_SQUARE_DRAWINGS
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['key', 'width_pt', 'height_pt', 'pitch_y_pt', 'source', 'page', 'status'])
    for family, drawings, page in (
            ('round', DRAWINGS, '294'), ('thick_round', THICK_DRAWINGS, '296'),
            ('square', SQUARE_DRAWINGS, '294'), ('thick_square', THICK_SQUARE_DRAWINGS, '296')):
        spec = next(iter(drawings.values()))
        values = spans(page_paths(str(Path(sys.argv[1])/('0'+page+'.pdf')), 0),
                       spec['clip'], spec['stroke_pt'])
        writer.writerow([family, *[f'{value:.4f}' for value in values], 'S'+page, page, 'measured'])


if __name__ == '__main__':
    main()

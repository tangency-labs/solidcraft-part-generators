"""Audit saved real end sections against catalog vectors without rendering."""
import json
from pathlib import Path
from . import proof
from runtime.proof import section, compare, drawing
def audit(code, build, pdf):
    """Return five separated worst points in each direction, in millimeters."""
    spec = proof.drawing(code)
    props = section.properties(build['edges'], spec['plane'], spec['at'])
    dr = proof.outline(code, pdf, spec)
    target = compare._Segs([drawing.sample([s], 60) for s in dr['segments']])
    pts = [p for lp in props['loops']
           for p in section.polyline(lp, .02, lines_too=True)]
    part = proof.parse(code)
    def feature(p):
        if (part.series == 'RGW' and part.block
                and abs(p[0]) > part.block['W']*.3
                and p[1] < part.block['H']*.55):
            return 'lower flange underside'
        return 'channel or rail profile'
    def worst(items):
        result = []
        for dist, p in sorted(items, reverse=True):
            if all(sum((p[k]-w['at'][k])**2 for k in (0, 1)) > 1
                   for w in result):
                result.append(dict(at=p, mm=dist, feature=feature(p)))
            if len(result) == 5:
                break
        return result
    source = drawing.sample(dr['segments'])
    ours = compare._Segs([section.polyline(lp, .01) for lp in props['loops']])
    return dict(ours_to_drawing=worst((target.dist(p), p) for p in pts),
                drawing_to_ours=worst((ours.dist(p), p) for p in source))


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', type=Path)
    parser.add_argument('codes', nargs='+')
    parser.add_argument('--evidence', type=Path, default=Path('.proof'))
    args = parser.parse_args()
    print(json.dumps({code: audit(code, json.loads(
        (args.evidence/code/'build.json').read_text()), args.pdf)
        for code in args.codes}, indent=2))


if __name__ == '__main__':
    main()

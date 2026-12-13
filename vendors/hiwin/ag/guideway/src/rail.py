"""Independent rail requirements from printed pp.209–210, not model geometry."""
from .catalogue import LENGTHS, SIZES


def requirements(part, axis):
    """Nominal top-mounted rail dimensions and standard-end hole centres.

    Bottom mounting is referred to HG on p.204 and is not dimensioned in the
    supplied AG chapter. Never apply the top counterbore to a bottom rail.
    """
    if axis not in ('x', 'y'):
        raise ValueError('rail axis must be x or y')
    mounting = getattr(part, axis + '_mounting')
    if mounting != 'R':
        raise ValueError('p.204: bottom mounting requires HG dimensions; not modelled')
    length = getattr(part, axis + '_length')
    row = SIZES[part.model]
    lengths = LENGTHS[part.model[2:4]]
    pitch, end = int(lengths['pitch']), int(lengths['end'])
    if length > int(lengths['maximum']) or length < 100 or (length - 2*end) % pitch:
        raise ValueError('p.203/209: length violates maximum or standard-end pitch rule')
    centres = tuple(range(end, length-end+1, pitch))
    return dict(length=length, width=float(row['WR']), height=float(row['HR']),
                bore=float(row['d']), counterbore=float(row['D']),
                counterbore_depth=float(row['h']), pitch=pitch, end=end,
                centres=centres)


def evaluate(part, axis, measured):
    """Compare independently supplied geometric probes, never design parameters.

    Probe contract: lengths in mm, centres ordered along the rail from its
    first end, and hole_count counting complete counterbored mounting holes.
    An absent inspection (None) declares GAPs. Missing required probes in a
    supplied inspection fail, including an empty inspection.
    """
    from runtime.check import Rows
    from .check import declared_gap
    spec = requirements(part, axis)
    absent = measured is None
    measured = {} if absent else measured
    rows = Rows()

    def number(name, expected, actual, source):
        label = axis + ' rail ' + name
        if actual is None and absent:
            declared_gap(rows, label, expected, source, 'Built-model rail probe unavailable')
        else:
            rows.num(label, expected, actual, .005, source)

    for key in ('length', 'width', 'height', 'bore', 'counterbore', 'counterbore_depth'):
        source = 'S209 p.209' if key == 'length' else 'S210 p.210'
        number(key, spec[key], measured.get(key), source)
    count_source = 'S209 p.209: L=(n-1)P+2E'
    if measured.get('hole_count') is None and absent:
        declared_gap(rows, axis + ' rail hole count', len(spec['centres']),
                     count_source, 'Built-model rail probe unavailable')
    else:
        rows.eq(axis + ' rail hole count', len(spec['centres']),
                measured.get('hole_count'), count_source)
    centres = measured.get('centres')
    for i, expected in enumerate(spec['centres']):
        actual = centres[i] if centres is not None and i < len(centres) else None
        number('hole centre ' + str(i+1), expected, actual, 'S209 p.209')
    number('first end', spec['end'], centres[0] if centres else None, 'S209 p.209')
    last = None
    if centres and measured.get('length') is not None:
        last = measured['length'] - centres[-1]
    number('last end', spec['end'], last, 'S209 p.209')
    for i in range(len(spec['centres'])-1):
        actual = centres[i+1]-centres[i] if centres is not None and i+1 < len(centres) else None
        number('pitch ' + str(i+1), spec['pitch'], actual, 'S209 p.209')
    return rows

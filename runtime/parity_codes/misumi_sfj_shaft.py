"""Independent shaft reader expectations and deterministic boundary probes.

Only catalog data and public ordering samples are read; design tables and recipe
parameters are deliberately excluded from the expected values.
"""
import csv
import random


def codes(gen, n, seed=20261214):
    if n < 0:
        raise ValueError('n must be non-negative')
    out = {}
    for raw in (gen.dir / 'codes.txt').read_text().splitlines():
        raw = raw.split('#', 1)[0].strip()
        if raw and not raw.startswith('#'):
            out[raw.lstrip('!')] = 'candidate' if raw.startswith('!') else 'valid'
    rng = random.Random(seed)
    with (gen.dir / 'data/sizes.csv').open(newline='') as stream:
        sizes = list(csv.DictReader(stream))
    for row in sizes:
        size = row['key']
        low, high = int(row['l_min']), int(row['l_max'])
        for length in (low, high, *(rng.randint(low, high) for _ in range(n))):
            out[f'SFJ{size}-{length}'] = 'valid'
        for length in (low-1, high+1, 0):
            out[f'SFJ{size}-{length}'] = 'invalid: diameter-specific L range'
        out[f'SFJ{size}-{low}.1'] = 'invalid: L increment without LKC'
        out[f'SFJ{size}-{low}.1-LKC'] = 'valid'
        out[f'SFJ{size}-{low}-LKC-LKC'] = 'invalid: duplicate alteration'
        out[f'SFJ{size}-{low}-UNKNOWN'] = 'invalid: unsupported alteration'
    return list(out.items())


def expected(part):
    """Check the resolved geometry controls, not just acceptance of the code."""
    p = dict(part_type=part.part_type, diameter=part.size, length=part.length)
    if part.family:
        m = float(part.threads[0])
        n = float(part.threads[1]) if len(part.threads) > 1 else 0
        p.update(tap_m=m, tap_n=n, pilot_l=min(2.5*m, part.total),
                 pilot_r=min(2.5*n, part.total), flats=int(part.wrench))
    if part.wrench:
        # spec data belongs to the independent reader's module, which can also
        # be loaded by the registry under a different package name.
        from importlib import import_module
        data = import_module(type(part).__module__)
        row = data.FLATS[part.size]
        p.update(flat_at=part.flat_at, flat_width=row['width'], flat_length=row['flat_length'])
    if part.step_p:
        p.update(step_d=part.step_p, step_f=part.step_f,
                 step_t=part.step_t or 1, both_ends=int(bool(part.step_t)))
    if part.flat_length is not None:
        from importlib import import_module
        data = import_module(type(part).__module__)
        p.update(cut_length=part.flat_length, cut_start=part.flat_start,
                 cut_depth=data.DEPTHS[part.size]['depth'])
        if part.flat_end is not None:
            p['cut_end'] = part.flat_end
    return dict(configuration=part.size, parameters=p)

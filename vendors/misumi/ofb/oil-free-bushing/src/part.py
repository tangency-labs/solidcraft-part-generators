"""Registered routing for prepared US recipes and independent measurements."""
from dataclasses import dataclass

from runtime.check import run_measure

from . import ordering


@dataclass(frozen=True)
class Part:
    code: str
    spec: dict


def parse(code, **opts):
    if opts:
        raise ValueError('no ordering alterations are listed for these US types')
    spec = ordering.catalogue(code)
    if spec['type'] in ('MPTSZ', 'MPTNZ'):
        raise ValueError(spec['type'] + ': valid type, not modeled (2019 US p.447)')
    return Part(code.strip().upper(), spec)


def check(part, design, out):
    from . import check as straight_check, bronze_check, round_check
    kind = part.spec['type']
    if kind in ('SHBZ', 'SHBR', 'SHFZ', 'MPGZ'):
        return bronze_check.check(part, design, out, measure=run_measure)
    if kind in ('MPTZ', 'SHTZ', 'SHTNZ'):
        return round_check.check(part, design, out, measure=run_measure)
    return straight_check.check(part, design, out, measure=run_measure)
